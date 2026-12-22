#pragma once
#include "pc/calculator.hpp"
#include <complex>
#include <string>
#include <string_view>

namespace pc {

struct ComplexResult {
    bool ok = false;
    std::complex<double> value{};
    std::string error;
};

// Evaluate a complex-number expression. Uses the double-precision complex
// backend and the Environment only for variables A-Z (case-sensitive single
// uppercase letters, env.variables[0..25]); env.x/ans/degrees are ignored.
//
// Supported syntax:
//   numbers (decimal, optional . and exponent), i / j (sqrt(-1)),
//   constants pi, e, variables A-Z, parentheses,
//   unary + and -, binary + - * / and right-associative ^,
//   implicit multiplication when a factor is followed by a name or '('
//   (e.g. 2i, 3(1+i), 2pi, (1+i)(1-i)).
// Functions (lowercase):
//   sqrt, abs, arg, conj, re, im, exp, ln, log (base 10),
//   sin, cos, tan, asin, acos, atan,
//   sinh, cosh, tanh, asinh, acosh, atanh,
//   cis(theta) = cos(theta) + i sin(theta),
//   polar(r, theta) = r*(cos(theta) + i sin(theta)),
//   rect(re, im) = re + i*im.
//
// `degrees` selects degree measure for the arguments of sin/cos/tan, the
// results of asin/acos/atan/arg, and the angle argument of cis/polar. `ln`,
// `log`, `exp` and hyperbolic functions always use radians / natural units.
// Division by zero and non-finite intermediate or final results are errors.
// Limits: expression length <= 256, nesting depth <= 48; malformed input is
// rejected with a non-empty error message.
ComplexResult evaluate_complex(std::string_view expression, const Environment &env = {},
                               bool degrees = false);

// Format z for display using up to `digits` significant digits (clamped to
// 1..17) and the given NumberFormat.
//   Rectangular (polar == false): "3+4i", "3-4i", "4i", "-i", "0".
//   Parts whose magnitude is <= 1e-12 * max(|re|, |im|) are treated as 0.
//   Polar (polar == true): ASCII form "r @ theta deg" when degrees is true,
//   otherwise "r @ theta rad", with theta in (-180, 180] or (-pi, pi];
//   angle magnitudes <= 1e-12 (after conversion) are shown as 0.
// Non-finite components yield "undefined".
std::string format_complex(std::complex<double> z, int digits = 10,
                           NumberFormat format = NumberFormat::General, bool polar = false,
                           bool degrees = false);

// Construct r * (cos(theta) + i sin(theta)); theta is in degrees when
// `degrees` is true, radians otherwise. Inputs are assumed finite.
std::complex<double> complex_from_polar(double r, double theta, bool degrees = false);

} // namespace pc
