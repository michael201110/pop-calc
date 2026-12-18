#include "pc/complex_calc.hpp"
#include "pc/math_helpers.hpp"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <limits>
#include <cstddef>
#include <cstdlib>
#include <new>
#include <string>
#include <utility>
#include <vector>

namespace pc {
namespace {

using Complex = std::complex<double>;

constexpr double kPi = 3.14159265358979323846;
constexpr std::size_t kMaxLength = 256;
constexpr int kMaxDepth = 48;

bool finite_complex(Complex z) {
    return std::isfinite(z.real()) && std::isfinite(z.imag());
}

Complex c_sin(const Complex &z) {
    const double x = z.real(), y = z.imag();
    return Complex(std::sin(x) * cosh_calc(y), std::cos(x) * sinh_calc(y));
}
Complex c_cos(const Complex &z) {
    const double x = z.real(), y = z.imag();
    return Complex(std::cos(x) * cosh_calc(y), -std::sin(x) * sinh_calc(y));
}
Complex c_tan(const Complex &z) { return c_sin(z) / c_cos(z); }
Complex c_log(const Complex &z) {
    return Complex(log_calc(hypot_calc(z.real(), z.imag())), atan2_calc(z.imag(), z.real()));
}
Complex c_exp(const Complex &z) {
    const double e = exp_calc(z.real());
    return Complex(e * std::cos(z.imag()), e * std::sin(z.imag()));
}
Complex c_asin(const Complex &z) {
    const Complex i(0.0, 1.0);
    return -i * c_log(i * z + std::sqrt(Complex(1.0, 0.0) - z * z));
}
Complex c_acos(const Complex &z) { return Complex(kPi * 0.5, 0.0) - c_asin(z); }
Complex c_atan(const Complex &z) {
    const Complex i(0.0, 1.0);
    return Complex(0.0, 0.5) * (c_log(Complex(1.0, 0.0) - i * z) - c_log(Complex(1.0, 0.0) + i * z));
}
Complex c_sinh(const Complex &z) {
    const double x = z.real(), y = z.imag();
    return Complex(sinh_calc(x) * std::cos(y), cosh_calc(x) * std::sin(y));
}
Complex c_cosh(const Complex &z) {
    const double x = z.real(), y = z.imag();
    return Complex(cosh_calc(x) * std::cos(y), sinh_calc(x) * std::sin(y));
}
Complex c_tanh(const Complex &z) { return c_sinh(z) / c_cosh(z); }
Complex c_asinh(const Complex &z) { return c_log(z + std::sqrt(z * z + Complex(1.0, 0.0))); }
Complex c_acosh(const Complex &z) {
    return c_log(z + std::sqrt(z + Complex(1.0, 0.0)) * std::sqrt(z - Complex(1.0, 0.0)));
}
Complex c_atanh(const Complex &z) {
    return Complex(0.5, 0.0) * (c_log(Complex(1.0, 0.0) + z) - c_log(Complex(1.0, 0.0) - z));
}

struct DepthGuard {
    int &depth;
    explicit DepthGuard(int &d) : depth(d) { ++depth; }
    ~DepthGuard() { --depth; }
};

bool is_function_name(const std::string &name) {
    static const char *const names[] = {
        "sqrt",  "abs",   "arg",   "conj",  "re",    "im",    "exp",   "ln",
        "log",   "sin",   "cos",   "tan",   "asin",  "acos",  "atan",  "sinh",
        "cosh",  "tanh",  "asinh", "acosh", "atanh", "cis",   "polar", "rect",
    };
    for (const char *entry : names) {
        if (name == entry)
            return true;
    }
    return false;
}

class Parser {
  public:
    Parser(std::string_view input, const Environment &env, bool degrees)
        : s_(input), env_(env), degrees_(degrees) {}

    bool run(Complex &out) {
        if (s_.size() > kMaxLength) {
            fail("Expression too long (max 256)");
            return false;
        }
        skip();
        if (pos_ >= s_.size()) {
            fail("Empty expression");
            return false;
        }
        Complex value = parse_expression();
        if (failed())
            return false;
        skip();
        if (pos_ != s_.size()) {
            fail("Unexpected trailing input");
            return false;
        }
        if (!finite_complex(value)) {
            fail("Result is not finite");
            return false;
        }
        out = value;
        return true;
    }

    const std::string &error() const { return error_; }

  private:
    std::string s_;
    const Environment &env_;
    bool degrees_;
    std::size_t pos_ = 0;
    int depth_ = 0;
    std::string error_;

    void skip() {
        while (pos_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[pos_])))
            ++pos_;
    }

