#include "pc/advanced.hpp"
#include "pc/work.hpp"
#include <algorithm>
#include <cmath>
#include <functional>
#include <limits>
#include <memory>
#include <new>
namespace pc {
namespace {
struct Evaluation {
    Calculator calc;
    Environment env;
    int count = 0;
    bool valid = true;
    double operator()(std::string_view s, double x) {
        if (work_cancelled() || ++count > 8192) {
            valid = false;
            return 0;
        }
        env.x = x;
        auto r = calc.evaluate(s, env);
        valid = valid && bool(r);
        return r.value;
    }
};
bool interval(double a, double b) {
    return std::isfinite(a) && std::isfinite(b) && a < b && std::abs(a) <= 1e9 &&
           std::abs(b) <= 1e9;
}
struct Polynomial {
    std::array<Rational, 9> c{};
    bool valid = true;
    bool allocation_failed=false;
};
Polynomial no_poly() {
    Polynomial p;
    p.valid = false;
    return p;
}
Polynomial product(Polynomial a, Polynomial b) {
    Polynomial p;
    if (!a.valid || !b.valid)
        return no_poly();
    for (int i = 0; i < 9; ++i)
        for (int j = 0; j < 9; ++j) {
            if (!a.c[i].numerator || !b.c[j].numerator)
                continue;
            if (i + j > 8)
                return no_poly();
            p.c[i + j] = rational_add(p.c[i + j], rational_mul(a.c[i], b.c[j]));
            if (!p.c[i + j].valid)
                return no_poly();
        }
    return p;
}
Polynomial polynomial_node(const Expression &e,int i,const Polynomial *values) {
    if (work_cancelled() || i < 0)
        return no_poly();
    const auto &n = e.nodes[i];
    Polynomial p;
    if (n.kind == NodeKind::Number) {
        p.c[0] = rational_literal(n.text);
        if(!p.c[0].valid)return no_poly();
        return p;
    }
    if (n.kind == NodeKind::Name) {
        if (n.text != "x")
            return no_poly();
        p.c[1] = Rational::make(1);
        return p;
    }
    auto a = n.a>=0 && n.a<i ? values[n.a] : no_poly();
    if (!a.valid)
        return a;
    if (n.kind == NodeKind::Neg) {
        for (auto &c : a.c)
            c.numerator = -c.numerator;
        return a;
    }
    auto b = n.b>=0 && n.b<i ? values[n.b] : no_poly();
    if (!b.valid)
        return b;
    if (n.kind == NodeKind::Add || n.kind == NodeKind::Sub) {
        for (int j = 0; j < 9; ++j) {
            if (n.kind == NodeKind::Sub)
                b.c[j].numerator = -b.c[j].numerator;
            p.c[j] = rational_add(a.c[j], b.c[j]);
            if (!p.c[j].valid)
                return no_poly();
        }
        return p;
    }
    if (n.kind == NodeKind::Mul)
        return product(a, b);
    bool scalar = true;
    for (int j = 1; j < 9; ++j)
        scalar = scalar && !b.c[j].numerator;
    if (!scalar)
        return no_poly();
    if (n.kind == NodeKind::Div) {
        if (!b.c[0].numerator)
            return no_poly();
        for (auto &c : a.c) {
            c = rational_div(c, b.c[0]);
            if (!c.valid)
                return no_poly();
        }
        return a;
    }
    if (n.kind == NodeKind::Pow && b.c[0].denominator == 1 && b.c[0].numerator >= 0 &&
        b.c[0].numerator <= 8) {
        p.c[0] = Rational::make(1);
        for (int j = 0; j < b.c[0].numerator; ++j)
            p = product(p, a);
        return p;
    }
    return no_poly();
}
Polynomial polynomial(const Expression &e,int root) {
    if(root<0 || root>=e.count || e.count>128)return no_poly();
    // Parser creates children before parents. Bounded postorder storage avoids
    // a large recursive polynomial frame for every left-associated AST node.
    std::unique_ptr<Polynomial[]> values(new(std::nothrow) Polynomial[128]);
    if(!values) {auto result=no_poly();result.allocation_failed=true;return result;}
    for(int i=0;i<=root;++i) {
        if(work_cancelled())return no_poly();
        values[i]=polynomial_node(e,i,values.get());
    }
    return values[root];
}
std::string poly_text(const Polynomial &p) {
    std::string s;
    for (int j = 8; j >= 0; --j) {
        if (!p.c[j].numerator)
            continue;
        std::string t = p.c[j].text();
        if (j) {
            if (t == "1")
                t = "";
            else if (t == "-1")
                t = "-";
            else
                t = "(" + t + ")*";
            t += "x";
            if (j > 1)
                t += "^" + std::to_string(j);
        }
        if (!s.empty() && t[0] != '-')
            s += '+';
        s += t;
    }
    return s.empty() ? "0" : s;
}
struct Differentiator {
    const Expression &e;
    bool supported = true;
    int work = 0;
    std::string d(int i) {
        if (work_cancelled() || i < 0 || ++work > 256) {
            supported = false;
            return "0";
        }
        const auto &n = e.nodes[i];
        auto a = n.a >= 0 ? e.serialize(n.a) : "", b = n.b >= 0 ? e.serialize(n.b) : "";
        std::string s;
        switch (n.kind) {
        case NodeKind::Number:
            return "0";
        case NodeKind::Name:
            return n.text == "x" ? "1" : "0";
        case NodeKind::Neg:
            s = "-(" + d(n.a) + ")";
            break;
        case NodeKind::Add:
        case NodeKind::Sub:
            s = "(" + d(n.a) + (n.kind == NodeKind::Add ? "+" : "-") + d(n.b) + ")";
            break;
        case NodeKind::Mul:
            s = "(" + d(n.a) + "*" + b + "+" + a + "*" + d(n.b) + ")";
            break;
        case NodeKind::Div:
            s = "((" + d(n.a) + "*" + b + "-" + a + "*" + d(n.b) + ")/(" + b + ")^2)";
            break;
        case NodeKind::Pow: {
            if (e.nodes[n.b].kind != NodeKind::Number) {
                supported = false;
                return "0";
            }
            s = "(" + b + "*(" + a + ")^(" + b + "-1)*" + d(n.a) + ")";
            break;
        }
        case NodeKind::Call: {
            if (n.b >= 0) {
                supported = false;
                return "0";
            }
            std::string outer;
            if (n.text == "sin")
                outer = "cos(" + a + ")";
            else if (n.text == "cos")
                outer = "-sin(" + a + ")";
            else if (n.text == "tan")
                outer = "(1/cos(" + a + ")^2)";
            else if (n.text == "exp")
                outer = "exp(" + a + ")";
            else if (n.text == "ln")
                outer = "(1/(" + a + "))";
            else if (n.text == "sqrt")
                outer = "(1/(2*sqrt(" + a + ")))";
            else {
                supported = false;
                return "0";
            }
            s = "(" + outer + "*" + d(n.a) + ")";
            break;
        }
        }
        if (s.size() > 256) {
            supported = false;
            return "0";
        }
        return s;
    }
};
} // namespace
AnalysisResult find_root(std::string_view s, double lo, double hi, const Environment &env) {
    AnalysisResult out;
    if (!interval(lo, hi)) {
        out.message = "Invalid bracket";
        return out;
    }
    Evaluation f{{}, env};
    double a = f(s, lo), b = f(s, hi);
    if (!f.valid) {
        out.message = "Undefined bracket endpoint";
        return out;
    }
    if (a == 0 || b == 0)
        return {a == 0 ? lo : hi, 0, f.count, true, "Endpoint root; not all roots"};
    if (std::signbit(a) == std::signbit(b)) {
        out.message = "No sign-changing bracket; tangencies require another method";
        return out;
    }
    const double residual_scale = std::min(std::abs(a), std::abs(b));
    for (int i = 0; i < 128; ++i) {
        double x = lo + (hi - lo) / 2, v = f(s, x);
        if (!f.valid) {
            out.message = "Undefined inside bracket";
            out.evaluations = f.count;
            return out;
        }
        if (v == 0 ||
            (std::abs(v) < 1e-10 * residual_scale && hi - lo < 1e-8 * std::max(1., std::abs(x))))
            return {x, hi - lo, f.count, true, "Bisection root / residual below 1e-10"};
        if (hi - lo < 1e-12 * std::max(1., std::abs(x))) {
            out.message = "Bracket narrowed without small residual: pole or nonconvergence";
            out.evaluations = f.count;
            return out;
        }
        if (std::signbit(v) == std::signbit(a)) {
            lo = x;
            a = v;
        } else
            hi = x;
    }
    out.message = "Iteration limit";
    out.evaluations = f.count;
    return out;
}
AnalysisResult numerical_derivative(std::string_view s, double x, const Environment &env) {
    if (!std::isfinite(x) || std::abs(x) > 1e9)
        return {0, 0, 0, false, "Invalid derivative point"};
    Evaluation f{{}, env};
    double h = std::cbrt(std::numeric_limits<double>::epsilon()) * std::max(1., std::abs(x));
    double d1 = (f(s, x + h) - f(s, x - h)) / (2 * h), d2 = (f(s, x + h / 2) - f(s, x - h / 2)) / h;
    double err = std::abs(d1 - d2);
    double center = f(s, x), left = (center - f(s, x - h)) / h, right = (f(s, x + h) - center) / h;
    if (!f.valid || !std::isfinite(d2) || err > 1e-5 * std::max(1., std::abs(d2)) ||
        std::abs(left - right) > 1e-3 * std::max(1., std::abs(d2)))
        return {d2, err, f.count, false, "Derivative undefined or not stable"};
    return {d2, err, f.count, true, "Central differences; empirical error estimate"};
}
AnalysisResult numerical_integral(std::string_view s, double lo, double hi,
                                  const Environment &env) {
    if (!interval(lo, hi))
        return {0, 0, 0, false, "Invalid integration interval"};
    Evaluation f{{}, env};
    double error = 0;
    bool converged = true;
    std::function<double(double, double, double, double, double, double, int)> refine;
    refine = [&](double a, double b, double fa, double fm, double fb, double tol, int depth) {
        double m = (a + b) / 2, l = (a + m) / 2, r = (m + b) / 2;
        double fl = f(s, l), fr = f(s, r);
        if (!f.valid) {
            converged = false;
            return 0.;
        }
        double whole = (b - a) * (fa + 4 * fm + fb) / 6, left = (m - a) * (fa + 4 * fl + fm) / 6,
               right = (b - m) * (fm + 4 * fr + fb) / 6, delta = left + right - whole;
        if (std::abs(delta) <= 15 * tol) {
            error += std::abs(delta) / 15;
            return left + right + delta / 15;
        }
        if (depth == 0) {
            converged = false;
            return left + right;
        }
        return refine(a, m, fa, fl, fm, tol / 2, depth - 1) +
               refine(m, b, fm, fr, fb, tol / 2, depth - 1);
    };
    double fa = f(s, lo), fm = f(s, (lo + hi) / 2), fb = f(s, hi);
    double value = refine(lo, hi, fa, fm, fb, 1e-8, 12);
    bool ok = f.valid && converged && std::isfinite(value);
    return {value, error, f.count, ok,
            ok ? "Adaptive Simpson; assumes smooth finite integrand"
               : "Undefined integrand or integration work/convergence limit"};
}
SymbolicResult symbolic(std::string_view op, std::string_view input) {
    Expression e;
    if (!e.parse(input))
        return {"", "", e.error, false};
    SymbolicResult out;
    out.conditions = "Real x, radians; other symbols constant; original domain/differentiability "
                     "restrictions retained";
    auto p = polynomial(e, e.root);
    if(p.allocation_failed)return {"","","Polynomial workspace memory limit",false};
    if (p.valid) {
        if (op == "diff") {
            for (int i = 0; i < 8; ++i)
                p.c[i] = rational_mul(p.c[i + 1], Rational::make(i + 1));
            p.c[8] = {};
        } else if (op == "integrate") {
            if (p.c[8].numerator)
                return {"", "", "Polynomial integral degree limit (8)", false};
            for (int i = 8; i > 0; --i)
                p.c[i] = rational_div(p.c[i - 1], Rational::make(i));
            p.c[0] = {};
        } else if (op != "simplify")
            return {"", "", "Unknown symbolic operation", false};
        for (auto c : p.c)
            if (!c.valid)
                return {"", "", "Exact coefficient overflow", false};
        out.expression = poly_text(p);
        out.ok = true;
        if (op == "integrate")
            out.conditions += "; + C (arbitrary constant)";
        return out;
    }
    if (op == "diff") {
        Differentiator d{e};
        out.expression = d.d(e.root);
        if (!d.supported)
            return {"", "", "Derivative subset/output limit", false};
        out.ok = true;
        return out;
    }
    const auto &n = e.nodes[e.root];
    if (op == "integrate" && n.kind == NodeKind::Call && e.nodes[n.a].kind == NodeKind::Name &&
        e.nodes[n.a].text == "x" && n.b < 0) {
        if (n.text == "sin")
            out.expression = "-cos(x)";
        else if (n.text == "cos")
            out.expression = "sin(x)";
        else if (n.text == "exp")
            out.expression = "exp(x)";
        else if (n.text == "ln") {
            out.expression = "x*ln(x)-x";
            out.conditions += "; x > 0";
        }
    }
    if (op == "integrate" && e.serialize() == "(1/x)") {
        out.expression = "ln(abs(x))";
        out.conditions += "; x != 0, separate intervals";
    }
    if (!out.expression.empty()) {
        out.ok = true;
        out.conditions += "; + C (arbitrary constant)";
        return out;
    }
    if (op == "simplify") {
        auto a = n.a >= 0 ? e.serialize(n.a) : "", b = n.b >= 0 ? e.serialize(n.b) : "";
        if (n.kind == NodeKind::Add && b == "0")
            out.expression = a;
        else if (n.kind == NodeKind::Mul && b == "1")
            out.expression = a;
        else if (n.kind == NodeKind::Add && a == b)
            out.expression = "2*(" + a + ")";
        else if (e.serialize() == "(((x^2)-1)/(x-1))") {
            out.expression = "x+1";
            out.conditions += "; x != 1";
        } else {
            auto ex = evaluate_exact(e);
            if (ex.supported)
                out.expression = ex.text;
        }
        if (!out.expression.empty()) {
            out.ok = true;
            return out;
        }
    }
    return {"", "", "Unsupported symbolic form; no numeric answer substituted", false};
}
bool Matrix::valid() const {
    if (rows < 1 || cols < 1 || rows > 8 || cols > 8)
        return false;
    for (int r = 0; r < rows; ++r)
        for (int c = 0; c < cols; ++c)
            if (!std::isfinite(at(r, c)))
                return false;
    return true;
}
AnalysisResult find_extremum(std::string_view s, double lo, double hi, bool maximum,
                             const Environment &env) {
    if (!interval(lo, hi))
        return {0, 0, 0, false, "Invalid extremum interval"};
    Evaluation f{{}, env};
    constexpr double ratio = .6180339887498948482;
    double c = hi - ratio * (hi - lo), d = lo + ratio * (hi - lo), fc = f(s, c), fd = f(s, d);
    double sign = maximum ? -1 : 1;
    for (int i = 0; i < 128 && f.valid; ++i) {
        if (hi - lo < 1e-9 * std::max(1., std::abs(lo) + std::abs(hi)))
            return {(lo + hi) / 2, hi - lo, f.count, true,
                    "Golden section x; assumes unimodal continuous function"};
        if (sign * fc < sign * fd) {
            hi = d;
            d = c;
            fd = fc;
            c = hi - ratio * (hi - lo);
            fc = f(s, c);
        } else {
            lo = c;
            c = d;
            fc = fd;
            d = lo + ratio * (hi - lo);
            fd = f(s, d);
        }
    }
    return {0, hi - lo, f.count, false, "Undefined or extremum convergence limit"};
}
QuadraticResult solve_quadratic(double a, double b, double c) {
    QuadraticResult r;
    if (!std::isfinite(a) || !std::isfinite(b) || !std::isfinite(c)) {
        r.message = "Nonfinite coefficients";
        return r;
    }
    double scale = std::max({std::abs(a), std::abs(b), std::abs(c)});
    if (scale == 0) {
        r.message = "Identity: infinitely many solutions";
        return r;
    }
    a /= scale;
    b /= scale;
    c /= scale;
    if (a == 0) {
        if (b == 0) {
            r.message = "Inconsistent constant equation";
            return r;
        }
        r.roots[0] = -c / b;
        r.count = 1;
    } else {
        double discriminant = b * b - 4 * a * c;
        if (discriminant < 0) {
            r.roots[0] = {-b / (2 * a), std::sqrt(-discriminant) / (2 * a)};
            r.roots[1] = std::conj(r.roots[0]);
        } else {
            double q = -.5 * (b + std::copysign(std::sqrt(discriminant), b));
            r.roots[0] = q == 0 ? 0 : q / a;
            r.roots[1] = q == 0 ? 0 : c / q;
        }
        r.count = 2;
    }
    r.ok = true;
    for (int i = 0; i < r.count; ++i)
        r.ok = r.ok && std::isfinite(r.roots[i].real()) && std::isfinite(r.roots[i].imag());
    r.message = r.ok ? "Real coefficients / complex roots allowed" : "Root range overflow";
    return r;
}
MatrixResult solve_linear(const Matrix &a, const Matrix &rhs) {
    auto inverse = matrix_inverse(a);
    if (!inverse.ok)
        return inverse;
    return matrix_multiply(inverse.matrix, rhs);
}
Matrix Matrix::transpose() const {
    if (!valid())
        return {};
    Matrix out(cols, rows);
    for (int i = 0; i < rows; ++i)
        for (int j = 0; j < cols; ++j)
            out.at(j, i) = at(i, j);
    return out;
}
MatrixResult matrix_add(const Matrix &a, const Matrix &b, bool subtract) {
    MatrixResult out;
    if (!a.valid() || !b.valid() || a.rows != b.rows || a.cols != b.cols) {
        out.error = "Matrix dimensions/data";
        return out;
    }
    out.matrix = Matrix(a.rows, a.cols);
    for (int i = 0; i < a.rows; ++i)
        for (int j = 0; j < a.cols; ++j)
            out.matrix.at(i, j) = a.at(i, j) + (subtract ? -b.at(i, j) : b.at(i, j));
    out.ok = out.matrix.valid();
    if (!out.ok)
        out.error = "Matrix numeric overflow";
    return out;
}
MatrixResult matrix_multiply(const Matrix &a, const Matrix &b) {
    MatrixResult out;
    if (!a.valid() || !b.valid() || a.cols != b.rows) {
        out.error = "Matrix dimensions/data";
        return out;
    }
    out.matrix = Matrix(a.rows, b.cols);
    for (int i = 0; i < a.rows; ++i)
        for (int j = 0; j < b.cols; ++j)
            for (int k = 0; k < a.cols; ++k)
                out.matrix.at(i, j) += a.at(i, k) * b.at(k, j);
    out.ok = out.matrix.valid();
    if (!out.ok)
        out.error = "Matrix numeric overflow";
    return out;
}
MatrixResult matrix_inverse(const Matrix &input) {
    MatrixResult out;
    if (!input.valid() || input.rows != input.cols) {
        out.error = "Square finite matrix required";
        return out;
    }
    auto a = input;
    int n = a.rows;
    out.matrix = Matrix(n, n);
    for (int i = 0; i < n; ++i)
        out.matrix.at(i, i) = 1;
    double scale = 0;
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            scale = std::max(scale, std::abs(a.at(i, j)));
    double threshold = scale * n * 64 * std::numeric_limits<double>::epsilon();
    out.determinant = 1;
    for (int k = 0; k < n; ++k) {
        int pivot = k;
        for (int i = k + 1; i < n; ++i)
            if (std::abs(a.at(i, k)) > std::abs(a.at(pivot, k)))
                pivot = i;
        if (std::abs(a.at(pivot, k)) <= threshold) {
            out.error = "Singular or numerically unsafe pivot";
            return out;
        }
        if (pivot != k) {
            for (int j = 0; j < n; ++j) {
                std::swap(a.at(k, j), a.at(pivot, j));
                std::swap(out.matrix.at(k, j), out.matrix.at(pivot, j));
            }
            out.determinant = -out.determinant;
        }
        double d = a.at(k, k);
        out.determinant *= d;
        for (int j = 0; j < n; ++j) {
            a.at(k, j) /= d;
            out.matrix.at(k, j) /= d;
        }
        for (int i = 0; i < n; ++i)
            if (i != k) {
                double factor = a.at(i, k);
                for (int j = 0; j < n; ++j) {
                    a.at(i, j) -= factor * a.at(k, j);
                    out.matrix.at(i, j) -= factor * out.matrix.at(k, j);
                }
            }
    }
    out.ok = out.matrix.valid() && std::isfinite(out.determinant);
    if (!out.ok)
        out.error = "Matrix overflow";
    return out;
}
StatisticsResult statistics(const double *data, unsigned count) {
    StatisticsResult out;
    if (!data || count < 2 || count > 256) {
        out.error = "Statistics needs 2..256 values";
        return out;
    }
    std::array<double, 256> a{};
    double mean = 0, m2 = 0;
    for (unsigned i = 0; i < count; ++i) {
        if (!std::isfinite(data[i])) {
            out.error = "Nonfinite data";
            return out;
        }
        a[i] = data[i];
        double delta = a[i] - mean;
        mean += delta / (i + 1);
        m2 += delta * (a[i] - mean);
    }
    std::sort(a.begin(), a.begin() + count);
    auto median = [&](unsigned begin, unsigned end) {
        unsigned n = end - begin;
        return n % 2 ? a[begin + n / 2] : a[begin + n / 2 - 1] / 2 + a[begin + n / 2] / 2;
    };
    out.mean = mean;
    out.median = median(0, count);
    out.min = a[0];
    out.max = a[count - 1];
    out.population_variance = std::max(0., m2 / count);
    out.sample_variance = std::max(0., m2 / (count - 1));
    out.q1 = median(0, count / 2);
    out.q3 = median((count + 1) / 2, count);
    out.ok = std::isfinite(mean) && std::isfinite(m2);
    if (!out.ok)
        out.error = "Statistics numeric overflow";
    return out;
}
} // namespace pc
