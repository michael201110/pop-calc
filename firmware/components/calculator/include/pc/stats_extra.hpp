#pragma once
#include <string>

namespace pc {

// Regression models for two-variable statistics.
//   Linear:        y = a + b*x
//   Quadratic:     y = a + b*x + c*x^2
//   Logarithmic:   y = a + b*ln(x)        (requires x > 0)
//   Exponential:   y = a*exp(b*x)         (requires y > 0)
//   Power:         y = a*x^b              (requires x > 0 and y > 0)
//   Cubic:         y = a + b*x + c*x^2 + d*x^3
//   Quartic:       y = a + b*x + c*x^2 + d*x^3 + e*x^4
//   MedMed:        robust median-median line y = a + b*x
//   Sinusoidal:    y = a*sin(b*x + c) + d
//   Logistic:      y = a / (1 + b*exp(-c*x))  (b > 0, positive y data)
//   ExponentialBase: y = a * b^x            (requires y > 0)
enum class RegressionModel {
    Linear, Quadratic, Logarithmic, Exponential, Power,
    Cubic, Quartic, MedMed, Sinusoidal, Logistic, ExponentialBase
};

struct RegressionResult {
    bool ok = false;
    RegressionModel model = RegressionModel::Linear;
    double a = 0, b = 0, c = 0, d = 0, e = 0;
    // Linear/transformed models expose signed/linearized r; polynomial and
    // nonlinear models expose multiple R = sqrt(r2) (non-negative).
    double r = 0, r2 = 0;
    std::string equation, error;
};

// Fits the requested model. Requires at least 2 points (3 for Quadratic), finite
// inputs, and at most 1,000,000 points. Returns ok=false with a descriptive error
// on invalid inputs or a degenerate fit.
RegressionResult regression_fit(RegressionModel model, const double *x, const double *y,
                                unsigned n);

// Pearson correlation coefficient. Sets ok=false and returns 0 when n < 2, inputs are
// non-finite, or either variable has zero variance.
double correlation_coefficient(const double *x, const double *y, unsigned n, bool &ok);

// Two-variable summary statistics. sumX2 = sum(x^2), sumXY = sum(x*y).
// varX/varY/cov are sample variance/covariance (division by n - 1); requires n >= 2,
// finite inputs, and at most 1,000,000 points.
struct TwoVarSummary {
    bool ok = false;
    double meanX = 0, meanY = 0;
    double sumX = 0, sumY = 0, sumX2 = 0, sumY2 = 0, sumXY = 0;
    double varX = 0, varY = 0, cov = 0;
    std::string error;
};
TwoVarSummary two_variable_summary(const double *x, const double *y, unsigned n);

} // namespace pc