    void fail(const std::string &message) {
        if (!error_.empty())
            return;
        error_ = message + " at position " + std::to_string(pos_ + 1);
    }

    bool failed() const { return !error_.empty(); }

    Complex checked(Complex z) {
        if (failed())
            return Complex(0.0, 0.0);
        if (!finite_complex(z)) {
            fail("Result is not finite (domain error or overflow)");
            return Complex(0.0, 0.0);
        }
        // Canonicalize signed zeros so principal branches (sqrt, ln, asin,
        // ...) on the negative real axis use the +0 imaginary side.
        if (z.imag() == 0.0)
            z = Complex(z.real(), 0.0);
        if (z.real() == 0.0)
            z = Complex(0.0, z.imag());
        return z;
    }

    Complex parse_expression() {
        Complex a = parse_term();
        while (!failed()) {
            skip();
            if (pos_ < s_.size() && s_[pos_] == '+') {
                ++pos_;
                Complex b = parse_term();
                a = checked(a + b);
            } else if (pos_ < s_.size() && s_[pos_] == '-') {
                ++pos_;
                Complex b = parse_term();
                a = checked(a - b);
            } else {
                break;
            }
        }
        return a;
    }

    bool starts_implicit_factor() {
        skip();
        if (pos_ >= s_.size())
            return false;
        char c = s_[pos_];
        return std::isalpha(static_cast<unsigned char>(c)) || c == '(';
    }

    Complex parse_term() {
        Complex a = parse_unary();
        while (!failed()) {
            skip();
            if (pos_ < s_.size() && s_[pos_] == '*') {
                ++pos_;
                Complex b = parse_unary();
                a = checked(a * b);
            } else if (pos_ < s_.size() && s_[pos_] == '/') {
                ++pos_;
                Complex b = parse_unary();
                if (failed())
                    return Complex(0.0, 0.0);
                if (b == Complex(0.0, 0.0)) {
                    fail("Division by zero");
                    return Complex(0.0, 0.0);
                }
                a = checked(a / b);
            } else if (starts_implicit_factor()) {
                Complex b = parse_unary();
                a = checked(a * b);
            } else {
                break;
            }
        }
        return a;
    }

    Complex parse_unary() {
        if (failed())
            return Complex(0.0, 0.0);
        skip();
        if (pos_ >= s_.size()) {
            fail("Unexpected end of expression");
            return Complex(0.0, 0.0);
        }
        if (depth_ >= kMaxDepth) {
            fail("Expression too deeply nested");
            return Complex(0.0, 0.0);
        }
        DepthGuard guard(depth_);
        char c = s_[pos_];
        if (c == '+') {
            ++pos_;
            return parse_unary();
        }
        if (c == '-') {
            ++pos_;
            return checked(-parse_unary());
        }
        return parse_power();
    }

    Complex parse_power() {
        Complex base = parse_primary();
        if (failed())
            return Complex(0.0, 0.0);
        skip();
        if (pos_ < s_.size() && s_[pos_] == '^') {
            ++pos_;
            Complex exponent = parse_unary();
            if (failed())
                return Complex(0.0, 0.0);
            if (base == Complex(0.0, 0.0)) {
                if (exponent == Complex(0.0, 0.0)) return checked(Complex(1.0, 0.0));
                if (exponent.imag() == 0.0 && exponent.real() > 0.0) return checked(Complex(0.0, 0.0));
                return checked(Complex(std::numeric_limits<double>::quiet_NaN(), 0.0));
            }
            return checked(c_exp(exponent * c_log(base)));
        }
        return base;
    }

    Complex parse_primary() {
        if (failed())
            return Complex(0.0, 0.0);
        skip();
        if (pos_ >= s_.size()) {
            fail("Unexpected end of expression");
            return Complex(0.0, 0.0);
        }
        char c = s_[pos_];
        if (c == '(') {
            ++pos_;
            Complex value = parse_expression();
            if (failed())
                return Complex(0.0, 0.0);
            skip();
            if (pos_ >= s_.size() || s_[pos_] != ')') {
                fail("Expected ')'");
                return Complex(0.0, 0.0);
            }
            ++pos_;
            return value;
        }
        if (std::isdigit(static_cast<unsigned char>(c)) || c == '.')
            return parse_number();
        if (std::isalpha(static_cast<unsigned char>(c)))
            return parse_identifier();
        std::string shown;
        if (std::isprint(static_cast<unsigned char>(c)))
            shown.assign(1, c);
        else
            shown = "?";
        fail("Unexpected character '" + shown + "'");
        return Complex(0.0, 0.0);
    }

