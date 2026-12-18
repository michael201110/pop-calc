#pragma once
namespace pc {
inline constexpr const char *function_catalog[] = {
    "sin(", "cos(", "tan(", "asin(",  "acos(", "atan(", "sqrt(",  "root(",  "ln(",
    "log(", "exp(", "abs(", "sinh(",  "cosh(", "tanh(", "asinh(", "acosh(", "atanh(",
    "ncr(", "npr(", "mod(", "round(", "floor(", "ceil(", "deg(",  "rad(",  "!",      "%",      ","};
inline constexpr int catalog_count = sizeof(function_catalog) / sizeof(function_catalog[0]);
inline const char *catalog_group(int i) {
    if (i < 6) return "TRIG";
    if (i < 12) return "FUNCTIONS";
    if (i < 18) return "HYPERBOLIC";
    if (i < 20) return "PROBABILITY";
    if (i < 24) return "ARITHMETIC";
    if (i < 26) return "CONVERSION";
    return "SYMBOLS";
}
} // namespace pc
