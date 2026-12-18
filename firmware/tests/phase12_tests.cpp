#include "pc/advanced.hpp"
#include "pc/ui.hpp"
#include <cmath>
extern void check(bool, const char *);
void run_phase12_tests() {
    auto q = pc::solve_quadratic(1, -3, 2);
    check(q.ok && std::abs(q.roots[0].real() * q.roots[1].real() - 2) < 1e-12,
          "quadratic Vieta reference");
    q = pc::solve_quadratic(1, 0, 1);
    check(q.ok && std::abs(q.roots[0].imag()) == 1, "complex conjugate roots");
    q = pc::solve_quadratic(0, 2, -4);
    check(q.ok && q.count == 1 && q.roots[0].real() == 2, "degenerate linear equation");
    check(!pc::solve_quadratic(0, 0, 0).ok, "identity not finite root list");
    auto minimum = pc::find_extremum("(x-2)^2", -1, 5);
    check(minimum.ok && std::abs(minimum.value - 2) < 1e-6, "unimodal numerical minimum");
    auto root = pc::find_root("x^2-2", 0, 2);
    check(root.ok && std::abs(root.value - std::sqrt(2.)) < 1e-9, "bisection reference sqrt2");
    check(!pc::find_root("x^2", -1, 1).ok, "no tangency promise");
    check(!pc::find_root("1/x", -1, 1).ok, "singular bracket rejected");
    check(!pc::find_root("1/(x-0.1)", -1, 1).ok, "pole not a root");
    check(!pc::find_root("sqrt(x)", -1, 1).ok, "undefined endpoint");
    auto d = pc::numerical_derivative("sin(x)", .4);
    check(d.ok && std::abs(d.value - std::cos(.4)) < 1e-9, "derivative analytic reference");
    check(!pc::numerical_derivative("abs(x)", 0).ok, "cusp derivative rejected");
    check(!pc::find_root("1e-100/(x-0.1)", -1, 1).ok, "small-scaled pole not root");
    auto integral = pc::numerical_integral("x^2", 0, 1);
    check(integral.ok && std::abs(integral.value - 1. / 3) < 1e-10,
          "integral polynomial reference");
    integral = pc::numerical_integral("sin(x)", 0, 3.14159265358979323846);
    check(integral.ok && std::abs(integral.value - 2) < 1e-8, "integral trig reference");
    check(!pc::numerical_integral("1/x", -1, 1).ok, "integral singularity");
    auto s = pc::symbolic("simplify", "x+x");
    check(s.ok && s.expression == "(2)*x", "collect like terms");
    s = pc::symbolic("simplify", "x^2*x^3");
    check(s.ok && s.expression == "x^5", "polynomial multiplication");
    s = pc::symbolic("simplify", "(x^2-1)/(x-1)");
    check(s.ok && s.expression == "x+1" && s.conditions.find("x != 1") != std::string::npos,
          "cancel retains excluded point");
    pc::Calculator c;
    pc::Environment e;
    for (auto expr : {"x^2", "x^3+2*x", "sin(x)", "cos(x)", "exp(x)", "ln(x)", "sin(x^2)",
                      "x*sin(x)", "sin(x)/x"}) {
        auto derivative = pc::symbolic("diff", expr);
        check(derivative.ok, expr);
        for (double x : {.3, .7, 1.2}) {
            e.x = x;
            auto exact = c.evaluate(derivative.expression, e);
            auto reference = pc::numerical_derivative(expr, x);
            check(exact && reference.ok && std::abs(exact.value - reference.value) < 1e-6,
                  "symbolic derivative vs independent finite difference");
        }
    }
    for (auto expr : {"2*x", "x^3", "cos(x)", "sin(x)", "exp(x)", "ln(x)", "1/x"}) {
        auto antiderivative = pc::symbolic("integrate", expr);
        check(antiderivative.ok, expr);
        auto derivative = pc::numerical_derivative(antiderivative.expression, .7);
        e.x = .7;
        auto reference = c.evaluate(expr, e);
        check(derivative.ok && reference && std::abs(derivative.value - reference.value) < 1e-6,
              "differentiate antiderivative numerically");
    }
    check(!pc::symbolic("integrate", "sin(x^2)").ok, "unsupported integral explicit");
    check(!pc::symbolic("diff", "abs(x)").ok, "unsupported derivative explicit");
    pc::Matrix a(2, 2);
    a.at(0, 0) = 4;
    a.at(0, 1) = 7;
    a.at(1, 0) = 2;
    a.at(1, 1) = 6;
    auto inverse = pc::matrix_inverse(a);
    check(inverse.ok && std::abs(inverse.determinant - 10) < 1e-12, "pivot inverse determinant");
    auto identity = pc::matrix_multiply(a, inverse.matrix);
    for (int i = 0; i < 2; ++i)
        for (int j = 0; j < 2; ++j)
            check(identity.ok && std::abs(identity.matrix.at(i, j) - (i == j ? 1 : 0)) < 1e-12,
                  "inverse residual");
    a.at(1, 0) = 8;
    a.at(1, 1) = 14;
    check(!pc::matrix_inverse(a).ok, "singular matrix");
    check(!pc::Matrix(9, 1).valid(), "matrix memory bound");
    check(!pc::matrix_multiply(a, pc::Matrix(3, 2)).ok, "matrix dimensions");
    double values[] = {1, 2, 3, 4, 5};
    auto stats = pc::statistics(values, 5);
    check(stats.ok && stats.mean == 3 && stats.median == 3 && stats.sample_variance == 2.5 &&
              stats.population_variance == 2,
          "statistics reference");
    check(stats.q1 == 1.5 && stats.q3 == 4.5, "specified quartiles");
    double large[] = {1e12 + 1, 1e12 + 2, 1e12 + 3};
    stats = pc::statistics(large, 3);
    check(stats.ok && std::abs(stats.sample_variance - 1) < 1e-9, "large-offset stable variance");
    check(!pc::statistics(values, 0).ok && !pc::statistics(values, 1000).ok, "statistics bound");
    pc::Application app(true);
    check(app.command("function 1 x^2") == pc::Status::Ok &&
              app.command("function 2 sin(x)") == pc::Status::Ok,
          "multiple functions");
    check(app.command("show 2 0") == pc::Status::Ok, "hide curve");
    check(app.command("function 5 x") == pc::Status::Invalid, "function bound");
    check(app.command("root 0 2 x^2-2") == pc::Status::Ok, "solver UI integration");
    check(app.command("diff x^2") == pc::Status::Ok && app.page() == pc::Page::Equations,
          "CAS UI integration");
    app.command("matrix new 2 2");
    app.command("expr 4");
    app.key({26, pc::KeyType::Press});
    check(app.page() == pc::Page::Matrices, "matrix keypad entry");
    app.command("data clear confirm");
    app.command("data add 1");
    app.command("data add 3");
    check(app.command("stats") == pc::Status::Ok, "statistics app integration");
    pc::Framebuffer f;
    f.allocate(800, 480);
    app.render(f);
    app.command("graph tan(x)");
    app.render(f);
    app.command("pan 1 1");
    app.render(f);
    check(app.command("viewport 1 1 0 1") == pc::Status::Invalid, "degenerate viewport");
    app.command("exam");
    check(app.json().find("tool_output\":\"\"") != std::string::npos,
          "restricted entry purges tool data");
}