    Complex parse_number() {
        std::size_t start = pos_;
        bool any_digit = false;
        while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
            ++pos_;
            any_digit = true;
        }
        if (pos_ < s_.size() && s_[pos_] == '.') {
            ++pos_;
            while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
                ++pos_;
                any_digit = true;
            }
        }
        if (!any_digit) {
            fail("Invalid number");
            return Complex(0.0, 0.0);
        }
        if (pos_ < s_.size() && (s_[pos_] == 'e' || s_[pos_] == 'E')) {
            std::size_t save = pos_;
            std::size_t q = pos_ + 1;
            if (q < s_.size() && (s_[q] == '+' || s_[q] == '-'))
                ++q;
            bool exp_digits = false;
            while (q < s_.size() && std::isdigit(static_cast<unsigned char>(s_[q]))) {
                ++q;
                exp_digits = true;
            }
            if (exp_digits)
                pos_ = q;
            else
                pos_ = save; // Leave 'e' to be parsed as Euler's constant.
        }
        std::string token = s_.substr(start, pos_ - start);
        char *end = nullptr;
        double value = parse_double_calc(token.c_str(), &end);
        if (end != token.c_str() + token.size()) {
            fail("Invalid number");
            return Complex(0.0, 0.0);
        }
        if (!std::isfinite(value)) {
            fail("Number out of range");
            return Complex(0.0, 0.0);
        }
        return Complex(value, 0.0);
    }

    Complex parse_identifier() {
        std::size_t begin = pos_;
        while (pos_ < s_.size() && std::isalpha(static_cast<unsigned char>(s_[pos_])))
            ++pos_;
        std::string name = s_.substr(begin, pos_ - begin);
        skip();
        bool call = pos_ < s_.size() && s_[pos_] == '(';
        if (is_function_name(name)) {
            if (!call) {
                fail("Function '" + name + "' requires parentheses");
                return Complex(0.0, 0.0);
            }
            ++pos_; // consume '('
            std::vector<Complex> args;
            skip();
            if (pos_ < s_.size() && s_[pos_] == ')') {
                ++pos_;
            } else {
                for (;;) {
                    if (args.size() >= 4) {
                        fail("Too many function arguments");
                        return Complex(0.0, 0.0);
                    }
                    args.push_back(parse_expression());
                    if (failed())
                        return Complex(0.0, 0.0);
                    skip();
                    if (pos_ < s_.size() && s_[pos_] == ',') {
                        ++pos_;
                        continue;
                    }
                    break;
                }
                if (pos_ >= s_.size() || s_[pos_] != ')') {
                    fail("Expected ')'");
                    return Complex(0.0, 0.0);
                }
                ++pos_;
            }
            return apply_function(name, args);
        }
        if (name == "i" || name == "j")
            return Complex(0.0, 1.0);
        if (name == "pi")
            return Complex(kPi, 0.0);
        if (name == "e")
            return Complex(exp_calc(1.0), 0.0);
        if (name == "theta")
            return Complex(env_.variables[19], 0.0);
        if (name.size() == 1 && name[0] >= 'A' && name[0] <= 'Z')
            return Complex(env_.variables[static_cast<std::size_t>(name[0] - 'A')], 0.0);
        if (call)
            fail("Unknown function '" + name + "'");
        else
            fail("Unknown name '" + name + "'");
        return Complex(0.0, 0.0);
    }

    Complex apply_function(const std::string &name, const std::vector<Complex> &args) {
        const double deg_to_rad = kPi / 180.0;
        const double rad_to_deg = 180.0 / kPi;
        auto require_count = [&](std::size_t count) -> bool {
            if (args.size() == count)
                return true;
            fail("Function '" + name + "' expects " + std::to_string(count) +
                 (count == 1 ? " argument" : " arguments"));
            return false;
        };

        if (name == "polar") {
            if (!require_count(2))
                return Complex(0.0, 0.0);
            double scale = degrees_ ? deg_to_rad : 1.0;
            Complex unit = c_exp(Complex(0.0, 1.0) * (args[1] * scale));
            return checked(args[0] * unit);
        }
        if (name == "rect") {
            if (!require_count(2))
                return Complex(0.0, 0.0);
            return checked(Complex(args[0].real(), args[1].real()));
        }
        if (name == "logb") {
            if (!require_count(2))
                return Complex(0.0, 0.0);
            if (std::abs(args[1]) < 1e-15) {
                fail("logb base cannot be zero");
                return Complex(0.0, 0.0);
            }
            return checked(c_log(args[0]) / c_log(args[1]));
        }
        if (!require_count(1))
            return Complex(0.0, 0.0);
        const Complex a = args[0];

        if (name == "sqrt")
            return checked(std::sqrt(a));
        if (name == "abs")
            return checked(Complex(std::abs(a), 0.0));
        if (name == "arg")
            return checked(Complex(atan2_calc(a.imag(), a.real()) * (degrees_ ? rad_to_deg : 1.0), 0.0));
        if (name == "conj")
            return checked(std::conj(a));
        if (name == "re")
            return checked(Complex(a.real(), 0.0));
        if (name == "im")
            return checked(Complex(a.imag(), 0.0));
        if (name == "exp")
            return checked(c_exp(a));
        if (name == "ln")
            return checked(c_log(a));
        if (name == "log")
            return checked(c_log(a) / log_calc(10.0));
        if (name == "sin")
            return checked(c_sin(degrees_ ? a * deg_to_rad : a));
        if (name == "cos")
            return checked(c_cos(degrees_ ? a * deg_to_rad : a));
        if (name == "tan")
            return checked(c_tan(degrees_ ? a * deg_to_rad : a));
        if (name == "asin")
            return checked(c_asin(a) * (degrees_ ? rad_to_deg : 1.0));
        if (name == "acos")
            return checked(c_acos(a) * (degrees_ ? rad_to_deg : 1.0));
        if (name == "atan")
            return checked(c_atan(a) * (degrees_ ? rad_to_deg : 1.0));
        if (name == "sinh")
            return checked(c_sinh(a));
        if (name == "cosh")
            return checked(c_cosh(a));
        if (name == "tanh")
            return checked(c_tanh(a));
        if (name == "asinh")
            return checked(c_asinh(a));
        if (name == "acosh")
            return checked(c_acosh(a));
        if (name == "atanh")
            return checked(c_atanh(a));
        if (name == "cis") {
            double scale = degrees_ ? deg_to_rad : 1.0;
            return checked(c_exp(Complex(0.0, 1.0) * (a * scale)));
        }
        fail("Unknown function '" + name + "'");
        return Complex(0.0, 0.0);
    }
};

} // namespace

