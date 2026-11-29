// Host developer utility. This is file-fixture I/O, never camera/USB hardware.
#include "pc/photos.hpp"
#ifndef ESP_PLATFORM
#include <algorithm>
#include <cerrno>
#include <charconv>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <string>
#include <system_error>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <fcntl.h>
#include <io.h>
#include <process.h>
#include <share.h>
#include <sys/stat.h>
#else
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace {
namespace fs = std::filesystem;
constexpr std::size_t maximum_jpeg_bytes = 2u * 1024 * 1024;
constexpr const char *scope = "HOST DEVELOPER FILE REPOSITORY; NO CAMERA CAPTURE OR USB DEVICE";

std::string quote(std::string_view input) {
    std::string output = "\"";
    for (unsigned char c : input) {
        if (c == '"' || c == '\\') {output += '\\';output += char(c);}
        else if (c < 32) {char escaped[7];std::snprintf(escaped, sizeof(escaped), "\\u%04x", unsigned(c));output += escaped;}
        else output += char(c);
    }
    return output + '"';
}

int error(pc::Status status, std::string_view reason, bool usage = false) {
    std::cout << "{\"status\":" << quote(pc::status_name(status)) << ",\"error\":" << quote(reason)
              << ",\"scope\":" << quote(scope) << ",\"physical_testing\":false}\n";
    return usage ? 2 : 3;
}

void help() {
    std::cout << "popcalc_photo_tool --root DIRECTORY [--restricted] COMMAND\n"
                 "  list\n  import JPEG_PATH\n  verify DECIMAL_ID\n"
                 "  export DECIMAL_ID NEW_PATH\n  delete confirm DECIMAL_ID\n\n"
                 "Host developer file repository only; no camera capture or USB device.\n"
                 "JPEG limit: 2 MiB; catalog limit: 64 files; software quota: 48 MiB.\n"
                 "No output is overwritten. Existing damaged catalogs are not formatted.\n"
                 "Delete updates the catalog; recovery generations may retain bytes. It is not secure erase.\n"
                 "--restricted blocks repository access; this standalone utility does not\n"
                 "infer calculator exam policy and is not an exam security boundary.\n";
}

bool id_value(std::string_view text, uint32_t &id) {
    if (text.empty() || text.size() > 10 || text[0] == '0' ||
        !std::all_of(text.begin(), text.end(), [](char c) {return c >= '0' && c <= '9';})) return false;
    const auto result = std::from_chars(text.data(), text.data() + text.size(), id);
    return result.ec == std::errc{} && result.ptr == text.data() + text.size() && id != 0;
}

bool unsafe(const fs::path &path) {
    std::error_code ec;
    const auto state = fs::symlink_status(path, ec);
    if (ec && ec != std::errc::no_such_file_or_directory) return true;
    if (fs::is_symlink(state)) return true;
#ifdef _WIN32
    const auto attributes = GetFileAttributesW(path.c_str());
    if (attributes != INVALID_FILE_ATTRIBUTES && (attributes & FILE_ATTRIBUTE_REPARSE_POINT)) return true;
#endif
    return false;
}

bool safe_absolute(const fs::path &input, fs::path &output) {
    std::error_code ec;
    output = fs::absolute(input, ec).lexically_normal();
    if (ec || output.empty()) return false;
    fs::path part;
    for (const auto &element : output) {part /= element;if (unsafe(part)) return false;}
    return true;
}

bool inside(const fs::path &directory, const fs::path &path) {
    std::error_code ec;
    const auto relative = fs::relative(path, directory, ec);
    if (ec || relative.empty() || relative.is_absolute()) return true;
    return *relative.begin() != "..";
}

bool input_bytes(const fs::path &source, std::string &bytes) {
    fs::path path;
    if (!safe_absolute(source, path)) return false;
    std::error_code ec;
    if (!fs::is_regular_file(path, ec) || ec) return false;
    const auto size = fs::file_size(path, ec);
    if (ec || !size || size > maximum_jpeg_bytes) return false;
    std::ifstream input(path, std::ios::binary);
    if (!input) return false;
    bytes.resize(std::size_t(size));
    input.read(bytes.data(), std::streamsize(bytes.size()));
    if (input.gcount() != std::streamsize(bytes.size()) || input.peek() != std::char_traits<char>::eof()) {
        bytes.clear();return false;
    }
    return true;
}

int exclusive_file(const fs::path &path) {
#ifdef _WIN32
    int descriptor = -1;
    if (_wsopen_s(&descriptor, path.c_str(), _O_WRONLY | _O_CREAT | _O_EXCL | _O_BINARY,
                 _SH_DENYRW, _S_IREAD | _S_IWRITE)) return -1;
    return descriptor;
#else
    return ::open(path.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
#endif
}

bool write_and_commit(int descriptor, std::string_view bytes) {
    while (!bytes.empty()) {
        const auto size = std::min<std::size_t>(bytes.size(), 65536);
#ifdef _WIN32
        const int wrote = _write(descriptor, bytes.data(), unsigned(size));
#else
        const auto wrote = ::write(descriptor, bytes.data(), size);
#endif
        if (wrote < 0 && errno == EINTR) continue;
        if (wrote <= 0) return false;
        bytes.remove_prefix(std::size_t(wrote));
    }
#ifdef _WIN32
    return _commit(descriptor) == 0;
#else
    return fsync(descriptor) == 0;
#endif
}

bool close_file(int descriptor) {
#ifdef _WIN32
    return _close(descriptor) == 0;
#else
    return ::close(descriptor) == 0;
#endif
}

bool publish_new(const fs::path &temporary, const fs::path &destination) {
#ifdef _WIN32
    // Omitting REPLACE_EXISTING is intentional, including during a race.
    return MoveFileExW(temporary.c_str(), destination.c_str(), MOVEFILE_WRITE_THROUGH) != 0;
#else
    // Same-directory hard-link publication is atomic and cannot replace a name.
    if (::link(temporary.c_str(), destination.c_str()) != 0) return false;
    ::unlink(temporary.c_str());
    return true;
#endif
}

pc::Status export_new(const fs::path &root, const fs::path &requested, std::string_view bytes) {
    fs::path destination;
    if (!safe_absolute(requested, destination) || destination.filename().empty() ||
        inside(root, destination)) return pc::Status::Invalid;
    std::error_code ec;
    if (!fs::is_directory(destination.parent_path(), ec) || ec) return pc::Status::Invalid;
    const auto state = fs::symlink_status(destination, ec);
    if ((ec && ec != std::errc::no_such_file_or_directory) || state.type() != fs::file_type::not_found)
        return pc::Status::Blocked;
#ifdef _WIN32
    const auto pid = _getpid();
#else
    const auto pid = getpid();
#endif
    fs::path temporary;
    int descriptor = -1;
    for (unsigned attempt = 0; attempt < 32 && descriptor < 0; ++attempt) {
        temporary = destination;
        temporary += ".popcalc-photo-" + std::to_string(pid) + "-" + std::to_string(attempt) + ".pending";
        descriptor = exclusive_file(temporary);
    }
    if (descriptor < 0) return pc::Status::IoError;
    const bool written = write_and_commit(descriptor, bytes);
    const bool closed = close_file(descriptor);
    const bool published = written && closed && publish_new(temporary, destination);
    // Only our exclusively created temporary name is eligible for cleanup.
    if (!published) {std::error_code ignored;fs::remove(temporary, ignored);return pc::Status::IoError;}
#ifndef _WIN32
    const int directory = ::open(destination.parent_path().c_str(), O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
    if (directory < 0) return pc::Status::IoError;
    const bool flushed = fsync(directory) == 0;
    ::close(directory);
    if (!flushed) return pc::Status::IoError; // Complete file exists, durability acknowledgement failed.
#endif
    return pc::Status::Ok;
}

void photo_json(const pc::PhotoInfo &photo) {
    std::cout << "{\"id\":" << photo.id << ",\"name\":" << quote(photo.name)
              << ",\"bytes\":" << photo.bytes << ",\"width\":" << photo.width
              << ",\"height\":" << photo.height << ",\"crc32\":" << photo.crc32 << '}';
}

int run(int argc, char **argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--help") {help();return 0;}
    fs::path root;
    bool restricted = false, root_set = false;
    int next = 1;
    while (next < argc && std::string_view(argv[next]).substr(0, 2) == "--") {
        const std::string_view option = argv[next++];
        if (option == "--root" && !root_set && next < argc && argv[next][0]) {
            root = argv[next++];root_set = true;
        } else if (option == "--restricted" && !restricted) restricted = true;
        else return error(pc::Status::Invalid, "Invalid or duplicate option; use --help", true);
    }
    if (!root_set || next >= argc) return error(pc::Status::Invalid, "An explicit --root and command are required", true);
    const std::string command = argv[next++];
    const int operands = argc - next;
    uint32_t id = 0;
    if (command == "list") {if (operands) return error(pc::Status::Invalid, "list takes no operands", true);}
    else if (command == "import") {if (operands != 1) return error(pc::Status::Invalid, "import requires one JPEG path", true);}
    else if (command == "verify" || command == "export") {
        if (operands != (command == "verify" ? 1 : 2) || !id_value(argv[next], id))
            return error(pc::Status::Invalid, "Expected a positive decimal catalog ID and exact operands", true);
    } else if (command == "delete") {
        if (operands != 2 || std::string_view(argv[next]) != "confirm" || !id_value(argv[next + 1], id))
            return error(pc::Status::Invalid, "Deletion requires: delete confirm DECIMAL_ID", true);
    } else return error(pc::Status::Invalid, "Unknown command; use --help", true);
    if (restricted) return error(pc::Status::Blocked, "Repository access blocked by requested restricted policy");
    fs::path absolute_root;
    if (!safe_absolute(root, absolute_root)) return error(pc::Status::Invalid, "Unsafe repository root");
    std::string incoming;
    if (command == "import" && !input_bytes(argv[next], incoming))
        return error(pc::Status::Invalid, "Input must be a readable regular JPEG file of at most 2 MiB");
    pc::FilePhotoStore storage(absolute_root.string());
    if (storage.ready() != pc::Status::Ok) return error(storage.ready(), "Repository unavailable or already owned by another process");
    pc::PhotoRepository repository(storage);
    pc::Status status = pc::Status::Invalid;
    if (command == "list") {
        pc::PhotoCatalog catalog;
        status = repository.list(catalog);
        if (status != pc::Status::Ok) return error(status, repository.last_error());
        std::cout << "{\"status\":\"OK\",\"count\":" << catalog.count << ",\"used_bytes\":" << catalog.used_bytes
                  << ",\"capacity_bytes\":" << catalog.capacity_bytes << ",\"recovery_required\":" << (repository.recovery_required()?"true":"false") << ",\"photos\":[";
        for (std::size_t i = 0; i < catalog.count; ++i) {if (i) std::cout << ',';photo_json(catalog.entries[i]);}
        std::cout << "],\"scope\":" << quote(scope) << ",\"physical_testing\":false}\n";
        return 0;
    }
    if (command == "import") {
        pc::PhotoInfo created;
        status = repository.import_jpeg(incoming, created);
        if (status != pc::Status::Ok) return error(status, repository.last_error());
        std::cout << "{\"status\":\"OK\",\"imported\":";photo_json(created);
        std::cout << ",\"scope\":" << quote(scope) << ",\"physical_testing\":false}\n";
        return 0;
    }
    if (command == "verify") status = repository.verify(id);
    else if (command == "delete") status = repository.erase(id);
    else {
        std::string jpeg;
        status = repository.read(id, jpeg); // Bounded complete CRC + JPEG structure validation.
        if (status != pc::Status::Ok) return error(status, repository.last_error());
        status = export_new(absolute_root, argv[next + 1], jpeg);
        if (status != pc::Status::Ok) return error(status, "Export failed or durability unconfirmed; inspect destination before retry. Destination must be new, external to the repository, and writable");
    }
    if (status != pc::Status::Ok) return error(status, repository.last_error());
    std::cout << "{\"status\":\"OK\",\"id\":" << id << ",\"operation\":" << quote(command)
              << ",\"scope\":" << quote(scope) << ",\"physical_testing\":false}\n";
    return 0;
}
} // namespace

int main(int argc, char **argv) {
    try {return run(argc, argv);}
    catch (const std::exception &) {return error(pc::Status::IoError, "Host photo operation failed; no automatic formatting or erase attempted");}
}
#endif
