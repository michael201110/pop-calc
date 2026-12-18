#include "pc/distributions.hpp"
#include "pc/math_helpers.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <string>

namespace pc {
namespace {

constexpr double kPi = 3.14159265358979323846264338327950288;
constexpr double kSqrt2 = 1.41421356237309504880168872420969808;
constexpr double kSqrt2Pi = 2.50662827463100050241576528481104525;
constexpr double kFpMin = 1e-300;
constexpr int kMaxIterations = 100000;
constexpr double kEps = 8.0 * std::numeric_limits<double>::epsilon();

bool is_integer(double v) {
    return std::isfinite(v) && floor_calc(v) == v;
}

// Lanczos log-gamma (g=7, 9 coefficients) for positive arguments; reflection
// covers x < 0.5. Keeps full double precision without linking libm lgamma.
double log_gamma(double x) {
    if (x < 0.5)
        return log_calc(kPi / std::fabs(std::sin(kPi * x))) - log_gamma(1.0 - x);
    static const double coeff[9] = {
        0.99999999999980993, 676.5203681218851, -1259.1392167224028,
        771.32342877765313, -176.61502916214059, 12.507343278686905,
        -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7
    };
    x -= 1.0;
    const double t = x + 7.5;
    double a = coeff[0];
    for (int i = 1; i < 9; ++i) a += coeff[i] / (x + i);
    return 0.5 * log_calc(2.0 * kPi) + (x + 0.5) * log_calc(t) - t + log_calc(a);
}

bool fail(double &out, std::string &error, const char *message) {
    out = 0;
    error = message;
    return false;
}

bool succeed(double &out, std::string &error, double value, const char *message) {
    if (!std::isfinite(value)) {
        out = 0;
        error = message;
        return false;
    }
    out = value;
    error.clear();
    return true;
}

// ---------------------------------------------------------------------------
// Regularized incomplete gamma functions
// ---------------------------------------------------------------------------

// Series representation of P(a, x), used when x < a + 1.
bool gamma_series(double a, double x, double &p, std::string &error) {
    double ap = a;
    double sum = 1.0 / a;
    double del = sum;
    bool converged = false;
    for (int n = 0; n < kMaxIterations; ++n) {
        ap += 1.0;
        del *= x / ap;
        sum += del;
        if (std::fabs(del) <= std::fabs(sum) * kEps) {
            converged = true;
            break;
        }
    }
    if (!converged) {
        error = "incomplete gamma series did not converge";
        return false;
    }
    double log_pref = -x + a * log_calc(x) - log_gamma(a);
    double pref = exp_calc(log_pref);
    double value = sum * pref;
    if (!std::isfinite(value)) {
        error = "incomplete gamma overflow";
        return false;
    }
    if (value < 0.0)
        value = 0.0;
    if (value > 1.0)
        value = 1.0;
    p = value;
    return true;
}

// Continued fraction representation of Q(a, x), used when x >= a + 1.
bool gamma_cf(double a, double x, double &q, std::string &error) {
    double b = x + 1.0 - a;
    double c = 1.0 / kFpMin;
    double d = 1.0 / b;
    if (std::fabs(d) < kFpMin)
        d = 1.0 / kFpMin;
    double h = d;
    bool converged = false;
    for (int i = 1; i <= kMaxIterations; ++i) {
        double an = -static_cast<double>(i) * (static_cast<double>(i) - a);
        b += 2.0;
        d = an * d + b;
        if (std::fabs(d) < kFpMin)
            d = kFpMin;
        c = b + an / c;
        if (std::fabs(c) < kFpMin)
            c = kFpMin;
        d = 1.0 / d;
        double del = d * c;
        h *= del;
        if (std::fabs(del - 1.0) <= kEps) {
            converged = true;
            break;
        }
    }
    if (!converged) {
        error = "incomplete gamma continued fraction did not converge";
        return false;
    }
    double log_pref = -x + a * log_calc(x) - log_gamma(a);
    double value = exp_calc(log_pref) * h;
    if (!std::isfinite(value)) {
        // An underflowed upper tail is zero; a genuine overflow is an error.
        if (log_pref < -700.0 || value == 0.0) {
            q = 0.0;
            return true;
        }
        error = "incomplete gamma overflow";
        return false;
    }
    if (value < 0.0)
        value = 0.0;
    if (value > 1.0)
        value = 1.0;
    q = value;
    return true;
}

// Computes P(a, x) and Q(a, x) = 1 - P(a, x) for a > 0, x >= 0.
bool regularized_gamma_pq(double a, double x, double &p, double &q, std::string &error) {
    if (!(a > 0.0) || std::isnan(x)) {
        error = "invalid incomplete gamma arguments";
        return false;
    }
    if (x <= 0.0) {
        p = 0.0;
        q = 1.0;
        return true;
    }
    if (x >= a + 1.0) {
        if (!gamma_cf(a, x, q, error))
            return false;
        p = 1.0 - q;
        if (p < 0.0)
            p = 0.0;
        if (p > 1.0)
            p = 1.0;
        return true;
    }
    if (!gamma_series(a, x, p, error))
        return false;
    q = 1.0 - p;
    if (q < 0.0)
        q = 0.0;
    if (q > 1.0)
        q = 1.0;
    return true;
}

// ---------------------------------------------------------------------------
// Regularized incomplete beta function
// ---------------------------------------------------------------------------

bool beta_cf(double a, double b, double x, double &out, std::string &error) {
    double qab = a + b;
    double qap = a + 1.0;
    double qam = a - 1.0;
    double c = 1.0;
    double d = 1.0 - qab * x / qap;
    if (std::fabs(d) < kFpMin)
        d = kFpMin;
    d = 1.0 / d;
    double h = d;
    bool converged = false;
    for (int m = 1; m <= kMaxIterations; ++m) {
        int m2 = 2 * m;
        double dm = static_cast<double>(m);
        double aa = dm * (b - dm) * x / ((qam + static_cast<double>(m2)) *
                                         (a + static_cast<double>(m2)));
        d = 1.0 + aa * d;
        if (std::fabs(d) < kFpMin)
            d = kFpMin;
        c = 1.0 + aa / c;
        if (std::fabs(c) < kFpMin)
            c = kFpMin;
        d = 1.0 / d;
        h *= d * c;
        aa = -(a + dm) * (qab + dm) * x /
             ((a + static_cast<double>(m2)) * (qap + static_cast<double>(m2)));
        d = 1.0 + aa * d;
        if (std::fabs(d) < kFpMin)
            d = kFpMin;
        c = 1.0 + aa / c;
        if (std::fabs(c) < kFpMin)
            c = kFpMin;
        d = 1.0 / d;
        double del = d * c;
        h *= del;
        if (std::fabs(del - 1.0) <= kEps) {
            converged = true;
            break;
        }
    }
    if (!converged) {
        error = "incomplete beta continued fraction did not converge";
        return false;
    }
    if (!std::isfinite(h)) {
        error = "incomplete beta overflow";
        return false;
    }
    out = h;
    return true;
}

// Computes I_x(a, b) for 0 <= x <= 1, a > 0, b > 0.
bool regularized_beta(double x, double a, double b, double &out, std::string &error) {
    if (!(a > 0.0) || !(b > 0.0) || std::isnan(x)) {
        error = "invalid incomplete beta arguments";
        return false;
    }
    if (x <= 0.0) {
        out = 0.0;
        return true;
    }
    if (x >= 1.0) {
        out = 1.0;
        return true;
    }
    double log_bt = log_gamma(a + b) - log_gamma(a) - log_gamma(b) +
                    a * log_calc(x) + b * log1p_calc(-x);
    double bt = exp_calc(log_bt);
    double value = 0.0;
    if (x < (a + 1.0) / (a + b + 2.0)) {
        double cf = 0.0;
        if (!beta_cf(a, b, x, cf, error))
            return false;
        value = bt * cf / a;
    } else {
        double cf = 0.0;
        if (!beta_cf(b, a, 1.0 - x, cf, error))
            return false;
        value = 1.0 - bt * cf / b;
    }
    if (!std::isfinite(value)) {
        error = "incomplete beta overflow";
        return false;
    }
    if (value < 0.0)
        value = 0.0;
    if (value > 1.0)
        value = 1.0;
    out = value;
    return true;
}

// ---------------------------------------------------------------------------
// Standard normal inverse (Acklam approximation + Halley refinement)
// ---------------------------------------------------------------------------

// Solves Phi(x) = p for 0 < p <= 0.5.
double normal_inv_lower(double p) {
    static const double a[6] = {
        -3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
        1.383577518672690e+02,  -3.066479806614716e+01, 2.506628277459239e+00};
    static const double b[5] = {
        -5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
        6.680131188771972e+01,  -1.328068155288572e+01};
    static const double c[6] = {
        -7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
        -2.549732539343734e+00, 4.374664141464968e+00,  2.938163982698783e+00};
    static const double d[4] = {7.784695709041462e-03, 3.224671290700398e-01,
                                2.445134137142996e+00, 3.754408661907416e+00};
    constexpr double kPLow = 0.02425;
    double x = 0.0;
    if (p < kPLow) {
        double q = std::sqrt(-2.0 * log_calc(p));
        x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0);
    } else {
        double q = p - 0.5;
        double r = q * q;
        x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q /
            (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0);
    }
    // One Halley step using erfc-based CDF gives essentially full double precision.
    double cdf = 0.5 * erfc_calc(-x / kSqrt2);
    double e = cdf - p;
    double exponent = 0.5 * x * x;
    if (exponent < 700.0) {
        double u = e * kSqrt2Pi * exp_calc(exponent);
        double denom = 1.0 + 0.5 * x * u;
        if (std::isfinite(u) && std::isfinite(denom) && denom != 0.0) {
            double refined = x - u / denom;
            if (std::isfinite(refined))
                x = refined;
        }
    }
    return x;
}

double normal_inv_standard(double p) {
    if (p > 0.5)
        return -normal_inv_lower(1.0 - p);
    return normal_inv_lower(p);
}

// ---------------------------------------------------------------------------
// Parameter helpers
// ---------------------------------------------------------------------------

bool validate_params(DistributionKind kind, const DistributionParams &p, std::string &error) {
    switch (kind) {
    case DistributionKind::Normal:
        if (!std::isfinite(p.a)) {
            error = "mu must be finite";
            return false;
        }
        if (!std::isfinite(p.b) || !(p.b > 0.0)) {
            error = "sigma must be positive and finite";
            return false;
        }
        return true;
    case DistributionKind::StudentT:
    case DistributionKind::ChiSquare:
        if (!std::isfinite(p.a) || !(p.a > 0.0)) {
            error = "degrees of freedom must be positive and finite";
            return false;
        }
        if (p.a > kDistributionParameterLimit) {
            error = "degrees of freedom too large (maximum 1000000)";
            return false;
        }
        return true;
    case DistributionKind::F:
        if (!std::isfinite(p.a) || !(p.a > 0.0) || !std::isfinite(p.b) || !(p.b > 0.0)) {
            error = "degrees of freedom must be positive and finite";
            return false;
        }
        if (p.a > kDistributionParameterLimit || p.b > kDistributionParameterLimit) {
            error = "degrees of freedom too large (maximum 1000000)";
            return false;
        }
        return true;
    case DistributionKind::Binomial:
        if (!is_integer(p.a) || p.a < 0.0 || p.a > kDistributionParameterLimit) {
            error = "n must be an integer between 0 and 1000000";
            return false;
        }
        if (!std::isfinite(p.b) || p.b < 0.0 || p.b > 1.0) {
            error = "p must be between 0 and 1";
            return false;
        }
        return true;
    case DistributionKind::Poisson:
        if (!std::isfinite(p.a) || p.a < 0.0 || p.a > kDistributionParameterLimit) {
            error = "lambda must be between 0 and 1000000";
            return false;
        }
        return true;
    case DistributionKind::Geometric:
        if (!std::isfinite(p.a) || !(p.a > 0.0) || p.a > 1.0) {
            error = "p must satisfy 0 < p <= 1";
            return false;
        }
        return true;
    case DistributionKind::Hypergeometric: {
        if (!is_integer(p.a) || p.a < 0.0 || p.a > kDistributionParameterLimit) {
            error = "population must be an integer between 0 and 1000000";
            return false;
        }
        if (!is_integer(p.b) || p.b < 0.0 || p.b > p.a) {
            error = "successes must be an integer between 0 and population";
            return false;
        }
        if (!is_integer(p.c) || p.c < 0.0 || p.c > p.a) {
            error = "draws must be an integer between 0 and population";
            return false;
        }
        return true;
    }
    }
    error = "unknown distribution kind";
    return false;
}

// ---------------------------------------------------------------------------
// Discrete distribution helpers (parameters already validated)
// ---------------------------------------------------------------------------

void poisson_pmf_value(double lambda, double x, double &out, std::string &error) {
    if (!is_integer(x)) {
        fail(out, error, "x must be an integer for a discrete distribution");
        return;
    }
    if (x < 0.0) {
        out = 0.0;
        error.clear();
        return;
    }
    if (lambda == 0.0) {
        out = (x == 0.0) ? 1.0 : 0.0;
        error.clear();
        return;
    }
    double k = x;
    double logp = k * log_calc(lambda) - lambda - log_gamma(k + 1.0);
    if (logp < -745.0) {
        out = 0.0;
        error.clear();
        return;
    }
    double value = exp_calc(logp);
    if (value > 1.0)
        value = 1.0;
    succeed(out, error, value, "Poisson probability is not finite");
}

void poisson_cdf_value(double lambda, double x, double &out, std::string &error) {
    if (x < 0.0) {
        out = 0.0;
        error.clear();
        return;
    }
    if (lambda == 0.0) {
        out = 1.0;
        error.clear();
        return;
    }
    double k = floor_calc(x);
    if (k > 5.0 * lambda + 1000.0) {
        out = 1.0;
        error.clear();
        return;
    }
    // P(X <= k) = Q(k + 1, lambda).
    double p_lower = 0.0, q_upper = 0.0;
    if (!regularized_gamma_pq(k + 1.0, lambda, p_lower, q_upper, error)) {
        out = 0.0;
        return;
    }
    (void)p_lower;
    succeed(out, error, q_upper, "Poisson CDF is not finite");
}

void geometric_pmf_value(double prob, double x, double &out, std::string &error) {
    if (!is_integer(x)) {
        fail(out, error, "x must be an integer for a discrete distribution");
        return;
    }
    if (x < 1.0) {
        out = 0.0;
        error.clear();
        return;
    }
    if (prob == 1.0) {
        out = (x == 1.0) ? 1.0 : 0.0;
        error.clear();
        return;
    }
    double logp = log_calc(prob) + (x - 1.0) * log1p_calc(-prob);
    if (logp < -745.0) {
        out = 0.0;
        error.clear();
        return;
    }
    succeed(out, error, exp_calc(logp), "geometric probability is not finite");
}

void geometric_cdf_value(double prob, double x, double &out, std::string &error) {
    if (x < 1.0) {
        out = 0.0;
        error.clear();
        return;
    }
    if (prob == 1.0) {
        out = 1.0;
        error.clear();
        return;
    }
    double k = floor_calc(x);
    // 1 - (1 - p)^k evaluated accurately with expm1.
    double value = -expm1_calc(k * log1p_calc(-prob));
    if (value < 0.0)
        value = 0.0;
    if (value > 1.0)
        value = 1.0;
    succeed(out, error, value, "geometric CDF is not finite");
}

void binomial_pmf_value(double n_d, double prob, double x, double &out, std::string &error) {
    if (!is_integer(x)) {
        fail(out, error, "x must be an integer for a discrete distribution");
        return;
    }
    double n = n_d;
    if (x < 0.0 || x > n) {
        out = 0.0;
        error.clear();
        return;
    }
    if (prob == 0.0) {
        out = (x == 0.0) ? 1.0 : 0.0;
        error.clear();
        return;
    }
    if (prob == 1.0) {
        out = (x == n) ? 1.0 : 0.0;
        error.clear();
        return;
    }
    double k = x;
    double logp = log_gamma(n + 1.0) - log_gamma(k + 1.0) - log_gamma(n - k + 1.0) +
                  k * log_calc(prob) + (n - k) * log1p_calc(-prob);
    if (logp < -745.0) {
        out = 0.0;
        error.clear();
        return;
    }
    double value = exp_calc(logp);
    if (value > 1.0)
        value = 1.0;
    succeed(out, error, value, "binomial probability is not finite");
}

void binomial_cdf_value(double n_d, double prob, double x, double &out, std::string &error) {
    double n = n_d;
    if (x < 0.0) {
        out = 0.0;
        error.clear();
        return;
    }
    if (x >= n) {
        out = 1.0;
        error.clear();
        return;
    }
    if (prob == 0.0) {
        out = 1.0; // x >= 0 here, so P(X <= x) = P(X = 0) = 1
        error.clear();
        return;
    }
    if (prob == 1.0) {
        out = 0.0; // x < n
        error.clear();
        return;
    }
    double k = floor_calc(x);
    // P(X <= k) = I_{1-p}(n - k, k + 1).
    double value = 0.0;
    if (!regularized_beta(1.0 - prob, n - k, k + 1.0, value, error)) {
        out = 0.0;
        return;
    }
    succeed(out, error, value, "binomial CDF is not finite");
}

double hyper_logpmf(int N, int K, int n, int k) {
    double logp = log_gamma(K + 1.0) - log_gamma(k + 1.0) - log_gamma(K - k + 1.0) +
                  log_gamma(N - K + 1.0) - log_gamma(n - k + 1.0) -
                  log_gamma(N - K - (n - k) + 1.0) -
                  (log_gamma(N + 1.0) - log_gamma(n + 1.0) - log_gamma(N - n + 1.0));
    return logp;
}

void hyper_pmf_value(int N, int K, int n, double x, double &out, std::string &error) {
    if (!is_integer(x)) {
        fail(out, error, "x must be an integer for a discrete distribution");
        return;
    }
    int lo = std::max(0, n - (N - K));
    int hi = std::min(n, K);
    if (x < static_cast<double>(lo) || x > static_cast<double>(hi)) {
        out = 0.0;
        error.clear();
        return;
    }
    double logp = hyper_logpmf(N, K, n, static_cast<int>(x));
    if (logp < -745.0) {
        out = 0.0;
        error.clear();
        return;
    }
    double value = exp_calc(logp);
    if (value > 1.0)
        value = 1.0;
    succeed(out, error, value, "hypergeometric probability is not finite");
}

void hyper_cdf_value(int N, int K, int n, double x, double &out, std::string &error) {
    int lo = std::max(0, n - (N - K));
    int hi = std::min(n, K);
    if (x < static_cast<double>(lo)) {
        out = 0.0;
        error.clear();
        return;
    }
    if (x >= static_cast<double>(hi)) {
        out = 1.0;
        error.clear();
        return;
    }
    int k = static_cast<int>(floor_calc(x));
    double logp = hyper_logpmf(N, K, n, lo);
    double max_log = 0.0;
    double sum = 0.0;
    for (int i = lo; i <= k; ++i) {
        if (i > lo) {
            double prev = static_cast<double>(i - 1);
            logp += log_calc(static_cast<double>(K) - prev) - log_calc(static_cast<double>(i)) +
                    log_calc(static_cast<double>(n) - prev) -
                    log_calc(static_cast<double>(N - K - n) + prev + 1.0);
        }
        if (sum == 0.0) {
            max_log = logp;
            sum = 1.0;
        } else if (logp > max_log) {
            sum = sum * exp_calc(max_log - logp) + 1.0;
            max_log = logp;
        } else if (logp > max_log - 745.0) {
            sum += exp_calc(logp - max_log);
        }
    }
    double log_cdf = max_log + log_calc(sum);
    double value = (log_cdf >= 0.0) ? 1.0 : exp_calc(log_cdf);
    if (value < 0.0)
        value = 0.0;
    if (value > 1.0)
        value = 1.0;
    succeed(out, error, value, "hypergeometric CDF is not finite");
}

// ---------------------------------------------------------------------------
// Continuous distribution helpers
// ---------------------------------------------------------------------------

bool normal_pdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    double z = (x - p.a) / p.b;
    double exponent = -0.5 * z * z;
    double value = (exponent < -745.0) ? 0.0 : exp_calc(exponent) / (p.b * kSqrt2Pi);
    return succeed(out, error, value, "normal density is not finite");
}

