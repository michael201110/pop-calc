#include "pc/base_n.hpp"
#include <cctype>
#include <cstddef>
#include <new>
#include <string>

namespace pc {
namespace {

constexpr std::size_t kMaxExpressionLength = 256;
constexpr int kMaxDepth = 48;
constexpr uint64_t kUint32Max = 0xFFFFFFFFULL;

struct DepthGuard {
    int &depth;
    explicit DepthGuard(int &d) : depth(d) { ++depth; }
    ~DepthGuard() { --depth; }
};

class Parser {
  public:
    explicit Parser(std::string_view input) : s_(input) {}

    bool run(uint32_t &out) {
        skip();
        if (pos_ >= s_.size()) {
            fail("Empty expression");
            return false;
        }
        uint32_t value = parse_or();
        if (failed_)
            return false;
        skip();
        if (pos_ != s_.size()) {
            fail("Unexpected trailing input");
            return false;
        }
        out = value;
        return true;
    }

    const std::string &error() const { return error_; }

  private:
    std::string_view s_;
    std::size_t pos_ = 0;
    int depth_ = 0;
    bool failed_ = false;
    std::string error_;

    void skip() {
        while (pos_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[pos_])))
            ++pos_;
    }

    void fail(const std::string &message) {
        if (failed_)
            return;
        failed_ = true;
        error_ = message + " at position " + std::to_string(pos_ + 1);
    }

    bool take(char c) {
        skip();
        if (pos_ < s_.size() && s_[pos_] == c) {
            ++pos_;
            return true;
        }
        return false;
    }

    // Match a whole ASCII word operator (case-insensitive). On a mismatch the
    // cursor is left unchanged so word operators can be tried at several
    // precedence levels without losing input.
    bool match_word(std::string_view word) {
        std::size_t save = pos_;
        skip();
        if (pos_ >= s_.size() || !std::isalpha(static_cast<unsigned char>(s_[pos_]))) {
            pos_ = save;
            return false;
        }
        std::size_t begin = pos_;
        while (pos_ < s_.size() && std::isalpha(static_cast<unsigned char>(s_[pos_])))
            ++pos_;
        std::size_t length = pos_ - begin;
        bool matches = length == word.size();
        for (std::size_t i = 0; matches && i < length; ++i) {
            unsigned char c = static_cast<unsigned char>(s_[begin + i]);
            if (std::toupper(c) != static_cast<unsigned char>(word[i]))
                matches = false;
        }
        if (!matches) {
            pos_ = save;
            return false;
        }
        return true;
    }

    static int digit_value(char c) {
        if (c >= '0' && c <= '9')
            return c - '0';
        if (c >= 'a' && c <= 'f')
            return 10 + (c - 'a');
        if (c >= 'A' && c <= 'F')
            return 10 + (c - 'A');
        return -1;
    }

    uint32_t parse_or() {
        uint32_t a = parse_xor();
        while (!failed_) {
            if (take('|')) {
                uint32_t b = parse_xor();
                a = a | b;
            } else if (match_word("OR")) {
                uint32_t b = parse_xor();
                a = a | b;
            } else {
                break;
            }
        }
        return a;
    }

    uint32_t parse_xor() {
        uint32_t a = parse_and();
        while (!failed_) {
            if (take('^')) {
                uint32_t b = parse_and();
                a = a ^ b;
            } else if (match_word("XOR")) {
                uint32_t b = parse_and();
                a = a ^ b;
            } else {
                break;
            }
        }
        return a;
    }

    uint32_t parse_and() {
        uint32_t a = parse_shift();
        while (!failed_) {
            if (take('&')) {
                uint32_t b = parse_shift();
                a = a & b;
            } else if (match_word("AND")) {
                uint32_t b = parse_shift();
                a = a & b;
            } else {
                break;
            }
        }
        return a;
    }

