#include "pc/polynomial.hpp"
#include "pc/math_helpers.hpp"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <limits>
#include <new>
#include <string>
#include <utility>
#include <vector>

namespace pc {
namespace {

constexpr int kMaxPolynomialDegree = 8;
constexpr double kDoubleEps = std::numeric_limits<double>::epsilon();

using Complex = std::complex<double>;

bool finite_complex(Complex z) {
    return std::isfinite(z.real()) && std::isfinite(z.imag());
}

std::string format_value(double v, int digits) {
    if (std::isnan(v))
        return "NaN";
    if (std::isinf(v))
        return v < 0.0 ? "-inf" : "inf";
    digits = digits < 1 ? 1 : (digits > 17 ? 17 : digits);
    if (v == 0.0)
        v = 0.0; // normalize negative zero
    char buffer[64];
    std::snprintf(buffer, sizeof(buffer), "%.*g", digits, v);
    return std::string(buffer);
}

// Check finite coefficients and trim leading zero / near-zero terms. A
// leading coefficient is treated as numerical zero when it is <= 1e-12 times
// the magnitude of the following coefficient (exact zeros are always
// trimmed). Comparing against the next coefficient rather than the global
// maximum preserves well-scaled polynomials with large roots such as
// (x - 1e6)^2. Returns false on empty or non-finite input; all_zero is set
// when every coefficient is zero.
bool prepare_coefficients(const std::vector<double> &input, std::vector<double> &out,
                          bool &all_zero) {
    all_zero = false;
    if (input.empty())
        return false;
    for (double c : input) {
        if (!std::isfinite(c))
            return false;
    }
    bool any_nonzero = false;
    for (double c : input) {
        if (c != 0.0) {
            any_nonzero = true;
            break;
        }
    }
    if (!any_nonzero) {
        all_zero = true;
        out.assign(1, 0.0);
        return true;
    }
    std::size_t start = 0;
    while (start + 1 < input.size() &&
           std::abs(input[start]) <= 1e-12 * std::abs(input[start + 1])) {
        ++start;
    }
    out.assign(input.begin() + static_cast<std::ptrdiff_t>(start), input.end());
    return true;
}

// ---------------------------------------------------------------------------
// Helpers for polynomial inequalities
// ---------------------------------------------------------------------------

double eval_poly(const std::vector<double> &c, double x) {
    double v = 0.0;
    for (double a : c)
        v = v * x + a;
    return v;
}

double eval_abs_sum(const std::vector<double> &c, double x) {
    double ax = std::abs(x);
    double v = 0.0;
    for (double a : c)
        v = v * ax + std::abs(a);
    return v;
}

bool relation_holds(double value, InequalityRelation relation) {
    switch (relation) {
    case InequalityRelation::LT:
        return value < 0.0;
    case InequalityRelation::LE:
        return value <= 0.0;
    case InequalityRelation::GT:
        return value > 0.0;
    case InequalityRelation::GE:
        return value >= 0.0;
    }
    return false;
}

// Recursively isolate all distinct real roots of c (highest degree first)
// using the real roots of the derivative as monotonicity boundaries.
// Repeated roots appear as critical points where p is numerically zero.
bool real_roots_rec(std::vector<double> c, std::vector<double> &roots) {
    // Normalize for numerical stability.
    double scale = 0.0;
    for (double v : c)
        scale = std::max(scale, std::abs(v));
    if (!(scale > 0.0) || !std::isfinite(scale))
        return false;
    for (double &v : c)
        v /= scale;

    std::size_t first = 0;
    while (first + 1 < c.size() && c[first] == 0.0)
        ++first;
    if (first > 0)
        c.erase(c.begin(), c.begin() + static_cast<std::ptrdiff_t>(first));
    const int d = static_cast<int>(c.size()) - 1;
    if (d <= 0)
        return true;
    if (d == 1) {
        double r = -c[1] / c[0];
        if (!std::isfinite(r))
            return false;
        roots.push_back(r);
        return true;
    }

    // Derivative polynomial (degree d-1), highest-first.
    std::vector<double> dc(static_cast<std::size_t>(d));
    for (int i = 0; i < d; ++i)
        dc[static_cast<std::size_t>(i)] = c[static_cast<std::size_t>(i)] * static_cast<double>(d - i);
    std::vector<double> crit;
    if (!real_roots_rec(dc, crit))
        return false;
    std::sort(crit.begin(), crit.end());

    // Merge numerically duplicate critical points.
    std::vector<double> unique_crit;
    const double crit_merge = 1e-11;
    for (double r : crit) {
        if (unique_crit.empty()) {
            unique_crit.push_back(r);
            continue;
        }
        double prev = unique_crit.back();
        double tolerance = crit_merge * std::max(1.0, std::max(std::abs(r), std::abs(prev)));
        if (r - prev > tolerance) {
            unique_crit.push_back(r);
        } else {
            unique_crit.back() = 0.5 * (prev + r);
        }
    }
    crit.swap(unique_crit);

    // Cauchy root bound: all real roots lie in [-R, R].
    double max_ratio = 0.0;
    for (int i = 1; i <= d; ++i)
        max_ratio = std::max(max_ratio, std::abs(c[static_cast<std::size_t>(i)] / c[0]));
    double radius = 1.0 + max_ratio;
    if (!std::isfinite(radius) || radius <= 0.0)
        return false;

    // Keep critical points that lie in the bound (clamp tiny excursions).
    // Critical points within 1e-14 of zero are snapped to exact zero so that
    // a repeated root at the origin is recognized reliably even when its
    // lower-order terms vanish (e.g. x^2(x-1) at x = 0).
    std::vector<double> bounded_crit;
    for (double r : crit) {
        if (r >= -radius && r <= radius) {
            bounded_crit.push_back(std::abs(r) <= 1e-14 ? 0.0 : r);
        } else if (r >= -radius * (1.0 + 1e-12) && r <= radius * (1.0 + 1e-12)) {
            bounded_crit.push_back(r < 0.0 ? -radius : radius);
        }
    }
    std::sort(bounded_crit.begin(), bounded_crit.end());
    crit.clear();
    for (double r : bounded_crit) {
        if (crit.empty()) {
            crit.push_back(r);
            continue;
        }
        double prev = crit.back();
        double tolerance = crit_merge * std::max(1.0, std::max(std::abs(r), std::abs(prev)));
        if (r - prev > tolerance)
            crit.push_back(r);
        else
            crit.back() = 0.5 * (prev + r);
    }

    // A critical point where p is numerically zero is a multiple root. The
    // tolerance is close to evaluation roundoff so distinct close roots (for
    // example 1 and 1.000001) are not collapsed into a double root.
    std::vector<char> crit_zero(crit.size(), 0);
    const double zero_tol = 1e-14;
    for (std::size_t i = 0; i < crit.size(); ++i) {
        double value = std::abs(eval_poly(c, crit[i]));
        double term_scale = eval_abs_sum(c, crit[i]);
        if (value <= zero_tol * std::max(term_scale, 1e-300)) {
            crit_zero[i] = 1;
            roots.push_back(crit[i]);
        }
    }

    // Nodes: -R, critical points, +R. p is monotone between adjacent nodes.
    std::vector<double> nodes;
    nodes.reserve(crit.size() + 2);
    nodes.push_back(-radius);
    for (double r : crit)
        nodes.push_back(r);
    nodes.push_back(radius);

    for (std::size_t seg = 0; seg + 1 < nodes.size(); ++seg) {
        double left = nodes[seg];
        double right = nodes[seg + 1];
        if (!(right > left))
            continue;
        bool left_zero = (seg >= 1) && crit_zero[seg - 1] != 0;
        bool right_zero = (seg + 1 <= crit.size()) && crit_zero[seg] != 0;
        if (left_zero || right_zero)
            continue;
        double fl = eval_poly(c, left);
        double fr = eval_poly(c, right);
        if (!std::isfinite(fl) || !std::isfinite(fr))
            return false;
        if (fl == 0.0) {
            roots.push_back(left);
            continue;
        }
        if (fr == 0.0) {
            roots.push_back(right);
            continue;
        }
        if ((fl < 0.0) == (fr < 0.0))
            continue;

        // Sign change on a monotone segment: unique simple root, bisect.
        double a = left;
        double b = right;
        double fa = fl;
        for (int iteration = 0; iteration < 120; ++iteration) {
            double mid = 0.5 * a + 0.5 * b;
            if (mid <= a || mid >= b)
                break;
            double fm = eval_poly(c, mid);
            if (fm == 0.0) {
                a = mid;
                b = mid;
                break;
            }
            if ((fa < 0.0) != (fm < 0.0)) {
                b = mid;
            } else {
                a = mid;
                fa = fm;
            }
        }
        roots.push_back(0.5 * a + 0.5 * b);
    }
    return true;
}

InequalityInterval make_interval(double lo, double hi, bool lo_closed, bool hi_closed) {
    InequalityInterval iv;
    iv.lo = lo;
    iv.hi = hi;
    iv.lo_closed = lo_closed;
    iv.hi_closed = hi_closed;
    return iv;
}

} // namespace

// ---------------------------------------------------------------------------
// Linear systems
// ---------------------------------------------------------------------------

LinearSystemResult solve_linear_system(const std::vector<std::vector<double>> &augmentedOrA,
                                       const std::vector<double> &b) {
    LinearSystemResult result;
#if defined(__cpp_exceptions)
    try {
#endif
        const int n = static_cast<int>(augmentedOrA.size());
        if (n < 1 || n > 8) {
            result.error = "Linear system must have 1..8 equations";
            return result;
        }
        result.n = n;
        std::vector<std::vector<double>> m(static_cast<std::size_t>(n),
                                           std::vector<double>(static_cast<std::size_t>(n + 1), 0.0));
        if (!b.empty()) {
            if (static_cast<int>(b.size()) != n) {
                result.error = "Right-hand side size must match equation count";
                return result;
            }
            for (int i = 0; i < n; ++i) {
                if (static_cast<int>(augmentedOrA[static_cast<std::size_t>(i)].size()) != n) {
                    result.error = "Coefficient matrix must be square, or pass an augmented "
                                   "matrix with an empty RHS";
                    return result;
                }
                for (int j = 0; j < n; ++j)
                    m[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)] =
                        augmentedOrA[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)];
                m[static_cast<std::size_t>(i)][static_cast<std::size_t>(n)] =
                    b[static_cast<std::size_t>(i)];
            }
        } else {
            for (int i = 0; i < n; ++i) {
                if (static_cast<int>(augmentedOrA[static_cast<std::size_t>(i)].size()) != n + 1) {
                    result.error = "Augmented matrix must have n+1 columns, or pass square A "
                                   "with a non-empty RHS vector";
                    return result;
                }
                for (int j = 0; j <= n; ++j)
                    m[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)] =
                        augmentedOrA[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)];
            }
        }
        for (int i = 0; i < n; ++i) {
            for (int j = 0; j <= n; ++j) {
                if (!std::isfinite(m[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)])) {
                    result.error = "Non-finite matrix or RHS value";
                    return result;
                }
            }
        }

        std::vector<double> row_scale(static_cast<std::size_t>(n), 0.0);
        for (int i = 0; i < n; ++i) {
            for (int j = 0; j < n; ++j) {
                row_scale[static_cast<std::size_t>(i)] =
                    std::max(row_scale[static_cast<std::size_t>(i)],
                             std::abs(m[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)]));
            }
        }
        double rhs_scale = 0.0;
        for (int i = 0; i < n; ++i)
            rhs_scale = std::max(rhs_scale, std::abs(m[static_cast<std::size_t>(i)][static_cast<std::size_t>(n)]));

        const double tol = 64.0 * static_cast<double>(n) * kDoubleEps;
        int rank = 0;
        std::vector<int> pivot_column;

        for (int col = 0; col < n && rank < n; ++col) {
            int pivot = -1;
            double best = 0.0;
            for (int r = rank; r < n; ++r) {
                double scale_r = row_scale[static_cast<std::size_t>(r)];
                if (scale_r <= 0.0)
                    continue;
                double ratio = std::abs(m[static_cast<std::size_t>(r)][static_cast<std::size_t>(col)]) / scale_r;
                if (ratio > best) {
                    best = ratio;
                    pivot = r;
                }
            }
            if (pivot < 0 || best <= tol)
                continue;
            if (pivot != rank) {
                std::swap(m[static_cast<std::size_t>(pivot)], m[static_cast<std::size_t>(rank)]);
                std::swap(row_scale[static_cast<std::size_t>(pivot)],
                          row_scale[static_cast<std::size_t>(rank)]);
            }
            const double pivot_value = m[static_cast<std::size_t>(rank)][static_cast<std::size_t>(col)];
            if (pivot_value == 0.0)
                continue;
            for (int j = 0; j <= n; ++j)
                m[static_cast<std::size_t>(rank)][static_cast<std::size_t>(j)] /= pivot_value;
            for (int r = 0; r < n; ++r) {
                if (r == rank)
                    continue;
                double factor = m[static_cast<std::size_t>(r)][static_cast<std::size_t>(col)];
                if (factor == 0.0)
                    continue;
                for (int j = 0; j <= n; ++j) {
                    m[static_cast<std::size_t>(r)][static_cast<std::size_t>(j)] -=
                        factor * m[static_cast<std::size_t>(rank)][static_cast<std::size_t>(j)];
                }
            }
            pivot_column.push_back(col);
            ++rank;
        }

        if (rank < n) {
            const double rhs_tol =
                tol * std::max(rhs_scale, std::numeric_limits<double>::min());
            for (int r = rank; r < n; ++r) {
                if (std::abs(m[static_cast<std::size_t>(r)][static_cast<std::size_t>(n)]) > rhs_tol) {
                    result.error = "Inconsistent system (no solution)";
                    return result;
                }
            }
            result.error = "Singular matrix (infinitely many solutions)";
            return result;
        }

        result.solution.assign(static_cast<std::size_t>(n), 0.0);
        for (int r = 0; r < n; ++r) {
            double value = m[static_cast<std::size_t>(r)][static_cast<std::size_t>(n)];
            if (!std::isfinite(value)) {
                result.solution.clear();
                result.error = "Solution overflow or non-finite";
                return result;
            }
            result.solution[static_cast<std::size_t>(pivot_column[static_cast<std::size_t>(r)])] = value;
        }
        result.ok = true;
        result.error.clear();
        return result;