bool normal_cdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    double z = (x - p.a) / p.b;
    double value = 0.5 * erfc_calc(-z / kSqrt2);
    if (value < 0.0)
        value = 0.0;
    if (value > 1.0)
        value = 1.0;
    return succeed(out, error, value, "normal CDF is not finite");
}

bool t_pdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    double v = p.a;
    double log_coef = log_gamma(0.5 * (v + 1.0)) - log_gamma(0.5 * v) -
                      0.5 * log_calc(v * kPi);
    if (x == 0.0) {
        return succeed(out, error, exp_calc(log_coef), "Student t density is not finite");
    }
    double x2 = x * x;
    double log_arg;
    if (std::isinf(x2)) {
        out = 0.0;
        error.clear();
        return true;
    }
    log_arg = log1p_calc(x2 / v);
    double log_pdf = log_coef - 0.5 * (v + 1.0) * log_arg;
    if (log_pdf < -745.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    return succeed(out, error, exp_calc(log_pdf), "Student t density is not finite");
}

bool t_cdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    if (x == 0.0) {
        out = 0.5;
        error.clear();
        return true;
    }
    double v = p.a;
    double t;
    double x2 = x * x;
    if (std::isinf(x2)) {
        t = 0.0;
    } else {
        t = v / (v + x2);
    }
    double ib = 0.0;
    if (!regularized_beta(t, 0.5 * v, 0.5, ib, error)) {
        out = 0.0;
        return false;
    }
    double half = 0.5 * ib;
    double value = (x > 0.0) ? (1.0 - half) : half;
    if (value < 0.0)
        value = 0.0;
    if (value > 1.0)
        value = 1.0;
    return succeed(out, error, value, "Student t CDF is not finite");
}

