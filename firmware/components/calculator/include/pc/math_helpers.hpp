#pragma once
#include <cmath>

namespace pc {

// Small bounded replacements for libm expm1/log1p/erfc keep finance and
// distribution math in-house without linking ~5 KiB of general libm helpers.
// Inputs used by the calculator are ordinary finite doubles near 0..1.
double expm1_calc(double x);
double log1p_calc(double x);
double exp_calc(double x);
double log_calc(double x);
double atan_calc(double x);
double atan2_calc(double y, double x);
double erfc_calc(double x);
double sinh_calc(double x);
double cosh_calc(double x);
double tanh_calc(double x);
double asinh_calc(double x);
double acosh_calc(double x);
double atanh_calc(double x);
double trunc_calc(double x);
double floor_calc(double x);
double ceil_calc(double x);
double round_calc(double x);
double parse_double_calc(const char *s, char **end);
double fmod_calc(double a, double b);
double log10_calc(double x);
double asin_calc(double x);
double acos_calc(double x);
double pow_calc(double a, double b);
double remainder_calc(double x, double y);
double hypot_calc(double x, double y);
long long llround_calc(double x);
int lround_calc(double x);

} // namespace pc