    uint32_t parse_shift() {
        uint32_t a = parse_add();
        while (!failed_) {
            skip();
            if (pos_ + 1 < s_.size() && s_[pos_] == '<' && s_[pos_ + 1] == '<') {
                pos_ += 2;
                uint32_t b = parse_add();
                a = b >= 32 ? 0u : static_cast<uint32_t>(a << b);
            } else if (pos_ + 1 < s_.size() && s_[pos_] == '>' && s_[pos_ + 1] == '>') {
                pos_ += 2;
                uint32_t b = parse_add();
                a = b >= 32 ? 0u : static_cast<uint32_t>(a >> b);
            } else {
                break;
            }
        }
        return a;
    }

    uint32_t parse_add() {
        uint32_t a = parse_mul();
        while (!failed_) {
            if (take('+')) {
                uint32_t b = parse_mul();
                a = static_cast<uint32_t>(static_cast<uint64_t>(a) + b);
            } else if (take('-')) {
                uint32_t b = parse_mul();
                a = static_cast<uint32_t>(static_cast<uint64_t>(a) - b);
            } else {
                break;
            }
        }
        return a;
    }

    uint32_t parse_mul() {
        uint32_t a = parse_unary();
        while (!failed_) {
            skip();
            if (pos_ < s_.size() && s_[pos_] == '*') {
                ++pos_;
                uint32_t b = parse_unary();
                a = static_cast<uint32_t>(static_cast<uint64_t>(a) * b);
            } else if (pos_ < s_.size() && s_[pos_] == '/') {
                ++pos_;
                uint32_t b = parse_unary();
                if (failed_)
                    return 0;
                if (b == 0) {
                    fail("Division by zero");
                    return 0;
                }
                a = a / b;
            } else if (pos_ < s_.size() && s_[pos_] == '%') {
                ++pos_;
                uint32_t b = parse_unary();
                if (failed_)
                    return 0;
                if (b == 0) {
                    fail("Modulo by zero");
                    return 0;
                }
                a = a % b;
            } else {
                break;
            }
        }
        return a;
    }

    uint32_t parse_unary() {
        if (failed_)
            return 0;
        skip();
        if (pos_ >= s_.size()) {
            fail("Unexpected end of expression");
            return 0;
        }
        if (depth_ >= kMaxDepth) {
            fail("Expression too deeply nested");
            return 0;
        }
        DepthGuard guard(depth_);
        char c = s_[pos_];
        if (c == '+') {
            ++pos_;
            return parse_unary();
        }
        if (c == '-') {
            ++pos_;
            uint32_t v = parse_unary();
            return static_cast<uint32_t>(0u - v);
        }
        if (c == '~') {
            ++pos_;
            uint32_t v = parse_unary();
            return static_cast<uint32_t>(~v);
        }
        if (match_word("NOT")) {
            uint32_t v = parse_unary();
            return static_cast<uint32_t>(~v);
        }
        return parse_primary();
    }

    uint32_t parse_primary() {
        if (failed_)
            return 0;
        skip();
        if (pos_ >= s_.size()) {
            fail("Unexpected end of expression");
            return 0;
        }
        char c = s_[pos_];
        if (c == '(') {
            ++pos_;
            uint32_t value = parse_or();
            if (failed_)
                return 0;
            skip();
            if (pos_ >= s_.size() || s_[pos_] != ')') {
                fail("Missing ')'");
                return 0;
            }
            ++pos_;
            return value;
        }
        if (c >= '0' && c <= '9')
            return parse_number();
        if (std::isalpha(static_cast<unsigned char>(c))) {
            std::size_t begin = pos_;
            while (pos_ < s_.size() && std::isalpha(static_cast<unsigned char>(s_[pos_])))
                ++pos_;
            std::string name(s_.substr(begin, pos_ - begin));
            fail("Unknown operator or name '" + name + "'");
            return 0;
        }
        std::string shown;
        if (std::isprint(static_cast<unsigned char>(c)))
            shown.assign(1, c);
        else
            shown = "?";
        fail("Unexpected character '" + shown + "'");
        return 0;
    }