bool chi2_pdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    if (x < 0.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    double v = p.a;
    if (x == 0.0) {
        if (v > 2.0) {
            out = 0.0;
            error.clear();
            return true;
        }
        if (v == 2.0) {
            out = 0.5;
            error.clear();
            return true;
        }
        return fail(out, error, "chi-square density is infinite at x = 0 for df < 2");
    }
    double k = 0.5 * v;
    double log_pdf = (k - 1.0) * log_calc(x) - 0.5 * x - k * log_calc(2.0) -
                     log_gamma(k);
    if (log_pdf < -745.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    return succeed(out, error, exp_calc(log_pdf), "chi-square density is not finite");
}

bool chi2_cdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    if (x <= 0.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    double pl = 0.0, qu = 0.0;
    if (!regularized_gamma_pq(0.5 * p.a, 0.5 * x, pl, qu, error)) {
        out = 0.0;
        return false;
    }
    (void)qu;
    return succeed(out, error, pl, "chi-square CDF is not finite");
}

bool f_pdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    if (x < 0.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    double d1 = p.a;
    double d2 = p.b;
    if (x == 0.0) {
        if (d1 > 2.0) {
            out = 0.0;
            error.clear();
            return true;
        }
        if (d1 == 2.0) {
            out = 1.0;
            error.clear();
            return true;
        }
        return fail(out, error, "F density is infinite at x = 0 for df1 < 2");
    }
    double log_pdf = 0.5 * d1 * log_calc(d1 / d2) + (0.5 * d1 - 1.0) * log_calc(x) -
                     log_gamma(0.5 * d1) - log_gamma(0.5 * d2) +
                     log_gamma(0.5 * (d1 + d2));
    double ratio = d1 * x / d2;
    double log_term;
    if (std::isfinite(ratio)) {
        log_term = log1p_calc(ratio);
    } else {
        log_term = log_calc(d1) + log_calc(x) - log_calc(d2);
    }
    log_pdf -= 0.5 * (d1 + d2) * log_term;
    if (log_pdf < -745.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    return succeed(out, error, exp_calc(log_pdf), "F density is not finite");
}

bool f_cdf_value(const DistributionParams &p, double x, double &out, std::string &error) {
    if (x <= 0.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    double d1 = p.a;
    double d2 = p.b;
    // z = d1*x / (d1*x + d2), arranged to avoid overflow.
    double ratio = (d2 / d1) / x;
    double z = 1.0 / (1.0 + ratio);
    if (z <= 0.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    if (z >= 1.0) {
        out = 1.0;
        error.clear();
        return true;
    }
    double value = 0.0;
    if (!regularized_beta(z, 0.5 * d1, 0.5 * d2, value, error)) {
        out = 0.0;
        return false;
    }
    return succeed(out, error, value, "F CDF is not finite");
}

bool bisect_continuous(DistributionKind kind, const DistributionParams &params, double lo,
                       double hi, double target, double &out, std::string &error) {
    for (int it = 0; it < 200; ++it) {
        double mid = lo + (hi - lo) * 0.5;
        if (mid == lo || mid == hi)
            break;
        double c = 0.0;
        std::string cdf_error;
        if (!distribution_cdf(kind, params, mid, c, cdf_error)) {
            error = cdf_error;
            out = 0.0;
            return false;
        }
        if (c >= target)
            hi = mid;
        else
            lo = mid;
    }
    double result = lo + (hi - lo) * 0.5;
    return succeed(out, error, result, "inverse CDF result is not finite");
}

bool t_inv_value(const DistributionParams &params, double p, double &out, std::string &error) {
    if (p == 0.5) {
        out = 0.0;
        error.clear();
        return true;
    }
    double target = (p < 0.5) ? p : (1.0 - p);
    // Find the negative quantile x with CDF(x) = target, then reflect if needed.
    double lo = -1.0;
    double c = 0.0;
    for (int i = 0; i < 1100; ++i) {
        std::string cdf_error;
        if (!distribution_cdf(DistributionKind::StudentT, params, lo, c, cdf_error)) {
            error = cdf_error;
            out = 0.0;
            return false;
        }
        if (c <= target)
            break;
        lo *= 2.0;
        if (!std::isfinite(lo) || lo < -1e300) {
            return fail(out, error, "unable to bracket Student t quantile");
        }
    }
    double x = 0.0;
    if (!bisect_continuous(DistributionKind::StudentT, params, lo, 0.0, target, x, error))
        return false;
    out = (p < 0.5) ? x : -x;
    error.clear();
    return true;
}

bool positive_inv_value(DistributionKind kind, const DistributionParams &params, double p,
                        double &out, std::string &error) {
    double hi = 1.0;
    double c = 0.0;
    for (int i = 0; i < 1100; ++i) {
        std::string cdf_error;
        if (!distribution_cdf(kind, params, hi, c, cdf_error)) {
            error = cdf_error;
            out = 0.0;
            return false;
        }
        if (c >= p)
            break;
        hi *= 2.0;
        if (!std::isfinite(hi) || hi > 1e300) {
            return fail(out, error, "unable to bracket inverse CDF");
        }
    }
    return bisect_continuous(kind, params, 0.0, hi, p, out, error);
}

bool binomial_inv_value(const DistributionParams &params, double p, double &out,
                        std::string &error) {
    int n = static_cast<int>(params.a);
    double prob = params.b;
    if (p == 0.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    if (p == 1.0) {
        out = static_cast<double>(n);
        error.clear();
        return true;
    }
    int lo = 0, hi = n;
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        double c = 0.0;
        std::string cdf_error;
        binomial_cdf_value(params.a, prob, static_cast<double>(mid), c, cdf_error);
        if (!cdf_error.empty()) {
            out = 0;
            error = cdf_error;
            return false;
        }
        if (c >= p)
            hi = mid;
        else
            lo = mid + 1;
    }
    out = static_cast<double>(lo);
    error.clear();
    return true;
}

bool poisson_inv_value(const DistributionParams &params, double p, double &out,
                       std::string &error) {
    double lambda = params.a;
    if (p == 0.0) {
        out = 0.0;
        error.clear();
        return true;
    }
    if (p == 1.0) {
        if (lambda == 0.0) {
            out = 0.0;
            error.clear();
            return true;
        }
        return fail(out, error, "p = 1 has no finite Poisson quantile");
    }
    double lo = 0.0;
    double hi = std::max(1.0, ceil_calc(lambda) + 1.0);
    double c = 0.0;
    for (int i = 0; i < 200; ++i) {
        std::string cdf_error;
        poisson_cdf_value(lambda, hi, c, cdf_error);
        if (!cdf_error.empty()) {
            error = cdf_error;
            out = 0.0;
            return false;
        }
        if (c >= p)
            break;
        hi *= 2.0;
        if (!std::isfinite(hi) || hi > 1e15) {
            return fail(out, error, "unable to bracket Poisson quantile");
        }
    }
    if (c < p)
        return fail(out, error, "unable to bracket Poisson quantile");
    for (int iter = 0; iter < 100 && lo < hi; ++iter) {
        double mid = floor_calc((lo + hi) * 0.5);
        std::string cdf_error;
        poisson_cdf_value(lambda, mid, c, cdf_error);
        if (!cdf_error.empty()) {
            error = cdf_error;
            out = 0.0;
            return false;
        }
        if (c >= p)
            hi = mid;
        else
            lo = mid + 1.0;
    }
    if (lo > hi)
        return fail(out, error, "Poisson quantile search failed");
    // Recompute CDF at final candidate for consistency check.
    std::string cdf_error;
    poisson_cdf_value(lambda, lo, c, cdf_error);
    if (!cdf_error.empty()) {
        error = cdf_error;
        out = 0.0;
        return false;
    }
    if (c < p && lo < 1e15) {
        // One last safety adjustment for floating-point rounding.
        for (int i = 0; i < 4 && c < p; ++i) {
            lo += 1.0;
            poisson_cdf_value(lambda, lo, c, cdf_error);
            if (!cdf_error.empty()) {
                error = cdf_error;
                out = 0.0;
                return false;
            }
        }
    }
    out = lo;
    error.clear();
    return true;
}

bool geometric_inv_value(const DistributionParams &params, double p, double &out,
                         std::string &error) {
    double prob = params.a;
    if (p == 0.0) {
        out = 1.0;
        error.clear();
        return true;
    }
    if (p == 1.0) {
        if (prob == 1.0) {
            out = 1.0;
            error.clear();
            return true;
        }
        return fail(out, error, "p = 1 has no finite geometric quantile");
    }
    if (prob == 1.0) {
        out = 1.0;
        error.clear();
        return true;
    }
    double ratio = log1p_calc(-p) / log1p_calc(-prob);
    if (!std::isfinite(ratio)) {
        return fail(out, error, "geometric quantile is too large");
    }
    double k = ceil_calc(ratio);
    if (!(k >= 1.0))
        k = 1.0;
    double c = 0.0;
    std::string cdf_error;
    // Adjust for floating-point error near integer boundaries.
    for (int i = 0; i < 100 && k > 1.0; ++i) {
        geometric_cdf_value(prob, k - 1.0, c, cdf_error);
        if (!cdf_error.empty()) {
            error = cdf_error;
            out = 0.0;
            return false;
        }
        if (c >= p)
            k -= 1.0;
        else
            break;
    }
    for (int i = 0; i < 100; ++i) {
        geometric_cdf_value(prob, k, c, cdf_error);
        if (!cdf_error.empty()) {
            error = cdf_error;
            out = 0.0;
            return false;
        }
        if (c >= p)
            break;
        k += 1.0;
        if (i == 99)
            return fail(out, error, "geometric quantile adjustment failed");
    }
    if (!std::isfinite(k))
        return fail(out, error, "geometric quantile is too large");
    out = k;
    error.clear();
    return true;
}

double hyper_next_logpmf(int N, int K, int n, int prev, double logp) {
    return logp + log_calc(static_cast<double>(K - prev)) -
           log_calc(static_cast<double>(prev + 1)) +
           log_calc(static_cast<double>(n - prev)) -
           log_calc(static_cast<double>(N - K - n) + static_cast<double>(prev) + 1.0);
}

bool hyper_inv_value(const DistributionParams &params, double p, double &out,
                     std::string &error) {
    int N = static_cast<int>(params.a);
    int K = static_cast<int>(params.b);
    int n = static_cast<int>(params.c);
    int lo = std::max(0, n - (N - K));
    int hi = std::min(n, K);
    if (p == 0.0) {
        out = static_cast<double>(lo);
        error.clear();
        return true;
    }
    if (p == 1.0) {
        out = static_cast<double>(hi);
        error.clear();
        return true;
    }
    // Two O(support) passes with log-sum-exp scaling: pass 1 computes the scaled
    // total probability mass, pass 2 accumulates the CDF until it reaches p.
    double logp = hyper_logpmf(N, K, n, lo);
    double max_log = logp;
    double total = 1.0;
    for (int i = lo + 1; i <= hi; ++i) {
        logp = hyper_next_logpmf(N, K, n, i - 1, logp);
        if (logp > max_log) {
            total = total * exp_calc(max_log - logp) + 1.0;
            max_log = logp;
        } else if (logp > max_log - 745.0) {
            total += exp_calc(logp - max_log);
        }
    }
    if (!(total > 0.0) || !std::isfinite(total)) {
        // Fall back to a direct lgamma PMF summation if scaling degenerated.
        total = 0.0;
        max_log = -std::numeric_limits<double>::infinity();
        for (int i = lo; i <= hi; ++i) {
            double lp = hyper_logpmf(N, K, n, i);
            if (lp > max_log) {
                total = total * exp_calc(max_log - lp) + 1.0;
                max_log = lp;
            } else if (lp > max_log - 745.0) {
                total += exp_calc(lp - max_log);
            }
        }
    }
    if (!(total > 0.0) || !std::isfinite(total)) {
        return fail(out, error, "hypergeometric quantile normalization failed");
    }
    double threshold = p * total;
    double cumulative = 0.0;
    logp = hyper_logpmf(N, K, n, lo);
    for (int i = lo; i <= hi; ++i) {
        if (i > lo)
            logp = hyper_next_logpmf(N, K, n, i - 1, logp);
        if (logp > max_log - 745.0)
            cumulative += exp_calc(logp - max_log);
        if (cumulative >= threshold) {
            out = static_cast<double>(i);
            error.clear();
            return true;
        }
    }
    out = static_cast<double>(hi);
    error.clear();
    return true;
}

} // namespace

const char *distribution_name(DistributionKind kind) {
    switch (kind) {
    case DistributionKind::Normal:
        return "Normal";
    case DistributionKind::StudentT:
        return "Student's t";
    case DistributionKind::ChiSquare:
        return "Chi-square";
    case DistributionKind::F:
        return "F";
    case DistributionKind::Binomial:
        return "Binomial";
    case DistributionKind::Poisson:
        return "Poisson";
    case DistributionKind::Geometric:
        return "Geometric";
    case DistributionKind::Hypergeometric:
        return "Hypergeometric";
    }
    return "Unknown";
}

int distribution_param_count(DistributionKind kind) {
    switch (kind) {
    case DistributionKind::Normal:
        return 2;
    case DistributionKind::StudentT:
    case DistributionKind::ChiSquare:
        return 1;
    case DistributionKind::F:
        return 2;
    case DistributionKind::Binomial:
        return 2;
    case DistributionKind::Poisson:
        return 1;
    case DistributionKind::Geometric:
        return 1;
    case DistributionKind::Hypergeometric:
        return 3;
    }
    return 0;
}

const char *distribution_param_name(DistributionKind kind, int index) {
    if (index < 0 || index >= distribution_param_count(kind))
        return nullptr;
    switch (kind) {
    case DistributionKind::Normal:
        return index == 0 ? "mu" : "sigma";
    case DistributionKind::StudentT:
    case DistributionKind::ChiSquare:
        return "df";
    case DistributionKind::F:
        return index == 0 ? "df1" : "df2";
    case DistributionKind::Binomial:
        return index == 0 ? "n" : "p";
    case DistributionKind::Poisson:
        return "lambda";
    case DistributionKind::Geometric:
        return "p";
    case DistributionKind::Hypergeometric:
        return index == 0 ? "population" : (index == 1 ? "successes" : "draws");
    }
    return nullptr;
}

bool distribution_pdf(DistributionKind kind, const DistributionParams &params, double x,
                      double &out, std::string &error) {
    if (!validate_params(kind, params, error)) {
        out = 0;
        return false;
    }
    if (!std::isfinite(x)) {
        return fail(out, error, "x must be finite");
    }
    switch (kind) {
    case DistributionKind::Normal:
        return normal_pdf_value(params, x, out, error);
    case DistributionKind::StudentT:
        return t_pdf_value(params, x, out, error);
    case DistributionKind::ChiSquare:
        return chi2_pdf_value(params, x, out, error);
    case DistributionKind::F:
        return f_pdf_value(params, x, out, error);
    case DistributionKind::Binomial:
        binomial_pmf_value(params.a, params.b, x, out, error);
        return error.empty();
    case DistributionKind::Poisson:
        poisson_pmf_value(params.a, x, out, error);
        return error.empty();
    case DistributionKind::Geometric:
        geometric_pmf_value(params.a, x, out, error);
        return error.empty();
    case DistributionKind::Hypergeometric:
        hyper_pmf_value(static_cast<int>(params.a), static_cast<int>(params.b),
                        static_cast<int>(params.c), x, out, error);
        return error.empty();
    }
    return fail(out, error, "unknown distribution kind");
}

bool distribution_cdf(DistributionKind kind, const DistributionParams &params, double x,
                      double &out, std::string &error) {
    if (!validate_params(kind, params, error)) {
        out = 0;
        return false;
    }
    if (!std::isfinite(x)) {
        return fail(out, error, "x must be finite");
    }
    switch (kind) {
    case DistributionKind::Normal:
        return normal_cdf_value(params, x, out, error);
    case DistributionKind::StudentT:
        return t_cdf_value(params, x, out, error);
    case DistributionKind::ChiSquare:
        return chi2_cdf_value(params, x, out, error);
    case DistributionKind::F:
        return f_cdf_value(params, x, out, error);
    case DistributionKind::Binomial:
        binomial_cdf_value(params.a, params.b, x, out, error);
        return error.empty();
    case DistributionKind::Poisson:
        poisson_cdf_value(params.a, x, out, error);
        return error.empty();
    case DistributionKind::Geometric:
        geometric_cdf_value(params.a, x, out, error);
        return error.empty();
    case DistributionKind::Hypergeometric:
        hyper_cdf_value(static_cast<int>(params.a), static_cast<int>(params.b),
                        static_cast<int>(params.c), x, out, error);
        return error.empty();
    }
    return fail(out, error, "unknown distribution kind");
}

bool distribution_inv(DistributionKind kind, const DistributionParams &params, double p,
                      double &out, std::string &error) {
    if (!validate_params(kind, params, error)) {
        out = 0;
        return false;
    }
    if (!std::isfinite(p)) {
        return fail(out, error, "probability must be finite");
    }
    bool discrete = kind == DistributionKind::Binomial || kind == DistributionKind::Poisson ||
                    kind == DistributionKind::Geometric ||
                    kind == DistributionKind::Hypergeometric;
    if (discrete) {
        if (p < 0.0 || p > 1.0) {
            return fail(out, error, "probability must be between 0 and 1");
        }
    } else {
        if (!(p > 0.0) || !(p < 1.0)) {
            return fail(out, error, "probability must be strictly between 0 and 1");
        }
    }
    switch (kind) {
    case DistributionKind::Normal: {
        double z = normal_inv_standard(p);
        if (!std::isfinite(z))
            return fail(out, error, "inverse normal failed");
        return succeed(out, error, params.a + params.b * z,
                       "inverse normal result is not finite");
    }
    case DistributionKind::StudentT:
        return t_inv_value(params, p, out, error);
    case DistributionKind::ChiSquare:
        return positive_inv_value(DistributionKind::ChiSquare, params, p, out, error);
    case DistributionKind::F:
        return positive_inv_value(DistributionKind::F, params, p, out, error);
    case DistributionKind::Binomial:
        return binomial_inv_value(params, p, out, error);
    case DistributionKind::Poisson:
        return poisson_inv_value(params, p, out, error);
    case DistributionKind::Geometric:
        return geometric_inv_value(params, p, out, error);
    case DistributionKind::Hypergeometric:
        return hyper_inv_value(params, p, out, error);
    }
    return fail(out, error, "unknown distribution kind");
}

} // namespace pc
