#pragma once
#include <array>
#include <string>
#include <string_view>
namespace pc {
enum class MathError {
    None,
    Syntax,
    UnknownName,
    Domain,
    DivideByZero,
    Overflow,
    Underflow,
    TooLong,
    TooDeep
};
struct Result {
    double value = 0;
    MathError error = MathError::None;
    std::size_t position = 0;
    explicit operator bool() const { return error == MathError::None; }
};
const char *math_error_name(MathError);
struct Environment {
    double x = 0, ans = 0;
    std::array<double, 26> variables{};
    bool degrees = false, gradian = false;
};
// Approximate binary64 backend. Exact/CAS backends can implement this contract later.
class Calculator {
  public:
    Result evaluate(std::string_view, const Environment & = {}) const;
};
std::string format_number(double value, int digits = 12);
enum class NumberFormat { General, Scientific, Engineering };
std::string format_number(double value, int digits, NumberFormat);
} // namespace pc
