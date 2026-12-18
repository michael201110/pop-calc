#pragma once
#include "pc/calculator.hpp"
#include <complex>
#include <string>
#include <vector>

namespace pc {

// ---------------------------------------------------------------------------
// Linear systems
// ---------------------------------------------------------------------------
struct LinearSystemResult {
    bool ok = false;
    int n = 0;
    std::vector<double> solution;
    std::string error;
};

// Solve an n x n real linear system (1 <= n <= 8) using Gauss-Jordan
// elimination with scaled partial pivoting.
//   Standard form: pass square A (n rows, n columns) and b (size n).
//   Augmented form: pass n rows of n+1 columns (A|b) and an empty b.
// On success returns ok=true, solution of size n, and empty error.
// Singular systems return ok=false with "Singular matrix (infinitely many
// solutions)" or "Inconsistent system (no solution)"; non-finite inputs and
// bad dimensions are errors. Near-singular pivots relative to their row scale
// (tolerance ~ 64*n*DBL_EPSILON) are treated as zero.
LinearSystemResult solve_linear_system(const std::vector<std::vector<double>> &augmentedOrA,
                                       const std::vector<double> &b = {});

// ---------------------------------------------------------------------------
// Polynomial roots
// ---------------------------------------------------------------------------
struct PolynomialResult {
    bool ok = false;
    int degree = 0;
    std::vector<std::complex<double>> roots;
    std::string error;
};

// Solve p(x) = 0 for real coefficients ordered highest degree first, e.g.
// {1, 0, -4} represents x^2 - 4. Leading coefficients whose magnitude is
// <= 1e-12 * |next coefficient| are trimmed as numerical zeros (exact zeros
// are always trimmed). Supports degree
// 1..8 (linear direct, quadratic analytic with stable formula, cubic..octic
// via bounded Durand-Kerner iteration, max 1000 sweeps). All roots counted
// with multiplicity are returned; roots are sorted real-first (ascending real
// part, then imaginary part). Imaginary parts <= 1e-9 * max(1, |Re|) for
// degrees 1-2 (<= 1e-7 * max(1, |Re|) for degrees 3-8 to absorb iterative
// repeated-root noise) are snapped to 0. Errors: empty/non-finite input, zero
// polynomial, constant
// nonzero polynomial (degree 0), degree > 8, or non-convergence/overflow.
// Roots are double-precision approximations; multiple roots are inherently
// less accurate (roughly sqrt(eps) for double roots).
PolynomialResult solve_polynomial(const std::vector<double> &coefficients);

// Discriminant b^2 - 4ac (no validation; returns the direct double result).
double quadratic_discriminant(double a, double b, double c);

// ---------------------------------------------------------------------------
// Polynomial inequalities
// ---------------------------------------------------------------------------
enum class InequalityRelation { LT, LE, GT, GE };

// Interval of real x satisfying an inequality. Infinite endpoints are
// represented with +/-infinity and open closure. A single point [r, r] uses
// lo == hi with lo_closed == hi_closed == true.
struct InequalityInterval {
    double lo = 0.0;
    double hi = 0.0;
    bool lo_closed = false;
    bool hi_closed = false;
};

struct InequalityResult {
    bool ok = false;
    std::vector<InequalityInterval> intervals;
    bool all_real = false;
    bool no_solution = false;
    std::vector<double> real_roots;
    std::string error;
};

// Solve p(x) REL 0 for real coefficients (highest degree first), degree up to
// 8. Handles strict (<, >) and non-strict (<=, >=) relations, including
// constant and zero polynomials. Distinct real roots are isolated robustly
// from p and its derivatives (so even-multiplicity roots do not rely on
// clustered complex approximations) and the sign of p is sampled in every
// open interval between unique real roots. For <= / >=, roots themselves are
// included (closed endpoints, or isolated closed point intervals such as
// x^2 <= 0 -> [0, 0]). `eps` (default 1e-9) is used as the minimum relative
// root-merging tolerance (floored at 1e-11) and is sanitized to 1e-9 if it is
// not finite and positive.
//
// Result conventions: ok=true on success. For the all-real solution,
// all_real=true, no_solution=false and intervals is empty. For the empty
// solution, no_solution=true, all_real=false and intervals is empty.
// Otherwise intervals holds disjoint, ordered intervals and real_roots holds
// the unique real roots found. Numeric root approximations are double
// precision; roots closer than the merge tolerance are merged.
InequalityResult solve_polynomial_inequality(const std::vector<double> &coefficients,
                                             InequalityRelation relation, double eps = 1e-9);

// ASCII formatting of an inequality solution, e.g.:
//   "x <= -2 or x >= 2", "-2 < x < 2", "-2 <= x <= 2", "x = 0",
//   "All real values", "No solution".
// Uses up to `digits` significant digits (clamped to 1..17). If !result.ok,
// returns result.error (or "Invalid inequality" when error is empty).
std::string format_inequality_intervals(const InequalityResult &result, int digits = 6);

} // namespace pc