#if defined(__cpp_exceptions)
    } catch (const std::bad_alloc &) {
        result.ok = false;
        result.solution.clear();
        result.error = "Out of memory";
        return result;
    } catch (...) {
        result.ok = false;
        result.solution.clear();
        result.error = "Linear solver failed";
        return result;
    }
#endif
}

// ---------------------------------------------------------------------------
// Polynomial roots
// ---------------------------------------------------------------------------

double quadratic_discriminant(double a, double b, double c) { return b * b - 4.0 * a * c; }

PolynomialResult solve_polynomial(const std::vector<double> &coefficients) {
    PolynomialResult result;
#if defined(__cpp_exceptions)
    try {
#endif
        if (coefficients.empty()) {
            result.error = "No coefficients";
            return result;
        }
        std::vector<double> c;
        bool all_zero = false;
        if (!prepare_coefficients(coefficients, c, all_zero)) {
            result.error = "Non-finite coefficient";
            return result;
        }
        if (all_zero) {
            result.error = "Zero polynomial";
            return result;
        }
        const int degree = static_cast<int>(c.size()) - 1;
        result.degree = degree;
        if (degree == 0) {
            result.error = "Degree 0 polynomial has no roots";
            return result;
        }
        if (degree > kMaxPolynomialDegree) {
            result.error = "Polynomial degree limit is 8";
            return result;
        }

        // Monic polynomial: coefficients[0] becomes 1. Since leading terms
        // were trimmed relative to max magnitude, ratios stay <= ~1e12.
        std::vector<double> monic(c.size());
        for (std::size_t i = 0; i < c.size(); ++i)
            monic[i] = c[i] / c[0];

        std::vector<Complex> roots;
        if (degree == 1) {
            double r = -monic[1];
            if (!std::isfinite(r)) {
                result.error = "Root is not finite";
                return result;
            }
            roots.push_back(Complex(r, 0.0));
        } else if (degree == 2) {
            const double b = monic[1];
            const double cc = monic[2];
            double disc = b * b - 4.0 * cc;
            const double disc_scale = b * b + std::abs(4.0 * cc);
            if (disc < 0.0 && disc >= -1e-14 * disc_scale)
                disc = 0.0;
            Complex s = std::sqrt(Complex(disc, 0.0));
            Complex q = b >= 0.0 ? -0.5 * (Complex(b, 0.0) + s)
                                 : -0.5 * (Complex(b, 0.0) - s);
            if (std::abs(q) == 0.0) {
                roots.push_back(Complex(0.0, 0.0));
                roots.push_back(Complex(0.0, 0.0));
            } else {
                roots.push_back(q);
                roots.push_back(Complex(cc, 0.0) / q);
            }
        } else {
            // Durand-Kerner on the monic polynomial.
            const int d = degree;
            const double pi = 3.14159265358979323846;
            double radius = 1.0;
            const double constant_mag = std::abs(monic[static_cast<std::size_t>(d)]);
            if (constant_mag > 1.0) {
                double r = pow_calc(constant_mag, 1.0 / static_cast<double>(d));
                if (std::isfinite(r) && r > 1.0)
                    radius = std::min(r, 1e12);
            }
            roots.resize(static_cast<std::size_t>(d));
            for (int k = 0; k < d; ++k) {
                double angle = 0.4 + 2.0 * pi * static_cast<double>(k) / static_cast<double>(d);
                roots[static_cast<std::size_t>(k)] =
                    Complex(radius * std::cos(angle), radius * std::sin(angle));
            }

            const int max_iterations = 1000;
            bool converged = false;
            for (int iteration = 0; iteration < max_iterations; ++iteration) {
                double max_delta = 0.0;
                bool numeric_failure = false;
                for (int k = 0; k < d; ++k) {
                    Complex z = roots[static_cast<std::size_t>(k)];
                    Complex p = Complex(monic[0], 0.0);
                    for (int i = 1; i <= d; ++i)
                        p = p * z + monic[static_cast<std::size_t>(i)];
                    Complex denominator(1.0, 0.0);
                    for (int j = 0; j < d; ++j) {
                        if (j == k)
                            continue;
                        denominator *= (z - roots[static_cast<std::size_t>(j)]);
                    }
                    if (std::abs(denominator) < 1e-300) {
                        roots[static_cast<std::size_t>(k)] +=
                            Complex(1e-12 * static_cast<double>(k + 1),
                                    1e-12 * static_cast<double>(k + 1));
                        continue;
                    }
                    Complex delta = p / denominator;
                    if (!finite_complex(delta)) {
                        numeric_failure = true;
                        break;
                    }
                    Complex updated = z - delta;
                    if (!finite_complex(updated)) {
                        numeric_failure = true;
                        break;
                    }
                    roots[static_cast<std::size_t>(k)] = updated;
                    double scaled = std::abs(delta) / (1.0 + std::abs(updated));
                    if (scaled > max_delta)
                        max_delta = scaled;
                }
                if (numeric_failure) {
                    result.error = "Root solver numeric overflow";
                    return result;
                }
                if (max_delta < 1e-13) {
                    converged = true;
                    break;
                }
            }

            if (!converged) {
                // Accept approximate clusters (e.g. multiple roots at the
                // floating-point accuracy floor) only if residuals are small.
                double max_residual = 0.0;
                for (const Complex &z : roots) {
                    Complex p = Complex(monic[0], 0.0);
                    double abs_sum = std::abs(monic[0]);
                    double az = std::abs(z);
                    for (std::size_t i = 1; i < monic.size(); ++i) {
                        p = p * z + monic[i];
                        abs_sum = abs_sum * az + std::abs(monic[i]);
                    }
                    double residual = std::abs(p) / std::max(1.0, abs_sum);
                    if (!std::isfinite(residual)) {
                        result.error = "Root solver numeric overflow";
                        return result;
                    }
                    if (residual > max_residual)
                        max_residual = residual;
                }
                if (max_residual > 1e-7) {
                    result.error = "Root solver did not converge";
                    return result;
                }
            }
        }

        // Snap tiny imaginary noise, normalize signed zero, and sort real
        // roots first (then by real part and imaginary part). The iterative
        // solver's repeated-root clusters have larger noise than the exact
        // linear/quadratic formulas, so they use a looser snapping threshold.
        const double imag_snap = degree >= 3 ? 1e-7 : 1e-9;
        for (Complex &z : roots) {
            if (!finite_complex(z)) {
                result.error = "Root is not finite";
                return result;
            }
            if (std::abs(z.imag()) <= imag_snap * std::max(1.0, std::abs(z.real())))
                z = Complex(z.real(), 0.0);
            if (z.real() == 0.0)
                z = Complex(0.0, z.imag());
            if (z.imag() == 0.0)
                z = Complex(z.real(), 0.0);
        }
        std::sort(roots.begin(), roots.end(), [](const Complex &a, const Complex &b) {
            bool ar = a.imag() == 0.0;
            bool br = b.imag() == 0.0;
            if (ar != br)
                return ar;
            if (a.real() != b.real())
                return a.real() < b.real();
            if (a.imag() != b.imag())
                return a.imag() < b.imag();
            return false;
        });

        result.ok = true;
        result.roots = std::move(roots);
        result.error.clear();
        return result;
#if defined(__cpp_exceptions)
    } catch (const std::bad_alloc &) {
        result.ok = false;
        result.roots.clear();
        result.error = "Out of memory";
        return result;
    } catch (...) {
        result.ok = false;
        result.roots.clear();
        result.error = "Polynomial solver failed";
        return result;
    }
#endif
}

