#include "pc/calculator.hpp"
#include "pc/math_helpers.hpp"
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
    int e = v == 0 ? 0 : 3 * static_cast<int>(floor_calc(log10_calc(std::abs(v)) / 3));
    double mantissa = v;
    // Repeated bounded scaling avoids 10^-324 underflow.
    int remain = e;
    while (remain > 0) {
        mantissa /= 1000;
        remain -= 3;
    }
    while (remain < 0) {
        mantissa *= 1000;
        remain += 3;
    }
    auto text = format_number(mantissa, digits);
    if (std::abs(parse_double_calc(text.c_str(), nullptr)) >= 1000) {
        mantissa /= 1000;
        e += 3;
        text = format_number(mantissa, digits);
    }
    return text + "e" + (e >= 0 ? "+" : "") + std::to_string(e);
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
                if (a < 0 || a != floor_calc(a)) {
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
            double v = pow_calc(a, b);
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
            double a = parse_double_calc(start, &end);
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
                        return checked(fmod_calc(a, b));
                    }
                    if (name == "root") {
                        if (b == 0) {
                            fail(MathError::Domain);
                            return 0;
                        }
                        if (a < 0 && b == floor_calc(b) && fmod_calc(std::abs(b), 2) == 1)
                            return checked(-pow_calc(-a, 1 / b));
                        return checked(pow_calc(a, 1 / b));
                    }
                    if (name == "logb") {
                        if (a <= 0 || b <= 0 || b == 1) {
                            fail(MathError::Domain);
                            return 0;
                        }
                        return checked(log_calc(a) / log_calc(b));
                    }
                    if (name == "ncr" || name == "npr") {
                        if (a < 0 || b < 0 || a != floor_calc(a) || b != floor_calc(b) || b > a ||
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
                double radians = env.gradian ? a * pi / 200 : env.degrees ? a * pi / 180 : a;
                if (name == "sin")
                    return checked(std::sin(radians));
                if (name == "cos")
                    return checked(std::cos(radians));
                if (name == "tan")
                    return checked(std::tan(radians));
                if (name == "asin" || name == "acos" || name == "atan") {
                    double b = name == "asin"   ? asin_calc(a)
                               : name == "acos" ? acos_calc(a)
                                                : atan_calc(a);
                    return checked(env.gradian ? b * 200 / pi : env.degrees ? b * 180 / pi : b);
                }
                if (name == "sqrt")
                    return checked(std::sqrt(a));
                if (name == "ln")
                    return checked(log_calc(a));
                if (name == "log")
                    return checked(log10_calc(a));
                if (name == "abs")
                    return std::abs(a);
                if (name == "exp") {
                    double v = exp_calc(a);
                    if (v == 0)
                        fail(MathError::Underflow);
                    return checked(v);
                }
                if (name == "floor")
                    return floor_calc(a);
                if (name == "ceil")
                    return ceil_calc(a);
                if (name == "round")
                    return round_calc(a);
                if (name == "sinh")
                    return checked(sinh_calc(a));
                if (name == "cosh")
                    return checked(cosh_calc(a));
                if (name == "tanh")
                    return checked(tanh_calc(a));
                if (name == "asinh")
                    return checked(asinh_calc(a));
                if (name == "acosh")
                    return checked(acosh_calc(a));
                if (name == "atanh")
                    return checked(atanh_calc(a));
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
                return exp_calc(1.0);
            if (name == "x")
                return env.x;
            if (name == "theta")
                return env.variables[19];
            if (name == "y")
                return env.variables[24]; // 3D / two-variable f(x,y) uses Y
            if (name == "z")
                return env.variables[25]; // 3D implicit F(x,y,z) uses Z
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
