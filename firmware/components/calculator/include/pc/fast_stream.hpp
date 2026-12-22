#pragma once
#include <algorithm>
#include <cctype>
#include <cmath>
#include "pc/math_helpers.hpp"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <string_view>
#include <type_traits>

namespace pc {

// Lightweight replacement for the small subset of std::ostringstream /
// std::istringstream used by the calculator. Keeping iostreams out of the
// firmware avoids pulling ~40 KiB of libstdc++ locale/facet/stream code into
// the 1 MiB ESP32-P4 app partition.
struct SetPrecision {
    int digits;
};
inline SetPrecision setprecision(int digits) { return {digits}; }

class FastOut {
    std::string buf_;
    int precision_ = 6;

  public:
    FastOut &operator<<(const char *s) {
        if (s) buf_ += s;
        return *this;
    }
    FastOut &operator<<(const std::string &s) {
        buf_ += s;
        return *this;
    }
    FastOut &operator<<(std::string_view s) {
        buf_.append(s.data(), s.size());
        return *this;
    }
    FastOut &operator<<(char c) {
        buf_.push_back(c);
        return *this;
    }
    FastOut &operator<<(bool v) {
        buf_.push_back(v ? '1' : '0');
        return *this;
    }
    template <typename T, typename std::enable_if_t<std::is_integral_v<T> && !std::is_same_v<T, char> &&
                                                    !std::is_same_v<T, bool>, int> = 0>
    FastOut &operator<<(T v) {
        if constexpr (std::is_signed_v<T>) buf_ += std::to_string(static_cast<long long>(v));
        else buf_ += std::to_string(static_cast<unsigned long long>(v));
        return *this;
    }
    FastOut &operator<<(double v) {
        char b[64];
        std::snprintf(b, sizeof b, "%.*g", precision_, v == 0.0 ? 0.0 : v);
        buf_ += b;
        return *this;
    }
    FastOut &operator<<(float v) { return *this << double(v); }
    FastOut &operator<<(SetPrecision p) {
        precision_ = std::clamp(p.digits, 1, 17);
        return *this;
    }
    std::string str() const { return buf_; }
    std::size_t tellp() const { return buf_.size(); }
    void clear() { buf_.clear(); }
};

struct QuotedProxy {
    const std::string *ro = nullptr;
    std::string *rw = nullptr;
};
inline QuotedProxy quoted(const std::string &s) { return {&s, nullptr}; }
inline QuotedProxy quoted(std::string &s) { return {&s, &s}; }

inline FastOut &operator<<(FastOut &out, const QuotedProxy &q) {
    out << '"';
    if (q.ro) {
        for (char c : *q.ro) {
            if (c == '"' || c == '\\') out << '\\';
            out << c;
        }
    }
    out << '"';
    return out;
}

class FastIn {
    std::string data_;
    std::size_t pos_ = 0;
    bool ok_ = true;

    void skip_ws() {
        while (pos_ < data_.size() && std::isspace(static_cast<unsigned char>(data_[pos_]))) ++pos_;
    }
    bool parse_signed(long long &out) {
        if (!ok_) return false;
        skip_ws();
        if (pos_ >= data_.size()) { ok_ = false; return false; }
        std::size_t p = pos_;
        bool neg = false;
        if (data_[p] == '+' || data_[p] == '-') { neg = data_[p] == '-'; ++p; }
        if (p >= data_.size() || !std::isdigit(static_cast<unsigned char>(data_[p]))) {
            ok_ = false;
            return false;
        }
        const unsigned long long limit = neg ? 9223372036854775808ULL : 9223372036854775807ULL;
        unsigned long long acc = 0;
        bool sat = false;
        while (p < data_.size() && std::isdigit(static_cast<unsigned char>(data_[p]))) {
            const unsigned d = static_cast<unsigned>(data_[p] - '0');
            if (!sat) {
                if (acc > (limit - d) / 10) { acc = limit; sat = true; }
                else acc = acc * 10 + d;
            }
            ++p;
        }
        if (neg) out = acc >= 9223372036854775808ULL ? (-9223372036854775807LL - 1)
                                                     : -static_cast<long long>(acc);
        else out = static_cast<long long>(acc);
        pos_ = p;
        return true;
    }
    bool parse_unsigned(unsigned long long &out) {
        if (!ok_) return false;
        skip_ws();
        if (pos_ >= data_.size() || data_[pos_] == '-') { ok_ = false; return false; }
        std::size_t p = pos_;
        if (data_[p] == '+') ++p;
        if (p >= data_.size() || !std::isdigit(static_cast<unsigned char>(data_[p]))) {
            ok_ = false;
            return false;
        }
        unsigned long long acc = 0;
        bool sat = false;
        while (p < data_.size() && std::isdigit(static_cast<unsigned char>(data_[p]))) {
            const unsigned d = static_cast<unsigned>(data_[p] - '0');
            if (!sat) {
                if (acc > (18446744073709551615ULL - d) / 10) { acc = 18446744073709551615ULL; sat = true; }
                else acc = acc * 10 + d;
            }
            ++p;
        }
        out = acc;
        pos_ = p;
        return true;
    }