// ---------------------------------------------------------------------------
// Polynomial inequalities
// ---------------------------------------------------------------------------

InequalityResult solve_polynomial_inequality(const std::vector<double> &coefficients,
                                             InequalityRelation relation, double eps) {
    InequalityResult result;
#if defined(__cpp_exceptions)
    try {
#endif
        if (relation != InequalityRelation::LT && relation != InequalityRelation::LE &&
            relation != InequalityRelation::GT && relation != InequalityRelation::GE) {
            result.error = "Invalid inequality relation";
            return result;
        }
        if (coefficients.empty()) {
            result.error = "No coefficients";
            return result;
        }
        for (double c : coefficients) {
            if (!std::isfinite(c)) {
                result.error = "Non-finite coefficient";
                return result;
            }
        }
        if (!std::isfinite(eps) || eps <= 0.0)
            eps = 1e-9;

        double scale = 0.0;
        for (double c : coefficients)
            scale = std::max(scale, std::abs(c));
        if (scale == 0.0) {
            result.ok = true;
            if (relation == InequalityRelation::LE || relation == InequalityRelation::GE)
                result.all_real = true;
            else
                result.no_solution = true;
            return result;
        }

        std::vector<double> c;
        bool all_zero = false;
        if (!prepare_coefficients(coefficients, c, all_zero)) {
            result.error = "Non-finite coefficient";
            return result;
        }
        if (all_zero) {
            result.ok = true;
            if (relation == InequalityRelation::LE || relation == InequalityRelation::GE)
                result.all_real = true;
            else
                result.no_solution = true;
            return result;
        }
        const int degree = static_cast<int>(c.size()) - 1;
        if (degree > kMaxPolynomialDegree) {
            result.error = "Polynomial degree limit is 8";
            return result;
        }
        if (degree == 0) {
            result.ok = true;
            if (relation_holds(c[0], relation))
                result.all_real = true;
            else
                result.no_solution = true;
            return result;
        }

        // Normalize coefficients for sign sampling (positive scale preserves sign).
        double c_scale = 0.0;
        for (double v : c)
            c_scale = std::max(c_scale, std::abs(v));
        for (double &v : c)
            v /= c_scale;

        std::vector<double> found;
        if (!real_roots_rec(c, found)) {
            result.error = "Real root isolation failed";
            return result;
        }
        std::sort(found.begin(), found.end());

        // Merge approximate duplicates (multiplicity does not affect signs
        // between distinct roots, and endpoints are handled by relation type).
        const double merge_tol = std::max(eps, 1e-11);
        std::vector<double> roots;
        for (double r : found) {
            if (!std::isfinite(r)) {
                result.error = "Non-finite root";
                return result;
            }
            if (roots.empty()) {
                roots.push_back(r);
                continue;
            }
            double prev = roots.back();
            double tolerance = merge_tol * std::max(1.0, std::max(std::abs(r), std::abs(prev)));
            if (r - prev > tolerance)
                roots.push_back(r);
            else
                roots.back() = 0.5 * (prev + r);
        }
        result.real_roots = roots;

        const int m = static_cast<int>(roots.size());
        const double infinity = std::numeric_limits<double>::infinity();

        // Sample each open interval between consecutive unique real roots
        // (and the two unbounded outer intervals).
        std::vector<char> region_ok(static_cast<std::size_t>(m + 1), 0);
        for (int region = 0; region <= m; ++region) {
            double sample = 0.0;
            if (m == 0) {
                sample = 0.0;
            } else if (region == 0) {
                sample = roots[0] - std::max(1.0, std::abs(roots[0]));
            } else if (region == m) {
                sample = roots[static_cast<std::size_t>(m - 1)] +
                         std::max(1.0, std::abs(roots[static_cast<std::size_t>(m - 1)]));
            } else {
                double a = roots[static_cast<std::size_t>(region - 1)];
                double b = roots[static_cast<std::size_t>(region)];
                sample = 0.5 * a + 0.5 * b;
                if (!(sample > a && sample < b))
                    sample = a + (b - a) * 0.5;
            }
            if (!std::isfinite(sample)) {
                result.error = "Interval sample overflow";
                return result;
            }
            double value = eval_poly(c, sample);
            if (!std::isfinite(value)) {
                result.error = "Polynomial evaluation overflow";
                return result;
            }
            region_ok[static_cast<std::size_t>(region)] = relation_holds(value, relation) ? 1 : 0;
        }

        if (m == 0) {
            result.ok = true;
            if (region_ok[0] != 0)
                result.all_real = true;
            else
                result.no_solution = true;
            return result;
        }

        const bool inclusive =
            (relation == InequalityRelation::LE || relation == InequalityRelation::GE);

        if (inclusive) {
            bool all_regions_ok = true;
            for (char ok : region_ok)
                all_regions_ok = all_regions_ok && ok != 0;
            if (all_regions_ok) {
                result.ok = true;
                result.all_real = true;
                return result;
            }

            // Runs of consecutive acceptable open regions merge across their
            // shared root because equality is included.
            int region = 0;
            while (region <= m) {
                if (region_ok[static_cast<std::size_t>(region)] == 0) {
                    ++region;
                    continue;
                }
                int first = region;
                while (region + 1 <= m && region_ok[static_cast<std::size_t>(region + 1)] != 0)
                    ++region;
                int last = region;
                double lo = (first == 0) ? -infinity : roots[static_cast<std::size_t>(first - 1)];
                double hi = (last == m) ? infinity : roots[static_cast<std::size_t>(last)];
                bool lo_closed = first != 0;
                bool hi_closed = last != m;
                result.intervals.push_back(make_interval(lo, hi, lo_closed, hi_closed));
                ++region;
            }
            // Roots with unacceptable regions on both sides are isolated
            // solution points (e.g. (x-1)^2 <= 0).
            for (int i = 0; i < m; ++i) {
                if (region_ok[static_cast<std::size_t>(i)] == 0 &&
                    region_ok[static_cast<std::size_t>(i + 1)] == 0) {
                    double r = roots[static_cast<std::size_t>(i)];
                    result.intervals.push_back(make_interval(r, r, true, true));
                }
            }
            std::sort(result.intervals.begin(), result.intervals.end(),
                      [](const InequalityInterval &a, const InequalityInterval &b) {
                          if (a.lo != b.lo)
                              return a.lo < b.lo;
                          return a.hi < b.hi;
                      });
        } else {
            // Strict inequalities exclude every root, so each acceptable open
            // region is its own interval with open endpoints (even when two
            // adjacent regions share the same sign around an even root).
            for (int region = 0; region <= m; ++region) {
                if (region_ok[static_cast<std::size_t>(region)] == 0)
                    continue;
                double lo = (region == 0) ? -infinity : roots[static_cast<std::size_t>(region - 1)];
                double hi = (region == m) ? infinity : roots[static_cast<std::size_t>(region)];
                result.intervals.push_back(make_interval(lo, hi, false, false));
            }
        }

        result.ok = true;
        if (result.intervals.empty()) {
            result.no_solution = true;
        }
        return result;
#if defined(__cpp_exceptions)
    } catch (const std::bad_alloc &) {
        result.ok = false;
        result.intervals.clear();
        result.error = "Out of memory";
        return result;
    } catch (...) {
        result.ok = false;
        result.intervals.clear();
        result.error = "Inequality solver failed";
        return result;
    }
#endif
}

