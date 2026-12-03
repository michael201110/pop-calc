#include "pc/math_layout.hpp"
#include "pc/ui.hpp"
#include <cmath>
#include <limits>
extern void check(bool, const char *);
void run_phase11_tests() {
    pc::Calculator c;
    auto near = [&](const char *s, double value) {
        auto r = c.evaluate(s);
        check(r && std::abs(r.value - value) < 1e-10 * std::max(1., std::abs(value)), s);
    };
    near("5!", 120);
    near("50%*8", 4);
    near("ncr(10,3)", 120);
    near("npr(10,3)", 720);
    near("root(-8,3)", -2);
    near("mod(17,5)", 2);
    near("sinh(0)", 0);
    near("cosh(0)", 1);
    near("atanh(0)", 0);
    near("deg(pi)", 180);
    near("rad(180)", 3.14159265358979323846);
    pc::Environment degrees;
    degrees.degrees = true;
    for (const char *pole : {"tan(90)", "tan(270)", "tan(-90)"})
        check(c.evaluate(pole, degrees).error == pc::MathError::Domain, pole);
    const auto near_pole = c.evaluate("tan(89.9999)", degrees);
    check(near_pole && near_pole.value > 1e5, "tangent near pole is finite");
    const auto large_angle = c.evaluate("sin(1e308)", degrees);
    check(large_angle && std::abs(large_angle.value) <= 1, "large finite degree angle");
    check(!c.evaluate("(-1)!"), "factorial domain");
    check(!c.evaluate("171!"), "factorial overflow");
    check(!c.evaluate("root(-1,2)"), "root domain");
    check(!c.evaluate("root(1,0)"), "zeroth root");
    check(!c.evaluate("ncr(1,2)"), "combination domain");
    check(!c.evaluate("sin(1,2)"), "arity");
    check(!c.evaluate("0^0"), "undefined zero power");
    check(c.evaluate("1e-999").error == pc::MathError::Underflow, "literal underflow distinct");
    check(c.evaluate("exp(-10000)").error == pc::MathError::Underflow,
          "function underflow distinct");
    near("2+2", 4);
    pc::Expression e;
    auto exact = [&](const char *s, const char *expected) {
        check(e.parse(s), "exact AST parse");
        auto r = pc::evaluate_exact(e);
        check(r.supported && r.text == expected, s);
    };
    exact("1/3+1/6", "1/2");
    exact("sqrt(16)", "4");
    exact("sqrt(2)", "sqrt(2)");
    exact("2^-3", "1/8");
    exact("0.125+0.375", "1/2");
    exact("9007199254740993+2", "9007199254740995");
    exact("-2^2", "-4");
    exact("2^3^2", "512");
    e.parse("9223372036854775807+1");
    check(!pc::evaluate_exact(e).supported, "checked int64 overflow");
    e.parse("1/0");
    check(!pc::evaluate_exact(e).supported, "exact divide zero");
    e.parse("sqrt(-1)");
    check(!pc::evaluate_exact(e).supported, "exact negative root");
    e.parse("0^0");
    check(!pc::evaluate_exact(e).supported, "exact undefined power");
    check(!e.parse(std::string(257, '1')), "AST length bound");
    check(!e.parse(std::string(55, '(') + "1" + std::string(55, ')')), "AST depth bound");
    check(!e.parse("1+"), "malformed AST");
    check(!e.parse("1.2.3"), "second decimal point rejected");
    check(!e.parse("."), "bare decimal point rejected");
    check(!e.parse("1e+"), "incomplete exponent rejected");
    pc::ExpressionEditor edit;
    check(edit.fraction(), "fraction insertion");
    check(edit.insert("x^2+1"), "replace selected numerator");
    check(edit.slot(true), "fraction denominator navigation");
    check(edit.insert("x+1"), "denominator replacement");
    check(edit.source == "(x^2+1)/(x+1)", "nested fraction editing");
    edit.left(true);
    check(edit.insert("2"), "selection replacement");
    edit.erase();
    check(edit.cursor <= edit.source.size(), "erase bounds");
    for (int i = -20; i <= 20; ++i) {
        auto a = pc::Rational::make(i, 6), b = pc::Rational::make(1, 3);
        check(std::abs(pc::rational_add(a, b).approximate() - (i / 6. + 1 / 3.)) < 1e-14,
              "rational reference range");
    }
    const auto eng = pc::NumberFormat::Engineering;
    check(pc::format_number(12345, 4, eng) == "12.35e+3", "engineering format");
    check(pc::format_number(123000, 2, eng) == "120e+3", "engineering low precision");
    check(pc::format_number(-99900, 1, eng) == "-100e+3", "engineering signed carry");
    check(pc::format_number(999600, 3, eng) == "1e+6", "engineering exponent carry");
    check(pc::format_number(0.00012, 2, eng) == "120e-6", "engineering negative exponent");
    check(pc::format_number(0.9996, 3, eng) == "1e+0", "engineering carry through exponent zero");
    check(pc::format_number(-0., 12, eng) == "0e+0", "engineering negative zero");
    check(pc::format_number(std::numeric_limits<double>::denorm_min(), 1, eng) == "5e-324",
          "engineering subnormal");
    check(pc::format_number(1e-9, 4, pc::NumberFormat::Scientific) == "1.000e-09",
          "scientific format");
    check(pc::format_number(-0., 12) == "0", "negative zero display");
    pc::Application a(true);
    a.command("calc 1/3+1/6");
    auto h = a.history_count();
    a.command("exact");
    check(a.result() == "1/2" && a.history_count() == h, "exact toggle preserves history");
    a.command("approx");
    check(a.result() == "0.5", "approx toggle");
    a.command("store B 3");
    a.command("calc B^2");
    check(a.result() == "9", "named variable");
    check(a.command("precision 18") == pc::Status::Invalid, "precision bounds");
    a.command("precision 4");
    a.command("calc 1/7");
    check(a.result() == "0.1429", "significant digit setting");
    a.command("history");
    a.command("history recall");
    check(a.expression() == "1/7", "history recall");
    check(a.command("history clear") == pc::Status::Blocked, "clear confirmation");
    a.command("history clear confirm");
    check(a.history_count() == 0, "clear confirmed");
    a.command("apps");
    a.key({26, pc::KeyType::Press});
    check(a.page() == pc::Page::Home, "launcher keyboard selection");
    a.key({2, pc::KeyType::Long});
    check(a.page() == pc::Page::Apps, "long home launcher");
    pc::Framebuffer f;
    check(f.allocate(800, 480), "layout framebuffer");
    e.parse("(x^2+1)/(x+1)");
    pc::MathLayout layout(e);
    auto box = layout.measure();
    check(box.ascent > 14 && box.descent > 4, "fraction metrics");
    layout.draw(f, 30, 160, 2, 65535, 3);
    check(f.at(30, 160) == 65535, "fraction bar rendered");
    a.command("home");
    a.set_expression(e.source);
    a.render(f);
    check(f.allocate(1280, 720, 1843200), "higher resolution allocation explicit budget");
    a.render(f);
    check(f.width() == 1280 && f.height() == 720 && f.logical_width() == 800,
          "logical physical separation");
}