  public:
    explicit FastIn(std::string data) : data_(std::move(data)) {}
    explicit FastIn(std::string_view data) : data_(data) {}
    explicit FastIn(const char *data) : data_(data ? data : "") {}
    bool good() const { return ok_; }
    explicit operator bool() const { return ok_; }
    bool eof() const { return pos_ >= data_.size(); }
    bool fail() const { return !ok_; }
    void clear() { ok_ = true; }
    const std::string &str() const { return data_; }

    FastIn &operator>>(std::string &out) {
        out.clear();
        if (!ok_) return *this;
        skip_ws();
        if (pos_ >= data_.size()) { ok_ = false; return *this; }
        const std::size_t begin = pos_;
        while (pos_ < data_.size() && !std::isspace(static_cast<unsigned char>(data_[pos_]))) ++pos_;
        out.assign(data_, begin, pos_ - begin);
        return *this;
    }
    FastIn &operator>>(char &out) {
        out = '\0';
        if (!ok_) return *this;
        skip_ws();
        if (pos_ >= data_.size()) { ok_ = false; return *this; }
        out = data_[pos_++];
        return *this;
    }
    template <typename T, typename std::enable_if_t<std::is_integral_v<T> && !std::is_same_v<T, char>, int> = 0>
    FastIn &operator>>(T &out) {
        if constexpr (std::is_signed_v<T>) {
            long long v = 0;
            out = 0;
            if (parse_signed(v)) out = static_cast<T>(v);
        } else {
            unsigned long long v = 0;
            out = 0;
            if (parse_unsigned(v)) out = static_cast<T>(v);
        }
        return *this;
    }
    FastIn &operator>>(double &out) {
        out = 0.0;
        if (!ok_) return *this;
        skip_ws();
        if (pos_ >= data_.size()) { ok_ = false; return *this; }
        const char *start = data_.c_str() + pos_;
        char *end = nullptr;
        const double v = parse_double_calc(start, &end);
        if (end == start) { ok_ = false; return *this; }
        out = v;
        pos_ = static_cast<std::size_t>(end - data_.c_str());
        return *this;
    }
    FastIn &operator>>(float &out) {
        double v = 0;
        *this >> v;
        if (ok_) out = static_cast<float>(v);
        return *this;
    }
    FastIn &operator>>(const QuotedProxy &q) {
        if (!ok_ || !q.rw) { ok_ = false; return *this; }
        skip_ws();
        if (pos_ >= data_.size() || data_[pos_] != '"') { ok_ = false; return *this; }
        ++pos_;
        q.rw->clear();
        bool closed = false;
        while (pos_ < data_.size()) {
            char c = data_[pos_++];
            if (c == '\\') {
                if (pos_ >= data_.size()) { ok_ = false; return *this; }
                q.rw->push_back(data_[pos_++]);
            } else if (c == '"') {
                closed = true;
                break;
            } else {
                q.rw->push_back(c);
            }
        }
        if (!closed) ok_ = false;
        return *this;
    }
    FastIn &getline(std::string &out, char delim = '\n') {
        out.clear();
        if (!ok_ || pos_ >= data_.size()) { ok_ = false; return *this; }
        const std::size_t begin = pos_;
        while (pos_ < data_.size() && data_[pos_] != delim) ++pos_;
        out.assign(data_, begin, pos_ - begin);
        if (pos_ < data_.size() && data_[pos_] == delim) ++pos_;
        return *this;
    }
};

inline FastIn &getline(FastIn &in, std::string &out, char delim = '\n') { return in.getline(out, delim); }

} // namespace pc
