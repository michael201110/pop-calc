#include "pc/stats_extra.hpp"
#include "pc/math_helpers.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <string>
#include <vector>
#include "pc/fast_stream.hpp"

namespace pc {
namespace {

constexpr unsigned kMaxSamples = 1000000;
constexpr double kVarTol = 1e-28;

struct KahanSum {
    double sum = 0.0;
    double correction = 0.0;
    void add(double value) {
        double y = value - correction;
        double t = sum + y;
        correction = (t - sum) - y;
        sum = t;
    }
};

bool finite_data(const double *x, const double *y, unsigned n, std::string &error) {
    if (!x || !y) {
        error = "data pointer is null";
        return false;
    }
    if (n > kMaxSamples) {
        error = "too many data points (maximum 1000000)";
        return false;
    }
    for (unsigned i = 0; i < n; ++i) {
        if (!std::isfinite(x[i]) || !std::isfinite(y[i])) {
            FastOut ss;
            ss << "non-finite value at data index " << i;
            error = ss.str();
            return false;
        }
    }
    return true;
}

// True when the centered sum of squares is too small to represent meaningful variation.
bool variance_too_small(double centered_sum, unsigned n, double max_abs, double mean) {
    double scale = std::max(max_abs, std::fabs(mean));
    if (!(centered_sum > 0.0) || !(scale > 0.0))
        return true;
    double threshold = kVarTol * static_cast<double>(n) * scale * scale;
    return centered_sum <= threshold;
}

std::string fmt(double v) {
    if (v == 0.0)
        v = 0.0; // avoid printing "-0"
    FastOut ss;
    ss << setprecision(8) << v;
    return ss.str();
}

std::string signed_term(double v, const std::string &body) {
    if (std::signbit(v))
        return " - " + fmt(-v) + body;
    return " + " + fmt(v) + body;
}

std::string make_equation(RegressionModel model, double a, double b, double c, double d = 0,
                          double e = 0) {
    switch (model) {
    case RegressionModel::Linear:
    case RegressionModel::MedMed:
        return "y = " + fmt(a) + signed_term(b, "x");
    case RegressionModel::Quadratic:
        return "y = " + fmt(a) + signed_term(b, "x") + signed_term(c, "x^2");
    case RegressionModel::Cubic:
        return "y = " + fmt(a) + signed_term(b, "x") + signed_term(c, "x^2") + signed_term(d, "x^3");
    case RegressionModel::Quartic:
        return "y = " + fmt(a) + signed_term(b, "x") + signed_term(c, "x^2") + signed_term(d, "x^3") +
               signed_term(e, "x^4");
    case RegressionModel::Logarithmic:
        return "y = " + fmt(a) + signed_term(b, " ln(x)");
    case RegressionModel::Exponential:
        return "y = " + fmt(a) + " * exp(" + fmt(b) + " * x)";
    case RegressionModel::ExponentialBase:
        return "y = " + fmt(a) + " * " + fmt(b) + "^x";
    case RegressionModel::Power:
        return "y = " + fmt(a) + " * x^" + fmt(b);
    case RegressionModel::Sinusoidal:
        return "y = " + fmt(a) + " * sin(" + fmt(b) + "x + " + fmt(c) + ")" + signed_term(d, "");
    case RegressionModel::Logistic:
        return "y = " + fmt(a) + " / (1 + " + fmt(b) + " * exp(-" + fmt(c) + " * x))";
    }
    return std::string();
}

struct LinearFit {
    bool ok = false;
    double a = 0, b = 0, r = 0, r2 = 0;
    std::string error;
};

template <typename FX, typename FY>
LinearFit fit_linear(unsigned n, FX fx, FY fy) {
    LinearFit result;
    KahanSum sx, sy;
    double min_x = 0, max_x = 0, min_y = 0, max_y = 0;
    double max_abs_x = 0, max_abs_y = 0;
    for (unsigned i = 0; i < n; ++i) {
        double tx = fx(i);
        double ty = fy(i);
        if (!std::isfinite(tx) || !std::isfinite(ty)) {
            result.error = "transformed value is not finite";
            return result;
        }
        if (i == 0) {
            min_x = max_x = tx;
            min_y = max_y = ty;
        } else {
            min_x = std::min(min_x, tx);
            max_x = std::max(max_x, tx);
            min_y = std::min(min_y, ty);
            max_y = std::max(max_y, ty);
        }
        max_abs_x = std::max(max_abs_x, std::fabs(tx));
        max_abs_y = std::max(max_abs_y, std::fabs(ty));
        sx.add(tx);
        sy.add(ty);
        if (!std::isfinite(sx.sum) || !std::isfinite(sy.sum)) {
            result.error = "numeric overflow while summing data";
            return result;
        }
    }
    if (min_x == max_x) {
        result.error = "x values have zero variance";
        return result;
    }
    double mean_x = sx.sum / static_cast<double>(n);
    double mean_y = (min_y == max_y) ? min_y : sy.sum / static_cast<double>(n);
    if (!std::isfinite(mean_x) || !std::isfinite(mean_y)) {
        result.error = "numeric overflow while computing means";
        return result;
    }
    KahanSum sxx, syy, sxy;
    for (unsigned i = 0; i < n; ++i) {
        double tx = fx(i);
        double ty = fy(i);
        double dx = tx - mean_x;
        double dy = ty - mean_y;
        sxx.add(dx * dx);
        syy.add(dy * dy);
        sxy.add(dx * dy);
    }
    if (!std::isfinite(sxx.sum) || !std::isfinite(syy.sum) || !std::isfinite(sxy.sum)) {
        result.error = "numeric overflow while computing sums of squares";
        return result;
    }
    if (variance_too_small(sxx.sum, n, max_abs_x, mean_x)) {
        result.error = "x values have zero or near-zero variance";
        return result;
    }
    if (min_y == max_y) {
        result.ok = true;
        result.a = mean_y;
        result.b = 0.0;
        result.r = 0.0;
        result.r2 = 1.0;
        return result;
    }
    if (!(syy.sum > 0.0)) {
        result.error = "y values have zero variance";
        return result;
    }
    double b = sxy.sum / sxx.sum;
    double a = mean_y - b * mean_x;
    double r = sxy.sum / std::sqrt(sxx.sum * syy.sum);
    if (!std::isfinite(a) || !std::isfinite(b) || !std::isfinite(r)) {
        result.error = "regression result is not finite";
        return result;
    }
    if (r > 1.0)
        r = 1.0;
    if (r < -1.0)
        r = -1.0;
    result.ok = true;
    result.a = a;
    result.b = b;
    result.r = r;
    result.r2 = r * r;
    return result;
}

bool solve_small(int n, double aug[5][6], double sol[5]) {
    double scale = 0.0;
    for (int r = 0; r < n; ++r)
        for (int c = 0; c < n; ++c) scale = std::max(scale, std::fabs(aug[r][c]));
    if (!(scale > 0.0) || !std::isfinite(scale)) return false;
    for (int col = 0; col < n; ++col) {
        int pivot = col;
        for (int r = col + 1; r < n; ++r)
            if (std::fabs(aug[r][col]) > std::fabs(aug[pivot][col])) pivot = r;
        if (std::fabs(aug[pivot][col]) <= 1e-13 * scale) return false;
        if (pivot != col)
            for (int c = col; c <= n; ++c) std::swap(aug[col][c], aug[pivot][c]);
        for (int r = col + 1; r < n; ++r) {
            const double f = aug[r][col] / aug[col][col];
            aug[r][col] = 0.0;
            for (int c = col + 1; c <= n; ++c) aug[r][c] -= f * aug[col][c];
        }
    }
    for (int r = n - 1; r >= 0; --r) {
        double v = aug[r][n];
        for (int c = r + 1; c < n; ++c) v -= aug[r][c] * sol[c];
        if (!std::isfinite(v)) return false;
        sol[r] = v / aug[r][r];
        if (!std::isfinite(sol[r])) return false;
    }
    return true;
}

bool solve_3x3(double m[3][4], double sol[3]) {
    double scale = 0.0;
    for (int r = 0; r < 3; ++r)
        for (int c = 0; c < 3; ++c)
            scale = std::max(scale, std::fabs(m[r][c]));
    if (!(scale > 0.0) || !std::isfinite(scale))
        return false;
    for (int col = 0; col < 3; ++col) {
        int pivot = col;
        for (int r = col + 1; r < 3; ++r)
            if (std::fabs(m[r][col]) > std::fabs(m[pivot][col]))
                pivot = r;
        if (std::fabs(m[pivot][col]) <= 1e-13 * scale)
            return false;
        if (pivot != col)
            for (int c = col; c < 4; ++c)
                std::swap(m[col][c], m[pivot][c]);
        for (int r = col + 1; r < 3; ++r) {
            double factor = m[r][col] / m[col][col];
            m[r][col] = 0.0;
            for (int c = col + 1; c < 4; ++c)
                m[r][c] -= factor * m[col][c];
        }
    }
    for (int r = 2; r >= 0; --r) {
        double v = m[r][3];
        for (int c = r + 1; c < 3; ++c)
            v -= m[r][c] * sol[c];
        if (!std::isfinite(v))
            return false;
        sol[r] = v / m[r][r];
        if (!std::isfinite(sol[r]))
            return false;
    }
    return true;
}

double choose_small(int n, int k) {
    if (k < 0 || k > n) return 0;
    double r = 1;
    for (int i = 1; i <= k; ++i) r = r * (n - k + i) / i;
    return r;
}

struct PolyFit {
    bool ok = false;
    std::string error;
    double coef[5] = {0, 0, 0, 0, 0};
    double r2 = 0;
};

PolyFit fit_polynomial(const double *x, const double *y, unsigned n, int degree) {
    PolyFit out;
    KahanSum sx, sy;
    double minX = x[0], maxX = x[0], minY = y[0], maxY = y[0];
    for (unsigned i = 0; i < n; ++i) {
        sx.add(x[i]); sy.add(y[i]);
        minX = std::min(minX, x[i]); maxX = std::max(maxX, x[i]);
        minY = std::min(minY, y[i]); maxY = std::max(maxY, y[i]);
    }
    if (minX == maxX) { out.error = "x values have zero variance"; return out; }
    if (minY == maxY) {
        out.ok = true; out.coef[0] = minY; out.r2 = 1.0; return out;
    }
    const double mx = sx.sum / n, my = sy.sum / n;
    KahanSum sxx, syy;
    for (unsigned i = 0; i < n; ++i) {
        sxx.add((x[i] - mx) * (x[i] - mx));
        syy.add((y[i] - my) * (y[i] - my));
    }
    const double s = std::sqrt(sxx.sum / n);
    if (!(s > 0.0) || !std::isfinite(s) || !(syy.sum > 0.0)) {
        out.error = "x values have zero or near-zero variance"; return out;
    }
    if (degree < 0 || degree > 4) { out.error = "polynomial regression degree out of range"; return out; }
    const int m = degree + 1;
    double aug[5][6] = {};
    for (unsigned i = 0; i < n; ++i) {
        const double u = (x[i] - mx) / s;
        double pw[9] = {};
        pw[0] = 1.0;
        for (int k = 1; k < 2 * m - 1; ++k) pw[k] = pw[k - 1] * u;
        for (int r = 0; r < m; ++r) {
            for (int c = 0; c < m; ++c) aug[r][c] += pw[r + c];
            aug[r][m] += y[i] * pw[r];
        }
    }
    double sol[5] = {};
    if (!solve_small(m, aug, sol)) {
        out.error = "polynomial regression is singular (need distinct x values)";
        return out;
    }
    for (int k = 0; k <= degree; ++k)
        for (int j = 0; j <= k; ++j)
            out.coef[j] += sol[k] * choose_small(k, j) * pow_calc(-mx, k - j) / pow_calc(s, k);
    // Simpler and more stable: evaluate SSE directly from the normalized fit.
    KahanSum sse;
    for (unsigned i = 0; i < n; ++i) {
        const double u = (x[i] - mx) / s;
        double pred = 0, up = 1;
        for (int k = 0; k < m; ++k) { pred += sol[k] * up; up *= u; }
        const double res = y[i] - pred;
        sse.add(res * res);
    }
    double r2 = 1.0 - sse.sum / syy.sum;
    out.r2 = std::clamp(r2, 0.0, 1.0);
    out.ok = true;
    return out;
}

bool fit_sinusoidal(const double *x, const double *y, unsigned n, RegressionResult &out) {
    double minX = x[0], maxX = x[0];
    KahanSum sy;
    for (unsigned i = 0; i < n; ++i) { minX = std::min(minX, x[i]); maxX = std::max(maxX, x[i]); sy.add(y[i]); }
    if (minX == maxX) { out.error = "sinusoidal regression requires varying x"; return false; }
    KahanSum syy;
    const double my = sy.sum / n;
    for (unsigned i = 0; i < n; ++i) syy.add((y[i] - my) * (y[i] - my));
    if (!(syy.sum > 0.0)) { out.error = "y values have zero variance"; return false; }
    auto solve_b = [&](double b, double &A, double &B, double &D, double &sse) -> bool {
        double m[3][4] = {};
        for (unsigned i = 0; i < n; ++i) {
            const double sn = std::sin(b * x[i]), cs = std::cos(b * x[i]);
            const double row[3] = {sn, cs, 1.0};
            for (int r = 0; r < 3; ++r) {
                for (int c = 0; c < 3; ++c) m[r][c] += row[r] * row[c];
                m[r][3] += row[r] * y[i];
            }
        }
        double sol[3] = {};
        if (!solve_3x3(m, sol)) return false;
        KahanSum s;
        for (unsigned i = 0; i < n; ++i) {
            const double pred = sol[0] * std::sin(b * x[i]) + sol[1] * std::cos(b * x[i]) + sol[2];
            const double res = y[i] - pred;
            s.add(res * res);
        }
        A = sol[0]; B = sol[1]; D = sol[2]; sse = s.sum;
        return std::isfinite(sse);
    };
    const double range = maxX - minX;
    const double bMin = 0.02, bMax = std::max(12.0, 40.0 / std::max(range, 1e-6));
    const int steps = 160;
    double bestB = 0, bestSSE = std::numeric_limits<double>::infinity();
    double bA = 0, bB = 0, bD = 0;
    for (int i = 0; i <= steps; ++i) {
        const double b = exp_calc(log_calc(bMin) + (log_calc(bMax) - log_calc(bMin)) * i / steps);
        double A = 0, B = 0, D = 0, sse = 0;
        if (solve_b(b, A, B, D, sse) && sse < bestSSE) { bestSSE = sse; bestB = b; bA = A; bB = B; bD = D; }
    }
    if (!(bestB > 0.0)) { out.error = "sinusoidal regression failed"; return false; }
    double lo = bestB * exp_calc(-(log_calc(bMax) - log_calc(bMin)) / steps);
    double hi = bestB * exp_calc((log_calc(bMax) - log_calc(bMin)) / steps);
    for (int it = 0; it < 28; ++it) {
        const double m1 = lo + (hi - lo) / 3.0, m2 = hi - (hi - lo) / 3.0;
        double A1 = 0, B1 = 0, D1 = 0, s1 = 0, A2 = 0, B2 = 0, D2 = 0, s2 = 0;
        const bool ok1 = solve_b(m1, A1, B1, D1, s1), ok2 = solve_b(m2, A2, B2, D2, s2);
        if (!ok1 || (ok2 && s1 < s2)) { hi = m2; }
        else { lo = m1; }
    }
    bestB = (lo + hi) * 0.5;
    if (!solve_b(bestB, bA, bB, bD, bestSSE)) { out.error = "sinusoidal regression failed"; return false; }
    const double amp = hypot_calc(bA, bB);
    const double phase = atan2_calc(bB, bA);
    double r2 = std::clamp(1.0 - bestSSE / syy.sum, 0.0, 1.0);
    out.ok = true;
    out.a = amp; out.b = bestB; out.c = phase; out.d = bD;
    out.r2 = r2; out.r = std::sqrt(r2);
    out.equation = make_equation(RegressionModel::Sinusoidal, amp, bestB, phase, bD);
    return true;
}

bool fit_logistic(const double *x, const double *y, unsigned n, RegressionResult &out) {
    double minX = x[0], maxX = x[0], maxY = y[0], meanY = 0;
    for (unsigned i = 0; i < n; ++i) {
        if (!(y[i] > 0.0)) { out.error = "logistic regression requires all y > 0"; return false; }
        minX = std::min(minX, x[i]); maxX = std::max(maxX, x[i]);
        maxY = std::max(maxY, y[i]);
        meanY += y[i];
    }
    meanY /= n;
    if (minX == maxX) { out.error = "logistic regression requires varying x"; return false; }
    const double ymid = y[0];
    double a = maxY * 1.15 + 1e-9;
    double c = (y[n - 1] >= y[0] ? 1.0 : -1.0) * 4.0 / (maxX - minX);
    double b = std::clamp((a / std::max(ymid, 1e-9) - 1.0) * exp_calc(c * minX), 1e-3, 1e6);
    auto predict = [&](double xv, double av, double bv, double cv) {
        return av / (1.0 + bv * exp_calc(-cv * xv));
    };
    auto sse_of = [&](double av, double bv, double cv) {
        double s = 0;
        for (unsigned i = 0; i < n; ++i) {
            const double d = y[i] - predict(x[i], av, bv, cv);
            s += d * d;
        }
        return s;
    };
    double curSSE = sse_of(a, b, c);
    bool converged = false;
    for (int it = 0; it < 60; ++it) {
        double aug[3][5] = {};
        for (unsigned i = 0; i < n; ++i) {
            const double ex = exp_calc(-c * x[i]);
            const double den = 1.0 + b * ex;
            if (!(den > 0) || !std::isfinite(den)) continue;
            const double pred = a / den;
            const double res = y[i] - pred;
            const double ja = 1.0 / den;
            const double jb = -a * ex / (den * den);
            const double jc = a * b * x[i] * ex / (den * den);
            const double J[3] = {ja, jb, jc};
            for (int r = 0; r < 3; ++r) {
                for (int col = 0; col < 3; ++col) aug[r][col] += J[r] * J[col];
                aug[r][3] += J[r] * res;
            }
        }
        // Add tiny Levenberg damping for stability.
        double scale = 1.0;
        for (int r = 0; r < 3; ++r) scale = std::max(scale, aug[r][r]);
        for (int r = 0; r < 3; ++r) aug[r][r] += 1e-10 * scale;
        // Reuse 3x3 solver by copying into a 3x4-compatible augmented matrix; solve_small handles 3x3.
        double m[5][6] = {};
        for (int r = 0; r < 3; ++r)
            for (int c = 0; c < 4; ++c) m[r][c] = aug[r][c];
        double delta[5] = {};
        if (!solve_small(3, m, delta)) break;
        bool accepted = false;
        double step = 1.0;
        for (int trial = 0; trial < 12; ++trial) {
            const double na = a + step * delta[0], nb = b + step * delta[1], nc = c + step * delta[2];
            if (nb > 1e-9 && std::abs(nc) < 1e4 && std::isfinite(na) && std::isfinite(nb) && std::isfinite(nc)) {
                const double ns = sse_of(na, nb, nc);
                if (std::isfinite(ns) && ns <= curSSE) {
                    a = na; b = nb; c = nc; curSSE = ns; accepted = true; break;
                }
            }
            step *= 0.5;
        }
        if (!accepted) break;
        if (std::abs(step * delta[0]) + std::abs(step * delta[1]) + std::abs(step * delta[2]) < 1e-10 *
                (1.0 + std::abs(a) + std::abs(b) + std::abs(c))) { converged = true; break; }
    }
    if (!std::isfinite(a) || !std::isfinite(b) || !std::isfinite(c) || b <= 0) {
        out.error = "logistic regression failed to converge"; return false;
    }
    KahanSum syy;
    for (unsigned i = 0; i < n; ++i) syy.add((y[i] - meanY) * (y[i] - meanY));
    double r2 = syy.sum > 0 ? std::clamp(1.0 - curSSE / syy.sum, 0.0, 1.0) : 1.0;
    out.ok = true;
    out.a = a; out.b = b; out.c = c; out.r2 = r2; out.r = std::sqrt(r2);
    out.equation = make_equation(RegressionModel::Logistic, a, b, c);
    (void)converged;
    return true;
}

} // namespace

RegressionResult regression_fit(RegressionModel model, const double *x, const double *y,
                                unsigned n) {
    RegressionResult result;
    result.model = model;
    unsigned minimum = 2u;
    if (model == RegressionModel::Quadratic) minimum = 3u;
    else if (model == RegressionModel::Cubic) minimum = 4u;
    else if (model == RegressionModel::Quartic) minimum = 5u;
    if (!x || !y) {
        result.error = "data pointer is null";
        return result;
    }
    if (n < minimum) {
        FastOut ss;
        ss << "at least " << minimum << " data points are required";
        result.error = ss.str();
        return result;
    }
    if (!finite_data(x, y, n, result.error))
        return result;

    switch (model) {
    case RegressionModel::Linear: {
        LinearFit fit = fit_linear(
            n, [&](unsigned i) { return x[i]; }, [&](unsigned i) { return y[i]; });
        if (!fit.ok) {
            result.error = fit.error;
            return result;
        }
        result.ok = true;
        result.a = fit.a;
        result.b = fit.b;
        result.r = fit.r;
        result.r2 = fit.r2;
        result.equation = make_equation(model, result.a, result.b, 0.0);
        return result;
    }
    case RegressionModel::Logarithmic: {
        for (unsigned i = 0; i < n; ++i) {
            if (!(x[i] > 0.0)) {
                result.error = "logarithmic regression requires all x > 0";
                return result;
            }
        }
        LinearFit fit = fit_linear(
            n, [&](unsigned i) { return log_calc(x[i]); },
            [&](unsigned i) { return y[i]; });
        if (!fit.ok) {
            result.error = fit.error;
            return result;
        }
        result.ok = true;
        result.a = fit.a;
        result.b = fit.b;
        result.r = fit.r;
        result.r2 = fit.r2;
        result.equation = make_equation(model, result.a, result.b, 0.0);
        return result;
    }
    case RegressionModel::Exponential: {
        for (unsigned i = 0; i < n; ++i) {
            if (!(y[i] > 0.0)) {
                result.error = "exponential regression requires all y > 0";
                return result;
            }
        }
        LinearFit fit = fit_linear(
            n, [&](unsigned i) { return x[i]; },
            [&](unsigned i) { return log_calc(y[i]); });
        if (!fit.ok) {
            result.error = fit.error;
            return result;
        }
        double a = exp_calc(fit.a);
        if (!std::isfinite(a) || !(a > 0.0)) {
            result.error = "exponential regression coefficient overflow";
            return result;
        }
        result.ok = true;
        result.a = a;
        result.b = fit.b;
        result.r = fit.r;
        result.r2 = fit.r2;
        result.equation = make_equation(model, result.a, result.b, 0.0);
        return result;
    }
    case RegressionModel::Power: {
        for (unsigned i = 0; i < n; ++i) {
            if (!(x[i] > 0.0) || !(y[i] > 0.0)) {
                result.error = "power regression requires all x > 0 and y > 0";
                return result;
            }
        }
        LinearFit fit = fit_linear(
            n, [&](unsigned i) { return log_calc(x[i]); },
            [&](unsigned i) { return log_calc(y[i]); });
        if (!fit.ok) {
            result.error = fit.error;
            return result;
        }
        double a = exp_calc(fit.a);
        if (!std::isfinite(a) || !(a > 0.0)) {
            result.error = "power regression coefficient overflow";
            return result;
        }
        result.ok = true;
        result.a = a;
        result.b = fit.b;
        result.r = fit.r;
        result.r2 = fit.r2;
        result.equation = make_equation(model, result.a, result.b, 0.0);
        return result;
    }
    case RegressionModel::ExponentialBase: {
        for (unsigned i = 0; i < n; ++i)
            if (!(y[i] > 0.0)) { result.error = "exponential regression requires all y > 0"; return result; }
        LinearFit fit = fit_linear(n, [&](unsigned i) { return x[i]; },
                                   [&](unsigned i) { return log_calc(y[i]); });
        if (!fit.ok) { result.error = fit.error; return result; }
        const double base = exp_calc(fit.b);
        const double a = exp_calc(fit.a);
        if (!std::isfinite(a) || !std::isfinite(base) || !(a > 0) || !(base > 0)) {
            result.error = "exponential regression coefficient overflow"; return result;
        }
        result.ok = true; result.a = a; result.b = base;
        result.r = fit.r; result.r2 = fit.r2;
        result.equation = make_equation(model, a, base, 0);
        return result;
    }
    case RegressionModel::Cubic:
    case RegressionModel::Quartic: {
        const int degree = model == RegressionModel::Cubic ? 3 : 4;
        PolyFit fit = fit_polynomial(x, y, n, degree);
        if (!fit.ok) { result.error = fit.error; return result; }
        result.ok = true;
        result.a = fit.coef[0]; result.b = fit.coef[1]; result.c = fit.coef[2];
        result.d = fit.coef[3]; result.e = fit.coef[4];
        result.r2 = fit.r2; result.r = std::sqrt(fit.r2);
        result.equation = make_equation(model, result.a, result.b, result.c, result.d, result.e);
        return result;
    }
    case RegressionModel::MedMed: {
        KahanSum sy;
        double minX = x[0], maxX = x[0];
        for (unsigned i = 0; i < n; ++i) { sy.add(y[i]); minX = std::min(minX, x[i]); maxX = std::max(maxX, x[i]); }
        if (minX == maxX) { result.error = "x values have zero variance"; return result; }
        std::vector<double> slopes;
        for (unsigned i = 0; i < n; ++i)
            for (unsigned j = i + 1; j < n; ++j)
                if (std::abs(x[j] - x[i]) > 1e-15) slopes.push_back((y[j] - y[i]) / (x[j] - x[i]));
        if (slopes.empty()) { result.error = "med-med regression requires distinct x values"; return result; }
        std::sort(slopes.begin(), slopes.end());
        const double b = slopes.size() & 1 ? slopes[slopes.size() / 2]
                                           : 0.5 * (slopes[slopes.size() / 2 - 1] + slopes[slopes.size() / 2]);
        std::vector<double> intercepts;
        intercepts.reserve(n);
        for (unsigned i = 0; i < n; ++i) intercepts.push_back(y[i] - b * x[i]);
        std::sort(intercepts.begin(), intercepts.end());
        const double a = intercepts.size() & 1 ? intercepts[intercepts.size() / 2]
                                               : 0.5 * (intercepts[intercepts.size() / 2 - 1] + intercepts[intercepts.size() / 2]);
        if (!std::isfinite(a) || !std::isfinite(b)) { result.error = "med-med result is not finite"; return result; }
        const double my = sy.sum / n;
        KahanSum sse, syy;
        for (unsigned i = 0; i < n; ++i) {
            const double res = y[i] - (a + b * x[i]);
            sse.add(res * res); syy.add((y[i] - my) * (y[i] - my));
        }
        result.ok = true; result.a = a; result.b = b;
        result.r2 = syy.sum > 0 ? std::clamp(1.0 - sse.sum / syy.sum, 0.0, 1.0) : 1.0;
        result.r = std::sqrt(result.r2);
        result.equation = make_equation(model, a, b, 0);
        return result;
    }
    case RegressionModel::Sinusoidal:
        if (!fit_sinusoidal(x, y, n, result)) return result;
        return result;
    case RegressionModel::Logistic:
        if (!fit_logistic(x, y, n, result)) return result;
        return result;
    case RegressionModel::Quadratic:
        break;
    default:
        result.error = "unknown regression model";
        return result;
    }

    // Quadratic regression y = a + b*x + c*x^2, solved in normalized coordinates
    // u = (x - meanX) / s to keep the normal equations well conditioned.
    if (n < 3) {
        result.error = "at least 3 data points are required";
        return result;
    }
    KahanSum sx, sy;
    double min_x = x[0], max_x = x[0], min_y = y[0], max_y = y[0];
    double max_abs_x = 0.0;
    for (unsigned i = 0; i < n; ++i) {
        sx.add(x[i]);
        sy.add(y[i]);
        min_x = std::min(min_x, x[i]);
        max_x = std::max(max_x, x[i]);
        min_y = std::min(min_y, y[i]);
        max_y = std::max(max_y, y[i]);
        max_abs_x = std::max(max_abs_x, std::fabs(x[i]));
        if (!std::isfinite(sx.sum) || !std::isfinite(sy.sum)) {
            result.error = "numeric overflow while summing data";
            return result;
        }
    }
    if (min_x == max_x) {
        result.error = "x values have zero variance";
        return result;
    }
    double mean_x = sx.sum / static_cast<double>(n);
    double mean_y = (min_y == max_y) ? min_y : sy.sum / static_cast<double>(n);
    if (!std::isfinite(mean_x) || !std::isfinite(mean_y)) {
        result.error = "numeric overflow while computing means";
        return result;
    }
    KahanSum sxx, syy;
    for (unsigned i = 0; i < n; ++i) {
        double dx = x[i] - mean_x;
        double dy = y[i] - mean_y;
        sxx.add(dx * dx);
        syy.add(dy * dy);
    }
    if (!std::isfinite(sxx.sum) || !std::isfinite(syy.sum)) {
        result.error = "numeric overflow while computing sums of squares";
        return result;
    }
    if (variance_too_small(sxx.sum, n, max_abs_x, mean_x)) {
        result.error = "x values have zero or near-zero variance";
        return result;
    }
    if (min_y == max_y) {
        result.ok = true;
        result.a = mean_y;
        result.b = 0.0;
        result.c = 0.0;
        result.r = 0.0;
        result.r2 = 1.0;
        result.equation = make_equation(model, result.a, 0.0, 0.0);
        return result;
    }
    if (!(syy.sum > 0.0)) {
        result.error = "y values have zero variance";
        return result;
    }
    double s = std::sqrt(sxx.sum / static_cast<double>(n));
    if (!(s > 0.0) || !std::isfinite(s)) {
        result.error = "x values have zero or near-zero variance";
        return result;
    }
    KahanSum su1, su2, su3, su4, ty, tuy, tu2y;
    for (unsigned i = 0; i < n; ++i) {
        double u = (x[i] - mean_x) / s;
        double u2 = u * u;
        su1.add(u);
        su2.add(u2);
        su3.add(u2 * u);
        su4.add(u2 * u2);
        ty.add(y[i]);
        tuy.add(u * y[i]);
        tu2y.add(u2 * y[i]);
    }
    double dn = static_cast<double>(n);
    double m[3][4] = {{dn, su1.sum, su2.sum, ty.sum},
                      {su1.sum, su2.sum, su3.sum, tuy.sum},
                      {su2.sum, su3.sum, su4.sum, tu2y.sum}};
    double sol[3] = {0, 0, 0};
    if (!solve_3x3(m, sol)) {
        result.error = "quadratic regression is singular (need at least 3 distinct x values)";
        return result;
    }
    double p0 = sol[0], p1 = sol[1], p2 = sol[2];
    double c = p2 / (s * s);
    double b = p1 / s - 2.0 * p2 * mean_x / (s * s);
    double a = p0 - p1 * mean_x / s + p2 * mean_x * mean_x / (s * s);
    if (!std::isfinite(a) || !std::isfinite(b) || !std::isfinite(c)) {
        result.error = "quadratic regression coefficients overflow";
        return result;
    }
    KahanSum sse;
    for (unsigned i = 0; i < n; ++i) {
        double u = (x[i] - mean_x) / s;
        double pred = p0 + p1 * u + p2 * u * u;
        double res = y[i] - pred;
        sse.add(res * res);
    }
    if (!std::isfinite(sse.sum)) {
        result.error = "numeric overflow while computing residuals";
        return result;
    }
    double r2 = 1.0 - sse.sum / syy.sum;
    if (r2 < 0.0)
        r2 = 0.0;
    if (r2 > 1.0)
        r2 = 1.0;
    result.ok = true;
    result.a = a;
    result.b = b;
    result.c = c;
    result.r2 = r2;
    result.r = std::sqrt(r2);
    result.equation = make_equation(model, a, b, c);
    return result;
}

double correlation_coefficient(const double *x, const double *y, unsigned n, bool &ok) {
    ok = false;
    if (!x || !y || n < 2 || n > kMaxSamples)
        return 0.0;
    KahanSum sx, sy;
    double min_x = x[0], max_x = x[0], min_y = y[0], max_y = y[0];
    double max_abs_x = 0.0, max_abs_y = 0.0;
    for (unsigned i = 0; i < n; ++i) {
        if (!std::isfinite(x[i]) || !std::isfinite(y[i]))
            return 0.0;
        sx.add(x[i]);
        sy.add(y[i]);
        min_x = std::min(min_x, x[i]);
        max_x = std::max(max_x, x[i]);
        min_y = std::min(min_y, y[i]);
        max_y = std::max(max_y, y[i]);
        max_abs_x = std::max(max_abs_x, std::fabs(x[i]));
        max_abs_y = std::max(max_abs_y, std::fabs(y[i]));
        if (!std::isfinite(sx.sum) || !std::isfinite(sy.sum))
            return 0.0;
    }
    if (min_x == max_x || min_y == max_y)
        return 0.0;
    double mean_x = sx.sum / static_cast<double>(n);
    double mean_y = sy.sum / static_cast<double>(n);
    if (!std::isfinite(mean_x) || !std::isfinite(mean_y))
        return 0.0;
    KahanSum sxx, syy, sxy;
    for (unsigned i = 0; i < n; ++i) {
        double dx = x[i] - mean_x;
        double dy = y[i] - mean_y;
        sxx.add(dx * dx);
        syy.add(dy * dy);
        sxy.add(dx * dy);
    }
    if (!std::isfinite(sxx.sum) || !std::isfinite(syy.sum) || !std::isfinite(sxy.sum))
        return 0.0;
    if (variance_too_small(sxx.sum, n, max_abs_x, mean_x) ||
        variance_too_small(syy.sum, n, max_abs_y, mean_y))
        return 0.0;
    double r = sxy.sum / std::sqrt(sxx.sum * syy.sum);
    if (!std::isfinite(r))
        return 0.0;
    if (r > 1.0)
        r = 1.0;
    if (r < -1.0)
        r = -1.0;
    ok = true;
    return r;
}

TwoVarSummary two_variable_summary(const double *x, const double *y, unsigned n) {
    TwoVarSummary result;
    if (!x || !y) {
        result.error = "data pointer is null";
        return result;
    }
    if (n < 2) {
        result.error = "at least 2 data points are required";
        return result;
    }
    if (!finite_data(x, y, n, result.error))
        return result;

    KahanSum sx, sy, sx2, sy2, sxy;
    for (unsigned i = 0; i < n; ++i) {
        sx.add(x[i]);
        sy.add(y[i]);
        sx2.add(x[i] * x[i]);
        sy2.add(y[i] * y[i]);
        sxy.add(x[i] * y[i]);
        if (!std::isfinite(sx.sum) || !std::isfinite(sy.sum) || !std::isfinite(sx2.sum) ||
            !std::isfinite(sy2.sum) || !std::isfinite(sxy.sum)) {
            result.error = "numeric overflow while summing data";
            return result;
        }
    }
    double dn = static_cast<double>(n);
    double mean_x = sx.sum / dn;
    double mean_y = sy.sum / dn;
    if (!std::isfinite(mean_x) || !std::isfinite(mean_y)) {
        result.error = "numeric overflow while computing means";
        return result;
    }
    KahanSum cxx, cyy, cxy;
    for (unsigned i = 0; i < n; ++i) {
        double dx = x[i] - mean_x;
        double dy = y[i] - mean_y;
        cxx.add(dx * dx);
        cyy.add(dy * dy);
        cxy.add(dx * dy);
    }
    if (!std::isfinite(cxx.sum) || !std::isfinite(cyy.sum) || !std::isfinite(cxy.sum)) {
        result.error = "numeric overflow while computing variances";
        return result;
    }
    double var_x = cxx.sum / (dn - 1.0);
    double var_y = cyy.sum / (dn - 1.0);
    double cov = cxy.sum / (dn - 1.0);
    if (var_x < 0.0)
        var_x = 0.0;
    if (var_y < 0.0)
        var_y = 0.0;
    if (!std::isfinite(var_x) || !std::isfinite(var_y) || !std::isfinite(cov)) {
        result.error = "variance calculation overflow";
        return result;
    }
    result.ok = true;
    result.meanX = mean_x;
    result.meanY = mean_y;
    result.sumX = sx.sum;
    result.sumY = sy.sum;
    result.sumX2 = sx2.sum;
    result.sumY2 = sy2.sum;
    result.sumXY = sxy.sum;
    result.varX = var_x;
    result.varY = var_y;
    result.cov = cov;
    result.error.clear();
    return result;
}

} // namespace pc
