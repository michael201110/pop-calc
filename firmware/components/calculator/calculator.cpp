#include "pc/calculator.hpp"
#include <algorithm>
#include <cctype>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
namespace pc {
const char *math_error_name(MathError e) {
    switch (e) {
    case MathError::None:
        return "";
    case MathError::Syntax:
        return "Syntax error";
    case MathError::UnknownName:
        return "Unknown name";
    case MathError::Domain:
        return "Domain error";
    case MathError::DivideByZero:
        return "Division by zero";
    case MathError::Overflow:
        return "Numeric overflow";
    case MathError::Underflow:
        return "Numeric underflow";
    case MathError::TooLong:
        return "Expression limit (256)";
    default:
        return "Nesting limit (48)";
    }
}
std::string format_number(double v, int digits) {
    digits = std::max(1, std::min(17, digits));
    char b[80];
    std::snprintf(b, sizeof(b), "%.*g", digits, v == 0 ? 0 : v);
    return b;
}
std::string format_number(double v, int digits, NumberFormat mode) {
    digits = std::max(1, std::min(17, digits));
    if (mode == NumberFormat::General || !std::isfinite(v))
        return format_number(v, digits);
    char b[96];
    if (mode == NumberFormat::Scientific) {
        std::snprintf(b, sizeof(b), "%.*e", digits - 1, v == 0 ? 0 : v);
        return b;
    }

    const int base_exponent =
        v == 0 ? 0 : 3 * static_cast<int>(std::floor(std::log10(std::abs(v)) / 3));
    double mantissa = v == 0 ? 0 : v;
    // Bounded scaling keeps subnormals representable and preserves the
    // calculator's existing rounding for the engineering mantissa.
    for (int e = base_exponent; e > 0; e -= 3)
        mantissa /= 1000;
    for (int e = base_exponent; e < 0; e += 3)
        mantissa *= 1000;

    // Use the rounded digits and exponent separately so the mantissa never
    // contributes a second exponent, including when rounding reaches 1000.
    std::snprintf(b, sizeof(b), "%.*e", digits - 1, mantissa);
    const std::string rounded(b);
    const auto marker = rounded.find_first_of("eE");
    const int scientific_exponent = std::atoi(b + marker + 1);
    const int shift = (scientific_exponent % 3 + 3) % 3;
    const int exponent = base_exponent + scientific_exponent - shift;
    const auto integral_digits = static_cast<std::size_t>(shift + 1);

    std::string significand;
    for (std::size_t i = 0; i < marker; ++i) {
        if (rounded[i] >= '0' && rounded[i] <= '9')
            significand.push_back(rounded[i]);
    }
    if (significand.size() < integral_digits)
        significand.resize(integral_digits, '0');
    while (significand.size() > integral_digits && significand.back() == '0')
        significand.pop_back();
    if (significand.size() > integral_digits)
        significand.insert(integral_digits, 1, '.');
    if (rounded.front() == '-')
        significand.insert(0, 1, '-');
    return significand + "e" + (exponent >= 0 ? "+" : "") + std::to_string(exponent);
}
namespace {
constexpr double pi = 3.14159265358979323846;
struct Parser {
    std::string s;
    const Environment &env;
    std::size_t pos = 0;
    int depth = 0;
    Result result;
    void fail(MathError e) {
        if (result.error == MathError::None) {
            result.error = e;
            result.position = pos;
        }
    }
    void space() {
        while (pos < s.size() && std::isspace(static_cast<unsigned char>(s[pos])))
            ++pos;
    }
    bool take(char c) {
        space();
        if (pos < s.size() && s[pos] == c) {
            ++pos;
            return true;
        }
        return false;
    }
    double checked(double x) {
        if (!std::isfinite(x))
            fail(std::isnan(x) ? MathError::Domain : MathError::Overflow);
        else if (errno == ERANGE && (x == 0 || std::abs(x) < std::numeric_limits<double>::min()))
            fail(MathError::Underflow);
        return x;
    }
    double expression() {
        double a = term();
        for (;;) {
            if (take('+'))
                a = checked(a + term());
            else if (take('-'))
                a = checked(a - term());
            else
                return a;
        }
    }
    double term() {
        double a = unary();
        for (;;) {
            if (take('*')) {
                double b = unary(), v = a * b;
                if (v == 0 && a != 0 && b != 0)
                    fail(MathError::Underflow);
                a = checked(v);
            } else if (take('/')) {
                double b = unary();
                if (b == 0) {
                    fail(MathError::DivideByZero);
                    return 0;
                }
                double v = a / b;
                if (v == 0 && a != 0)
                    fail(MathError::Underflow);
                a = checked(v);
            } else
                return a;
        }
    }
    double unary() {
        if (++depth > 48) {
            fail(MathError::TooDeep);
            --depth;
            return 0;
        }
        double a;
        if (take('+'))
            a = unary();
        else if (take('-'))
            a = -unary();
        else
            a = power();
        --depth;
        return a;
    }
    double power() {
        double a = primary();
        while (true) {
            if (take('!')) {
                if (a < 0 || a != std::floor(a)) {
                    fail(MathError::Domain);
                    return 0;
                }
                if (a > 170) {
                    fail(MathError::Overflow);
                    return 0;
                }
                double v = 1;
                for (int i = 2; i <= a; ++i)
                    v *= i;
                a = v;
            } else if (take('%'))
                a /= 100;
            else
                break;
        }
        if (take('^')) {
            double b = unary();
            if (a == 0 && b == 0)
                fail(MathError::Domain);
            errno = 0;
            double v = std::pow(a, b);
            if (v == 0 && a != 0)
                fail(MathError::Underflow);
            a = checked(v);
        }
        return a;
    }
    double primary() {
        space();
        if (result.error != MathError::None)
            return 0;
        if (take('(')) {
            double a = expression();
            if (!take(')'))
                fail(MathError::Syntax);
            return a;
        }
        if (pos >= s.size()) {
            fail(MathError::Syntax);
            return 0;
        }
        if (std::isdigit(static_cast<unsigned char>(s[pos])) || s[pos] == '.') {
            char *end = nullptr;
            const char *start = s.c_str() + pos;
            errno = 0;
            double a = std::strtod(start, &end);
            if (end == start) {
                fail(MathError::Syntax);
                ++pos;
                return 0;
            }
            pos = static_cast<std::size_t>(end - s.c_str());
            if (errno == ERANGE)
                fail(std::isfinite(a) ? MathError::Underflow : MathError::Overflow);
            return checked(a);
        }
        if (std::isalpha(static_cast<unsigned char>(s[pos]))) {
            auto begin = pos;
            while (pos < s.size() && std::isalpha(static_cast<unsigned char>(s[pos])))
                ++pos;
            auto name = s.substr(begin, pos - begin);
            if (take('(')) {
                double a = expression();
                double b = 0;
                bool binary = take(',');
                if (binary)
                    b = expression();
                if (!take(')'))
                    fail(MathError::Syntax);
                errno = 0;
                if (binary) {
                    if (name == "mod") {
                        if (b == 0) {
                            fail(MathError::DivideByZero);
                            return 0;
                        }
                        return checked(std::fmod(a, b));
                    }
                    if (name == "root") {
                        if (b == 0) {
                            fail(MathError::Domain);
                            return 0;
                        }
                        if (a < 0 && b == std::floor(b) && std::fmod(std::abs(b), 2) == 1)
                            return checked(-std::pow(-a, 1 / b));
                        return checked(std::pow(a, 1 / b));
                    }
                    if (name == "ncr" || name == "npr") {
                        if (a < 0 || b < 0 || a != std::floor(a) || b != std::floor(b) || b > a ||
                            a > 10000) {
                            fail(MathError::Domain);
                            return 0;
                        }
                        double k = name == "ncr" ? std::min(b, a - b) : b, v = 1;
                        for (int i = 0; i < k; ++i) {
                            v *= (a - i) / (name == "ncr" ? i + 1 : 1);
                            if (!std::isfinite(v)) {
                                fail(MathError::Overflow);
                                return 0;
                            }
                        }
                        return v;
                    }
                    fail(MathError::UnknownName);
                    return 0;
                }
                if (name == "sin" || name == "cos" || name == "tan") {
                    // Reduce degrees before conversion to avoid overflowing
                    // on large finite angles and to recognize exact tan poles.
                    const double angle = env.degrees ? std::remainder(a, 360.0) : a;
                    const double radians = env.degrees ? angle * (pi / 180) : angle;
                    if (name == "sin")
                        return checked(std::sin(radians));
                    if (name == "cos")
                        return checked(std::cos(radians));
                    if (env.degrees && std::abs(angle) == 90) {
                        fail(MathError::Domain);
                        return 0;
                    }
                    return checked(std::tan(radians));
                }
                if (name == "asin" || name == "acos" || name == "atan") {
                    double b = name == "asin"   ? std::asin(a)
                               : name == "acos" ? std::acos(a)
                                                : std::atan(a);
                    return checked(env.degrees ? b * 180 / pi : b);
                }
                if (name == "sqrt")
                    return checked(std::sqrt(a));
                if (name == "ln")
                    return checked(std::log(a));
                if (name == "log")
                    return checked(std::log10(a));
                if (name == "abs")
                    return std::abs(a);
                if (name == "exp") {
                    double v = std::exp(a);
                    if (v == 0)
                        fail(MathError::Underflow);
                    return checked(v);
                }
                if (name == "floor")
                    return std::floor(a);
                if (name == "ceil")
                    return std::ceil(a);
                if (name == "round")
                    return std::round(a);
                if (name == "sinh")
                    return checked(std::sinh(a));
                if (name == "cosh")
                    return checked(std::cosh(a));
                if (name == "tanh")
                    return checked(std::tanh(a));
                if (name == "asinh")
                    return checked(std::asinh(a));
                if (name == "acosh")
                    return checked(std::acosh(a));
                if (name == "atanh")
                    return checked(std::atanh(a));
                if (name == "deg")
                    return checked(a * 180 / pi);
                if (name == "rad")
                    return checked(a * pi / 180);
                fail(MathError::UnknownName);
                return 0;
            }
            if (name == "pi")
                return pi;
            if (name == "e")
                return std::exp(1.0);
            if (name == "x")
                return env.x;
            if (name == "ans")
                return env.ans;
            if (name.size() == 1 && name[0] >= 'A' && name[0] <= 'Z')
                return env.variables[name[0] - 'A'];
            fail(MathError::UnknownName);
            return 0;
        }
        fail(MathError::Syntax);
        ++pos;
        return 0;
    }
};
} // namespace
Result Calculator::evaluate(std::string_view s, const Environment &env) const {
    if (s.size() > 256)
        return {0, MathError::TooLong, 256};
    Parser p{std::string(s), env, 0, 0, {}};
    p.result.value = p.expression();
    p.space();
    if (p.pos != p.s.size())
        p.fail(MathError::Syntax);
    return p.result;
}
} // namespace pc