ComplexResult evaluate_complex(std::string_view expression, const Environment &env, bool degrees) {
    ComplexResult result;
#if defined(__cpp_exceptions)
    try {
#endif
        Parser parser(expression, env, degrees);
        Complex value(0.0, 0.0);
        if (!parser.run(value)) {
            result.ok = false;
            result.value = Complex(0.0, 0.0);
            result.error = parser.error();
            if (result.error.empty())
                result.error = "Syntax error";
            return result;
        }
        result.ok = true;
        result.value = value;
        result.error.clear();
        return result;
#if defined(__cpp_exceptions)
    } catch (const std::bad_alloc &) {
        result.ok = false;
        result.value = Complex(0.0, 0.0);
        result.error = "Out of memory";
        return result;
    } catch (...) {
        result.ok = false;
        result.value = Complex(0.0, 0.0);
        result.error = "Evaluation failed";
        return result;
    }
#endif
}

std::string format_complex(std::complex<double> z, int digits, NumberFormat format, bool polar,
                           bool degrees) {
#if defined(__cpp_exceptions)
    try {
#endif
        const double re = z.real();
        const double im = z.imag();
        if (!std::isfinite(re) || !std::isfinite(im))
            return "undefined";
        const double mag = std::max(std::abs(re), std::abs(im));
        const double eps = 1e-12 * mag;

        if (polar) {
            double r = std::abs(z);
            double theta = (r == 0.0) ? 0.0 : atan2_calc(z.imag(), z.real());
            if (degrees)
                theta *= 180.0 / kPi;
            if (std::abs(theta) <= 1e-12)
                theta = 0.0;
            std::string out = format_number(r, digits, format);
            out += " @ ";
            out += format_number(theta, digits, format);
            out += degrees ? " deg" : " rad";
            return out;
        }

        double r = std::abs(re) <= eps ? 0.0 : re;
        double i = std::abs(im) <= eps ? 0.0 : im;
        if (r == 0.0 && i == 0.0)
            return "0";
        if (i == 0.0)
            return format_number(r, digits, format);

        std::string imag_text = format_number(std::abs(i), digits, format);
        bool unit_imag = imag_text == "1";
        std::string out;
        if (r != 0.0)
            out += format_number(r, digits, format);
        if (i > 0.0) {
            if (!out.empty())
                out += "+";
        } else {
            out += "-";
        }
        if (!unit_imag)
            out += imag_text;
        out += "i";
        return out;
#if defined(__cpp_exceptions)
    } catch (...) {
        return "";
    }
#endif
}

std::complex<double> complex_from_polar(double r, double theta, bool degrees) {
    const double rad = degrees ? theta * kPi / 180.0 : theta;
    return std::polar(r, rad);
}

} // namespace pc
