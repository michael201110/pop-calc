#pragma once
#include <string>

namespace pc {

// Probability distributions used by the CG100-style Distribution application.
enum class DistributionKind {
    Normal,
    StudentT,
    ChiSquare,
    F,
    Binomial,
    Poisson,
    Geometric,
    Hypergeometric
};

const char *distribution_name(DistributionKind kind);
int distribution_param_count(DistributionKind kind);
// Returns the ASCII parameter name for index [0, count), or nullptr.
const char *distribution_param_name(DistributionKind kind, int index);

// Parameter meaning per kind (unused fields are ignored):
//   Normal(a=mu, b=sigma)                 sigma > 0
//   StudentT(a=df)                        df > 0
//   ChiSquare(a=df)                       df > 0
//   F(a=df1, b=df2)                       df1 > 0, df2 > 0
//   Binomial(a=n, b=p)                    integer n in [0, 1e6], 0 <= p <= 1
//   Poisson(a=lambda)                     lambda in [0, 1e6]
//   Geometric(a=p)                        p in (0, 1]; trial count to first success,
//                                         P(X=x) = p * (1-p)^(x-1), x = 1, 2, ...
//   Hypergeometric(a=N, b=K, c=n)         integers N in [0, 1e6], 0 <= K <= N, 0 <= n <= N
struct DistributionParams {
    double a = 0, b = 0, c = 0, d = 0;
};

// Maximum value accepted for integer/count/degrees-of-freedom/lambda parameters.
constexpr double kDistributionParameterLimit = 1e6;

// PDF for continuous kinds, PMF for discrete kinds. Discrete kinds require x to be an
// integer (out-of-support integers produce 0). Continuous densities that are singular
// at x = 0 (ChiSquare with df < 2, F with df1 < 2) return false with an error.
bool distribution_pdf(DistributionKind kind, const DistributionParams &params, double x,
                      double &out, std::string &error);

// CDF for continuous kinds, cumulative probability for discrete kinds. For discrete
// kinds any finite real x is accepted and floored to an integer.
bool distribution_cdf(DistributionKind kind, const DistributionParams &params, double x,
                      double &out, std::string &error);

// Inverse CDF (quantile).
//   Continuous kinds: require 0 < p < 1.
//   Bounded discrete kinds (Binomial, Hypergeometric): accept 0 <= p <= 1 and return
//     the smallest support value with CDF >= p.
//   Unbounded discrete kinds (Poisson, Geometric): accept 0 <= p <= 1; p = 1 returns
//     an error when the distribution has no finite upper support point (Poisson with
//     lambda > 0, Geometric with p < 1), and returns 0 or 1 respectively for the
//     degenerate cases Poisson(lambda = 0) and Geometric(p = 1).
bool distribution_inv(DistributionKind kind, const DistributionParams &params, double p,
                      double &out, std::string &error);

} // namespace pc