std::string format_inequality_intervals(const InequalityResult &result, int digits) {
#if defined(__cpp_exceptions)
    try {
#endif
        if (!result.ok)
            return result.error.empty() ? "Invalid inequality" : result.error;
        if (result.all_real)
            return "All real values";
        if (result.no_solution)
            return "No solution";
        if (result.intervals.empty())
            return "No solution";
        std::string out;
        for (std::size_t i = 0; i < result.intervals.size(); ++i) {
            if (i != 0)
                out += " or ";
            const InequalityInterval &iv = result.intervals[i];
            bool lo_inf = std::isinf(iv.lo) && iv.lo < 0.0;
            bool hi_inf = std::isinf(iv.hi) && iv.hi > 0.0;
            if (lo_inf && hi_inf) {
                out += "All real values";
            } else if (lo_inf) {
                out += "x ";
                out += iv.hi_closed ? "<=" : "<";
                out += " ";
                out += format_value(iv.hi, digits);
            } else if (hi_inf) {
                out += "x ";
                out += iv.lo_closed ? ">=" : ">";
                out += " ";
                out += format_value(iv.lo, digits);
            } else if (iv.lo_closed && iv.hi_closed && iv.lo == iv.hi) {
                out += "x = ";
                out += format_value(iv.lo, digits);
            } else {
                out += format_value(iv.lo, digits);
                out += " ";
                out += iv.lo_closed ? "<=" : "<";
                out += " x ";
                out += iv.hi_closed ? "<=" : "<";
                out += " ";
                out += format_value(iv.hi, digits);
            }
        }
        return out;
#if defined(__cpp_exceptions)
    } catch (...) {
        return "";
    }
#endif
}

} // namespace pc