    uint32_t parse_number() {
        int base = 10;
        if (s_[pos_] == '0' && pos_ + 1 < s_.size()) {
            char p = s_[pos_ + 1];
            if (p == 'x' || p == 'X')
                base = 16;
            else if (p == 'b' || p == 'B')
                base = 2;
            else if (p == 'o' || p == 'O')
                base = 8;
            if (base != 10)
                pos_ += 2;
        }

        std::size_t digits_begin = pos_;
        uint64_t acc = 0;
        const uint64_t ub = static_cast<uint64_t>(base);

        if (base != 10) {
            while (pos_ < s_.size()) {
                int d = digit_value(s_[pos_]);
                if (d < 0 || d >= base)
                    break;
                if (acc > (kUint32Max - static_cast<uint64_t>(d)) / ub) {
                    fail("Literal exceeds 32-bit unsigned range");
                    return 0;
                }
                acc = acc * ub + static_cast<uint64_t>(d);
                ++pos_;
            }
            if (pos_ == digits_begin) {
                fail("Missing digits after base prefix");
                return 0;
            }
            if (pos_ < s_.size()) {
                unsigned char next = static_cast<unsigned char>(s_[pos_]);
                if (std::isalnum(next) || next == '_') {
                    fail("Invalid digit in base-prefixed literal");
                    return 0;
                }
            }
            return static_cast<uint32_t>(acc);
        }

        while (pos_ < s_.size() && s_[pos_] >= '0' && s_[pos_] <= '9') {
            uint64_t d = static_cast<uint64_t>(s_[pos_] - '0');
            if (acc > (kUint32Max - d) / 10ULL) {
                fail("Literal exceeds 32-bit unsigned range");
                return 0;
            }
            acc = acc * 10ULL + d;
            ++pos_;
        }
        return static_cast<uint32_t>(acc);
    }
};

} // namespace

bool evaluate_base_n(std::string_view expression, uint32_t &result, std::string &error) {
    result = 0;
    error.clear();
#if defined(__cpp_exceptions)
    try {
#endif
        if (expression.size() > kMaxExpressionLength) {
            error = "Expression too long (max 256 characters)";
            return false;
        }
        Parser parser(expression);
        uint32_t value = 0;
        if (!parser.run(value)) {
            error = parser.error();
            if (error.empty())
                error = "Syntax error";
            return false;
        }
        result = value;
        error.clear();
        return true;
#if defined(__cpp_exceptions)
    } catch (const std::bad_alloc &) {
        result = 0;
        error = "Out of memory";
        return false;
    } catch (...) {
        result = 0;
        error = "Evaluation failed";
        return false;
    }
#endif
}

std::string format_base_n(uint32_t value, int base) {
    if (base != 2 && base != 8 && base != 10 && base != 16)
        return "";
#if defined(__cpp_exceptions)
    try {
#endif
        if (value == 0)
            return "0";
        static const char digits[] = "0123456789ABCDEF";
        char buffer[33];
        int count = 0;
        uint32_t v = value;
        uint32_t ub = static_cast<uint32_t>(base);
        while (v != 0 && count < 33) {
            buffer[count++] = digits[v % ub];
            v /= ub;
        }
        std::string out;
        out.reserve(static_cast<std::size_t>(count));
        while (count > 0)
            out.push_back(buffer[--count]);
        return out;
#if defined(__cpp_exceptions)
    } catch (...) {
        return "";
    }
#endif
}

std::string format_base_n_all(uint32_t value) {
#if defined(__cpp_exceptions)
    try {
#endif
        std::string out;
        out.reserve(64);
        out += "HEX ";
        out += format_base_n(value, 16);
        out += "  DEC ";
        out += format_base_n(value, 10);
        out += "  OCT ";
        out += format_base_n(value, 8);
        out += "  BIN ";
        out += format_base_n(value, 2);
        return out;
#if defined(__cpp_exceptions)
    } catch (...) {
        return "";
    }
#endif
}

} // namespace pc
