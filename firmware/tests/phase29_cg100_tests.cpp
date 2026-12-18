#include "pc/base_n.hpp"
#include "pc/complex_calc.hpp"
#include "pc/conic.hpp"
#include "pc/database_data.hpp"
#include "pc/geometry.hpp"
#include "pc/math_helpers.hpp"
#include "pc/distributions.hpp"
#include "pc/finance.hpp"
#include "pc/number_theory.hpp"
#include "pc/polynomial.hpp"
#include "pc/pylite.hpp"
#include "pc/stats_extra.hpp"
#include "pc/ui.hpp"
#include "pc/units.hpp"
#include <cmath>
#include <string>

extern void check(bool, const char *);

namespace {
void p29_tap(pc::Application &app, int sw, bool shift = false) {
    app.key({sw - 1, pc::KeyType::Press, 0, shift, false});
    app.key({sw - 1, pc::KeyType::Release, 1, shift, false});
}
bool p29_has(const std::string &s, const char *needle) { return s.find(needle) != std::string::npos; }
} // namespace

void run_phase29_cg100_tests() {
    using namespace pc;
    {
        Application d(true);
        check(d.command("list seq 1 10 0 1")==Status::Ok, "List input fixture");
        check(d.command("dist 4 2 0.5 0 0 1")==Status::Ok &&
              p29_has(d.json(),"P(X >= x) = 0.75"), "Discrete upper tail includes x");
        check(d.command("dist list 1")==Status::Ok && p29_has(d.json(),"1    0    =    0.25"),
              "Distribution reads statistics list without replacing it");
        p29_tap(d,28);
        check(p29_has(d.json(),"8    7    =    0"), "Distribution pages to remaining list values");
        check(d.command("dist list 27")==Status::Invalid && d.command("dist list 0")==Status::Invalid,
              "Distribution rejects invalid lists");
        p29_tap(d,1); p29_tap(d,9); p29_tap(d,13);
        check(d.page()==Page::Equations,"Alpha A opens Equation");
        p29_tap(d,1); p29_tap(d,28); p29_tap(d,27);
        check(d.page()==Page::Graph,"Down from Calculate selects Graph and Table");
    }
    // ---- pure math/data modules ----
    uint32_t bv = 0; std::string err;
    check(evaluate_base_n("0xFF + 1", bv, err) && bv == 256, "base_n hex literal add");
    check(evaluate_base_n("1 << 4 | 0b1010 & 0xF0", bv, err) && bv == 16, "base_n bitwise precedence");
    check(evaluate_base_n("~0", bv, err) && bv == 0xFFFFFFFFu, "base_n 32-bit complement");
    check(!evaluate_base_n("10 / 0", bv, err) && !err.empty(), "base_n division by zero error");
    check(format_base_n(255, 16) == "FF" && format_base_n(8, 2) == "1000", "base_n formatting");
    check(format_base_n_all(255).find("HEX FF") != std::string::npos, "base_n all-base summary");
    check(unit_category_count() == 12 && find_unit_category("Length") == 0, "units categories");
    double conv = 0;
    check(convert_unit(25.4, 0, find_unit(0, "cm"), find_unit(0, "in"), conv, err) &&
              std::abs(conv - 10.0) < 1e-9, "units cm to in");
    check(convert_unit(100, 2, find_unit(2, "C"), find_unit(2, "F"), conv, err) &&
              std::abs(conv - 212.0) < 1e-9, "units Celsius to Fahrenheit");
    check(prime_factorization_text(360) == "2^3 * 3^2 * 5", "number theory factorization");
    check(is_prime_u64(1000000007ull) && !is_prime_u64(1000000009ull * 3), "number theory primality");
    auto cr = evaluate_complex("(2+3i)*(4-i)");
    check(cr.ok && std::abs(cr.value.real() - 11) < 1e-12 && std::abs(cr.value.imag() - 10) < 1e-12,
          "complex arithmetic rectangular");
    cr = evaluate_complex("sqrt(-1)");
    check(cr.ok && std::abs(cr.value.imag() - 1) < 1e-12 && std::abs(cr.value.real()) < 1e-12,
          "complex sqrt(-1)");
    cr = evaluate_complex("cis(90)", {}, true);
    check(cr.ok && std::abs(cr.value.real()) < 1e-12 && std::abs(cr.value.imag() - 1) < 1e-12,
          "complex cis degrees");
    check(format_complex({3, 4}, 10, NumberFormat::General, false, false) == "3+4i", "complex formatting");
    auto lr = solve_linear_system({{1, 1, 5}, {1, -1, 1}});
    check(lr.ok && lr.solution.size() == 2 && std::abs(lr.solution[0] - 3) < 1e-12 &&
              std::abs(lr.solution[1] - 2) < 1e-12, "linear system 2x2");
    auto pr = solve_polynomial({1, -6, 11, -6});
    bool roots123 = pr.ok && pr.roots.size() == 3;
    if (roots123) {
        double r0 = pr.roots[0].real(), r1 = pr.roots[1].real(), r2 = pr.roots[2].real();
        roots123 = std::abs(r0 - 1) < 1e-6 && std::abs(r1 - 2) < 1e-6 && std::abs(r2 - 3) < 1e-6 &&
                   std::abs(pr.roots[0].imag()) < 1e-6;
    }
    check(roots123, "polynomial cubic roots");
    auto ir = solve_polynomial_inequality({1, 0, -4}, InequalityRelation::LT);
    check(ir.ok && format_inequality_intervals(ir, 6) == "-2 < x < 2", "polynomial inequality x^2-4<0");
    DistributionParams dp; dp.a = 0; dp.b = 1;
    double pdf = 0, cdf = 0, inv = 0;
    check(distribution_pdf(DistributionKind::Normal, dp, 0, pdf, err) &&
              std::abs(pdf - 1.0 / std::sqrt(2 * 3.14159265358979323846)) < 1e-10, "normal pdf");
    check(distribution_cdf(DistributionKind::Normal, dp, 0, cdf, err) && std::abs(cdf - 0.5) < 1e-10,
          "normal cdf");
    check(distribution_inv(DistributionKind::Normal, dp, 0.5, inv, err) && std::abs(inv) < 1e-6,
          "normal inverse cdf");
    DistributionParams bp; bp.a = 10; bp.b = 0.5;
    check(distribution_pdf(DistributionKind::Binomial, bp, 5, pdf, err) &&
              std::abs(pdf - 252.0 / 1024.0) < 1e-10, "binomial pmf");
    double xs[] = {0, 1, 2, 3}, ys[] = {1, 3, 5, 7};
    auto rr = regression_fit(RegressionModel::Linear, xs, ys, 4);
    check(rr.ok && std::abs(rr.b - 2.0) < 1e-9 && std::abs(rr.a - 1.0) < 1e-9, "linear regression");
    bool corr_ok = false;
    check(std::abs(correlation_coefficient(xs, ys, 4, corr_ok) - 1.0) < 1e-12 && corr_ok, "correlation");
    auto si = simple_interest(1000, 5, 2);
    check(si.ok && std::abs(si.interest - 100) < 1e-9 && std::abs(si.futureValue - 1100) < 1e-9,
          "simple interest");
    auto ci = compound_interest(1000, 5, 10, 12);
    check(ci.ok && ci.futureValue > 1600 && ci.futureValue < 1700, "compound interest");
    auto am = amortization(1000, 6, 1, 12);
    check(am.ok && am.payment > 80 && am.payment < 90, "amortization");
    auto dep = depreciation(DepreciationMethod::StraightLine, 1000, 100, 3, 1);
    check(dep.ok && std::abs(dep.depreciation - 300) < 1e-9, "depreciation");
    auto bond = bond_price(1000, 5, 5, 10, 2);
    check(bond.ok && std::abs(bond.price - 1000) < 1e-6, "par bond price");
    check(element_count() == 118 && find_element(6) && std::string(find_element(6)->symbol) == "C", "periodic table data");
    check(physical_constant_count() >= 25 && find_physical_constant("c"), "physical constants data");
    auto py = run_pylite("x = 0\nfor i in range(5):\n    x += i\nprint(x)");
    check(py.ok && py.output == "10\n", "PyLite loop output");
    auto pyd = run_pylite("clear_screen()\nset_pixel(10, 20, 2)\ndraw_line(0, 0, 50, 50, 3)\nprint('ok')");
    check(pyd.ok && pyd.draw.size() == 3 && pyd.output == "ok\n", "PyLite drawing commands");
    auto pye = run_pylite("x = nope");
    check(!pye.ok && !pye.error.empty(), "PyLite undefined name error");

    // ---- application commands and UI shell ----
    Application app(true);
    app.command("calc (2+3i)*(4-i)");
    check(app.result() == "11+10i", "Calculate complex arithmetic");
    app.command("calc sqrt(-1)");
    check(app.result() == "i", "Calculate complex sqrt(-1)");
    app.command("factor 360");
    check(app.result() == "2^3 * 3^2 * 5" && app.page() == Page::Home, "prime factorization command");
    check(app.command("basen FF+1 16") == Status::Ok, "Base-N command evaluates hex input");
    check(p29_has(app.json(), "\"base_value\":256"), "Base-N value exposed");
    check(app.command("convert 25.4 Length cm in") == Status::Ok, "unit conversion command");
    check(p29_has(app.json(), "\"unit_result\":\"10 in\""), "unit conversion result exposed");
    check(app.command("ineq 2 0 1 0 -4") == Status::Ok && p29_has(app.json(), "\"ineq_result\":\"-2 < x < 2\""),
          "Num Ineq solver command");
    check(app.command("dist 0 0 1 0 0") == Status::Ok, "Distribution Normal command");
    check(p29_has(app.json(), "0.39894228") && p29_has(app.json(), "0.5"), "Distribution PDF/CDF values");
    Application dstore(true);
    check(dstore.command("dist 4 10 0.5 3") == Status::Ok, "Distribution Binomial setup");
    check(dstore.command("dist store 2 0 1 5") == Status::Ok &&
              p29_has(dstore.json(), "\"stats_total_values\":5"),
          "Distribution stores PMF probabilities in List 2");
    check(dstore.command("list get 2 1") == Status::Ok && !dstore.result().empty(),
          "Stored distribution probabilities are readable from List 2");
    check(dstore.command("dist store 2 0 1 0") == Status::Invalid &&
              dstore.command("dist store 0 0 1 5") == Status::Invalid &&
              dstore.command("dist store 2 0 0 5") == Status::Invalid,
          "Distribution store validates list, count and step bounds");
    check(app.command("finance 0 1000 5 2") == Status::Ok && p29_has(app.json(), "INTEREST = 100"),
          "Financial simple interest command");
    check(app.command("probsim 0 100") == Status::Ok && p29_has(app.json(), "\"prob_trials\":100"),
          "Probability simulation command");
    check(app.command("econ 0 24") == Status::Ok && p29_has(app.json(), "\"econ_samples\":24"),
          "E-CON5 simulated sampling");
    check(app.command("python run") == Status::Ok && p29_has(app.json(), "Hello from Python!") &&
              p29_has(app.json(), "10"), "Python app runs bounded script");
    check(app.command("python script print(6*7)") == Status::Ok && app.command("python run") == Status::Ok &&
              p29_has(app.json(), "\"py_output\":\"42\\n\""), "Python script command");
    check(app.command("sheet set A1 5") == Status::Ok && app.command("sheet set A2 =A1*2") == Status::Ok &&
              app.command("sheet get A2") == Status::Ok && app.result() == "10", "Spreadsheet formula evaluation");
    check(app.command("sheet demo") == Status::Ok && app.command("sheet get D1") == Status::Ok &&
              app.result() == "24", "Spreadsheet SUM range formula");
    check(app.command("list clear 1") == Status::Ok && app.command("list add 1 1") == Status::Ok &&
              app.command("list add 1 2") == Status::Ok && app.command("list add 1 3") == Status::Ok &&
              app.command("list clear 2") == Status::Ok && app.command("list add 2 2") == Status::Ok &&
              app.command("list add 2 4") == Status::Ok && app.command("list add 2 6") == Status::Ok &&
              app.command("stats 2var 0") == Status::Ok && p29_has(app.json(), "MODEL y = 0 + 2x"),
          "Statistics two-variable regression");
    check(app.command("poly 1 -6 11 -6") == Status::Ok && p29_has(app.json(), "X1 = 1") &&
              p29_has(app.json(), "X3 = 3"), "Equation polynomial roots command");
    check(app.command("simul 2 1 1 5 1 -1 1") == Status::Ok && p29_has(app.json(), "X = 3") &&
              p29_has(app.json(), "Y = 2"), "Equation linear system command");
    // ---- Equation Type -> Degree/Unknowns -> Editor -> Result flow ----
    {
        Application eq(true);
        check(eq.command("equations") == Status::Ok && eq.page() == Page::Equations &&
                  p29_has(eq.json(), "\"eq_tab\":0"), "Equation app opens on Type tab");
        check(eq.command("eq type polynomial") == Status::Ok && p29_has(eq.json(), "\"eq_mode\":1") &&
                  p29_has(eq.json(), "\"eq_tab\":0"), "Equation Type selects Polynomial");
        check(eq.command("eq degree 2") == Status::Ok && p29_has(eq.json(), "\"eq_dim\":2") &&
                  p29_has(eq.json(), "\"eq_tab\":1"), "Equation Polynomial Degree step");
        check(eq.command("eq cell 1 1 1") == Status::Ok && eq.command("eq cell 1 2 -2") == Status::Ok &&
                  eq.command("eq cell 1 3 1") == Status::Ok, "Equation polynomial coefficient grid");
        check(eq.command("eq solve") == Status::Ok && p29_has(eq.json(), "\"eq_tab\":3") &&
                  p29_has(eq.json(), "DISC = 0") && p29_has(eq.json(), "X1 = 1 (MULT 2)") &&
                  !p29_has(eq.json(), "X2 = 1"),
              "Equation repeated quadratic root multiplicity and discriminant");
        check(eq.command("eq degree 3") == Status::Ok &&
                  eq.command("eq cell 1 1 1") == Status::Ok && eq.command("eq cell 1 2 -3") == Status::Ok &&
                  eq.command("eq cell 1 3 3") == Status::Ok && eq.command("eq cell 1 4 -1") == Status::Ok &&
                  eq.command("eq solve") == Status::Ok && p29_has(eq.json(), "X1 = 1 (MULT 3)"),
              "Equation cubic repeated root grouped multiplicity");
        Application exactq(true);
        exactq.command("eq type polynomial"); exactq.command("eq degree 2");
        exactq.command("eq cell 1 1 1"); exactq.command("eq cell 1 2 0"); exactq.command("eq cell 1 3 -2");
        check(exactq.command("eq solve") == Status::Ok &&
                  p29_has(exactq.json(), "EXACT: X1 = -sqrt(2); X2 = sqrt(2)") &&
                  p29_has(exactq.json(), "X1 = "),
              "Equation quadratic exact radical display");
        exactq.command("eq cell 1 2 -5"); exactq.command("eq cell 1 3 6");
        check(exactq.command("eq solve") == Status::Ok &&
                  p29_has(exactq.json(), "EXACT: X1 = 2; X2 = 3"),
              "Equation quadratic exact rational root display");
        Application sim(true);
        check(sim.command("eq type simultaneous") == Status::Ok &&
                  sim.command("eq unknowns 6") == Status::Ok && p29_has(sim.json(), "\"eq_dim\":6"),
              "Equation Simultaneous Unknowns step supports 6 unknowns");
        bool simCells = true;
        for (int i = 1; i <= 6; ++i) {
            simCells = simCells && sim.command("eq cell " + std::to_string(i) + " " + std::to_string(i) + " 1") == Status::Ok;
            simCells = simCells && sim.command("eq cell " + std::to_string(i) + " 7 " + std::to_string(i * 10)) == Status::Ok;
        }
        check(simCells && sim.command("eq solve") == Status::Ok && p29_has(sim.json(), "X = 10") &&
                  p29_has(sim.json(), "V = 60") && p29_has(sim.json(), "\"eq_tab\":3"),
              "Equation 6-unknown simultaneous flow solves to Result");
        Application sing(true);
        sing.command("eq type simultaneous"); sing.command("eq unknowns 2");
        sing.command("eq cell 1 1 1"); sing.command("eq cell 1 2 1"); sing.command("eq cell 1 3 2");
        sing.command("eq cell 2 1 1"); sing.command("eq cell 2 2 1"); sing.command("eq cell 2 3 2");
        check(sing.command("eq solve") == Status::Invalid &&
                  p29_has(sing.json(), "Infinitely Many Solutions"), "Equation singular system reports infinite solutions");
        Application sol(true);
        sol.command("eq type solver");
        sol.set_expression("x^2-2=0");
        check(sol.command("eq var X") == Status::Ok && sol.command("eq bounds 0 5") == Status::Ok &&
                  sol.command("eq guess 1") == Status::Ok && p29_has(sol.json(), "\"eq_tab\":1") &&
                  p29_has(sol.json(), "\"eq_lo\":0") && p29_has(sol.json(), "\"eq_hi\":5") &&
                  p29_has(sol.json(), "\"eq_guess\":1"),
              "Equation Solver Setup variable/bounds/guess controls");
        check(sol.command("eq solve") == Status::Ok && p29_has(sol.json(), "\"eq_tab\":2") &&
                  p29_has(sol.json(), "X = 1.41421356") && p29_has(sol.json(), "Lft = ") &&
                  p29_has(sol.json(), "Rgt = ") && p29_has(sol.json(), "CONVERGED"),
              "Equation Newton solver reports root with Lft/Rgt residuals");
        Application solbad(true);
        solbad.command("eq type solver");
        solbad.set_expression("x^2+1=0");
        check(solbad.command("eq solve") == Status::Invalid &&
                  (p29_has(solbad.json(), "WARNING: CONVERGENCE INSUFFICIENT") ||
                   p29_has(solbad.json(), "Can't Solve!")),
              "Equation Newton solver flags non-real/nonconvergent equation");
        check(sol.command("eq var 12") == Status::Invalid &&
                  sol.command("eq bounds 5 0") == Status::Invalid,
              "Equation Solver rejects invalid variable/bounds");
        Application autovar(true);
        autovar.command("eq type solver");
        autovar.set_expression("2*A+3=11");
        check(autovar.command("eq var auto") == Status::Ok &&
                  p29_has(autovar.json(), "\"message\":\"Solve for A\"") &&
                  autovar.command("eq solve") == Status::Ok &&
                  p29_has(autovar.json(), "A = 4") && p29_has(autovar.json(), "CONVERGED"),
              "Equation Solver auto-detects a single unknown variable");
        autovar.set_expression("x^2-2=0");
        check(autovar.command("eq var auto") == Status::Ok &&
                  autovar.command("eq solve") == Status::Ok && p29_has(autovar.json(), "X = 1.41421356"),
              "Equation Solver auto-detects lowercase x as X");
        exactq.command("eq cell 1 1 0"); exactq.command("eq cell 1 2 2"); exactq.command("eq cell 1 3 -4");
        check(exactq.command("eq solve") == Status::Ok && p29_has(exactq.json(), "EXACT: X = 2"),
              "Equation quadratic helper shows exact linear root when leading coefficient is zero");
        exactq.command("eq cell 1 1 1"); exactq.command("eq cell 1 2 0"); exactq.command("eq cell 1 3 1");
        check(exactq.command("eq solve") == Status::Ok &&
                  p29_has(exactq.json(), "EXACT: X1 = -i; X2 = i"),
              "Equation exact display handles negative discriminant complex roots");
        Application ekeys(true);
        ekeys.command("equations");
        p29_tap(ekeys, 26); // UP: Solver -> Polynomial
        check(p29_has(ekeys.json(), "\"eq_mode\":1") && p29_has(ekeys.json(), "\"eq_tab\":0"),
              "Equation keypad Type tab cycles to Polynomial");
        p29_tap(ekeys, 27); // OK -> Degree
        check(p29_has(ekeys.json(), "\"eq_tab\":1"), "Equation keypad Degree tab advances");
        p29_tap(ekeys, 27); // OK -> Editor
        check(p29_has(ekeys.json(), "\"eq_tab\":2"), "Equation keypad Editor tab opens");
        ekeys.set_expression("1"); p29_tap(ekeys, 27);
        ekeys.set_expression("-2"); p29_tap(ekeys, 27);
        ekeys.set_expression("1"); p29_tap(ekeys, 27);
        p29_tap(ekeys, 48); // EXACT solve
        check(p29_has(ekeys.json(), "\"eq_tab\":3") &&
                  p29_has(ekeys.json(), "DISC = 0") && p29_has(ekeys.json(), "X1 = 1 (MULT 2)"),
              "Equation keypad Editor entry solves repeated quadratic to Result tab");
    }
    check(app.command("vector") == Status::Ok && app.command("vector set a 1 2 3") == Status::Ok &&
              app.command("vector set b 4 5 6") == Status::Ok && app.command("vector dot") == Status::Ok &&
              p29_has(app.json(), "32"), "Vector dot product");
    check(app.command("vector cross") == Status::Ok && p29_has(app.json(), "(-3, 6, -3)"), "Vector cross product");
    check(app.command("database carbon") == Status::Ok && p29_has(app.json(), "\"db_z\":6"),
          "Database element lookup");
    check(app.command("db store element A") == Status::Ok && app.command("calc A") == Status::Ok &&
              p29_has(app.result(), "12.011"), "Database stores element mass");
    check(app.command("db const 0") == Status::Ok && app.command("db store const B") == Status::Ok,
          "Database stores physical constant");
    check(app.command("db category next") == Status::Ok &&
              p29_has(app.json(), "\"db_category\":\"Nonmetal\"") &&
              p29_has(app.json(), "\"db_z\":1") &&
              app.command("db next") == Status::Ok && p29_has(app.json(), "\"db_z\":6"),
          "Database category filter cycles and navigates matching elements");
    check(app.command("db category halogen") == Status::Ok &&
              p29_has(app.json(), "\"db_category\":\"Halogen\"") &&
              p29_has(app.json(), "\"db_z\":9") &&
              app.command("db category all") == Status::Ok &&
              p29_has(app.json(), "\"db_category\":\"\"") &&
              app.command("db category bogus") == Status::Invalid,
          "Database category filter accepts names, clears to all and validates");
    check(app.command("database He") == Status::Ok &&
              app.command("db blurb") == Status::Ok &&
              p29_has(app.json(), "He (Helium, Z=2)") &&
              p29_has(app.json(), "Group 18 monatomic gases") &&
              app.command("db zoom") == Status::Ok &&
              p29_has(app.json(), "\"db_zoom\":1") &&
              app.command("db zoom off") == Status::Ok &&
              p29_has(app.json(), "\"db_zoom\":0") &&
              app.command("db zoom weird") == Status::Invalid,
          "Database per-element prose and periodic element zoom toggle");
    check(app.command("db series next") == Status::Ok &&
              p29_has(app.json(), "\"db_series\":\"Nonmetal\"") &&
              app.command("db series halogen") == Status::Ok &&
              p29_has(app.json(), "\"db_series\":\"Halogen\"") &&
              app.command("db series all") == Status::Ok &&
              p29_has(app.json(), "\"db_series\":\"\"") &&
              app.command("db series bogus") == Status::Invalid,
          "Database series highlight cycles/selects/clears and validates");
    {
        Application srl(true);
        Framebuffer sf1, sf2;
        sf1.allocate(854, 480); sf2.allocate(854, 480);
        srl.command("db series halogen");
        srl.command("database Xe");
        srl.render(sf1);
        srl.command("db series all");
        srl.command("database Xe");
        srl.render(sf2);
        bool seriesDiff = false;
        for (int i = 0; i < 854 * 480; ++i)
            if (sf1.data()[i] != sf2.data()[i]) { seriesDiff = true; break; }
        check(seriesDiff, "Database series highlight renders periodic-cell borders");
    }
    Framebuffer dz1, dz2;
    dz1.allocate(854, 480); dz2.allocate(854, 480);
    app.command("db zoom on");
    app.render(dz1); app.render(dz2);
    bool zoomSame = true;
    for (int i = 0; i < 854 * 480; ++i)
        if (dz1.data()[i] != dz2.data()[i]) { zoomSame = false; break; }
    check(zoomSame, "Database zoom card renders deterministically");
    app.command("db zoom off");
    check(app.command("wizard") == Status::Ok && p29_has(app.json(), "\"wizard_active\":true"),
          "Initial setup wizard opens");
    for (int i = 0; i < 4; ++i) app.key({26, KeyType::Press}); // OK advances/commits
    for (int i = 0; i < 3; ++i) { app.key({28, KeyType::Press}); app.key({26, KeyType::Press}); }
    check(p29_has(app.json(), "\"wizard_done\":true"), "Initial setup wizard completes");
    app.command("home");
    app.command("calc 2+2");
    p29_tap(app, 34); // AC
    p29_tap(app, 26); // UP -> history browse
    check(p29_has(app.json(), "\"expression\":\"\"") , "AC clears expression before history browse");
    p29_tap(app, 27); // OK recalls
    check(app.expression() == "2+2" && app.result() == "4", "Home history browse recalls expression");
    app.command("format menu");
    check(p29_has(app.json(), "\"modal_open\":true"), "Format menu opens as modal");
    p29_tap(app, 42); // '3' = Mixed Fraction
    check(p29_has(app.json(), "\"format_view\":2") && p29_has(app.json(), "\"modal_open\":false"),
          "Format menu option numbers apply view");
    app.command("settings");
    p29_tap(app, 40); // '1' selects angle row via option number
    p29_tap(app, 29); // RIGHT cycles angle
    check(app.degrees(), "Settings direct option-number selection");
    app.command("home");
    app.command("calc 1/3+1/6");
    check(app.result() == "0.5", "format view does not corrupt stored approximate result");
    // Modal / new app rendering determinism and non-empty frames.
    Framebuffer a, b;
    a.allocate(854, 480); b.allocate(854, 480);
    for (const char *page : {"apps", "distribution", "spreadsheet", "dyna", "conic", "graph3d",
                             "recursion", "numineq", "python", "basen", "financial", "geometry",
                             "database", "probsim", "econ5", "exammode", "vector", "getstarted",
                             "help", "converter", "settings", "tools", "variables"}) {
        if (std::string(page) == "getstarted" || std::string(page) == "help" || std::string(page) == "converter")
            app.command(page);
        else if (std::string(page) == "settings" || std::string(page) == "tools" || std::string(page) == "variables")
            app.command(page);
        else if (std::string(page) == "vector")
            app.command("vector");
        else
            app.command(page);
        app.render(a); app.render(b);
        bool same = true;
        for (int i = 0; i < 854 * 480; ++i) if (a.data()[i] != b.data()[i]) { same = false; break; }
        check(same, "deterministic new page render");
    }
    // Exam mode app: two-step confirmation enters restricted mode with selected mode name.
    Application examapp(true);
    examapp.command("exammode");
    for (int i = 0; i < 4; ++i) p29_tap(examapp, 28); // SW28 DOWN -> Texas
    p29_tap(examapp, 27); // SW27 OK arms
    check(!p29_has(examapp.json(), "\"restricted\":true"), "exam mode first OK arms confirmation only");
    p29_tap(examapp, 27); // confirm
    check(p29_has(examapp.json(), "\"restricted\":true") && p29_has(examapp.json(), "\"exam_mode\":\"Texas\""),
          "Exam mode second OK enters selected exam policy");
    // Exam restrictions block apps (Texas blocks Python and Database).
    check(examapp.command("python") == Status::Blocked && examapp.command("database") == Status::Blocked,
          "Exam Mode blocks restricted apps");

    // New app navigation, tabs, tools and persistence.
    Application nav(true);
    nav.command("apps");
    p29_tap(nav, 8); // SHIFT modifier
    p29_tap(nav, 28); // shifted SW28 = ZOOMOUT -> next page in HOME
    check(p29_has(nav.json(), "\"app_page\":1") && nav.page() == Page::Apps, "HOME grid page switching via SHIFT+DOWN");
    p29_tap(nav, 42); // global Distribution shortcut 3
    check(nav.page() == Page::Distribution, "HOME shortcut 3 launches Distribution across pages");
    check(nav.command("dyna 1 2 0 0 5 0.5") == Status::Ok && nav.page() == Page::Dyna &&
              p29_has(nav.json(), "\"dyna_tab\":2"), "Dyna Graph command selects graph view");
    check(nav.command("conic 0 2 2 0 0") == Status::Ok && nav.page() == Page::Conic &&
              p29_has(nav.json(), "\"conic_tab\":1"), "Conic Graphs command selects graph view");
    nav.command("variables");
    check(p29_has(nav.json(), "\"modal_open\":true"), "Memory opens as modal");
    p29_tap(nav, 8); p29_tap(nav, 25); // SHIFT+LEFT tab switch
    check(p29_has(nav.json(), "\"modal_open\":true") && nav.page() == Page::Variables, "Memory tab switch stays in modal");
    nav.command("probsim 0 50");
    p29_tap(nav, 10, true); // SHIFT+VARIABLE = STORE -> counts to LIST 1
    check(nav.command("statistics") == Status::Ok && p29_has(nav.json(), "\"stats_count\":2"),
          "Probability results store into LIST 1");
    nav.command("converter");
    p29_tap(nav, 29); // field down? (RIGHT when field 0 does nothing) -> check modal stays
    check(p29_has(nav.json(), "\"modal_open\":true"), "Converter modal stays interactive");
    p29_tap(nav, 27); // convert default value 1 m -> ...
    check(p29_has(nav.json(), "\"unit_result\":\""), "Converter produces a result string");
    nav.command("home");
    check(nav.command("result mixed") == Status::Ok && p29_has(nav.json(), "\"format_view\":2"),
          "Format view command persists");
    nav.command("complexmode polar");
    nav.command("wizard");
    for (int i = 0; i < 4; ++i) p29_tap(nav, 27);
    // finish remaining wizard step(s)
    for (int i = 0; i < 3 && p29_has(nav.json(), "\"wizard_active\":true"); ++i) p29_tap(nav, 27);
    check(p29_has(nav.json(), "\"wizard_done\":true"), "Wizard completes through physical OK");
    const std::string saved = nav.session();
    Application restored(true);
    check(restored.restore_session(saved) && p29_has(restored.json(), "\"format_view\":2") &&
              p29_has(restored.json(), "\"complex_mode\":2") && p29_has(restored.json(), "\"wizard_done\":true"),
          "Session v2 restores CG100 settings and wizard state");
    restored.command("home");
    restored.command("calc 1/3+1/6");
    check(restored.result() == "0.5", "Restored calculator remains usable");
    check(restored.command("tools") == Status::Ok && p29_has(restored.json(), "\"modal_open\":true"),
          "Tools opens as modal");
    Application statsapp(true);
    for (int i = 1; i <= 5; ++i) statsapp.command("list add 1 " + std::to_string(i));
    check(statsapp.command("ztest 3") == Status::Ok && p29_has(statsapp.json(), "Z TEST") &&
              p29_has(statsapp.json(), "P = "), "Statistics Z-test command");
    check(statsapp.command("ttest 3") == Status::Ok && p29_has(statsapp.json(), "t TEST") &&
              p29_has(statsapp.json(), "DF = 4"), "Statistics t-test command");
    check(statsapp.command("cint 95") == Status::Ok && p29_has(statsapp.json(), "CONFIDENCE INTERVAL 95%"),
          "Statistics confidence interval command");

    // ---- Conic Graph Solve pure module ----
    auto cinfo = analyze_conic(0, {3, 0, 1, -2});
    check(cinfo.ok && p29_has(cinfo.text, "CENTER: (1, -2)") && p29_has(cinfo.text, "RADIUS: 3") &&
              p29_has(cinfo.text, "ECCENTRICITY: 0") && cinfo.marker_count >= 5, "Conic circle Graph Solve");
    auto pinfo = analyze_conic(2, {0.25, 0, 0, 0});
    check(pinfo.ok && p29_has(pinfo.text, "FOCUS: (0, 1)") && p29_has(pinfo.text, "DIRECTRIX: y = -1") &&
              p29_has(pinfo.text, "LATUS RECTUM: 4"), "Conic parabola Graph Solve");
    auto einfo = analyze_conic(1, {5, 3, 0, 0});
    check(einfo.ok && p29_has(einfo.text, "FOCI: (-4, 0), (4, 0)") && p29_has(einfo.text, "ECCENTRICITY: 0.8"),
          "Conic ellipse Graph Solve");
    auto hinfo = analyze_conic(3, {3, 4, 0, 0});
    check(hinfo.ok && p29_has(hinfo.text, "FOCI: (-5, 0), (5, 0)") && p29_has(hinfo.text, "ASYMPTOTES:") &&
              p29_has(hinfo.text, "ECCENTRICITY: 1.6666667"), "Conic hyperbola Graph Solve");
    check(!analyze_conic(0, {0, 0, 0, 0}).ok, "Conic invalid radius rejected");

    // ---- Geometry engine pure module ----
    GeometryScene gscene;
    geo_template(gscene, 0);
    check(gscene.count == 6, "Geometry template scene");
    geo_clear(gscene);
    check(geo_add_point(gscene, 1, 2) && geo_add_segment(gscene, 0, 0, 2, 0) &&
              geo_add_circle(gscene, 0, 0, 2) && geo_add_regular_polygon(gscene, 0, 0, 2, 4) &&
              gscene.count == 4, "Geometry arbitrary primitives");
    geo_clear(gscene);
    geo_add_segment(gscene, 0, 0, 2, 0);
    geo_add_segment(gscene, 1, -1, 1, 1);
    check(geo_add_midpoint(gscene, 0) && gscene.count == 3, "Geometry midpoint construction");
    check(geo_add_perpendicular_bisector(gscene, 0) && gscene.count == 4, "Geometry perpendicular bisector");
    check(geo_add_intersections(gscene, 0, 1) && gscene.count == 5, "Geometry intersection point");
    check(p29_has(geo_measure(gscene.shapes[0], 0), "LENGTH 2") &&
              geo_measure(gscene.shapes[4], 4).find("(1, 0)") != std::string::npos,
          "Geometry measurements");
    geo_clear(gscene);
    geo_add_point(gscene, 1, 0);
    check(geo_translate(gscene, 0, 2, 3) && geo_reflect(gscene, 0, 'X') &&
              geo_rotate(gscene, 0, 90, 0, 0) && geo_dilate(gscene, 0, 2, 0, 0) &&
              p29_has(geo_measure(gscene.shapes[0], 0), "(6, 6)"), "Geometry transformations");
    GeometryScene gcopy;
    check(geo_deserialize(geo_serialize(gscene), gcopy) && gcopy.count == 1 &&
              geo_deserialize(geo_serialize(gscene), gcopy), "Geometry scene serialization roundtrip");
    check(geo_delete(gscene, 0) && gscene.count == 0, "Geometry delete");

    // ---- Spreadsheet CSV / format / copy-paste / files / Memory manager ----
    Application ext(true);
    check(ext.command("sheet clear") == Status::Ok && ext.command("sheet set A1 5") == Status::Ok &&
              ext.command("sheet set A2 =A1*2") == Status::Ok &&
              ext.command("sheet set C1 =CELLSUM(A1:A2)") == Status::Ok &&
              ext.command("sheet get C1") == Status::Ok && ext.result() == "15",
          "Spreadsheet CellSum + formula evaluation");
    check(ext.command("sheet csv export") == Status::Ok && p29_has(ext.json(), "5,,15"),
          "Spreadsheet CSV export values");
    check(ext.command("sheet csv import 1,2,\"a,b\"\\n3,4,text") == Status::Ok &&
              ext.command("sheet get B1") == Status::Ok && ext.result() == "2" &&
              ext.command("sheet get C1") == Status::Ok && ext.result() == "a,b" &&
              ext.command("sheet get A2") == Status::Ok && ext.result() == "3",
          "Spreadsheet CSV import quoted/comma");
    check(ext.command("sheet format A1 fill=yellow fg=blue align=right num=fixed2") == Status::Ok &&
              p29_has(ext.json(), "\"sheet_style\":1831"), "Spreadsheet cell formatting");
    check(ext.command("sheet clear") == Status::Ok && ext.command("sheet set A1 2") == Status::Ok &&
              ext.command("sheet set A2 3") == Status::Ok &&
              ext.command("sheet set B1 =A1*10") == Status::Ok && ext.command("sheet select B1") == Status::Ok &&
              ext.command("sheet copy") == Status::Ok && ext.command("sheet select B2") == Status::Ok &&
              ext.command("sheet paste") == Status::Ok && ext.command("sheet get B2") == Status::Ok &&
              ext.result() == "30", "Spreadsheet relative copy/paste translation");
    check(ext.command("sheet sequence A5:A7 10 5") == Status::Ok &&
              ext.command("sheet set D1 =CELLMEDIAN(A5:A7)") == Status::Ok &&
              ext.command("sheet get D1") == Status::Ok && ext.result() == "15" &&
              ext.command("sheet set D2 =CELLPROD(A5:A6)") == Status::Ok &&
              ext.command("sheet get D2") == Status::Ok && ext.result() == "150" &&
              ext.command("sheet set D3 =CellMax(A5:A7)") == Status::Ok &&
              ext.command("sheet get D3") == Status::Ok && ext.result() == "20",
          "Spreadsheet sequence fill + Cell* functions");
    check(ext.command("sheet saveas WORK") == Status::Ok && p29_has(ext.json(), "\"name\":\"WORK.SHEET\"") &&
              ext.command("sheet new BLANK") == Status::Ok && ext.command("sheet open WORK") == Status::Ok &&
              ext.command("sheet get A1") == Status::Ok && ext.result() == "2", "Spreadsheet named file save/new/open");
    check(ext.command("memory backup") == Status::Ok && p29_has(ext.json(), "BACKUP.G4M") &&
              p29_has(ext.json(), "WORK.SHEET"), "Memory backup creates G4M storage file");
    check(ext.command("sheet set A1 999") == Status::Ok && ext.command("memory restore BACKUP.G4M") == Status::Ok &&
              ext.command("sheet get A1") == Status::Ok && ext.result() == "2" &&
              p29_has(ext.json(), "WORK.SHEET") && p29_has(ext.json(), "BACKUP.G4M"),
          "Memory backup restore preserves core state and storage");
    check(ext.command("memory mkdir WORKDIR") == Status::Ok &&
              ext.command("memory rename WORKDIR DATA") == Status::Ok &&
              p29_has(ext.json(), "\"name\":\"DATA\"") && ext.command("memory delete DATA") == Status::Ok &&
              ext.command("memory save NOTE.TXT TXT hello\\nworld") == Status::Ok &&
              ext.command("memory cat NOTE.TXT") == Status::Ok && ext.result() == "hello\nworld" &&
              ext.command("memory delete NOTE.TXT") == Status::Ok, "Memory file manager mkdir/rename/delete/save/cat");
    // Session v19 roundtrip covers sheet cells/styles, conic solve, recursion settings, storage, geometry,
    // plus statistics list files, sub-names/colours and Graph1-3 setups.
    ext.command("sheet set A1 42");
    ext.command("sheet format A1 fill=cyan fg=red align=center num=fixed4");
    ext.command("conic 0 3 1 2");
    ext.command("conic solve");
    ext.command("rec graph");
    ext.command("rec mode joined");
    ext.command("rec sum on");
    ext.command("geom clear");
    ext.command("geom point 1 2");
    ext.command("geom circle 0 0 1.5");
    const std::string v4 = ext.session();
    Application ext2(true);
    check(v4.rfind("SESSION 21 ", 0) == 0 && ext2.restore_session(v4), "Session v19 restore");
    check(ext2.command("sheet get A1") == Status::Ok && ext2.result() == "42" &&
              p29_has(ext2.json(), "\"sheet_style\":") && ext2.command("conic solve") == Status::Ok &&
              p29_has(ext2.json(), "RADIUS: 3") && p29_has(ext2.json(), "\"rec_graph_mode\":1") &&
              p29_has(ext2.json(), "\"rec_sum\":true") && p29_has(ext2.json(), "\"geom_scene_count\":2") &&
              p29_has(ext2.json(), "WORK.SHEET") && p29_has(ext2.json(), "BACKUP.G4M"),
          "Session v19 persists sheet, conic/recursion, geometry and storage");

    // ---- Spreadsheet editing pass: insert/delete/sort/CellIf/show/store/recall/grab ----
    {
        Application ed(true);
        ed.command("sheet clear");
        ed.command("sheet set A1 30");
        ed.command("sheet set A2 10");
        ed.command("sheet set A3 20");
        check(ed.command("sheet set B1 =CellIf(A1>20,\"BIG\",\"SMALL\")") == Status::Ok &&
                  ed.command("sheet get B1") == Status::Ok && ed.result() == "BIG" &&
                  ed.command("sheet set B2 =CellIf(A2>20,100,200)") == Status::Ok &&
                  ed.command("sheet get B2") == Status::Ok && ed.result() == "200",
              "Spreadsheet CellIf numeric and string branches");
        ed.command("sheet set C1 7"); ed.command("sheet set C2 3"); ed.command("sheet set C3 9");
        check(ed.command("sheet sort C1:C3 ASC") == Status::Ok && ed.command("sheet get C1") == Status::Ok &&
                  ed.result() == "3" && ed.command("sheet get C3") == Status::Ok && ed.result() == "9" &&
                  ed.command("sheet sort C1:C3 DESC") == Status::Ok && ed.command("sheet get C1") == Status::Ok &&
                  ed.result() == "9", "Spreadsheet range sort ascending/descending");
        check(ed.command("sheet insertrow 2") == Status::Ok && ed.command("sheet get A3") == Status::Ok &&
                  ed.result() == "10" && ed.command("sheet deleterow 2") == Status::Ok &&
                  ed.command("sheet get A2") == Status::Ok && ed.result() == "10" &&
                  ed.command("sheet get A3") == Status::Ok && ed.result() == "20",
              "Spreadsheet insert/delete row shifts and restores cells");
        ed.command("sheet clear");
        ed.command("sheet set A1 5"); ed.command("sheet set B1 7");
        check(ed.command("sheet insertcol B") == Status::Ok && ed.command("sheet get C1") == Status::Ok &&
                  ed.result() == "7" && ed.command("sheet deletecol B") == Status::Ok &&
                  ed.command("sheet get B1") == Status::Ok && ed.result() == "7",
              "Spreadsheet insert/delete column shifts and restores cells");
        check(ed.command("sheet show formula") == Status::Ok && p29_has(ed.json(), "\"sheet_show_formula\":true") &&
                  ed.command("sheet show value") == Status::Ok &&
                  p29_has(ed.json(), "\"sheet_show_formula\":false"), "Spreadsheet formula/value display toggle");
        ed.command("sheet set A1 12.5");
        check(ed.command("sheet store A1 D") == Status::Ok && ed.command("calc D") == Status::Ok &&
                  ed.result() == "12.5" && ed.command("sheet recall D B2") == Status::Ok &&
                  ed.command("sheet get B2") == Status::Ok && ed.result() == "12.5",
              "Spreadsheet store cell to variable and recall variable");
        check(ed.command("sheet grab C3") == Status::Ok && ed.result() == "C3",
              "Spreadsheet grab cell reference");
    }

    // ---- Spreadsheet sparse 999x26 grid, scrolling range and multi-cell copy/paste ----
    {
        Application sx(true);
        check(sx.command("sheet set Z999 42") == Status::Ok && sx.command("sheet get Z999") == Status::Ok &&
                  sx.result() == "42" && p29_has(sx.json(), "\"sheet_rows\":999") &&
                  p29_has(sx.json(), "\"sheet_cols\":26") && p29_has(sx.json(), "\"sheet_cell_count\":1"),
              "Spreadsheet sparse A1:Z999 addressing");
        sx.command("sheet set A100 =Z999+8");
        check(sx.command("sheet get A100") == Status::Ok && sx.result() == "50" &&
                  sx.command("sheet select Z999") == Status::Ok && p29_has(sx.json(), "\"sheet_row\":998") &&
                  p29_has(sx.json(), "\"sheet_col\":25"),
              "Spreadsheet far-row formula and selection");
        {
            Framebuffer sf1, sf2;
            sf1.allocate(854, 480); sf2.allocate(854, 480);
            sx.command("spreadsheet"); sx.render(sf1); sx.render(sf2);
            bool same = true;
            for (int i = 0; i < 854 * 480; ++i) if (sf1.data()[i] != sf2.data()[i]) { same = false; break; }
            check(same, "Spreadsheet far-cell scrolled view renders deterministically");
        }
        sx.command("sheet clear");
        sx.command("sheet set A1 1"); sx.command("sheet set A2 2");
        sx.command("sheet set B1 =A1*10"); sx.command("sheet set B2 =A2*10");
        check(sx.command("sheet format A1 fill=yellow fg=blue align=center num=fixed2") == Status::Ok &&
                  sx.command("sheet range A1:B2") == Status::Ok &&
                  p29_has(sx.json(), "\"sheet_selection\":[0,0,1,1]") &&
                  sx.command("sheet copy") == Status::Ok &&
                  p29_has(sx.json(), "\"sheet_clip_size\":[2,2]") &&
                  p29_has(sx.json(), "\"sheet_clip_count\":4"),
              "Spreadsheet range selection and multi-cell copy");
        check(sx.command("sheet select D5") == Status::Ok && sx.command("sheet paste") == Status::Ok &&
                  p29_has(sx.json(), "\"sheet_selection\":[4,3,5,4]") &&
                  sx.command("sheet get D5") == Status::Ok && sx.result() == "1" &&
                  sx.command("sheet get E5") == Status::Ok && sx.result() == "10" &&
                  sx.command("sheet get D6") == Status::Ok && sx.result() == "2" &&
                  sx.command("sheet get E6") == Status::Ok && sx.result() == "20" &&
                  sx.command("sheet select D5") == Status::Ok && p29_has(sx.json(), "\"sheet_style\":1575"),
              "Spreadsheet multi-cell paste translates formulas and styles");
        check(sx.command("sheet range D5:E6") == Status::Ok && sx.command("sheet cut") == Status::Ok &&
                  sx.command("sheet get D5") == Status::Ok && sx.result().empty() &&
                  sx.command("sheet select G8") == Status::Ok && sx.command("sheet paste") == Status::Ok &&
                  sx.command("sheet get G8") == Status::Ok && sx.result() == "1" &&
                  sx.command("sheet get H8") == Status::Ok && sx.result() == "10" &&
                  sx.command("sheet get G9") == Status::Ok && sx.result() == "2" &&
                  sx.command("sheet get H9") == Status::Ok && sx.result() == "20",
              "Spreadsheet multi-cell cut and paste");
        check(sx.command("sheet copy A1:H17") == Status::Blocked, "Spreadsheet copy range over 128-cell clipboard rejected");
        sx.command("sheet clear");
        sx.command("sheet set Z5 9");
        check(sx.command("sheet insertcol Z") == Status::Ok && sx.command("sheet get Z5") == Status::Ok &&
                  sx.result().empty(), "Spreadsheet insert column at Z drops overflowing column");
        sx.command("sheet set Z999 7");
        check(sx.command("sheet insertrow 999") == Status::Ok && sx.command("sheet get Z999") == Status::Ok &&
                  sx.result().empty(), "Spreadsheet insert row at 999 drops overflowing row");
        sx.command("sheet clear");
        std::string csv13;
        for (int i = 1; i <= 13; ++i) { if (i > 1) csv13 += "\\n"; csv13 += std::to_string(i); }
        check(sx.command("sheet csv import " + csv13) == Status::Ok && sx.command("sheet get A13") == Status::Ok &&
                  sx.result() == "13" && sx.command("sheet csv import 1,2,3,4,5,6,7,8,9") == Status::Ok &&
                  sx.command("sheet get I1") == Status::Ok && sx.result() == "9",
              "Spreadsheet CSV import beyond legacy 12x8 grid");
        sx.command("sheet clear");
        sx.command("sheet set Z999 77");
        check(sx.command("sheet saveas BIG") == Status::Ok && p29_has(sx.json(), "BIG.SHEET") &&
                  sx.command("sheet new BLANK2") == Status::Ok && sx.command("sheet open BIG") == Status::Ok &&
                  sx.command("sheet get Z999") == Status::Ok && sx.result() == "77",
              "Spreadsheet SHEET v2 native save/open far cell");
        const std::string sess5 = sx.session();
        Application sx2(true);
        check(sess5.rfind("SESSION 21 ", 0) == 0 && sx2.restore_session(sess5) &&
                  sx2.command("sheet get Z999") == Status::Ok && sx2.result() == "77",
              "Session v19 persists sparse 999x26 sheet cell");
        sx.command("sheet clear");
        check(sx.command("sheet sequence A1:Z157 1 1") == Status::Ok &&
                  p29_has(sx.json(), "\"sheet_cell_count\":4082") &&
                  sx.command("sheet sequence A158:J158 1 1") == Status::Ok &&
                  p29_has(sx.json(), "\"sheet_cell_count\":4092") &&
                  sx.command("sheet sequence A159:D159 1 1") == Status::Ok &&
                  p29_has(sx.json(), "\"sheet_cell_count\":4096") &&
                  p29_has(sx.json(), "\"sheet_max_cells\":4096") &&
                  p29_has(sx.json(), "\"sheet_clip_max_cells\":128") &&
                  sx.command("sheet get Z157") == Status::Ok && sx.result() == "4082" &&
                  sx.command("sheet set E159 1") == Status::Blocked &&
                  sx.command("sheet fill A1:Z16 5") == Status::Ok &&
                  p29_has(sx.json(), "\"sheet_cell_count\":4096") &&
                  sx.command("sheet set E159 1") == Status::Blocked,
              "Spreadsheet 4096-cell sparse capacity boundary");
        sx.command("sheet clear");
        bool textFillOk = true;
        const std::string longText(128, 'x');
        for (int r = 1; r <= 16; ++r)
            for (char c = 'A'; c <= 'H'; ++c) {
                std::string ref(1, c);
                ref += std::to_string(r);
                if (sx.command("sheet set " + ref + " " + longText) != Status::Ok) textFillOk = false;
            }
        check(textFillOk && p29_has(sx.json(), "\"sheet_cell_count\":128") &&
                  p29_has(sx.json(), "\"sheet_text_budget\":16384") &&
                  p29_has(sx.json(), "\"sheet_text_used\":16384") &&
                  sx.command("sheet set A17 1") == Status::Blocked,
              "Spreadsheet 16 KiB cell-text budget boundary");

        // Dense-ish 2048-cell sheet survives the compact S4 session payload within the 32 KiB envelope.
        Application dense(true);
        check(dense.command("sheet sequence A1:Z78 1 1") == Status::Ok &&
                  dense.command("sheet format A1 fill=yellow fg=blue align=right num=fixed2") == Status::Ok &&
                  dense.command("sheet set Z78 99999") == Status::Ok &&
                  p29_has(dense.json(), "\"sheet_cell_count\":2028") &&
                  p29_has(dense.json(), "\"sheet_session_bytes\":"),
              "Spreadsheet dense range sequence and compact session estimate");
        const std::string denseSession = dense.session();
        Application dense2(true);
        check(denseSession.rfind("SESSION 21 ", 0) == 0 && denseSession.find("S4 ") != std::string::npos &&
                  denseSession.size() <= 32000 && dense2.restore_session(denseSession) &&
                  p29_has(dense2.json(), "\"sheet_cell_count\":2028") &&
                  dense2.command("sheet get A1") == Status::Ok && dense2.result() == "1" &&
                  dense2.command("sheet get Z78") == Status::Ok && dense2.result() == "99999" &&
                  dense2.command("sheet select A1") == Status::Ok &&
                  p29_has(dense2.json(), "\"sheet_style\":1831"),
              "Spreadsheet 2028-cell compact S4 session roundtrip within envelope");
    }

    // ---- Spreadsheet auto-recalc, cursor-move settings and selection format UI ----
    {
        Application sh(true);
        sh.command("sheet clear");
        sh.command("sheet set A1 2");
        sh.command("sheet set A2 =A1*10");
        check(sh.command("sheet get A2") == Status::Ok && sh.result() == "20",
              "Spreadsheet auto-recalc baseline formula value");
        check(sh.command("sheet autorecalc off") == Status::Ok &&
                  p29_has(sh.json(), "\"sheet_auto_recalc\":false") &&
                  sh.command("sheet set A1 5") == Status::Ok &&
                  sh.command("sheet get A2") == Status::Ok && sh.result() == "20",
              "Spreadsheet auto-recalc OFF freezes cached formula result");
        check(sh.command("sheet recalc") == Status::Ok &&
                  sh.command("sheet get A2") == Status::Ok && sh.result() == "50" &&
                  p29_has(sh.json(), "\"sheet_cache_count\":1"),
              "Spreadsheet manual recalc refreshes cached formula result");
        check(sh.command("sheet autorecalc on") == Status::Ok &&
                  p29_has(sh.json(), "\"sheet_auto_recalc\":true") &&
                  sh.command("sheet set A1 7") == Status::Ok &&
                  sh.command("sheet get A2") == Status::Ok && sh.result() == "70",
              "Spreadsheet auto-recalc ON updates formulas immediately");
        Application cm(true);
        cm.command("sheet clear"); cm.command("sheet select A1");
        check(cm.command("sheet cursormove off") == Status::Ok &&
                  p29_has(cm.json(), "\"sheet_cursor_move\":false"),
              "Spreadsheet cursor-move setting toggles off");
        p29_tap(cm, 27); p29_tap(cm, 36); p29_tap(cm, 27); // OK edit 5 OK
        check(p29_has(cm.json(), "\"sheet_row\":0") &&
                  cm.command("sheet get A1") == Status::Ok && cm.result() == "5",
              "Spreadsheet cursor stays on cell with cursor-move OFF");
        check(cm.command("sheet cursormove on") == Status::Ok &&
                  p29_has(cm.json(), "\"sheet_cursor_move\":true") &&
                  cm.command("sheet select A3") == Status::Ok,
              "Spreadsheet cursor-move setting toggles on");
        p29_tap(cm, 27); p29_tap(cm, 36); p29_tap(cm, 27);
        check(p29_has(cm.json(), "\"sheet_row\":3") &&
                  cm.command("sheet get A3") == Status::Ok && cm.result() == "5",
              "Spreadsheet cursor advances after edit with cursor-move ON");
        Application bf(true);
        bf.command("sheet clear");
        bf.command("sheet set A1 2"); bf.command("sheet set B1 3");
        bf.command("sheet set A2 4"); bf.command("sheet set B2 5");
        check(bf.command("sheet range A1:B2") == Status::Ok &&
                  bf.command("sheet format fill=green align=right num=fixed2") == Status::Ok &&
                  p29_has(bf.json(), "\"sheet_selection\":[0,0,1,1]") &&
                  p29_has(bf.json(), "\"sheet_style\":1812"),
              "Spreadsheet batch format applies selection-wide tokens");
        check(bf.command("sheet select B2") == Status::Ok &&
                  p29_has(bf.json(), "\"sheet_style\":1812") &&
                  bf.command("sheet range A1:B2") == Status::Ok &&
                  bf.command("sheet format next") == Status::Ok &&
                  p29_has(bf.json(), "\"sheet_style\":1813") &&
                  bf.command("sheet format reset") == Status::Ok &&
                  p29_has(bf.json(), "\"sheet_style\":0"),
              "Spreadsheet selection-wide format cycles and reset");
        Application hdr(true);
        Framebuffer hf1, hf2;
        hf1.allocate(854, 480); hf2.allocate(854, 480);
        hdr.command("sheet autorecalc off");
        hdr.command("sheet cursormove off");
        hdr.command("sheet select A1");
        hdr.render(hf1);
        hdr.command("sheet autorecalc on");
        hdr.command("sheet cursormove on");
        hdr.command("sheet select A1");
        hdr.render(hf2);
        bool hdrDiff = false;
        for (int i = 0; i < 854 * 480; ++i)
            if (hf1.data()[i] != hf2.data()[i]) { hdrDiff = true; break; }
        check(hdrDiff, "Spreadsheet MANUAL/NOADV header indicators render distinct states");
    }

    // ---- Statistics list-file persistence / sort / colours / Graph1-3 setups ----
    {
        Application sp(true);
        sp.command("list add 1 1"); sp.command("list add 1 2"); sp.command("list add 1 3");
        sp.command("stats subname 1 Temp");
        check(sp.command("stats color 1 red") == Status::Ok && p29_has(sp.json(), "\"stats_colors\":[3,0,0,0,0,0]"),
              "Statistics list colour");
        sp.command("stats file 2");
        sp.command("list add 1 10"); sp.command("list add 1 20");
        sp.command("stats subname 1 Pressure");
        sp.command("stats file 3");
        sp.command("list add 1 7"); sp.command("list add 1 8"); sp.command("list add 1 9");
        sp.command("stats subname 1 Gamma");
        sp.command("stats color 1 blue");
        sp.command("stats graph pie");
        sp.command("stats gsetup 2 histogram");
        check(sp.command("stats gsetup 3 ndc") == Status::Ok &&
                  p29_has(sp.json(), "\"stats_graph_setup\":2") &&
                  p29_has(sp.json(), "\"stats_graph_type\":6") &&
                  p29_has(sp.json(), "\"stats_graph_setups\":[3,1,6]"),
              "Statistics Graph1-3 independent setups");
        check(sp.command("stats gsetup 2 9") == Status::Ok &&
                  p29_has(sp.json(), "\"stats_graph_type\":1") && p29_has(sp.json(), "\"stats_graph_setups\":[3,1,6]"),
              "Statistics Graph setup keep-type sentinel");
        check(sp.command("stats gsetup 1") == Status::Ok && p29_has(sp.json(), "\"stats_graph_type\":3"),
              "Statistics recall Graph1 setup");
        check(sp.command("list sort 1 DESC") == Status::Ok && sp.command("list get 1 1") == Status::Ok &&
                  sp.result() == "9" && sp.command("list get 1 3") == Status::Ok && sp.result() == "7" &&
                  sp.command("list delete 1 2") == Status::Ok && p29_has(sp.json(), "\"stats_count\":2") &&
                  sp.command("list get 1 2") == Status::Ok && sp.result() == "7",
              "Statistics list sort and delete");
        sp.command("sheet show formula");
        const std::string s4 = sp.session();
        Application sp2(true);
        check(s4.rfind("SESSION 21 ", 0) == 0 && sp2.restore_session(s4), "Session v19 statistics restore");
        check(p29_has(sp2.json(), "\"stats_list_file\":2") && p29_has(sp2.json(), "\"stats_count\":2") &&
                  p29_has(sp2.json(), "\"stats_graph_setup\":0") &&
                  p29_has(sp2.json(), "\"stats_graph_setups\":[3,1,6]") &&
                  p29_has(sp2.json(), "\"stats_colors\":[2,0,0,0,0,0]") &&
                  p29_has(sp2.json(), "Gamma") && p29_has(sp2.json(), "\"sheet_show_formula\":true"),
              "Session v19 persists list files, colors, graph setups and formula view");
        sp2.command("stats file 1");
        check(p29_has(sp2.json(), "\"stats_count\":3") && p29_has(sp2.json(), "Temp") &&
                  p29_has(sp2.json(), "\"stats_colors\":[3,0,0,0,0,0]"),
              "Session v19 restores inactive list file data and colors");
        sp2.command("stats file 2");
        check(p29_has(sp2.json(), "\"stats_count\":2") && p29_has(sp2.json(), "Pressure"),
              "Session v19 restores second list file");
        Framebuffer stf1, stf2;
        stf1.allocate(854, 480); stf2.allocate(854, 480);
        sp2.command("stats tab 0"); sp2.render(stf1); sp2.render(stf2);
        bool same = true;
        for (int i = 0; i < 854 * 480; ++i) if (stf1.data()[i] != stf2.data()[i]) { same = false; break; }
        check(same, "Statistics colored list render deterministic");
    }

    // ---- Statistics 26-lists-per-file model: selection, transfer, setup X/Y, persistence ----
    {
        Application s26(true);
        check(s26.command("list add 26 5") == Status::Ok && s26.command("list add 26 10") == Status::Ok &&
                  s26.command("list get 26 2") == Status::Ok && s26.result() == "10" &&
                  s26.command("list select 26") == Status::Ok &&
                  p29_has(s26.json(), "\"stats_list\":25") &&
                  p29_has(s26.json(), "\"stats_list_page\":4") &&
                  p29_has(s26.json(), "\"stats_view_start\":24") &&
                  p29_has(s26.json(), "\"stats_list_count\":26") &&
                  p29_has(s26.json(), "\"stats_list_sizes\":[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2]"),
              "Statistics 26-list model and list 26 selection/page");
        check(s26.command("stats subname 26 HighTemp") == Status::Ok &&
                  p29_has(s26.json(), "\"stats_selected_subname\":\"HighTemp\"") &&
                  s26.command("stats color 26 red") == Status::Ok &&
                  p29_has(s26.json(), "\"stats_selected_color\":3"),
              "Statistics list 26 sub-name and colour");
        s26.command("list add 7 1"); s26.command("list add 7 2"); s26.command("list add 7 3");
        check(s26.command("list copy 7 25") == Status::Ok && s26.command("list get 25 2") == Status::Ok &&
                  s26.result() == "2" && s26.command("list copy 7 26") == Status::Ok &&
                  s26.command("list set 26 1 9") == Status::Ok &&
                  s26.command("list move 7 24") == Status::Ok &&
                  s26.command("list get 7 1") == Status::Invalid &&
                  s26.command("list get 24 1") == Status::Ok && s26.result() == "1" &&
                  s26.command("list swap 24 26") == Status::Ok &&
                  s26.command("list get 24 1") == Status::Ok && s26.result() == "9" &&
                  s26.command("list get 26 1") == Status::Ok && s26.result() == "1",
              "Statistics list copy/transfer/move/swap across 26 lists");
        s26.command("list clear 23");
        bool capOk = true;
        for (int i = 0; i < 999; ++i) if (s26.command("list add 23 " + std::to_string(i)) != Status::Ok) capOk = false;
        check(capOk && p29_has(s26.json(), "\"stats_list_max\":999") &&
                  s26.command("list add 23 999") == Status::Blocked &&
                  s26.command("list get 23 999") == Status::Ok && s26.result() == "998",
              "Statistics extra list 999-value capacity boundary");
        check(s26.command("list copy 23 22") == Status::Ok && s26.command("list get 22 999") == Status::Ok &&
                  s26.result() == "998" && s26.command("list swap 22 21") == Status::Ok &&
                  s26.command("list get 21 999") == Status::Ok && s26.result() == "998" &&
                  s26.command("list move 21 20") == Status::Ok &&
                  s26.command("list get 20 999") == Status::Ok && s26.result() == "998" &&
                  s26.command("list get 21 1") == Status::Invalid,
              "Statistics 999-value list copy/swap/move");
        s26.command("list clear 20"); s26.command("list clear 22"); s26.command("list clear 23");
        s26.command("list clear 1");
        s26.command("list clear 7"); s26.command("list clear 8");
        for (const char *v : {"1", "2", "3"}) s26.command(std::string("list add 7 ") + v);
        for (const char *v : {"2", "4", "6"}) s26.command(std::string("list add 8 ") + v);
        check(s26.command("stats xlist 7") == Status::Ok && s26.command("stats ylist 8") == Status::Ok &&
                  p29_has(s26.json(), "\"stats_x_list\":6") && p29_has(s26.json(), "\"stats_y_list\":7") &&
                  s26.command("stats 2var 0") == Status::Ok && p29_has(s26.json(), "R2 = 1") &&
                  s26.command("stats savefunc 1") == Status::Ok && p29_has(s26.json(), "0+2*x") &&
                  s26.command("stats residual 9") == Status::Ok &&
                  s26.command("list get 9 1") == Status::Ok && s26.result() == "0",
              "Statistics configurable X/Y lists drive regression/savefunc/residual");
        s26.command("list select 26");
        s26.command("stats file 2");
        s26.command("list add 26 11");
        check(s26.command("stats file 1") == Status::Ok && s26.command("list select 26") == Status::Ok &&
                  s26.command("list get 26 1") == Status::Ok && s26.result() == "1" &&
                  p29_has(s26.json(), "\"stats_selected_subname\":\"HighTemp\"") &&
                  p29_has(s26.json(), "\"stats_selected_color\":3") &&
                  s26.command("stats file 2") == Status::Ok && s26.command("list select 26") == Status::Ok &&
                  s26.command("list get 26 1") == Status::Ok && s26.result() == "11",
              "Statistics 26-list file snapshots preserve list 26 data and metadata");
        s26.command("stats file 1"); s26.command("list select 26");
        const std::string sess6 = s26.session();
        Application s26b(true);
        check(sess6.rfind("SESSION 21 ", 0) == 0 && s26b.restore_session(sess6) &&
                  p29_has(s26b.json(), "\"stats_list\":25") &&
                  p29_has(s26b.json(), "\"stats_x_list\":6") &&
                  p29_has(s26b.json(), "\"stats_y_list\":7") &&
                  p29_has(s26b.json(), "\"stats_selected_subname\":\"HighTemp\"") &&
                  s26b.command("list get 26 1") == Status::Ok && s26b.result() == "1" &&
                  s26b.command("stats file 2") == Status::Ok &&
                  s26b.command("list select 26") == Status::Ok &&
                  s26b.command("list get 26 1") == Status::Ok && s26b.result() == "11",
              "Session v19 persists 26-list data, files, metadata and X/Y setup");
        Framebuffer l1, l2;
        l1.allocate(854, 480); l2.allocate(854, 480);
        s26b.command("stats tab 0"); s26b.render(l1); s26b.render(l2);
        bool renderSame = true;
        for (int i = 0; i < 854 * 480; ++i) if (l1.data()[i] != l2.data()[i]) { renderSame = false; break; }
        check(renderSame, "Statistics list 26 page render deterministic");
    }

    // ---- Statistics 999-value lists, global value budget, L3 session encoding, row scroll ----
    {
        Application s999(true);
        s999.command("list seq 1 999 1 1");
        check(p29_has(s999.json(), "\"stats_count\":999") &&
                  p29_has(s999.json(), "\"stats_list_max\":999") &&
                  p29_has(s999.json(), "\"stats_total_value_budget\":2048") &&
                  p29_has(s999.json(), "\"stats_total_values\":999") &&
                  s999.command("list add 1 1000") == Status::Blocked &&
                  s999.command("list get 1 999") == Status::Ok && s999.result() == "999",
              "Statistics List 1 999-value capacity");
        check(s999.command("list seq 2 999 1 1") == Status::Ok &&
                  p29_has(s999.json(), "\"stats_total_values\":1998") &&
                  s999.command("list seq 3 50 1 1") == Status::Ok &&
                  p29_has(s999.json(), "\"stats_total_values\":2048") &&
                  s999.command("list add 3 99") == Status::Blocked &&
                  s999.command("list seq 4 1 1 1") == Status::Blocked &&
                  s999.command("list clear 2") == Status::Ok &&
                  s999.command("list add 3 99") == Status::Ok,
              "Statistics 2048-value global budget boundary");
        s999.command("list clear 1"); s999.command("list clear 2"); s999.command("list clear 3");
        check(s999.command("list seq 1 999 1.123456789012345 0.000000000001") == Status::Ok &&
                  s999.command("list seq 2 999 2.234567890123456 -0.000000000001") == Status::Ok &&
                  s999.command("list get 1 999") == Status::Ok, "Statistics decimal 999-value datasets");
        const std::string last1 = s999.result();
        s999.command("list get 2 999");
        const std::string last2 = s999.result();
        const std::string sess999 = s999.session();
        Application s999b(true);
        check(sess999.rfind("SESSION 21 ", 0) == 0 && sess999.find("L3 ") != std::string::npos &&
                  sess999.size() <= 32000 && s999b.restore_session(sess999) &&
                  p29_has(s999b.json(), "\"stats_count\":999") &&
                  p29_has(s999b.json(), "\"stats_total_values\":1998") &&
                  s999b.command("list get 1 999") == Status::Ok && s999b.result() == last1 &&
                  s999b.command("list get 2 999") == Status::Ok && s999b.result() == last2,
              "Statistics 1998-value session L3 compact roundtrip within envelope");
        check(s999b.command("stats row 992") == Status::Ok && p29_has(s999b.json(), "\"stats_row\":991") &&
                  p29_has(s999b.json(), "\"stats_tab\":0"),
              "Statistics list row scroll command");
        Framebuffer r1, r2;
        r1.allocate(854, 480); r2.allocate(854, 480);
        s999b.command("list select 2"); s999b.command("stats tab 0"); s999b.command("stats row 992");
        s999b.render(r1); s999b.render(r2);
        bool scrollSame = true;
        for (int i = 0; i < 854 * 480; ++i) if (r1.data()[i] != r2.data()[i]) { scrollSame = false; break; }
        check(scrollSame, "Statistics row-scrolled list render deterministic");
    }

    // ---- Conic / recursion commands and render states ----
    Application extras(true);
    check(extras.command("conic 2 1 0 -1") == Status::Ok && extras.command("conic solve") == Status::Ok &&
              p29_has(extras.json(), "\"conic_tab\":2") && p29_has(extras.json(), "VERTEX: (0, -1)") &&
              p29_has(extras.json(), "FOCUS: (0, -0.75)"), "Conic solve command parabola");
    check(extras.command("rec 3 0 1 0 0") == Status::Ok && extras.command("rec values") == Status::Ok &&
              extras.result() == "0, 1, 1, 2, 3, 5, 8, 13, 21, 34", "Recursion Fibonacci sequence corrected");
    check(extras.command("rec graph") == Status::Ok && p29_has(extras.json(), "\"rec_tab\":2") &&
              extras.command("rec mode joined") == Status::Ok && p29_has(extras.json(), "\"rec_graph_mode\":1") &&
              extras.command("rec sum on") == Status::Ok && p29_has(extras.json(), "\"rec_sum\":true") &&
              extras.command("rec table") == Status::Ok && p29_has(extras.json(), "\"rec_tab\":1"),
          "Recursion graph modes and sum display");
    check(extras.command("geom clear") == Status::Ok && extras.command("geom segment 0 0 2 0") == Status::Ok &&
              extras.command("geom segment 1 -1 1 1") == Status::Ok && extras.command("geom select 1") == Status::Ok &&
              extras.command("geom midpoint") == Status::Ok && extras.command("geom measure") == Status::Ok &&
              p29_has(extras.result(), "(1, 0)") && extras.command("geom select 1") == Status::Ok &&
              extras.command("geom perpbisector") == Status::Ok && p29_has(extras.json(), "\"geom_scene_count\":4") &&
              extras.command("geom intersection 1 2") == Status::Ok && p29_has(extras.json(), "\"geom_scene_count\":5") &&
              extras.command("geom regularpolygon 0 0 2 4") == Status::Ok &&
              extras.command("geom circle 0 0 2") == Status::Ok && p29_has(extras.json(), "\"geom_scene_count\":7") &&
              extras.command("geom select 1") == Status::Ok && extras.command("geom translate 1 2") == Status::Ok &&
              extras.command("geom reflect x") == Status::Ok && extras.command("geom rotate 90") == Status::Ok &&
              extras.command("geom dilate 2") == Status::Ok && extras.command("geom measure") == Status::Ok &&
              p29_has(extras.result(), "(4, 2)") && extras.command("geom delete") == Status::Ok &&
              p29_has(extras.json(), "\"geom_scene_count\":6"), "Geometry arbitrary constructions/transforms/measure");
    // ---- Geometry pointer editing / undo-redo / constraints / labels / style ----
    {
        GeometryScene gs;
        geo_add_segment(gs, 0, 0, 2, 0);
        check(geo_set_label(gs, 0, "AB") && geo_set_expr(gs, 0, "x+y") && geo_set_color(gs, 0, 4) &&
                  geo_set_locked(gs, 0, true) &&
                  !geo_translate(gs, 0, 1, 0) && !geo_delete(gs, 0),
              "Geometry label/expr/colour/lock engine constraints");
        const std::string gdata = geo_serialize(gs);
        GeometryScene gs2;
        check(gdata.rfind("GEO4 ", 0) == 0 && geo_deserialize(gdata, gs2) && gs2.count == 1 &&
                  gs2.shapes[0].label == "AB" && gs2.shapes[0].expr == "x+y" &&
                  gs2.shapes[0].color == 4 && gs2.shapes[0].locked &&
                  geo_hit_test(gs2, 1.1, 0.05, 0.2) == 0 && geo_hit_test(gs2, 1.1, 0.9, 0.2) == -1 &&
                  geo_set_locked(gs2, 0, false) && geo_translate(gs2, 0, 1, 0) &&
                  std::abs(gs2.shapes[0].x[0] - 1.0) < 1e-9,
              "Geometry GEO4 roundtrip, hit-test and unlock");
        GeometryScene gsOld, gsV2;
        check(geo_deserialize("GEO1 1\n0 1 0 1 2\n", gsOld) && gsOld.count == 1 &&
                  std::abs(gsOld.shapes[0].x[0] - 1.0) < 1e-9 &&
                  geo_deserialize("GEO2 1\n0 1 0 0 0 \"PT\" 1 2\n", gsV2) && gsV2.count == 1 &&
                  gsV2.shapes[0].label == "PT" && gsV2.shapes[0].expr.empty() &&
                  std::abs(gsV2.shapes[0].y[0] - 2.0) < 1e-9 &&
                  geo_deserialize("GEO3 1\n0 1 0 0 0 \"PT\" \"x+1\" 1 2\n", gsOld) && gsOld.count == 1 &&
                  gsOld.shapes[0].label == "PT" && gsOld.shapes[0].expr == "x+1",
              "Geometry legacy GEO1/GEO2/GEO3 deserialization compatibility");

        Application gm(true);
        gm.command("geom clear");
        check(gm.command("geom point 1 2") == Status::Ok &&
                  gm.command("geom segment 0 0 2 0") == Status::Ok &&
                  p29_has(gm.json(), "\"geom_scene_count\":2"), "Geometry pointer scene setup");
        gm.command("geom select 2");
        check(gm.command("geom label EDGE") == Status::Ok && p29_has(gm.json(), "\"geom_selected_label\":\"EDGE\"") &&
                  gm.command("geom style red") == Status::Ok && p29_has(gm.json(), "\"geom_selected_color\":3") &&
                  gm.command("geom lock") == Status::Ok && p29_has(gm.json(), "\"geom_selected_locked\":true"),
              "Geometry label/style/lock commands");
        check(gm.command("geom translate 1 1") == Status::Invalid && gm.command("geom delete") == Status::Invalid,
              "Geometry locked object refuses transform/delete");
        check(gm.command("geom unlock") == Status::Ok && gm.command("geom translate 1 1") == Status::Ok &&
                  p29_has(gm.json(), "\"geom_undo_count\":") && gm.command("geom undo") == Status::Ok &&
                  gm.command("geom measure") == Status::Ok && p29_has(gm.result(), "A(0, 0)") &&
                  gm.command("geom redo") == Status::Ok && gm.command("geom measure") == Status::Ok &&
                  p29_has(gm.result(), "A(1, 1)"),
              "Geometry translate undo/redo restores coordinates");
        check(gm.command("geom movevertex 2 4 1") == Status::Ok && gm.command("geom measure") == Status::Ok &&
                  p29_has(gm.result(), "LENGTH 3"), "Geometry vertex move editing");
        check(gm.command("geom hide") == Status::Ok && p29_has(gm.json(), "\"geom_selected_hidden\":true") &&
                  gm.command("geom show") == Status::Ok && p29_has(gm.json(), "\"geom_selected_hidden\":false"),
              "Geometry hide/show object");
        gm.command("geom cursor 1.05 2.05");
        check(gm.command("geom click") == Status::Ok && p29_has(gm.json(), "\"geom_selected\":0") &&
                  gm.command("geom cursor 4 -2") == Status::Ok && gm.command("geom click") == Status::Ok &&
                  p29_has(gm.json(), "\"geom_scene_count\":3"),
              "Geometry pointer hit-select and freehand point add");
        check(gm.command("geom undo") == Status::Ok && p29_has(gm.json(), "\"geom_scene_count\":2") &&
                  gm.command("geom redo") == Status::Ok && p29_has(gm.json(), "\"geom_scene_count\":3"),
              "Geometry pointer edit undo/redo");
        Framebuffer gf1, gf2;
        gf1.allocate(854, 480); gf2.allocate(854, 480);
        gm.command("geometry"); gm.render(gf1); gm.render(gf2);
        bool gsame = true;
        for (int i = 0; i < 854 * 480; ++i) if (gf1.data()[i] != gf2.data()[i]) { gsame = false; break; }
        check(gsame, "Geometry pointer/label scene renders deterministically");
    }

    // ---- Geometry drag strokes, expression/slider labels, animation, background image, session v7 ----
    {
        Application gm3(true);
        gm3.command("geom clear");
        check(gm3.command("geom drag 0 0 2 0") == Status::Ok &&
                  p29_has(gm3.json(), "\"geom_scene_count\":1") &&
                  gm3.command("geom measure") == Status::Ok && p29_has(gm3.result(), "LENGTH 2"),
              "Geometry drag stroke creates bounded segment");
        check(gm3.command("geom drag 1 0 3 1") == Status::Ok && gm3.command("geom measure") == Status::Ok &&
                  p29_has(gm3.result(), "A(2, 1)") && p29_has(gm3.result(), "LENGTH 2"),
              "Geometry drag on object moves it by pointer delta");
        check(gm3.command("geom undo") == Status::Ok && gm3.command("geom measure") == Status::Ok &&
                  p29_has(gm3.result(), "A(0, 0)") && gm3.command("geom lock") == Status::Ok &&
                  gm3.command("geom drag 1 0 2 0") == Status::Invalid &&
                  gm3.command("geom unlock") == Status::Ok,
              "Geometry drag undo and lock constraint");

        Application gm2(true);
        gm2.command("geom clear");
        check(gm2.command("geom point 1 2") == Status::Ok &&
                  gm2.command("geom label P") == Status::Ok &&
                  gm2.command("geom expr x^2+y^2+S") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_selected_expr\":\"x^2+y^2+S\"") &&
                  gm2.command("geom slider 0 10 4 2") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_slider_on\":true") &&
                  p29_has(gm2.json(), "\"geom_slider\":[0,10,4,2]") &&
                  p29_has(gm2.json(), "\"geom_selected_display\":\"P=9\"") &&
                  gm2.command("geom slider move 1") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_selected_display\":\"P=11\"") &&
                  gm2.command("geom slider set 4") == Status::Ok,
              "Geometry expression label with slider variable S");
        std::string pgm = "memory save BG.IMG IMG P2\\n4 4\\n255";
        for (int i = 0; i < 16; ++i) pgm += " " + std::to_string((i * 37) % 256);
        check(gm2.command(pgm) == Status::Ok && gm2.command("geom bg import BG.IMG") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_bg_mode\":2") &&
                  p29_has(gm2.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(gm2.json(), "\"geom_bg_name\":\"BG.IMG\"") &&
                  gm2.command("geom bg imagegrid") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_bg_mode\":3") &&
                  gm2.command("geom bg tone dark") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_bg_tone\":2") &&
                  gm2.command("geom bg off") == Status::Ok && p29_has(gm2.json(), "\"geom_bg_mode\":1") &&
                  gm2.command("geom bg image") == Status::Ok && p29_has(gm2.json(), "\"geom_bg_mode\":2") &&
                  gm2.command("geom bg imagegrid") == Status::Ok &&
                  gm2.command("geom bg import MISSING.IMG") == Status::Invalid,
              "Geometry ASCII PGM background import and background modes/tone");
        check(gm2.command("geom animate 4 2 4") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_anim_active\":true") &&
                  p29_has(gm2.json(), "\"geom_anim\":[0,4,0,4,2]") &&
                  gm2.command("geom anim tick") == Status::Ok &&
                  p29_has(gm2.json(), "\"geom_anim\":[0,4,1,4,2]") &&
                  p29_has(gm2.json(), "\"geom_selected_display\":\"P=14.25\""),
              "Geometry object animation frame tick updates coordinates and expression label");
        {
            Framebuffer b1, b2;
            b1.allocate(854, 480); b2.allocate(854, 480);
            gm2.command("geometry"); gm2.render(b1); gm2.render(b2);
            bool same = true;
            for (int i = 0; i < 854 * 480; ++i) if (b1.data()[i] != b2.data()[i]) { same = false; break; }
            check(same, "Geometry background/slider/expression render deterministic");
        }
        const std::string sess7 = gm2.session();
        Application gm2b(true);
        check(sess7.rfind("SESSION 21 ", 0) == 0 && gm2b.restore_session(sess7) &&
                  p29_has(gm2b.json(), "\"geom_bg_mode\":3") &&
                  p29_has(gm2b.json(), "\"geom_bg_tone\":2") &&
                  p29_has(gm2b.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(gm2b.json(), "\"geom_bg_name\":\"BG.IMG\"") &&
                  p29_has(gm2b.json(), "\"geom_slider_on\":true") &&
                  p29_has(gm2b.json(), "\"geom_slider\":[0,10,4,2]") &&
                  p29_has(gm2b.json(), "\"geom_anim_active\":true") &&
                  p29_has(gm2b.json(), "\"geom_anim\":[0,4,1,4,2]") &&
                  p29_has(gm2b.json(), "\"geom_selected_expr\":\"x^2+y^2+S\"") &&
                  p29_has(gm2b.json(), "\"geom_selected_display\":\"P=14.25\""),
              "Session v19 persists geometry expression/slider/animation/background state");
        check(gm2b.command("geom anim tick 3") == Status::Ok &&
                  p29_has(gm2b.json(), "\"geom_anim_active\":false") &&
                  p29_has(gm2b.json(), "\"geom_anim\":[0,4,4,4,2]") &&
                  gm2b.command("geom measure") == Status::Ok && p29_has(gm2b.result(), "(5, 4)") &&
                  gm2b.command("geom bg clear") == Status::Ok &&
                  p29_has(gm2b.json(), "\"geom_bg_mode\":0") &&
                  p29_has(gm2b.json(), "\"geom_bg_size\":[0,0]"),
              "Geometry restored animation completes and background clears");
    }

    // ---- Geometry curved strokes, animation timeline and binary images (pass 11) ----
    {
        GeometryScene gcurve;
        std::array<double, 16> sx{}, sy{};
        for (int i = 0; i < 16; ++i) {
            const double t = i / 15.0;
            sx[static_cast<std::size_t>(i)] = -3 + 6 * t;
            sy[static_cast<std::size_t>(i)] = std::sin(t * 6.283185307179586);
        }
        check(geo_add_stroke(gcurve, sx.data(), sy.data(), 16) && gcurve.count == 1 &&
                  gcurve.shapes[0].kind == 7 && gcurve.shapes[0].count == 16 &&
                  geo_hit_test(gcurve, sx[7], sy[7], 0.01) == 0 &&
                  geo_measure(gcurve.shapes[0], 0).find("STROKE (16 pts)") != std::string::npos,
              "Geometry 16-point stroke engine and hit-test");
        GeometryScene gbez;
        check(geo_add_bezier(gbez, 0, 0, 1, 2, 2, 2, 3, 0) && gbez.count == 1 &&
                  gbez.shapes[0].kind == 7 && gbez.shapes[0].count == 16 &&
                  geo_measure(gbez.shapes[0], 0).find("LENGTH") != std::string::npos,
              "Geometry cubic bezier curve sampling");
        const std::string bezData = geo_serialize(gbez);
        GeometryScene gbez2;
        check(bezData.rfind("GEO4 ", 0) == 0 && geo_deserialize(bezData, gbez2) && gbez2.count == 1 &&
                  gbez2.shapes[0].kind == 7 && gbez2.shapes[0].count == 16 &&
                  geo_move_vertex(gbez2, 0, 1, 1.25, 2.5),
              "Geometry GEO4 stroke serialization and vertex move");

        Application gnew(true);
        gnew.command("geom clear");
        check(gnew.command("geom stroke 0 0 1 1 2 0 3 1") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_scene_count\":1") &&
                  gnew.command("geom measure") == Status::Ok && p29_has(gnew.result(), "STROKE (4 pts)") &&
                  gnew.command("geom bezier 0 0 1 2 2 2 3 0") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_scene_count\":2") &&
                  gnew.command("geom measure") == Status::Ok && p29_has(gnew.result(), "STROKE (16 pts)") &&
                  gnew.command("geom stroke 0 0 1 0 2 0 3 0 4 0 5 0 6 0 7 0 8 0 9 0 10 0 11 0 12 0 13 0 14 0 15 0 16 0") == Status::Invalid,
              "Geometry multi-point stroke and cubic bezier commands");
        gnew.command("geom clear");
        gnew.command("geom point 0 0");
        check(gnew.command("geom animate 8 0 8") == Status::Ok &&
                  gnew.command("geom anim speed 2") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim_speed\":2") &&
                  gnew.command("geom anim tick") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim\":[0,8,2,8,0]") &&
                  gnew.command("geom anim pause") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim_paused\":true") &&
                  gnew.command("geom anim tick") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim\":[0,8,2,8,0]") &&
                  gnew.command("geom anim loop on") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim_loop\":true") &&
                  gnew.command("geom anim resume") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim_paused\":false") &&
                  gnew.command("geom anim seek 6") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim\":[0,8,6,8,0]") &&
                  gnew.command("geom anim tick") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim\":[0,8,8,8,0]") &&
                  p29_has(gnew.json(), "\"geom_anim_active\":true") &&
                  gnew.command("geom anim tick") == Status::Ok &&
                  p29_has(gnew.json(), "\"geom_anim\":[0,8,2,8,0]") &&
                  gnew.command("geom measure") == Status::Ok && p29_has(gnew.result(), "(2, 0)"),
              "Geometry animation timeline pause/loop/speed/seek");
        Application gtl(true);
        gtl.command("geom clear"); gtl.command("geom point 0 0");
        gtl.command("geom animate 4 0 4"); gtl.command("geom anim speed 2");
        gtl.command("geom anim loop on"); gtl.command("geom anim pause");
        const std::string tlSess = gtl.session();
        Application gtl2(true);
        check(tlSess.rfind("SESSION 21 ", 0) == 0 && gtl2.restore_session(tlSess) &&
                  p29_has(gtl2.json(), "\"geom_anim_paused\":true") &&
                  p29_has(gtl2.json(), "\"geom_anim_loop\":true") &&
                  p29_has(gtl2.json(), "\"geom_anim_speed\":2") &&
                  gtl2.command("geom anim resume") == Status::Ok &&
                  gtl2.command("geom anim tick") == Status::Ok &&
                  p29_has(gtl2.json(), "\"geom_anim\":[0,4,2,4,0]"),
              "Session v19 persists geometry timeline state");

        auto escapeBin = [](const std::string &bin) {
            static const char hex[] = "0123456789abcdef";
            std::string out;
            out.reserve(bin.size() * 4);
            for (unsigned char c : bin) {
                out += "\\x";
                out.push_back(hex[c >> 4]);
                out.push_back(hex[c & 15]);
            }
            return out;
        };
        std::string p5 = "P5\n4 4\n255\n";
        for (int i = 0; i < 16; ++i) p5.push_back(static_cast<char>((i * 37) % 256));
        std::string p6 = "P6\n2 2\n255\n";
        for (int i = 0; i < 12; ++i) p6.push_back(static_cast<char>((i * 50 + 10) % 256));
        std::string bmp(102, '\0');
        bmp[0] = 'B'; bmp[1] = 'M';
        auto put16 = [&](std::size_t off, unsigned v) {
            bmp[off] = static_cast<char>(v & 255);
            bmp[off + 1] = static_cast<char>((v >> 8) & 255);
        };
        auto put32 = [&](std::size_t off, unsigned v) {
            for (int k = 0; k < 4; ++k) bmp[off + static_cast<std::size_t>(k)] = static_cast<char>((v >> (8 * k)) & 255);
        };
        put32(2, 102); put32(10, 54); put32(14, 40); put32(18, 4); put32(22, 4);
        put16(26, 1); put16(28, 24); put32(30, 0); put32(34, 48);
        for (int y = 0; y < 4; ++y)
            for (int x = 0; x < 4; ++x) {
                const std::size_t at = 54 + static_cast<std::size_t>(y * 12 + x * 3);
                bmp[at] = static_cast<char>(20 + x * 40);
                bmp[at + 1] = static_cast<char>(30 + y * 50);
                bmp[at + 2] = static_cast<char>(200 - x * 30);
            }
        Application gbg(true);
        check(gbg.command("memory save BIN.PGM IMG " + escapeBin(p5)) == Status::Ok &&
                  gbg.command("geom bg import BIN.PGM") == Status::Ok &&
                  p29_has(gbg.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(gbg.json(), "\"geom_bg_name\":\"BIN.PGM\""),
              "Geometry binary P5 PGM background import");
        check(gbg.command("memory save BIN.PPM IMG " + escapeBin(p6)) == Status::Ok &&
                  gbg.command("geom bg import BIN.PPM") == Status::Ok &&
                  p29_has(gbg.json(), "\"geom_bg_size\":[2,2]"),
              "Geometry binary P6 PPM background import");
        check(gbg.command("memory save BIN.BMP IMG " + escapeBin(bmp)) == Status::Ok &&
                  gbg.command("geom bg import BIN.BMP") == Status::Ok &&
                  p29_has(gbg.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(gbg.json(), "\"geom_bg_name\":\"BIN.BMP\""),
              "Geometry binary BMP background import");
    }

    // ---- Geometry JPEG/PNG background decoding + binary hex storage (pass 13) ----
    {
        auto be32 = [](std::string &s, unsigned v) {
            s.push_back(static_cast<char>((v >> 24) & 255));
            s.push_back(static_cast<char>((v >> 16) & 255));
            s.push_back(static_cast<char>((v >> 8) & 255));
            s.push_back(static_cast<char>(v & 255));
        };
        auto addChunk = [&](std::string &png, const char *type, const std::string &data) {
            be32(png, static_cast<unsigned>(data.size()));
            png.append(type, 4);
            png += data;
            be32(png, 0);
        };
        auto toHex = [](const std::string &bin) {
            static const char hex[] = "0123456789abcdef";
            std::string out;
            out.reserve(bin.size() * 2);
            for (unsigned char c : bin) { out.push_back(hex[c >> 4]); out.push_back(hex[c & 15]); }
            return out;
        };
        std::string png(1, static_cast<char>(0x89));
        png += "PNG\r\n\x1a\n";
        std::string ihdr;
        be32(ihdr, 4); be32(ihdr, 4);
        ihdr.push_back(8); ihdr.push_back(2); ihdr.push_back(0); ihdr.push_back(0); ihdr.push_back(0);
        addChunk(png, "IHDR", ihdr);
        std::string rawRows;
        for (int y = 0; y < 4; ++y) {
            rawRows.push_back(0);
            for (int x = 0; x < 4; ++x) {
                rawRows.push_back(static_cast<char>(20 + x * 60));
                rawRows.push_back(static_cast<char>(30 + y * 60));
                rawRows.push_back(static_cast<char>(190 - x * 30 - y * 20));
            }
        }
        std::string zlib;
        zlib.push_back(static_cast<char>(0x78)); zlib.push_back(static_cast<char>(0x01));
        zlib.push_back(static_cast<char>(0x01));
        const unsigned rawLen = static_cast<unsigned>(rawRows.size());
        zlib.push_back(static_cast<char>(rawLen & 255)); zlib.push_back(static_cast<char>((rawLen >> 8) & 255));
        zlib.push_back(static_cast<char>((~rawLen) & 255)); zlib.push_back(static_cast<char>(((~rawLen) >> 8) & 255));
        zlib += rawRows;
        unsigned a = 1, b = 0;
        for (unsigned char c : rawRows) { a = (a + c) % 65521; b = (b + a) % 65521; }
        be32(zlib, (b << 16) | a);
        addChunk(png, "IDAT", zlib);
        addChunk(png, "IEND", "");
        Application gdec(true);
        check(gdec.command("memory savehex TEST.PNG IMG " + toHex(png)) == Status::Ok &&
                  gdec.command("geom bg import TEST.PNG") == Status::Ok &&
                  p29_has(gdec.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(gdec.json(), "\"geom_bg_name\":\"TEST.PNG\""),
              "Geometry PNG background import via hex storage");
        const char *jpegChunks[] = {
            "ffd8ffe000104a46494600010100000100010000ffdb00430017101114110e171412141a18171b223925221f1f224632352939524857555148504e5b66836f5b617c624e50729b737c878b929492586da0ac9f8eaa838f928dffdb004301181a1a221e22",
            "432525438d5e505e8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8d8dffc00011080004000403012200021101031101ffc4001f00000105010101010101000000000000000001",
            "02030405060708090a0bffc400b5100002010303020403050504040000017d01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a434445464748494a53545556",
            "5758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9faffc4001f010003",
            "0101010101010101010000000000000102030405060708090a0bffc400b51100020102040403040705040400010277000102031104052131061241510761711322328108144291a1b1c109233352f0156272d10a162434e125f11718191a262728292a35",
            "363738393a434445464748494a535455565758595a636465666768696a737475767778797a82838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae2e3e4e5e6e7e8e9ea",
            "f2f3f4f5f6f7f8f9faffda000c03010002110311003f00b3058c1e50f928a28ae0a93973bd4d694a5c8b53ffd9"
        };
        bool jpegSaved = gdec.command(std::string("memory savehex TINY.JPG IMG ") + jpegChunks[0]) == Status::Ok;
        for (int i = 1; i < 7 && jpegSaved; ++i)
            if (gdec.command(std::string("memory appendhex TINY.JPG ") + jpegChunks[i]) != Status::Ok)
                jpegSaved = false;
        check(jpegSaved && gdec.command("geom bg import TINY.JPG") == Status::Ok &&
                  p29_has(gdec.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(gdec.json(), "\"geom_bg_name\":\"TINY.JPG\""),
              "Geometry baseline JPEG background import via appended hex storage");
        check(gdec.command("memory savehex BAD.PNG IMG 89504e47") == Status::Ok &&
                  gdec.command("geom bg import BAD.PNG") == Status::Invalid &&
                  gdec.command("memory savehex BAD.HEX IMG zz") == Status::Invalid,
              "Geometry malformed PNG and invalid hex rejected");
    }

    // ---- 3D Graph templates / views / cross-sections / trace / relationships ----
    {
        Application g3(true);
        check(g3.command("graph3d template sphere") == Status::Ok &&
                  p29_has(g3.json(), "\"graph3d_template\":1") &&
                  g3.command("graph3d section z 0.5") == Status::Ok &&
                  p29_has(g3.json(), "\"graph3d_section_axis\":1") &&
                  p29_has(g3.json(), "SPHERE SECTION z=0.5") &&
                  p29_has(g3.json(), "CIRCLE RADIUS 0.866"),
              "3D Graph sphere cross-section");
        check(g3.command("graph3d template cone") == Status::Ok &&
                  g3.command("graph3d section z -1") == Status::Ok && p29_has(g3.json(), "NO INTERSECTION") &&
                  g3.command("graph3d template cylinder") == Status::Ok &&
                  g3.command("graph3d section z 0") == Status::Ok && p29_has(g3.json(), "CIRCLE RADIUS 1") &&
                  g3.command("graph3d template plane") == Status::Ok &&
                  g3.command("graph3d section y 0") == Status::Ok && p29_has(g3.json(), "PLANE SECTION y=0"),
              "3D Graph cone/cylinder/plane section reports");
        check(g3.command("graph3d template saddle") == Status::Ok &&
                  g3.command("graph3d section x 1") == Status::Ok && p29_has(g3.json(), "PARABOLA z = 1 - y^2"),
              "3D Graph saddle parabola section");
        check(g3.command("graph3d x^2+y^2") == Status::Ok && p29_has(g3.json(), "\"graph3d_template\":0") &&
                  g3.command("graph3d section z 1") == Status::Ok && p29_has(g3.json(), "CONTOUR") &&
                  g3.command("graph3d trace 0.5 0.5") == Status::Ok && p29_has(g3.json(), "TRACE (0.5, 0.5, 0.5)"),
              "3D Graph function contour section + trace");
        check(g3.command("graph3d view front") == Status::Ok &&
                  p29_has(g3.json(), "\"graph3d_rot\":[0,0]"), "3D Graph front view preset");
        check(g3.command("graph3d view top") == Status::Ok && p29_has(g3.json(), "1.5707"),
              "3D Graph top view preset");
        check(g3.command("graph3d orbit 45 10") == Status::Ok &&
                  g3.command("graph3d auto on") == Status::Ok && p29_has(g3.json(), "\"graph3d_auto\":true") &&
                  g3.command("graph3d tick") == Status::Ok && p29_has(g3.json(), "0.905"),
              "3D Graph orbit and auto-rotate tick");
        check(g3.command("graph3d intersect 1 2") == Status::Ok &&
                  p29_has(g3.json(), "SPHERE + CONE") &&
                  p29_has(g3.json(), "CIRCLE z=0.707107 RADIUS 0.707107"),
              "3D Graph sphere/cone relationship solver");
        g3.command("graph3d template 0"); g3.command("graph3d x^2+y^2");
        g3.command("graph3d section z 1"); g3.command("graph3d trace 0.5 0.5");
        g3.command("graph3d auto on");
        Framebuffer t31, t32;
        t31.allocate(854, 480); t32.allocate(854, 480);
        g3.render(t31); g3.render(t32);
        bool g3same = true;
        for (int i = 0; i < 854 * 480; ++i) if (t31.data()[i] != t32.data()[i]) { g3same = false; break; }
        check(g3same, "3D Graph section/trace render deterministic");
        const std::string s4g = g3.session();
        Application g3b(true);
        check(s4g.rfind("SESSION 21 ", 0) == 0 && g3b.restore_session(s4g) &&
                  p29_has(g3b.json(), "\"graph3d_section_axis\":1") &&
                  p29_has(g3b.json(), "\"graph3d_trace_on\":true") &&
                  p29_has(g3b.json(), "\"graph3d_auto\":true") &&
                  p29_has(g3b.json(), "TRACE (0.5, 0.5, 0.5)"),
              "Session v19 persists 3D Graph section/trace/auto state");

        Application g3r(true);
        g3r.command("graph3d template sphere"); g3r.command("graph3d view iso");
        Framebuffer wf, sf1, sf2;
        wf.allocate(854, 480); sf1.allocate(854, 480); sf2.allocate(854, 480);
        g3r.command("graph3d style wire"); g3r.render(wf);
        check(g3r.command("graph3d style shade") == Status::Ok &&
                  p29_has(g3r.json(), "\"graph3d_style\":1"),
              "3D Graph shaded render style command");
        g3r.render(sf1); g3r.render(sf2);
        bool sameShade = true;
        for (int i = 0; i < 854 * 480; ++i) if (sf1.data()[i] != sf2.data()[i]) { sameShade = false; break; }
        int diffPixels = 0;
        for (int i = 0; i < 854 * 480; ++i) if (wf.data()[i] != sf1.data()[i]) ++diffPixels;
        check(sameShade && diffPixels > 500, "3D Graph shaded render deterministic and distinct from wireframe");
        check(g3r.command("graph3d style both") == Status::Ok &&
                  p29_has(g3r.json(), "\"graph3d_style\":2"),
              "3D Graph shaded+wire style");
        check(g3r.command("graph3d x-y") == Status::Ok &&
                  g3r.command("graph3d intersect 0 5") == Status::Ok &&
                  p29_has(g3r.result(), "INTERSECTION CURVE") &&
                  p29_has(g3r.result(), "CURVE SEGMENTS:") &&
                  !p29_has(g3r.json(), "\"graph3d_curve_count\":0"),
              "3D Graph numeric intersection of arbitrary f(x,y) with plane");
        check(g3r.command("graph3d intersect fn y-1") == Status::Ok &&
                  p29_has(g3r.result(), "INTERSECTION CURVE") &&
                  !p29_has(g3r.json(), "\"graph3d_curve_count\":0"),
              "3D Graph function-vs-expression intersection curve");
        g3r.command("graph3d style both");
        const std::string s8g = g3r.session();
        Application g3r2(true);
        check(s8g.rfind("SESSION 21 ", 0) == 0 && g3r2.restore_session(s8g) &&
                  p29_has(g3r2.json(), "\"graph3d_style\":2") &&
                  p29_has(g3r2.json(), "INTERSECTION CURVE") &&
                  !p29_has(g3r2.json(), "\"graph3d_curve_count\":0"),
              "Session v19 persists 3D style and intersection curve segments");

        Application g3i(true);
        g3i.command("graph3d template sphere"); g3i.command("graph3d view iso"); g3i.command("graph3d style shade");
        check(g3i.command("graph3d light directional") == Status::Ok &&
                  p29_has(g3i.json(), "\"graph3d_light\":2") &&
                  g3i.command("graph3d shadow off") == Status::Ok &&
                  p29_has(g3i.json(), "\"graph3d_shadow\":false") &&
                  g3i.command("graph3d light bogus") == Status::Invalid &&
                  g3i.command("graph3d light studio") == Status::Ok &&
                  p29_has(g3i.json(), "\"graph3d_light\":0") &&
                  g3i.command("graph3d shadow on") == Status::Ok &&
                  p29_has(g3i.json(), "\"graph3d_shadow\":true"),
              "3D Graph lighting presets and shadow toggle");
        Framebuffer litA, litB;
        litA.allocate(854, 480); litB.allocate(854, 480);
        g3i.command("graph3d light directional"); g3i.command("graph3d shadow on");
        g3i.render(litA);
        g3i.command("graph3d shadow off");
        g3i.render(litB);
        int shadowDiff = 0;
        for (int i = 0; i < 854 * 480; ++i) if (litA.data()[i] != litB.data()[i]) ++shadowDiff;
        g3i.command("graph3d shadow on"); g3i.command("graph3d light ambient");
        g3i.render(litB);
        int lightDiff = 0;
        for (int i = 0; i < 854 * 480; ++i) if (litA.data()[i] != litB.data()[i]) ++lightDiff;
        check(shadowDiff > 200 && lightDiff > 500,
              "3D Graph shadow pass and lighting presets change shaded frame");
        check(g3i.command("graph3d intersect imp z-0.5") == Status::Ok &&
                  p29_has(g3i.result(), "IMPLICIT INTERSECTION") &&
                  p29_has(g3i.result(), "ON SPHERE") &&
                  p29_has(g3i.result(), "Z 0.5..0.5") &&
                  !p29_has(g3i.json(), "\"graph3d_curve_count\":0"),
              "3D Graph implicit-surface intersection on sphere");
        check(g3i.command("graph3d template cylinder") == Status::Ok &&
                  g3i.command("graph3d intersect imp x-0.5") == Status::Ok &&
                  p29_has(g3i.result(), "ON CYLINDER") &&
                  !p29_has(g3i.json(), "\"graph3d_curve_count\":0"),
              "3D Graph implicit-surface intersection on cylinder");
        check(g3i.command("graph3d x^2+y^2") == Status::Ok &&
                  g3i.command("graph3d intersect imp z-1") == Status::Ok &&
                  p29_has(g3i.result(), "ON FUNCTION") &&
                  p29_has(g3i.result(), "SEGMENTS:") &&
                  !p29_has(g3i.json(), "\"graph3d_curve_count\":0") &&
                  g3i.command("graph3d intersect imp z-100") == Status::Ok &&
                  p29_has(g3i.result(), "NO INTERSECTION IN BOUNDED GRID"),
              "3D Graph implicit-surface intersection on heightfield with bounded no-hit");
        g3i.command("graph3d template plane"); g3i.command("graph3d intersect imp z-0.5");
        g3i.command("graph3d light rim"); g3i.command("graph3d shadow off");
        const std::string sessImp = g3i.session();
        Application g3i2(true);
        check(sessImp.rfind("SESSION 21 ", 0) == 0 && g3i2.restore_session(sessImp) &&
                  p29_has(g3i2.json(), "\"graph3d_light\":4") &&
                  p29_has(g3i2.json(), "\"graph3d_shadow\":false") &&
                  p29_has(g3i2.json(), "IMPLICIT INTERSECTION") &&
                  !p29_has(g3i2.json(), "\"graph3d_curve_count\":0"),
              "Session v19 persists lighting, shadow and implicit intersection");
    }

    // ---- Dyna auto/loop/speed, Financial solve-for/table/bond memo, Prob Sim settings (pass 14) ----
    {
        Application dyna(true);
        check(dyna.command("dyna 1 2 0 0 2 1") == Status::Ok &&
                  p29_has(dyna.json(), "\"dyna_current\":0") &&
                  dyna.command("dyna speed 2") == Status::Ok &&
                  p29_has(dyna.json(), "\"dyna_speed\":2") &&
                  dyna.command("dyna tick") == Status::Ok &&
                  p29_has(dyna.json(), "\"dyna_current\":2") &&
                  dyna.command("dyna loop off") == Status::Ok &&
                  p29_has(dyna.json(), "\"dyna_loop\":false") &&
                  dyna.command("dyna play") == Status::Ok &&
                  p29_has(dyna.json(), "\"dyna_playing\":true") &&
                  dyna.command("dyna stop") == Status::Ok &&
                  p29_has(dyna.json(), "\"dyna_playing\":false") &&
                  dyna.command("dyna speed 1") == Status::Ok &&
                  dyna.command("dyna loop on") == Status::Ok &&
                  dyna.command("dyna tick") == Status::Ok &&
                  p29_has(dyna.json(), "\"dyna_current\":0"),
              "Dyna auto-play/loop/speed/coefficient stepping");

        Application fin(true);
        check(fin.command("finance 0 1000 5 2") == Status::Ok &&
                  p29_has(fin.json(), "INTEREST = 100") &&
                  fin.command("finance solvefor 0 2000") == Status::Ok &&
                  p29_has(fin.json(), "SOLVED Principal") &&
                  p29_has(fin.json(), "1818.1818") &&
                  fin.command("finance solvefor 0 -1") == Status::Invalid,
              "Financial solve-for unknown with bounded bracket");
        check(fin.command("finance 3 1000 5 2 12") == Status::Ok &&
                  p29_has(fin.json(), "PAYMENT =") &&
                  fin.command("finance table 2") == Status::Ok &&
                  p29_has(fin.json(), "\"fin_tab\":3") &&
                  p29_has(fin.json(), "\"fin_table_page\":1") &&
                  fin.command("finance bond memo 1000 5 5 10") == Status::Ok &&
                  p29_has(fin.json(), "COUPONS = 20") &&
                  p29_has(fin.json(), "COUPON PERIOD DAYS = 182.5") &&
                  fin.command("finance coupon days 4") == Status::Ok &&
                  p29_has(fin.json(), "91.25"),
              "Financial amortization table, bond memo and coupon-day tool");

        Application ps(true);
        check(ps.command("probsim seed 42") == Status::Ok && p29_has(ps.json(), "\"prob_seed\":42") &&
                  ps.command("probsim bias 1") == Status::Ok &&
                  p29_has(ps.json(), "\"prob_params\":[1,6,10]") &&
                  ps.command("probsim refresh 3") == Status::Ok &&
                  p29_has(ps.json(), "\"prob_refresh\":3") &&
                  ps.command("probsim 0 200") == Status::Ok &&
                  p29_has(ps.json(), "\"prob_trials\":200") &&
                  p29_has(ps.json(), "\"prob_counts\":[200,0,0,0,0,0,0,0,0,0,0,0]") &&
                  ps.command("probsim tick") == Status::Ok &&
                  p29_has(ps.json(), "\"prob_counts\":[203,0,0,0,0,0,0,0,0,0,0,0]"),
              "Probability Sim bias/refresh/tick settings");
        ps.command("probsim bias 0.5"); ps.command("probsim seed 1234"); ps.command("probsim run");
        const std::string psA = ps.json();
        ps.command("probsim seed 1234"); ps.command("probsim run");
        check(ps.json() == psA, "Probability Sim seed makes runs reproducible");
        check(ps.command("probsim 1 60") == Status::Ok &&
                  ps.command("probsim outcomes 8") == Status::Ok &&
                  p29_has(ps.json(), "\"prob_bins\":8") &&
                  ps.command("probsim run") == Status::Ok &&
                  p29_has(ps.json(), "\"prob_counts\":["),
              "Probability Sim per-type outcomes setting");

        Application tstore(true);
        tstore.command("dyna 1 2 0 0 5 1"); tstore.command("dyna speed 3");
        tstore.command("dyna loop off"); tstore.command("dyna play");
        tstore.command("finance 3 1000 5 2 12"); tstore.command("finance table 2");
        tstore.command("probsim seed 99"); tstore.command("probsim bias 0.75");
        tstore.command("probsim refresh 4");
        const std::string sess12 = tstore.session();
        Application restored(true);
        check(sess12.rfind("SESSION 21 ", 0) == 0 && restored.restore_session(sess12) &&
                  p29_has(restored.json(), "\"dyna_speed\":3") &&
                  p29_has(restored.json(), "\"dyna_loop\":false") &&
                  p29_has(restored.json(), "\"dyna_playing\":true") &&
                  p29_has(restored.json(), "\"fin_tab\":3") &&
                  p29_has(restored.json(), "\"fin_table_page\":1") &&
                  p29_has(restored.json(), "\"fin_mode\":3") &&
                  p29_has(restored.json(), "\"prob_seed\":99") &&
                  p29_has(restored.json(), "\"prob_refresh\":4") &&
                  p29_has(restored.json(), "\"prob_params\":[0.75,6,10]"),
              "Session v19 persists Dyna, Financial and Prob Sim settings");
    }

    // ---- Database search/filter, editable weights/constants, My Drawer, spreadsheet export (pass 15) ----
    {
        Application db(true);
        check(db.command("db search carbon") == Status::Ok &&
                  p29_has(db.json(), "\"db_z\":6") &&
                  p29_has(db.json(), "\"db_search\":\"carbon\"") &&
                  db.command("db search clear") == Status::Ok &&
                  p29_has(db.json(), "\"db_search\":\"\"") &&
                  db.command("db search zzzz") == Status::Unavailable,
              "Database search/filter finds elements and clears");
        check(db.command("db search alkali") == Status::Ok &&
                  p29_has(db.json(), "\"db_z\":3") &&
                  db.command("db next") == Status::Ok &&
                  p29_has(db.json(), "\"db_z\":4") &&
                  db.command("db next -1") == Status::Ok &&
                  p29_has(db.json(), "\"db_z\":3"),
              "Database filtered next/previous match");
        check(db.command("db const 1") == Status::Ok &&
                  db.command("db search planck") == Status::Ok &&
                  p29_has(db.json(), "\"db_const_sel\":1") &&
                  db.command("db next") == Status::Ok &&
                  p29_has(db.json(), "\"db_const_sel\":2") &&
                  db.command("db filter clear") == Status::Ok &&
                  p29_has(db.json(), "\"db_search\":\"\""),
              "Database search filters physical constants and skips matches");
        check(db.command("database carbon") == Status::Ok &&
                  db.command("db weight 13.5") == Status::Ok &&
                  p29_has(db.json(), "\"db_weight_overrides\":[[6,13.5]]") &&
                  db.command("db store element A") == Status::Ok &&
                  db.command("calc A") == Status::Ok && db.result() == "13.5" &&
                  db.command("db weight reset") == Status::Ok &&
                  db.command("db store element A") == Status::Ok &&
                  db.command("calc A") == Status::Ok && p29_has(db.result(), "12.011"),
              "Database editable element atomic weight with reset");
        check(db.command("db const 0") == Status::Ok &&
                  db.command("db const set 3.5") == Status::Ok &&
                  p29_has(db.json(), "\"db_const_overrides\":[[0,3.5]]") &&
                  db.command("db store const B") == Status::Ok &&
                  db.command("calc B") == Status::Ok && db.result() == "3.5" &&
                  db.command("db const reset") == Status::Ok &&
                  db.command("db store const B") == Status::Ok &&
                  db.command("calc B") == Status::Ok && db.result() == "299792458",
              "Database editable physical constant value with reset");
        check(db.command("db weight -1") == Status::Blocked &&
                  db.command("db weight abc") == Status::Invalid,
              "Database rejects invalid weight edits");
        check(db.command("database carbon") == Status::Ok && db.command("db pin") == Status::Ok &&
                  db.command("db const 1") == Status::Ok && db.command("db pin") == Status::Ok &&
                  p29_has(db.json(), "\"db_drawer_count\":2") &&
                  p29_has(db.json(), "\"db_drawer\":[12,1001]") &&
                  db.command("db pin") == Status::Blocked &&
                  db.command("db drawer") == Status::Ok &&
                  p29_has(db.json(), "\"db_tab\":2") &&
                  db.command("db open 1") == Status::Ok &&
                  p29_has(db.json(), "\"db_z\":6") &&
                  p29_has(db.json(), "\"db_tab\":0") &&
                  db.command("db unpin") == Status::Ok &&
                  p29_has(db.json(), "\"db_drawer_count\":1"),
              "Database My Drawer pin/open/unpin and duplicate rejection");
        Application cap(true);
        bool capOk = true;
        for (int i = 0; i < 13; ++i) {
            const std::string symbol = element_by_index(i).symbol;
            if (cap.command("database " + symbol) != Status::Ok) { capOk = false; break; }
            const Status st = cap.command("db pin");
            if (i < 12 ? st != Status::Ok : st != Status::Blocked) { capOk = false; break; }
        }
        check(capOk && p29_has(cap.json(), "\"db_drawer_count\":12"),
              "Database My Drawer capacity limit 12");
        Application ex(true);
        check(ex.command("db export elements") == Status::Ok &&
                  p29_has(ex.json(), "\"page\":\"spreadsheet\"") &&
                  p29_has(ex.json(), "\"sheet_name\":\"PERIODIC\"") &&
                  p29_has(ex.json(), "\"sheet_cell_count\":595") &&
                  ex.command("sheet get B2") == Status::Ok && ex.result() == "H" &&
                  ex.command("sheet get C2") == Status::Ok && ex.result() == "Hydrogen",
              "Database exports periodic table to spreadsheet");
        check(ex.command("db export constants") == Status::Ok &&
                  p29_has(ex.json(), "\"sheet_name\":\"CONSTANTS\"") &&
                  p29_has(ex.json(), "\"sheet_cell_count\":144") &&
                  ex.command("sheet get B2") == Status::Ok &&
                  ex.result() == "speed of light in vacuum",
              "Database exports constants to spreadsheet");
        Application dbs(true);
        dbs.command("db search carbon"); dbs.command("db weight 13.5"); dbs.command("db pin");
        dbs.command("db const 1"); dbs.command("db const set 6.6e-34"); dbs.command("db pin");
        dbs.command("db drawer");
        const std::string sess13 = dbs.session();
        Application dbr(true);
        check(sess13.rfind("SESSION 21 ", 0) == 0 && dbr.restore_session(sess13) &&
                  p29_has(dbr.json(), "\"db_search\":\"carbon\"") &&
                  p29_has(dbr.json(), "\"db_tab\":2") &&
                  p29_has(dbr.json(), "\"db_const_sel\":1") &&
                  p29_has(dbr.json(), "\"db_drawer_sel\":1") &&
                  p29_has(dbr.json(), "\"db_weight_count\":1") &&
                  p29_has(dbr.json(), "\"db_const_count\":1") &&
                  p29_has(dbr.json(), "\"db_weight_overrides\":[[6,13.5]]") &&
                  p29_has(dbr.json(), "\"db_drawer\":[12,1001]") &&
                  dbr.command("db store element C") == Status::Ok &&
                  dbr.command("calc C") == Status::Ok && dbr.result() == "13.5" &&
                  dbr.command("db open 2") == Status::Ok &&
                  p29_has(dbr.json(), "\"db_tab\":1") &&
                  p29_has(dbr.json(), "\"db_const_sel\":1"),
              "Session v19 persists Database search, edits and My Drawer");
    }

    {
        Application pyrecl(true);
        check(pyrecl.command("python script print(sum(range(1, 101)))") == Status::Ok &&
                  pyrecl.command("python run") == Status::Ok && p29_has(pyrecl.json(), "5050"),
              "PyLite range sum uses bounded double arithmetic");
    }

    // ---- Geometry background crop/transform, multi-object keyframe tracks, session v14 (pass 16) ----
    {
        Application gimg(true);
        gimg.command("geom clear");
        std::string pgm = "memory save CROP.IMG IMG P2\\n4 4\\n255";
        for (int i = 0; i < 16; ++i) pgm += " " + std::to_string((i * 37) % 256);
        check(gimg.command(pgm) == Status::Ok && gimg.command("geom bg import CROP.IMG") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_crop\":[0,0,1,1]") &&
                  p29_has(gimg.json(), "\"geom_bg_rot\":0") &&
                  gimg.command("geom bg crop 0.25 0.25 0.75 0.75") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_crop\":[0.25,0.25,0.75,0.75]") &&
                  gimg.command("geom bg rotate 90") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_rot\":90") &&
                  gimg.command("geom bg flip h") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_flip_h\":true") &&
                  gimg.command("geom bg flip v") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_flip_v\":true") &&
                  gimg.command("geom bg rotate 180") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_rot\":180"),
              "Geometry background crop/rotate/flip transforms");
        check(gimg.command("geom bg crop 0.8 0.1 0.2 0.9") == Status::Invalid &&
                  gimg.command("geom bg crop 0 0 0.01 1") == Status::Invalid &&
                  gimg.command("geom bg rotate 45") == Status::Invalid &&
                  gimg.command("geom bg flip q") == Status::Invalid &&
                  gimg.command("geom bg crop reset") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_crop\":[0,0,1,1]") &&
                  gimg.command("geom bg transform reset") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_rot\":0") &&
                  p29_has(gimg.json(), "\"geom_bg_flip_h\":false") &&
                  p29_has(gimg.json(), "\"geom_bg_flip_v\":false"),
              "Geometry background transform bounds and reset");
        gimg.command("geom circle 0 0 2");
        gimg.command("geom bg crop 0.25 0.25 0.75 0.75");
        gimg.command("geom bg rotate 270");
        gimg.command("geom bg flip h");
        {
            Framebuffer b1, b2;
            b1.allocate(854, 480); b2.allocate(854, 480);
            gimg.command("geometry");
            gimg.render(b1); gimg.render(b2);
            bool same = true;
            for (int i = 0; i < 854 * 480; ++i) if (b1.data()[i] != b2.data()[i]) { same = false; break; }
            check(same, "Geometry transformed background renders deterministically");
        }
        check(gimg.command("geom bg clear") == Status::Ok &&
                  p29_has(gimg.json(), "\"geom_bg_crop\":[0,0,1,1]") &&
                  p29_has(gimg.json(), "\"geom_bg_rot\":0") &&
                  p29_has(gimg.json(), "\"geom_bg_flip_h\":false"),
              "Geometry background clear resets transform");

        Application gt(true);
        gt.command("geom clear");
        gt.command("geom point 0 0");
        gt.command("geom point 2 1");
        gt.command("geom point -2 -1");
        gt.command("geom point 3 2");
        gt.command("geom point 3 0");
        check(gt.command("geom track add 1 8 4 2") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_track_count\":1") &&
                  p29_has(gt.json(), "\"geom_tracks\":[[0,2,0,0]]") &&
                  gt.command("geom track add 2 8 -2 3") == Status::Ok &&
                  gt.command("geom track add 3 8 0 -2") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_track_count\":3") &&
                  gt.command("geom track key 1 4 2 1") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_tracks\":[[0,3,0,0],[1,2,0,0],[2,2,0,0]]") &&
                  gt.command("geom track key 1 2 3 1") == Status::Blocked &&
                  gt.command("geom track add 2 8 1 1") == Status::Invalid &&
                  gt.command("geom track add 1 7 1 1") == Status::Invalid &&
                  gt.command("geom track add 4 8 1 1") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_track_count\":4") &&
                  gt.command("geom track add 5 8 1 1") == Status::Blocked,
              "Geometry multi-object keyframe track add/key/capacity/bounds");
        check(gt.command("geom anim seek 4") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_anim\":[0,8,4,4,2]") &&
                  p29_has(gt.json(), "\"geom_tracks\":[[0,3,2,1],[1,2,-1,1.5],[2,2,0,-1],[3,2,0.5,0.5]]") &&
                  gt.command("geom select 1") == Status::Ok && gt.command("geom measure") == Status::Ok &&
                  p29_has(gt.result(), "(2, 1)") &&
                  gt.command("geom select 2") == Status::Ok && gt.command("geom measure") == Status::Ok &&
                  p29_has(gt.result(), "(1, 2.5)") &&
                  gt.command("geom select 3") == Status::Ok && gt.command("geom measure") == Status::Ok &&
                  p29_has(gt.result(), "(-2, -2)") &&
                  gt.command("geom select 4") == Status::Ok && gt.command("geom measure") == Status::Ok &&
                  p29_has(gt.result(), "(3.5, 2.5)"),
              "Geometry multi-object keyframe interpolation at shared timeline frame");
        check(gt.command("geom track add 5 8 1 1") == Status::Invalid &&
                  gt.command("geom track key 1 4 2 1") == Status::Invalid &&
                  gt.command("geom anim seek 8") == Status::Ok &&
                  gt.command("geom select 1") == Status::Ok && gt.command("geom measure") == Status::Ok &&
                  p29_has(gt.result(), "(4, 2)") &&
                  gt.command("geom select 2") == Status::Ok && gt.command("geom measure") == Status::Ok &&
                  p29_has(gt.result(), "(0, 4)") &&
                  gt.command("geom track select 2") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_track_sel\":1") &&
                  gt.command("geom track remove 4") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_track_count\":3") &&
                  gt.command("geom track clear") == Status::Ok &&
                  p29_has(gt.json(), "\"geom_track_count\":0") &&
                  p29_has(gt.json(), "\"geom_anim_active\":false"),
              "Geometry multi-track seek/edit-guard/select/remove/clear");

        Application gs(true);
        gs.command("geom clear");
        gs.command("geom point 0 0");
        gs.command("geom point 2 0");
        gs.command(pgm);
        gs.command("geom bg import CROP.IMG");
        gs.command("geom bg crop 0.25 0.25 0.75 0.75");
        gs.command("geom bg rotate 270");
        gs.command("geom bg flip v");
        gs.command("geom track add 1 8 4 0");
        gs.command("geom track add 2 8 0 4");
        gs.command("geom track key 2 4 2 4");
        gs.command("geom anim seek 4");
        const std::string sess14 = gs.session();
        Application gs2(true);
        check(sess14.rfind("SESSION 21 ", 0) == 0 && gs2.restore_session(sess14) &&
                  p29_has(gs2.json(), "\"geom_bg_crop\":[0.25,0.25,0.75,0.75]") &&
                  p29_has(gs2.json(), "\"geom_bg_rot\":270") &&
                  p29_has(gs2.json(), "\"geom_bg_flip_v\":true") &&
                  p29_has(gs2.json(), "\"geom_track_count\":2") &&
                  p29_has(gs2.json(), "\"geom_track_sel\":1") &&
                  p29_has(gs2.json(), "\"geom_tracks\":[[0,2,2,0],[1,3,2,4]]") &&
                  gs2.command("geom select 2") == Status::Ok &&
                  gs2.command("geom measure") == Status::Ok && p29_has(gs2.result(), "(4, 4)") &&
                  gs2.command("geom anim seek 8") == Status::Ok &&
                  gs2.command("geom measure") == Status::Ok && p29_has(gs2.result(), "(2, 4)"),
              "Session v19 persists background transform and multi-track keyframes");

        Application gl(true);
        gl.command("geom clear");
        gl.command("geom point 0 0");
        gl.command("geom animate 4 0 4");
        gl.command("geom anim tick 1");
        std::string legacy = gl.session();
        legacy.replace(0, 11, "SESSION 13 ");
        Application gl2(true);
        bool legacy_restored = false;
        for (int strip = 0; strip < 400 && !legacy_restored; ++strip) {
            {
                std::size_t end = legacy.size();
                while (end > 0 && (legacy[end - 1] == '\n' || legacy[end - 1] == '\r')) --end;
                std::size_t pos = end;
                while (pos > 0 && (legacy[pos - 1] == ' ' || legacy[pos - 1] == '\t')) --pos;
                while (pos > 0 && legacy[pos - 1] != ' ' && legacy[pos - 1] != '\t' && legacy[pos - 1] != '\n') --pos;
                legacy.resize(pos);
                legacy.push_back('\n');
            }
            Application probe(true);
            legacy_restored = probe.restore_session(legacy);
            if (legacy_restored) gl2 = probe;
        }
        check(legacy_restored &&
                  p29_has(gl2.json(), "\"geom_track_count\":1") &&
                  p29_has(gl2.json(), "\"geom_anim\":[0,4,1,4,0]") &&
                  gl2.command("geom anim tick 3") == Status::Ok &&
                  p29_has(gl2.json(), "\"geom_anim\":[0,4,4,4,0]") &&
                  gl2.command("geom measure") == Status::Ok && p29_has(gl2.result(), "(4, 0)"),
              "Session v13 animation converts into keyframe track");
    }

    // ---- Geometry arbitrary-angle/scale background resampling, session v15 (pass 17) ----
    {
        Application gw(true);
        gw.command("geom clear");
        std::string pgm = "memory save ANG.IMG IMG P2\\n4 4\\n255";
        for (int i = 0; i < 16; ++i) pgm += " " + std::to_string((i * 37) % 256);
        check(gw.command(pgm) == Status::Ok && gw.command("geom bg import ANG.IMG") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_angle\":0") &&
                  p29_has(gw.json(), "\"geom_bg_scale\":1") &&
                  gw.command("geom bg angle 37.5") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_angle\":37.5") &&
                  gw.command("geom bg scale 1.75") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_scale\":1.75") &&
                  gw.command("geom bg angle -45") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_angle\":-45") &&
                  gw.command("geom bg angle reset") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_angle\":0") &&
                  gw.command("geom bg scale reset") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_scale\":1"),
              "Geometry background arbitrary angle and scale controls");
        check(gw.command("geom bg angle 361") == Status::Invalid &&
                  gw.command("geom bg angle -361") == Status::Invalid &&
                  gw.command("geom bg angle nan") == Status::Invalid &&
                  gw.command("geom bg scale 0.1") == Status::Invalid &&
                  gw.command("geom bg scale 9") == Status::Invalid &&
                  gw.command("geom bg scale abc") == Status::Invalid &&
                  gw.command("geom bg angle 30") == Status::Ok &&
                  gw.command("geom bg scale 0.5") == Status::Ok &&
                  gw.command("geom bg crop 0.25 0.25 0.75 0.75") == Status::Ok &&
                  gw.command("geom bg rotate 90") == Status::Ok &&
                  gw.command("geom bg flip v") == Status::Ok &&
                  gw.command("geom bg transform reset") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_angle\":0") &&
                  p29_has(gw.json(), "\"geom_bg_scale\":1") &&
                  p29_has(gw.json(), "\"geom_bg_crop\":[0,0,1,1]") &&
                  p29_has(gw.json(), "\"geom_bg_rot\":0") &&
                  gw.command("geom bg clear") == Status::Ok &&
                  p29_has(gw.json(), "\"geom_bg_angle\":0") &&
                  p29_has(gw.json(), "\"geom_bg_scale\":1"),
              "Geometry background angle/scale bounds and reset");

        Application wr(true);
        wr.command("geom clear");
        wr.command(pgm);
        wr.command("geom bg import ANG.IMG");
        wr.command("geom bg imagegrid");
        wr.command("geom bg tone medium");
        wr.command("geom circle 0 0 2");
        Framebuffer b0, b1, b2;
        b0.allocate(854, 480); b1.allocate(854, 480); b2.allocate(854, 480);
        wr.command("geometry");
        wr.render(b0);
        wr.command("geom bg angle 33.5");
        wr.command("geom bg scale 1.5");
        wr.command("geom bg crop 0.1 0.1 0.9 0.9");
        wr.command("geom bg flip h");
        wr.render(b1); wr.render(b2);
        bool deterministic = true;
        int diffPixels = 0;
        for (int i = 0; i < 854 * 480; ++i) {
            if (b1.data()[i] != b2.data()[i]) deterministic = false;
            if (b1.data()[i] != b0.data()[i]) ++diffPixels;
        }
        check(deterministic && diffPixels > 500,
              "Geometry arbitrary angle/scale bilinear resampling renders deterministically");

        Application ws(true);
        ws.command("geom clear");
        ws.command(pgm);
        ws.command("geom bg import ANG.IMG");
        ws.command("geom bg crop 0.2 0.2 0.8 0.8");
        ws.command("geom bg angle 42.5");
        ws.command("geom bg scale 0.5");
        const std::string sess15 = ws.session();
        Application ws2(true);
        check(sess15.rfind("SESSION 21 ", 0) == 0 && ws2.restore_session(sess15) &&
                  p29_has(ws2.json(), "\"geom_bg_angle\":42.5") &&
                  p29_has(ws2.json(), "\"geom_bg_scale\":0.5") &&
                  p29_has(ws2.json(), "\"geom_bg_crop\":[0.2,0.2,0.8,0.8]"),
              "Session v19 persists arbitrary background angle and scale");
        std::string legacy14 = sess15;
        legacy14.replace(0, 11, "SESSION 14 ");
        Application ws14(true);
        bool legacy14_ok = false;
        for (int strip = 0; strip < 400 && !legacy14_ok; ++strip) {
            std::size_t end = legacy14.size();
            while (end > 0 && (legacy14[end - 1] == '\n' || legacy14[end - 1] == '\r')) --end;
            std::size_t pos = end;
            while (pos > 0 && (legacy14[pos - 1] == ' ' || legacy14[pos - 1] == '\t')) --pos;
            while (pos > 0 && legacy14[pos - 1] != ' ' && legacy14[pos - 1] != '\t' && legacy14[pos - 1] != '\n') --pos;
            legacy14.resize(pos);
            legacy14.push_back('\n');
            Application probe(true);
            legacy14_ok = probe.restore_session(legacy14);
            if (legacy14_ok) ws14 = probe;
        }
        check(legacy14_ok &&
                  p29_has(ws14.json(), "\"geom_bg_angle\":0") &&
                  p29_has(ws14.json(), "\"geom_bg_scale\":1") &&
                  p29_has(ws14.json(), "\"geom_bg_crop\":[0.2,0.2,0.8,0.8]"),
              "Session v14 restores with default angle/scale");
    }

    // ---- Geometry measurement-box icon suite (pass 18) ----
    {
        Application gi(true);
        gi.command("geom clear");
        gi.command("geom point 0 0");
        check(p29_has(gi.json(), "\"geom_measure_icons\":18") &&
                  p29_has(gi.json(), "\"geom_measure_icon_mask\":1"),
              "Geometry measurement-box icon palette coordinates mask");
        gi.command("geom segment -1 0 1 2");
        check(p29_has(gi.json(), "\"geom_measure_icon_mask\":7") &&
                  gi.command("geom label S") == Status::Ok &&
                  gi.command("geom expr x+1") == Status::Ok &&
                  p29_has(gi.json(), "\"geom_measure_icon_mask\":196615"),
              "Geometry measurement-box icon mask tracks length/slope/label/expression");
        gi.command("geom clear");
        gi.command("geom vector 0 0 1 1");
        check(p29_has(gi.json(), "\"geom_measure_icon_mask\":1031"),
              "Geometry measurement-box vector component icon mask");
        gi.command("geom clear");
        gi.command("geom circle 0 0 2");
        check(p29_has(gi.json(), "\"geom_measure_icon_mask\":353"),
              "Geometry measurement-box radius/circumference/area icon mask");
        gi.command("geom clear");
        gi.command("geom polygon 0 0 1 0 0 1");
        check(p29_has(gi.json(), "\"geom_measure_icon_mask\":384"),
              "Geometry measurement-box polygon perimeter/area icon mask");
        gi.command("geom clear");
        gi.command("geom stroke -2 0 -1 1 0 0");
        check(p29_has(gi.json(), "\"geom_measure_icon_mask\":3") &&
                  gi.command("geom measure") == Status::Ok && p29_has(gi.result(), "LENGTH"),
              "Geometry measurement-box stroke coordinate/length icon mask");
        {
            Framebuffer i1, i2;
            i1.allocate(854, 480); i2.allocate(854, 480);
            gi.command("geom clear");
            gi.command("geom circle 0 0 2");
            gi.command("geom label C");
            gi.command("geom select 1");
            gi.command("geometry");
            gi.render(i1); gi.render(i2);
            bool same = true;
            for (int i = 0; i < 854 * 480; ++i) if (i1.data()[i] != i2.data()[i]) { same = false; break; }
            check(same, "Geometry measurement-box icon palette renders deterministically");
        }
    }

    // ---- Geometry independent X/Y scale, shear, pan and math-helper reclamation (pass 19) ----
    {
        check(std::abs(expm1_calc(1e-6) - 1.0000005000001667e-6) < 1e-18 &&
                  std::abs(log1p_calc(1e-6) - 9.999995000003333e-7) < 1e-19 &&
                  std::abs(erfc_calc(1.0) - 0.15729920705028513) < 1e-12 &&
                  std::abs(erfc_calc(-1.0) - 1.8427007929497149) < 1e-12,
              "Compact expm1/log1p/erfc helpers preserve accuracy");

        Application gs(true);
        gs.command("geom clear");
        std::string pgm = "memory save XF.IMG IMG P2\\n4 4\\n255";
        for (int i = 0; i < 16; ++i) pgm += " " + std::to_string((i * 37) % 256);
        check(gs.command(pgm) == Status::Ok && gs.command("geom bg import XF.IMG") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_scale_x\":1") &&
                  p29_has(gs.json(), "\"geom_bg_scale_y\":1") &&
                  p29_has(gs.json(), "\"geom_bg_shear_x\":0") &&
                  p29_has(gs.json(), "\"geom_bg_pan_x\":0") &&
                  gs.command("geom bg scale 1.5 0.75") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_scale\":1.5") &&
                  p29_has(gs.json(), "\"geom_bg_scale_x\":1.5") &&
                  p29_has(gs.json(), "\"geom_bg_scale_y\":0.75") &&
                  gs.command("geom bg shear 0.25 -0.2") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_shear_x\":0.25") &&
                  p29_has(gs.json(), "\"geom_bg_shear_y\":-0.2") &&
                  gs.command("geom bg pan 0.1 -0.15") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_pan_x\":0.1") &&
                  p29_has(gs.json(), "\"geom_bg_pan_y\":-0.15") &&
                  gs.command("geom bg scale 2") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_scale_x\":2") &&
                  p29_has(gs.json(), "\"geom_bg_scale_y\":2") &&
                  gs.command("geom bg scale reset") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_scale_x\":1") &&
                  gs.command("geom bg shear reset") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_shear_x\":0") &&
                  gs.command("geom bg pan reset") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_pan_x\":0") &&
                  gs.command("geom bg scale 1.5 0.75") == Status::Ok &&
                  gs.command("geom bg shear 0.25 -0.2") == Status::Ok &&
                  gs.command("geom bg pan 0.1 -0.15") == Status::Ok &&
                  gs.command("geom bg transform reset") == Status::Ok &&
                  p29_has(gs.json(), "\"geom_bg_scale_x\":1") &&
                  p29_has(gs.json(), "\"geom_bg_scale_y\":1") &&
                  p29_has(gs.json(), "\"geom_bg_shear_x\":0") &&
                  p29_has(gs.json(), "\"geom_bg_shear_y\":0") &&
                  p29_has(gs.json(), "\"geom_bg_pan_x\":0") &&
                  p29_has(gs.json(), "\"geom_bg_pan_y\":0"),
              "Geometry background independent scale/shear/pan controls");
        check(gs.command("geom bg scale 0.1 1") == Status::Invalid &&
                  gs.command("geom bg scale 1 9") == Status::Invalid &&
                  gs.command("geom bg shear 1 1") == Status::Invalid &&
                  gs.command("geom bg shear 2 0") == Status::Invalid &&
                  gs.command("geom bg pan 0.5 1.1") == Status::Invalid &&
                  gs.command("geom bg pan 1.5") == Status::Invalid,
              "Geometry background scale/shear/pan bounds");
        gs.command("geom bg clear");

        Application gw(true);
        gw.command("geom clear");
        gw.command(pgm);
        gw.command("geom bg import XF.IMG");
        gw.command("geom bg imagegrid");
        gw.command("geom bg tone medium");
        gw.command("geom circle 0 0 2");
        Framebuffer b0, b1, b2;
        b0.allocate(854, 480); b1.allocate(854, 480); b2.allocate(854, 480);
        gw.command("geometry");
        gw.render(b0);
        gw.command("geom bg scale 1.6 0.7");
        gw.command("geom bg shear 0.25 -0.1");
        gw.command("geom bg pan 0.1 -0.1");
        gw.command("geom bg angle 18");
        gw.render(b1); gw.render(b2);
        bool deterministic = true;
        int diffPixels = 0;
        for (int i = 0; i < 854 * 480; ++i) {
            if (b1.data()[i] != b2.data()[i]) deterministic = false;
            if (b1.data()[i] != b0.data()[i]) ++diffPixels;
        }
        check(deterministic && diffPixels > 500,
              "Geometry independent scale/shear/pan bilinear resampling renders deterministically");

        Application ws(true);
        ws.command("geom clear");
        ws.command(pgm);
        ws.command("geom bg import XF.IMG");
        ws.command("geom bg crop 0.1 0.2 0.9 0.8");
        ws.command("geom bg angle 15");
        ws.command("geom bg scale 1.25 0.75");
        ws.command("geom bg shear 0.2 -0.15");
        ws.command("geom bg pan 0.05 -0.1");
        const std::string sess16 = ws.session();
        Application ws2(true);
        check(sess16.rfind("SESSION 21 ", 0) == 0 && ws2.restore_session(sess16) &&
                  p29_has(ws2.json(), "\"geom_bg_angle\":15") &&
                  p29_has(ws2.json(), "\"geom_bg_scale_x\":1.25") &&
                  p29_has(ws2.json(), "\"geom_bg_scale_y\":0.75") &&
                  p29_has(ws2.json(), "\"geom_bg_shear_x\":0.2") &&
                  p29_has(ws2.json(), "\"geom_bg_shear_y\":-0.15") &&
                  p29_has(ws2.json(), "\"geom_bg_pan_x\":0.05") &&
                  p29_has(ws2.json(), "\"geom_bg_pan_y\":-0.1") &&
                  p29_has(ws2.json(), "\"geom_bg_crop\":[0.1,0.2,0.9,0.8]"),
              "Session v19 persists independent scale/shear/pan transform");
        std::string legacy15 = sess16;
        legacy15.replace(0, 11, "SESSION 15 ");
        Application ws15(true);
        bool legacy15_ok = false;
        for (int strip = 0; strip < 400 && !legacy15_ok; ++strip) {
            std::size_t end = legacy15.size();
            while (end > 0 && (legacy15[end - 1] == '\n' || legacy15[end - 1] == '\r')) --end;
            std::size_t pos = end;
            while (pos > 0 && (legacy15[pos - 1] == ' ' || legacy15[pos - 1] == '\t')) --pos;
            while (pos > 0 && legacy15[pos - 1] != ' ' && legacy15[pos - 1] != '\t' && legacy15[pos - 1] != '\n') --pos;
            legacy15.resize(pos);
            legacy15.push_back('\n');
            Application probe(true);
            legacy15_ok = probe.restore_session(legacy15);
            if (legacy15_ok) ws15 = probe;
        }
        check(legacy15_ok &&
                  p29_has(ws15.json(), "\"geom_bg_angle\":15") &&
                  p29_has(ws15.json(), "\"geom_bg_scale_x\":1.25") &&
                  p29_has(ws15.json(), "\"geom_bg_scale_y\":1.25") &&
                  p29_has(ws15.json(), "\"geom_bg_shear_x\":0") &&
                  p29_has(ws15.json(), "\"geom_bg_pan_x\":0"),
              "Session v15 restores independent scale as uniform with zero shear/pan");
    }

    // ---- Geometry 16-bit and Adam7-interlaced PNG decoding (pass 20) ----
    {
        auto be32 = [](std::string &s, unsigned v) {
            s.push_back(static_cast<char>((v >> 24) & 255));
            s.push_back(static_cast<char>((v >> 16) & 255));
            s.push_back(static_cast<char>((v >> 8) & 255));
            s.push_back(static_cast<char>(v & 255));
        };
        auto addChunk = [&](std::string &png, const char *type, const std::string &data) {
            be32(png, static_cast<unsigned>(data.size()));
            png.append(type, 4);
            png += data;
            be32(png, 0);
        };
        auto toHex = [](const std::string &bin) {
            static const char hex[] = "0123456789abcdef";
            std::string out;
            out.reserve(bin.size() * 2);
            for (unsigned char c : bin) { out.push_back(hex[c >> 4]); out.push_back(hex[c & 15]); }
            return out;
        };
        auto makePng = [&](int pw, int ph, int depth, int ctype, int inter, const std::string &raw,
                           const std::string &plte = std::string()) {
            std::string png(1, static_cast<char>(0x89));
            png += "PNG\r\n\x1a\n";
            std::string ihdr;
            be32(ihdr, static_cast<unsigned>(pw)); be32(ihdr, static_cast<unsigned>(ph));
            ihdr.push_back(static_cast<char>(depth)); ihdr.push_back(static_cast<char>(ctype));
            ihdr.push_back(0); ihdr.push_back(0); ihdr.push_back(static_cast<char>(inter));
            addChunk(png, "IHDR", ihdr);
            if (!plte.empty()) addChunk(png, "PLTE", plte);
            std::string zlib;
            zlib.push_back(static_cast<char>(0x78)); zlib.push_back(static_cast<char>(0x01));
            zlib.push_back(static_cast<char>(0x01));
            const unsigned rawLen = static_cast<unsigned>(raw.size());
            zlib.push_back(static_cast<char>(rawLen & 255));
            zlib.push_back(static_cast<char>((rawLen >> 8) & 255));
            zlib.push_back(static_cast<char>((~rawLen) & 255));
            zlib.push_back(static_cast<char>(((~rawLen) >> 8) & 255));
            zlib += raw;
            unsigned a = 1, b = 0;
            for (unsigned char c : raw) { a = (a + c) % 65521; b = (b + a) % 65521; }
            be32(zlib, (b << 16) | a);
            addChunk(png, "IDAT", zlib);
            addChunk(png, "IEND", "");
            return png;
        };
        auto loadPng = [&](Application &app, const char *name, const std::string &png) {
            return app.command(std::string("memory savehex ") + name + " IMG " + toHex(png)) == Status::Ok &&
                   app.command(std::string("geom bg import ") + name) == Status::Ok;
        };

        std::string rgb16;
        for (int y = 0; y < 4; ++y) {
            rgb16.push_back(0);
            for (int x = 0; x < 4; ++x) {
                rgb16.push_back(static_cast<char>(10 + x * 5));
                rgb16.push_back(static_cast<char>(0xff));
                rgb16.push_back(static_cast<char>(20 + y * 5));
                rgb16.push_back(static_cast<char>(0xff));
                rgb16.push_back(static_cast<char>(30 + x * 4));
                rgb16.push_back(static_cast<char>(0xff));
            }
        }
        const std::string png16 = makePng(4, 4, 16, 2, 0, rgb16);
        Application g16(true);
        check(loadPng(g16, "RGB16.PNG", png16) &&
                  p29_has(g16.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(g16.json(), "\"geom_bg_name\":\"RGB16.PNG\""),
              "Geometry 16-bit RGB PNG import");
        {
            Framebuffer fb16;
            fb16.allocate(854, 480);
            g16.command("geometry");
            g16.render(fb16);
            check(fb16.data()[131 * 854 + 65] != 0xffff,
                  "Geometry 16-bit PNG uses high sample byte for luminance");
        }
        std::string gray16;
        for (int y = 0; y < 2; ++y) {
            gray16.push_back(0);
            for (int x = 0; x < 2; ++x) {
                gray16.push_back(static_cast<char>(x ? 255 : 0));
                gray16.push_back(static_cast<char>(x ? 0 : 255));
            }
        }
        Application gg16(true);
        check(loadPng(gg16, "GRAY16.PNG", makePng(2, 2, 16, 0, 0, gray16)) &&
                  p29_has(gg16.json(), "\"geom_bg_size\":[2,2]"),
              "Geometry 16-bit grayscale PNG import");
        std::string rgba16;
        for (int y = 0; y < 2; ++y) {
            rgba16.push_back(0);
            for (int x = 0; x < 2; ++x) {
                rgba16.push_back(static_cast<char>(200)); rgba16.push_back(static_cast<char>(0x11));
                rgba16.push_back(static_cast<char>(10)); rgba16.push_back(static_cast<char>(0x22));
                rgba16.push_back(static_cast<char>(20)); rgba16.push_back(static_cast<char>(0x33));
                rgba16.push_back(static_cast<char>(255)); rgba16.push_back(static_cast<char>(0x44));
            }
        }
        Application ga16(true);
        check(loadPng(ga16, "RGBA16.PNG", makePng(2, 2, 16, 6, 0, rgba16)) &&
                  p29_has(ga16.json(), "\"geom_bg_size\":[2,2]"),
              "Geometry 16-bit RGBA PNG import");

        auto pixelAt = [](int x, int y) {
            return std::array<unsigned char, 3>{
                static_cast<unsigned char>(20 + x * 50),
                static_cast<unsigned char>(30 + y * 40),
                static_cast<unsigned char>(180 - x * 25 - y * 15)};
        };
        std::string flatRaw;
        for (int y = 0; y < 4; ++y) {
            flatRaw.push_back(0);
            for (int x = 0; x < 4; ++x) {
                const auto p = pixelAt(x, y);
                flatRaw.push_back(static_cast<char>(p[0]));
                flatRaw.push_back(static_cast<char>(p[1]));
                flatRaw.push_back(static_cast<char>(p[2]));
            }
        }
        static const int pX[7] = {0, 4, 0, 2, 0, 1, 0};
        static const int pY[7] = {0, 0, 4, 0, 2, 0, 1};
        static const int pDX[7] = {8, 8, 4, 4, 2, 2, 1};
        static const int pDY[7] = {8, 8, 8, 4, 4, 2, 2};
        std::string adam7Raw;
        for (int p = 0; p < 7; ++p) {
            const int pw = 4 > pX[p] ? (4 - pX[p] + pDX[p] - 1) / pDX[p] : 0;
            const int ph = 4 > pY[p] ? (4 - pY[p] + pDY[p] - 1) / pDY[p] : 0;
            if (pw <= 0 || ph <= 0) continue;
            for (int py = 0; py < ph; ++py) {
                adam7Raw.push_back(0);
                for (int px = 0; px < pw; ++px) {
                    const auto pxv = pixelAt(pX[p] + px * pDX[p], pY[p] + py * pDY[p]);
                    adam7Raw.push_back(static_cast<char>(pxv[0]));
                    adam7Raw.push_back(static_cast<char>(pxv[1]));
                    adam7Raw.push_back(static_cast<char>(pxv[2]));
                }
            }
        }
        Application gflat(true), gadam(true);
        const bool flatOk = loadPng(gflat, "BG.PNG", makePng(4, 4, 8, 2, 0, flatRaw));
        const bool adamOk = loadPng(gadam, "BG.PNG", makePng(4, 4, 8, 2, 1, adam7Raw));
        check(flatOk && adamOk &&
                  p29_has(gadam.json(), "\"geom_bg_size\":[4,4]") &&
                  p29_has(gadam.json(), "\"geom_bg_name\":\"BG.PNG\""),
              "Geometry Adam7-interlaced PNG import");
        {
            Framebuffer f1, f2;
            f1.allocate(854, 480); f2.allocate(854, 480);
            gflat.command("geometry"); gadam.command("geometry");
            gflat.render(f1); gadam.render(f2);
            bool same = true;
            for (int i = 0; i < 854 * 480; ++i) if (f1.data()[i] != f2.data()[i]) { same = false; break; }
            check(same, "Geometry Adam7 PNG reconstructs identical pixels to non-interlaced PNG");
        }
        Application gbad(true);
        check(loadPng(gbad, "BAD16PAL.PNG", makePng(2, 2, 16, 3, 0, gray16, std::string(3 * 3, '\0'))) == false &&
                  loadPng(gbad, "BAD4RGB.PNG", makePng(2, 2, 4, 2, 0, std::string(4, '\0'))) == false &&
                  loadPng(gbad, "BADINT.PNG", makePng(2, 2, 8, 0, 2, std::string(6, '\0'))) == false &&
                  loadPng(gbad, "TRUNC7.PNG", makePng(4, 4, 8, 2, 1, adam7Raw.substr(0, adam7Raw.size() - 1))) == false &&
                  loadPng(gbad, "WIDE.PNG", makePng(65, 1, 8, 0, 0, std::string(66, '\0'))) == false,
              "Geometry malformed/oversize PNG variants rejected");
    }

    // ---- Geometry low-bit PNG (1/2/4-bit gray/indexed, Adam7) + math reclamation (pass 22) ----
    {
        check(std::abs(asin_calc(0.5) - 0.52359877559829887308) < 1e-12 &&
                  std::abs(acos_calc(-0.5) - 2.0943951023931954923) < 1e-12 &&
                  std::isnan(asin_calc(1.01)) && std::isnan(acos_calc(-1.01)) &&
                  std::abs(log10_calc(1000.0) - 3.0) < 1e-12 &&
                  pow_calc(-2.0, 3.0) == -8.0 && pow_calc(2.0, 10.0) == 1024.0 &&
                  std::abs(pow_calc(9.0, 0.5) - 3.0) < 1e-12 && std::isnan(pow_calc(-2.0, 0.5)),
              "Math helpers pow/asin/acos/log10 bounds and accuracy");
        auto be32 = [](std::string &s, unsigned v) {
            s.push_back(static_cast<char>((v >> 24) & 255));
            s.push_back(static_cast<char>((v >> 16) & 255));
            s.push_back(static_cast<char>((v >> 8) & 255));
            s.push_back(static_cast<char>(v & 255));
        };
        auto addChunk = [&](std::string &png, const char *type, const std::string &data) {
            be32(png, static_cast<unsigned>(data.size()));
            png.append(type, 4);
            png += data;
            be32(png, 0);
        };
        auto toHex = [](const std::string &bin) {
            static const char hex[] = "0123456789abcdef";
            std::string out;
            out.reserve(bin.size() * 2);
            for (unsigned char c : bin) { out.push_back(hex[c >> 4]); out.push_back(hex[c & 15]); }
            return out;
        };
        auto makePng = [&](int pw, int ph, int depth, int ctype, int inter, const std::string &raw,
                           const std::string &plte = std::string()) {
            std::string png(1, static_cast<char>(0x89));
            png += "PNG\r\n\x1a\n";
            std::string ihdr;
            be32(ihdr, static_cast<unsigned>(pw)); be32(ihdr, static_cast<unsigned>(ph));
            ihdr.push_back(static_cast<char>(depth)); ihdr.push_back(static_cast<char>(ctype));
            ihdr.push_back(0); ihdr.push_back(0); ihdr.push_back(static_cast<char>(inter));
            addChunk(png, "IHDR", ihdr);
            if (!plte.empty()) addChunk(png, "PLTE", plte);
            std::string zlib;
            zlib.push_back(static_cast<char>(0x78)); zlib.push_back(static_cast<char>(0x01));
            zlib.push_back(static_cast<char>(0x01));
            const unsigned rawLen = static_cast<unsigned>(raw.size());
            zlib.push_back(static_cast<char>(rawLen & 255));
            zlib.push_back(static_cast<char>((rawLen >> 8) & 255));
            zlib.push_back(static_cast<char>((~rawLen) & 255));
            zlib.push_back(static_cast<char>(((~rawLen) >> 8) & 255));
            zlib += raw;
            unsigned a = 1, b = 0;
            for (unsigned char c : raw) { a = (a + c) % 65521; b = (b + a) % 65521; }
            be32(zlib, (b << 16) | a);
            addChunk(png, "IDAT", zlib);
            addChunk(png, "IEND", "");
            return png;
        };
        auto loadPng = [&](Application &app, const char *name, const std::string &png) {
            return app.command(std::string("memory savehex ") + name + " IMG " + toHex(png)) == Status::Ok &&
                   app.command(std::string("geom bg import ") + name) == Status::Ok;
        };
        auto packRow = [](const std::vector<int> &vals, int depth) {
            std::string r((vals.size() * static_cast<std::size_t>(depth) + 7) / 8, '\0');
            for (std::size_t i = 0; i < vals.size(); ++i) {
                const int bit = static_cast<int>(i) * depth;
                const unsigned shift = static_cast<unsigned>(8 - depth - (bit & 7));
                r[static_cast<std::size_t>(bit >> 3)] = static_cast<char>(
                    (static_cast<unsigned char>(r[static_cast<std::size_t>(bit >> 3)]) |
                     (static_cast<unsigned>(vals[i]) << shift)) & 255);
            }
            return r;
        };
        auto renderSame = [](Application &a, Application &b) {
            // ---- Math parser/rounding reclamation + 3D Graph ray-marched self-shadow (pass 23) ----
    {
        char *end = nullptr;
        const double pv1 = parse_double_calc("  -12.5e-2xyz", &end);
        const bool pOk1 = std::abs(pv1 + 0.125) < 1e-15 && end && std::string(end) == "xyz";
        const double pv2 = parse_double_calc("000.0012300", &end);
        const bool pOk2 = std::abs(pv2 - 0.00123) < 1e-15 && end && *end == '\0';
        const double pv3 = parse_double_calc("1e400", &end);
        const double pv4 = parse_double_calc("1e-400", &end);
        const double pv5 = parse_double_calc("nope", &end);
        const bool pOk3 = std::isinf(pv3) && pv4 == 0.0 && pv5 == 0.0 && end && std::string(end) == "nope" &&
                          std::isinf(parse_double_calc("-inf", &end)) &&
                          std::isnan(parse_double_calc("NaN", &end));
        check(pOk1 && pOk2 && pOk3 && floor_calc(-1.25) == -2.0 && ceil_calc(-1.25) == -1.0 &&
                  trunc_calc(-1.75) == -1.0 && round_calc(2.5) == 3.0 && round_calc(-2.5) == -3.0 &&
                  floor_calc(2.75) == 2.0,
              "In-house decimal parser and floor/ceil/trunc/round helpers");

        Application gss(true);
        check(p29_has(gss.json(), "\"graph3d_self_shadow\":false") &&
                  gss.command("graph3d template saddle") == Status::Ok &&
                  gss.command("graph3d view iso") == Status::Ok &&
                  gss.command("graph3d style shade") == Status::Ok &&
                  gss.command("graph3d light directional") == Status::Ok &&
                  gss.command("graph3d selfshadow on") == Status::Ok &&
                  p29_has(gss.json(), "\"graph3d_self_shadow\":true") &&
                  gss.command("graph3d selfshadow maybe") == Status::Invalid &&
                  gss.command("graph3d selfshadow off") == Status::Ok &&
                  p29_has(gss.json(), "\"graph3d_self_shadow\":false"),
              "3D Graph ray-marched self-shadow control and bounds");

        Application gsa(true);
        gsa.command("graph3d x^2+y^2");
        gsa.command("graph3d view iso");
        gsa.command("graph3d style shade");
        gsa.command("graph3d light directional");
        gsa.command("graph3d shadow off");
        Framebuffer foff, fon, fon2;
        foff.allocate(854, 480); fon.allocate(854, 480); fon2.allocate(854, 480);
        gsa.render(foff);
        gsa.command("graph3d selfshadow on");
        gsa.render(fon);
        gsa.render(fon2);
        bool det = true;
        int diff = 0;
        for (int i = 0; i < 854 * 480; ++i) {
            if (fon.data()[i] != fon2.data()[i]) det = false;
            if (fon.data()[i] != foff.data()[i]) ++diff;
        }
        check(det && diff > 120,
              "3D Graph self-shadow darkens occluded heightfield regions deterministically");

        Application gsv(true);
        gsv.command("graph3d template saddle");
        gsv.command("graph3d view iso");
        gsv.command("graph3d style shade");
        gsv.command("graph3d texture rings");
        gsv.command("graph3d alpha 60");
        gsv.command("graph3d light rim");
        gsv.command("graph3d shadow off");
        gsv.command("graph3d selfshadow on");
        const std::string sess18 = gsv.session();
        Application gsv2(true);
        check(sess18.rfind("SESSION 21 ", 0) == 0 && gsv2.restore_session(sess18) &&
                  p29_has(gsv2.json(), "\"graph3d_self_shadow\":true") &&
                  p29_has(gsv2.json(), "\"graph3d_texture\":4") &&
                  p29_has(gsv2.json(), "\"graph3d_alpha\":60") &&
                  p29_has(gsv2.json(), "\"graph3d_light\":4") &&
                  p29_has(gsv2.json(), "\"graph3d_shadow\":false") &&
                  p29_has(gsv2.json(), "\"graph3d_style\":1"),
              "Session v19 persists 3D self-shadow with texture/opacity state");
        std::string legacy17 = sess18;
        legacy17.replace(0, 11, "SESSION 17 ");
        Application gsv17(true);
        bool legacy17_ok = false;
        for (int strip = 0; strip < 400 && !legacy17_ok; ++strip) {
            std::size_t e = legacy17.size();
            while (e > 0 && (legacy17[e - 1] == '\n' || legacy17[e - 1] == '\r')) --e;
            std::size_t pos = e;
            while (pos > 0 && (legacy17[pos - 1] == ' ' || legacy17[pos - 1] == '\t')) --pos;
            while (pos > 0 && legacy17[pos - 1] != ' ' && legacy17[pos - 1] != '\t' && legacy17[pos - 1] != '\n') --pos;
            legacy17.resize(pos);
            legacy17.push_back('\n');
            Application probe(true);
            legacy17_ok = probe.restore_session(legacy17);
            if (legacy17_ok) gsv17 = probe;
        }
        check(legacy17_ok &&
                  p29_has(gsv17.json(), "\"graph3d_self_shadow\":false") &&
                  p29_has(gsv17.json(), "\"graph3d_texture\":4") &&
                  p29_has(gsv17.json(), "\"graph3d_alpha\":60") &&
                  p29_has(gsv17.json(), "\"graph3d_light\":4") &&
                  p29_has(gsv17.json(), "\"graph3d_shadow\":false"),
              "Session v17 restores default self-shadow while retaining texture/opacity");
    }

    // ---- Geometry per-track easing / keyframe table / session v19 (pass 24) ----
    {
        Application ge(true);
        ge.command("geom clear");
        ge.command("geom point 0 0");
        ge.command("geom point 2 0");
        ge.command("geom point 3 1");
        check(ge.command("geom track add 1 8 4 2") == Status::Ok &&
                  ge.command("geom track add 2 8 0 4") == Status::Ok &&
                  ge.command("geom track add 3 8 2 -2") == Status::Ok &&
                  p29_has(ge.json(), "\"geom_track_easing\":[0,0,0]") &&
                  p29_has(ge.json(), "\"geom_keyframes\":[[[0,0,0],[8,4,2]],[[0,0,0],[8,0,4]],[[0,0,0],[8,2,-2]]]") &&
                  ge.command("geom track key 1 4 2 1") == Status::Ok &&
                  ge.command("geom track easing 1 ease-in") == Status::Ok &&
                  ge.command("geom track easing 2 out") == Status::Ok &&
                  ge.command("geom track easing 3 inout") == Status::Ok &&
                  p29_has(ge.json(), "\"geom_track_easing\":[1,2,3]") &&
                  p29_has(ge.json(), "\"geom_keyframes\":[[[0,0,0],[4,2,1],[8,4,2]],[[0,0,0],[8,0,4]],[[0,0,0],[8,2,-2]]]") &&
                  ge.command("geom track easing 1 bogus") == Status::Invalid &&
                  ge.command("geom track easing 5 in") == Status::Invalid &&
                  ge.command("geom track table 1") == Status::Ok &&
                  p29_has(ge.result(), "KEYFRAME TABLE T1 OBJ 1") &&
                  p29_has(ge.result(), "EASING EASE-IN") &&
                  p29_has(ge.result(), "F4 DX 2 DY 1"),
              "Geometry per-track easing and keyframe table controls");

        const bool pos2 = ge.command("geom anim seek 2") == Status::Ok &&
                          ge.command("geom select 1") == Status::Ok && ge.command("geom measure") == Status::Ok &&
                          p29_has(ge.result(), "(0.5, 0.25)") &&
                          ge.command("geom select 2") == Status::Ok && ge.command("geom measure") == Status::Ok &&
                          p29_has(ge.result(), "(2, 1.75)") &&
                          ge.command("geom select 3") == Status::Ok && ge.command("geom measure") == Status::Ok &&
                          p29_has(ge.result(), "(3.25, 0.75)");
        const bool pos4 = ge.command("geom anim seek 4") == Status::Ok &&
                          ge.command("geom select 1") == Status::Ok && ge.command("geom measure") == Status::Ok &&
                          p29_has(ge.result(), "(2, 1)") &&
                          ge.command("geom select 2") == Status::Ok && ge.command("geom measure") == Status::Ok &&
                          p29_has(ge.result(), "(2, 3)") &&
                          ge.command("geom select 3") == Status::Ok && ge.command("geom measure") == Status::Ok &&
                          p29_has(ge.result(), "(4, 0)");
        check(pos2 && pos4 &&
                  ge.command("geom anim seek 8") == Status::Ok &&
                  ge.command("geom track easing 2 step") == Status::Invalid &&
                  ge.command("geom anim seek 0") == Status::Ok &&
                  ge.command("geom track easing 2 step") == Status::Ok &&
                  ge.command("geom anim seek 4") == Status::Ok &&
                  ge.command("geom select 2") == Status::Ok && ge.command("geom measure") == Status::Ok &&
                  p29_has(ge.result(), "(2, 0)") &&
                  ge.command("geom anim seek 8") == Status::Ok &&
                  ge.command("geom measure") == Status::Ok && p29_has(ge.result(), "(2, 4)"),
              "Geometry ease-in/ease-out/ease-in-out and step interpolation values");

        Application gs(true);
        gs.command("geom clear");
        gs.command("geom point 0 0");
        gs.command("geom point 2 0");
        gs.command("geom track add 1 8 4 0");
        gs.command("geom track add 2 8 0 4");
        gs.command("geom track key 1 4 2 0");
        gs.command("geom track easing 1 inout");
        gs.command("geom track easing 2 out");
        const std::string sess19 = gs.session();
        Application gs2(true);
        const bool restored = sess19.rfind("SESSION 21 ", 0) == 0 && gs2.restore_session(sess19) &&
                              p29_has(gs2.json(), "\"geom_track_easing\":[3,2]") &&
                              p29_has(gs2.json(), "\"geom_keyframes\":[[[0,0,0],[4,2,0],[8,4,0]],[[0,0,0],[8,0,4]]]") &&
                              gs2.command("geom anim seek 1") == Status::Ok &&
                              gs2.command("geom select 1") == Status::Ok &&
                              gs2.command("geom measure") == Status::Ok &&
                              p29_has(gs2.result(), "(0.25, 0)") &&
                              gs2.command("geom select 2") == Status::Ok && gs2.command("geom measure") == Status::Ok &&
                              p29_has(gs2.result(), "(2, 0.9375)");
        check(restored, "Session v19 persists per-track easing and keyframes");

        std::string legacy18 = sess19;
        legacy18.replace(0, 11, "SESSION 18 ");
        Application gs18(true);
        bool legacy18_ok = false;
        for (int strip = 0; strip < 400 && !legacy18_ok; ++strip) {
            std::size_t end = legacy18.size();
            while (end > 0 && (legacy18[end - 1] == '\n' || legacy18[end - 1] == '\r')) --end;
            std::size_t pos = end;
            while (pos > 0 && (legacy18[pos - 1] == ' ' || legacy18[pos - 1] == '\t')) --pos;
            while (pos > 0 && legacy18[pos - 1] != ' ' && legacy18[pos - 1] != '\t' && legacy18[pos - 1] != '\n') --pos;
            legacy18.resize(pos);
            legacy18.push_back('\n');
            Application probe(true);
            legacy18_ok = probe.restore_session(legacy18);
            if (legacy18_ok) gs18 = probe;
        }
        check(legacy18_ok &&
                  p29_has(gs18.json(), "\"geom_track_easing\":[0,0]") &&
                  gs18.command("geom anim seek 1") == Status::Ok &&
                  gs18.command("geom select 1") == Status::Ok &&
                  gs18.command("geom measure") == Status::Ok &&
                  p29_has(gs18.result(), "(0.5, 0)"),
              "Session v18 restores with default linear easing");
    }

    Framebuffer fa, fb;
            fa.allocate(854, 480); fb.allocate(854, 480);
            a.command("geometry"); b.command("geometry");
            a.render(fa); b.render(fb);
            for (int i = 0; i < 854 * 480; ++i) if (fa.data()[i] != fb.data()[i]) return false;
            return true;
        };

        const std::string pal4 = std::string("\0\0\0\xff\0\0\0\xff\0\0\0\xff", 12);
        static const int idx4[4][4] = {{0, 1, 2, 3}, {1, 2, 3, 0}, {2, 3, 0, 1}, {3, 0, 1, 2}};
        std::string rawIndexed4, rawRgb8;
        for (int y = 0; y < 4; ++y) {
            std::vector<int> row(idx4[y], idx4[y] + 4);
            rawIndexed4.push_back(0);
            rawIndexed4 += packRow(row, 4);
            rawRgb8.push_back(0);
            for (int x = 0; x < 4; ++x) {
                for (int c = 0; c < 3; ++c)
                    rawRgb8.push_back(idx4[y][x] == c + 1 ? static_cast<char>(255) : static_cast<char>(0));
            }
        }
        Application gi4(true), grgb8(true);
        const std::string pngI4 = makePng(4, 4, 4, 3, 0, rawIndexed4, pal4);
        check(loadPng(gi4, "BG.PNG", pngI4) &&
                  loadPng(grgb8, "BG.PNG", makePng(4, 4, 8, 2, 0, rawRgb8)) &&
                  p29_has(gi4.json(), "\"geom_bg_size\":[4,4]") &&
                  renderSame(gi4, grgb8),
              "Geometry 4-bit indexed PNG decodes to equivalent RGB8 background");

        std::string rawGray4, rawGray8;
        for (int y = 0; y < 4; ++y) {
            std::vector<int> row;
            rawGray4.push_back(0); rawGray8.push_back(0);
            for (int x = 0; x < 4; ++x) {
                const int v = y * 4 + x;
                row.push_back(v);
                rawGray8.push_back(static_cast<char>(v * 17));
            }
            rawGray4 += packRow(row, 4);
        }
        Application gg4(true), gg8(true);
        check(loadPng(gg4, "BG.PNG", makePng(4, 4, 4, 0, 0, rawGray4)) &&
                  loadPng(gg8, "BG.PNG", makePng(4, 4, 8, 0, 0, rawGray8)) &&
                  p29_has(gg4.json(), "\"geom_bg_size\":[4,4]") &&
                  renderSame(gg4, gg8),
              "Geometry 4-bit grayscale PNG decodes to equivalent 8-bit background");

        std::string rawGray1, rawGray1_8;
        for (int y = 0; y < 4; ++y) {
            std::vector<int> row;
            rawGray1.push_back(0); rawGray1_8.push_back(0);
            for (int x = 0; x < 4; ++x) {
                const int v = (x + y) & 1;
                row.push_back(v);
                rawGray1_8.push_back(static_cast<char>(v ? 255 : 0));
            }
            rawGray1 += packRow(row, 1);
        }
        Application gg1(true), gg1_8(true);
        check(loadPng(gg1, "BG.PNG", makePng(4, 4, 1, 0, 0, rawGray1)) &&
                  loadPng(gg1_8, "BG.PNG", makePng(4, 4, 8, 0, 0, rawGray1_8)) &&
                  p29_has(gg1.json(), "\"geom_bg_size\":[4,4]") &&
                  renderSame(gg1, gg1_8),
              "Geometry 1-bit grayscale PNG decodes to equivalent 8-bit background");

        auto idxAt = [](int x, int y) { return (x * 3 + y * 5 + (x ^ y)) & 3; };
        std::string rawIndexed2, rawAdam2;
        for (int y = 0; y < 5; ++y) {
            std::vector<int> row;
            rawIndexed2.push_back(0);
            for (int x = 0; x < 5; ++x) row.push_back(idxAt(x, y));
            rawIndexed2 += packRow(row, 2);
        }
        static const int pX[7] = {0, 4, 0, 2, 0, 1, 0};
        static const int pY[7] = {0, 0, 4, 0, 2, 0, 1};
        static const int pDX[7] = {8, 8, 4, 4, 2, 2, 1};
        static const int pDY[7] = {8, 8, 8, 4, 4, 2, 2};
        for (int p = 0; p < 7; ++p) {
            const int pw = 5 > pX[p] ? (5 - pX[p] + pDX[p] - 1) / pDX[p] : 0;
            const int ph = 5 > pY[p] ? (5 - pY[p] + pDY[p] - 1) / pDY[p] : 0;
            if (pw <= 0 || ph <= 0) continue;
            for (int py = 0; py < ph; ++py) {
                std::vector<int> row;
                for (int px = 0; px < pw; ++px)
                    row.push_back(idxAt(pX[p] + px * pDX[p], pY[p] + py * pDY[p]));
                rawAdam2.push_back(0);
                rawAdam2 += packRow(row, 2);
            }
        }
        Application gi2(true), gadam2(true);
        check(loadPng(gi2, "BG.PNG", makePng(5, 5, 2, 3, 0, rawIndexed2, pal4)) &&
                  loadPng(gadam2, "BG.PNG", makePng(5, 5, 2, 3, 1, rawAdam2, pal4)) &&
                  p29_has(gadam2.json(), "\"geom_bg_size\":[5,5]") &&
                  renderSame(gi2, gadam2),
              "Geometry 2-bit indexed Adam7 PNG matches non-interlaced background");

        Application gsess(true);
        const bool sLoad = loadPng(gsess, "SESSION4.PNG", pngI4);
        gsess.command("geom bg imagegrid");
        gsess.command("geom bg angle 17");
        gsess.command("geom bg scale 1.2 0.8");
        const std::string sess22 = gsess.session();
        Application gsess2(true);
        const bool sessOk = sLoad && sess22.rfind("SESSION 21 ", 0) == 0 &&
                            gsess2.restore_session(sess22) &&
                            p29_has(gsess2.json(), "\"geom_bg_size\":[4,4]") &&
                            p29_has(gsess2.json(), "\"geom_bg_name\":\"SESSION4.PNG\"") &&
                            p29_has(gsess2.json(), "\"geom_bg_angle\":17");
        gsess.command("geom bg imagegrid");
        gsess2.command("geom bg imagegrid");
        check(sessOk && renderSame(gsess, gsess2),
              "Session v19 preserves low-bit PNG decoded background pixels and transforms");

        Application gbadlow(true);
        std::string oneEntryPal(3, '\0');
        std::string badIdxRaw;
        badIdxRaw.push_back(0); badIdxRaw.push_back(static_cast<char>(0x3f));
        badIdxRaw.push_back(0); badIdxRaw.push_back(0);
        check(loadPng(gbadlow, "BADRGB4.PNG", makePng(2, 2, 4, 2, 0, std::string(4, '\0'))) == false &&
                  loadPng(gbadlow, "BADIDX.PNG", makePng(2, 2, 4, 3, 0, badIdxRaw, oneEntryPal)) == false &&
                  loadPng(gbadlow, "BADTRUNC.PNG", makePng(2, 2, 4, 0, 0, std::string(3, '\0'))) == false &&
                  loadPng(gbadlow, "BADNOPAL.PNG", makePng(2, 2, 1, 3, 0, std::string(4, '\0'))) == false &&
                  loadPng(gbadlow, "BAD3BIT.PNG", makePng(2, 2, 3, 0, 0, std::string(4, '\0'))) == false,
              "Geometry malformed low-bit PNG variants rejected");
    }

    // ---- 3D Graph procedural textures and transparency (pass 21) ----
    {
        Application gt(true);
        gt.command("graph3d template sphere");
        gt.command("graph3d view iso");
        gt.command("graph3d style shade");
        check(p29_has(gt.json(), "\"graph3d_texture\":0") &&
                  p29_has(gt.json(), "\"graph3d_alpha\":100") &&
                  gt.command("graph3d texture checker") == Status::Ok &&
                  p29_has(gt.json(), "\"graph3d_texture\":1") &&
                  gt.command("graph3d texture stripes") == Status::Ok &&
                  p29_has(gt.json(), "\"graph3d_texture\":2") &&
                  gt.command("graph3d texture bands") == Status::Ok &&
                  p29_has(gt.json(), "\"graph3d_texture\":3") &&
                  gt.command("graph3d texture rings") == Status::Ok &&
                  p29_has(gt.json(), "\"graph3d_texture\":4") &&
                  gt.command("graph3d alpha 55") == Status::Ok &&
                  p29_has(gt.json(), "\"graph3d_alpha\":55") &&
                  gt.command("graph3d transparent off") == Status::Ok &&
                  p29_has(gt.json(), "\"graph3d_alpha\":100") &&
                  gt.command("graph3d transparent on") == Status::Ok &&
                  p29_has(gt.json(), "\"graph3d_alpha\":45") &&
                  gt.command("graph3d transparent off") == Status::Ok,
              "3D Graph texture modes and opacity controls");
        check(gt.command("graph3d texture bogus") == Status::Invalid &&
                  gt.command("graph3d alpha 9") == Status::Invalid &&
                  gt.command("graph3d alpha 101") == Status::Invalid &&
                  gt.command("graph3d transparent maybe") == Status::Invalid,
              "3D Graph texture/opacity bounds");
        gt.command("graph3d alpha 100");
        gt.command("graph3d texture none");
        Framebuffer opaque, textured, translucent, translucent2;
        opaque.allocate(854, 480); textured.allocate(854, 480);
        translucent.allocate(854, 480); translucent2.allocate(854, 480);
        gt.render(opaque);
        gt.command("graph3d texture checker");
        gt.render(textured);
        gt.command("graph3d alpha 45");
        gt.render(translucent);
        gt.render(translucent2);
        bool det = true;
        int texDiff = 0, alphaDiff = 0;
        for (int i = 0; i < 854 * 480; ++i) {
            if (translucent.data()[i] != translucent2.data()[i]) det = false;
            if (textured.data()[i] != opaque.data()[i]) ++texDiff;
            if (translucent.data()[i] != textured.data()[i]) ++alphaDiff;
        }
        check(det && texDiff > 300 && alphaDiff > 300,
              "3D Graph texture and alpha blending change shaded frame deterministically");

        Application gst(true);
        gst.command("graph3d template saddle");
        gst.command("graph3d view iso");
        gst.command("graph3d style shade");
        gst.command("graph3d texture rings");
        gst.command("graph3d alpha 60");
        gst.command("graph3d light rim");
        gst.command("graph3d shadow off");
        const std::string sess17 = gst.session();
        Application gst2(true);
        check(sess17.rfind("SESSION 21 ", 0) == 0 && gst2.restore_session(sess17) &&
                  p29_has(gst2.json(), "\"graph3d_texture\":4") &&
                  p29_has(gst2.json(), "\"graph3d_alpha\":60") &&
                  p29_has(gst2.json(), "\"graph3d_light\":4") &&
                  p29_has(gst2.json(), "\"graph3d_shadow\":false") &&
                  p29_has(gst2.json(), "\"graph3d_style\":1"),
              "Session v19 persists 3D texture and opacity state");
        std::string legacy16 = sess17;
        legacy16.replace(0, 11, "SESSION 16 ");
        Application gst16(true);
        bool legacy16_ok = false;
        for (int strip = 0; strip < 400 && !legacy16_ok; ++strip) {
            std::size_t end = legacy16.size();
            while (end > 0 && (legacy16[end - 1] == '\n' || legacy16[end - 1] == '\r')) --end;
            std::size_t pos = end;
            while (pos > 0 && (legacy16[pos - 1] == ' ' || legacy16[pos - 1] == '\t')) --pos;
            while (pos > 0 && legacy16[pos - 1] != ' ' && legacy16[pos - 1] != '\t' && legacy16[pos - 1] != '\n') --pos;
            legacy16.resize(pos);
            legacy16.push_back('\n');
            Application probe(true);
            legacy16_ok = probe.restore_session(legacy16);
            if (legacy16_ok) gst16 = probe;
        }
        check(legacy16_ok &&
                  p29_has(gst16.json(), "\"graph3d_texture\":0") &&
                  p29_has(gst16.json(), "\"graph3d_alpha\":100") &&
                  p29_has(gst16.json(), "\"graph3d_light\":4") &&
                  p29_has(gst16.json(), "\"graph3d_shadow\":false"),
              "Session v16 restores default 3D texture/opacity");
    }

    Framebuffer fa, fb;
    fa.allocate(854, 480); fb.allocate(854, 480);
    for (const char *page : {"conic", "recursion", "geometry", "spreadsheet"}) {
        if (std::string(page) == "conic") extras.command("conic solve");
        if (std::string(page) == "recursion") extras.command("rec graph");
        if (std::string(page) == "geometry") extras.command("geometry");
        if (std::string(page) == "spreadsheet") { extras.command("sheet demo"); extras.command("memory storage"); }
        extras.render(fa); extras.render(fb);
        bool same = true;
        for (int i = 0; i < 854 * 480; ++i) if (fa.data()[i] != fb.data()[i]) { same = false; break; }
        check(same, "deterministic updated page render");
    }
    extras.command("memory storage");
    check(p29_has(extras.json(), "\"memory_tab\":2") && p29_has(extras.json(), "\"modal_open\":true"),
          "Memory Storage manager modal opens");

    // ---- Python file manager / bounds ----
    Application pyapp(true);
    check(pyapp.command("python script print(6*7)") == Status::Ok && pyapp.command("python run") == Status::Ok &&
              pyapp.command("python save TESTPY") == Status::Ok && p29_has(pyapp.json(), "TESTPY.PY") &&
              pyapp.command("python new") == Status::Ok && pyapp.command("python open TESTPY") == Status::Ok &&
              pyapp.command("python run") == Status::Ok && p29_has(pyapp.json(), "42") &&
              pyapp.command("python delete TESTPY") == Status::Ok, "Python file save/open/run/delete");
    std::string longLine = "python script print(\"";
    longLine += std::string(260, 'x') + "\")";
    check(pyapp.command(longLine) == Status::Invalid, "Python 255-char line limit");

    // ---- Statistics extended tests ----
    Application st(true);
    for (int i = 0; i < 5; ++i) {
        st.command("list add 1 " + std::to_string(i + 1));
        st.command("list add 2 " + std::to_string(i + 2));
    }
    check(st.command("ztest2") == Status::Ok && p29_has(st.json(), "2-SAMPLE Z TEST") &&
              p29_has(st.json(), "Z = -1"), "Statistics two-sample Z-test");
    check(st.command("ttest2") == Status::Ok && p29_has(st.json(), "2-SAMPLE t TEST") &&
              p29_has(st.json(), "DF = 8") && p29_has(st.json(), "t = -1"), "Statistics pooled two-sample t-test");
    check(st.command("ftest") == Status::Ok && p29_has(st.json(), "2-SAMPLE F TEST") &&
              p29_has(st.json(), "F = 1"), "Statistics F-test");
    check(st.command("tint 95") == Status::Ok && p29_has(st.json(), "t CONFIDENCE INTERVAL 95%") &&
              p29_has(st.json(), "DF = 4"), "Statistics t confidence interval");
    check(st.command("zprop 50 100 40 100") == Status::Ok && p29_has(st.json(), "2-PROPORTION Z TEST") &&
              p29_has(st.json(), "P1 = 0.5"), "Statistics two-proportion Z-test");
    st.command("list clear 1"); st.command("list clear 2");
    for (const char *v : {"10", "20", "30"}) st.command(std::string("list add 1 ") + v);
    for (const char *v : {"20", "20", "20"}) st.command(std::string("list add 2 ") + v);
    check(st.command("chigof") == Status::Ok && p29_has(st.json(), "CHI-SQUARE GOODNESS-OF-FIT") &&
              p29_has(st.json(), "CHI2 = 10") && p29_has(st.json(), "DF = 2"), "Statistics chi-square GOF");
    check(st.command("chi2way 2 2 10 20 30 40") == Status::Ok && p29_has(st.json(), "CHI-SQUARE TWO-WAY TEST") &&
              p29_has(st.json(), "CHI2 = 0.79365079"), "Statistics chi-square two-way");
    st.command("list clear 1"); st.command("list clear 2"); st.command("list clear 3");
    for (const char *v : {"1", "2", "3"}) st.command(std::string("list add 1 ") + v);
    for (const char *v : {"2", "3", "4"}) st.command(std::string("list add 2 ") + v);
    for (const char *v : {"3", "4", "5"}) st.command(std::string("list add 3 ") + v);
    check(st.command("anova1 3") == Status::Ok && p29_has(st.json(), "ONE-WAY ANOVA (3 LISTS)") &&
              p29_has(st.json(), "BETWEEN") && p29_has(st.json(), "TOTAL"), "Statistics one-way ANOVA");
    st.command("list clear 1"); st.command("list clear 2");
    for (const char *v : {"1", "2", "3", "4", "5"}) st.command(std::string("list add 1 ") + v);
    for (const char *v : {"2.1", "3.9", "6.2", "7.9", "10.1"}) st.command(std::string("list add 2 ") + v);
    check(st.command("linttest") == Status::Ok && p29_has(st.json(), "LINEAR REGRESSION t TEST") &&
              p29_has(st.json(), "DF = 3"), "Statistics linear regression t-test");

    // ---- Regression model extension (pure module) ----
    {
        const double xs[5] = {1, 2, 3, 4, 5};
        double yc[5], yq[5], ys[9], yl[9], yb[4];
        for (int i = 0; i < 5; ++i) {
            const double x = xs[i];
            yc[i] = 1 + 2 * x + 3 * x * x + 4 * x * x * x;
            yq[i] = 1 + 2 * x + 3 * x * x + 4 * x * x * x + 0.5 * x * x * x * x;
        }
        const double xb[4] = {0, 1, 2, 3};
        for (int i = 0; i < 4; ++i) yb[i] = 2 * std::pow(3.0, xb[i]);
        const double sx[9] = {0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4};
        for (int i = 0; i < 9; ++i) {
            ys[i] = 2 * std::sin(1.5 * sx[i] + 0.4) + 1;
            yl[i] = 10 / (1 + 2 * std::exp(-1.2 * sx[i]));
        }
        auto rc = regression_fit(RegressionModel::Cubic, xs, yc, 5);
        auto rq = regression_fit(RegressionModel::Quartic, xs, yq, 5);
        check(rc.ok && p29_has(rc.equation, "x^3") && std::abs(rc.a - 1) < 1e-6 &&
                  std::abs(rc.d - 4) < 1e-5 && rc.r2 > 0.9999, "Cubic regression fit");
        check(rq.ok && p29_has(rq.equation, "x^4") && std::abs(rq.e - 0.5) < 1e-5, "Quartic regression fit");
        const double ym[5] = {5, 8, 11, 14, 17};
        auto rm = regression_fit(RegressionModel::MedMed, xs, ym, 5);
        check(rm.ok && std::abs(rm.b - 3) < 1e-6 && std::abs(rm.a - 2) < 1e-6 &&
                  p29_has(rm.equation, "y = "), "Median-median regression");
        auto rs = regression_fit(RegressionModel::Sinusoidal, sx, ys, 9);
        check(rs.ok && std::abs(rs.b - 1.5) < 1e-3 && std::abs(rs.a - 2) < 1e-3 &&
                  std::abs(rs.d - 1) < 1e-3, "Sinusoidal regression fit");
        auto rl = regression_fit(RegressionModel::Logistic, sx, yl, 9);
        check(rl.ok && std::abs(rl.a - 10) < 1e-2 && std::abs(rl.b - 2) < 1e-2 &&
                  std::abs(rl.c - 1.2) < 1e-2, "Logistic regression fit");
        auto rb = regression_fit(RegressionModel::ExponentialBase, xb, yb, 4);
        check(rb.ok && std::abs(rb.a - 2) < 1e-6 && std::abs(rb.b - 3) < 1e-6, "Exponential base regression fit");
    }
    {
        Application rg(true);
        for (int i = 0; i < 5; ++i) {
            rg.command("list add 1 " + std::to_string(i + 1));
            rg.command("list add 2 " + std::to_string(1 + 2 * (i + 1) + 3 * (i + 1) * (i + 1)));
        }
        check(rg.command("stats 2var 1") == Status::Ok && p29_has(rg.json(), "\"stats_reg_model\":1") &&
                  p29_has(rg.json(), "x^2"), "Statistics quadratic regression command index");
        check(rg.command("stats 2var 8") == Status::Ok && p29_has(rg.json(), "sin("),
              "Statistics sinusoidal regression command");
    }

    // ---- Statistics list files / sub-names / graph suite / two-way ANOVA / save+residual ----
    {
        Application fs(true);
        for (const char *v : {"1", "2", "3"}) fs.command(std::string("list add 1 ") + v);
        check(fs.command("stats subname 1 Temp") == Status::Ok && p29_has(fs.json(), "Temp"),
              "Statistics list sub-name");
        check(fs.command("stats file 2") == Status::Ok && p29_has(fs.json(), "\"stats_list_file\":1") &&
                  p29_has(fs.json(), "\"stats_count\":0"), "Statistics switch list file clears active lists");
        fs.command("list add 1 10");
        check(fs.command("list add 1 20") == Status::Ok && p29_has(fs.json(), "\"stats_count\":2"),
              "Statistics second list file stores separate data");
        check(fs.command("stats file 1") == Status::Ok && p29_has(fs.json(), "\"stats_count\":3") &&
                  p29_has(fs.json(), "Temp"), "Statistics list file restores previous data");
        fs.command("list clear 1");
        for (const char *v : {"1", "2", "3", "4", "5", "6", "7", "8"}) fs.command(std::string("list add 1 ") + v);
        bool graphsOk = true;
        for (const char *g : {"box", "histogram", "broken", "pie", "bar", "npp", "ndc", "scatter", "xyline"}) {
            if (fs.command(std::string("stats graph ") + g) != Status::Ok || !p29_has(fs.json(), "\"stats_tab\":2"))
                graphsOk = false;
        }
        check(graphsOk, "Statistics 1-variable and 2-variable graph selection");
        fs.command("list clear 2");
        for (const char *v : {"1", "4", "9", "16", "25", "36", "49", "64"}) fs.command(std::string("list add 2 ") + v);
        fs.command("stats graph histogram");
        fs.command("list clear 3");
        for (const char *v : {"1", "2", "2", "3", "4", "5", "6", "7"}) fs.command(std::string("list add 3 ") + v);
        check(fs.command("stats file 3") == Status::Ok && fs.command("list clear 1") == Status::Ok &&
                  fs.command("list add 1 1") == Status::Ok, "Statistics prepare ANOVA file");
        fs.command("stats file 1");
        fs.command("list clear 3");
        // Restore enough data in List1 for two-way ANOVA and save/residual operations.
        fs.command("list clear 1");
        for (const char *v : {"1", "2", "2", "3", "4", "5", "6", "7"}) fs.command(std::string("list add 1 ") + v);
        check(fs.command("anova2 2 2 2") == Status::Ok && p29_has(fs.json(), "TWO-WAY ANOVA (2 X 2 X 2)") &&
                  p29_has(fs.json(), "AB") && p29_has(fs.json(), "ERR"), "Statistics two-way ANOVA");
        fs.command("list clear 1"); fs.command("list clear 2");
        for (int i = 1; i <= 5; ++i) {
            fs.command("list add 1 " + std::to_string(i));
            fs.command("list add 2 " + std::to_string(1 + 2 * i));
        }
        check(fs.command("stats savefunc 2") == Status::Ok && p29_has(fs.json(), "\"expression\":\"1+2*x\""),
              "Statistics save regression function");
        check(fs.command("stats residual 3") == Status::Ok && p29_has(fs.json(), "Residuals stored in List 3"),
              "Statistics save residuals in list");
        Framebuffer sf1, sf2;
        sf1.allocate(854, 480); sf2.allocate(854, 480);
        bool statsRenderOk = true;
        for (const char *g : {"box", "histogram", "broken", "pie", "bar", "npp", "ndc", "scatter", "xyline"}) {
            fs.command(std::string("stats graph ") + g);
            fs.render(sf1); fs.render(sf2);
            for (int i = 0; i < 854 * 480; ++i) if (sf1.data()[i] != sf2.data()[i]) { statsRenderOk = false; break; }
            if (!statsRenderOk) break;
        }
        check(statsRenderOk, "Statistics graph suite renders deterministically");
    }

    // ---- Graph & Table depth: 20 slots, mixed types, solve, modify, sketch, split, table store ----
    {
        Application ga(true);
        ga.command("gfunc 5 2*x+1");
        check(ga.command("gfunc show 5 1") == Status::Ok && p29_has(ga.json(), "\"graph_slots\":[") &&
                  p29_has(ga.json(), "2*x+1"), "Graph 20-slot extra function command");
        check(ga.command("gfunc type 5 1") == Status::Ok && p29_has(ga.json(), "\"type\":1") &&
                  p29_has(ga.json(), "\"visible\":true"), "Graph mixed slot type r=");
        check(ga.command("gfunc type 6 3") == Status::Ok && ga.command("gfunc 6 cos(x),sin(x)") == Status::Ok &&
                  p29_has(ga.json(), "cos(x),sin(x)"), "Graph parametric slot");
        check(ga.command("gfunc type 7 7") == Status::Ok && ga.command("gfunc 7 x^2") == Status::Ok &&
                  p29_has(ga.json(), "\"type\":7"), "Graph inequality slot Y>=");
        check(ga.command("graph select 1") == Status::Ok && ga.command("gfunc 1 x^2-4") == Status::Ok &&
                  ga.command("graph type 0") == Status::Ok, "Graph slot editor select/type");
        check(ga.command("graph solve root") == Status::Ok && p29_has(ga.json(), "ROOT: x = -2") &&
                  p29_has(ga.json(), "ROOT: x = 2"), "Graph Solve roots");
        check(ga.command("graph solve min") == Status::Ok && p29_has(ga.json(), "MINIMUM:") &&
                  p29_has(ga.json(), "y = -4"), "Graph Solve minimum");
        check(ga.command("gfunc 1 -x^2+4") == Status::Ok && ga.command("graph solve max") == Status::Ok &&
                  p29_has(ga.json(), "MAXIMUM:") && p29_has(ga.json(), "y = 4"), "Graph Solve maximum");
        ga.command("gfunc 1 x^2-4");
        check(ga.command("graph solve yint") == Status::Ok && p29_has(ga.json(), "Y-INTERCEPT: (0, -4)"),
              "Graph Solve y-intercept");
        check(ga.command("graph solve integral 0 2") == Status::Ok && p29_has(ga.json(), "-5.33333333"),
              "Graph Solve definite integral");
        check(ga.command("gfunc 2 -2*x") == Status::Ok && ga.command("graph select 1") == Status::Ok &&
                  ga.command("graph solve intersect 2") == Status::Ok &&
                  p29_has(ga.json(), "INTERSECT: (-3.236068, 6.472136)"), "Graph Solve intersection");
        check(ga.command("graph solve xcal 0") == Status::Ok && p29_has(ga.json(), "X-CAL: x = "),
              "Graph Solve x-cal");
        check(ga.command("graph modify A 2") == Status::Ok && p29_has(ga.json(), "\"value\":2"),
              "Graph Modify alpha coefficient");
        check(ga.command("graph split on") == Status::Ok && p29_has(ga.json(), "\"graph_split\":true") &&
                  ga.command("graph ineq intersection") == Status::Ok &&
                  p29_has(ga.json(), "\"graph_ineq_mode\":1"), "Graph split view and inequality mode");
        check(ga.command("table -2 1 5") == Status::Ok && ga.command("table store 1 3") == Status::Ok &&
                  p29_has(ga.json(), "Stored 5 values in List 3"), "Graph table store column in list");
        ga.command("graph split off");
        check(ga.command("graph sketch clear") == Status::Ok && ga.command("graph sketch point 0 -4") == Status::Ok &&
                  ga.command("graph sketch line -2 0 2 0") == Status::Ok &&
                  ga.command("graph sketch circle 0 0 2") == Status::Ok &&
                  ga.command("graph sketch vline 1") == Status::Ok &&
                  ga.command("graph sketch hline 1") == Status::Ok &&
                  ga.command("graph sketch text 1 1 hi") == Status::Ok &&
                  ga.command("graph sketch tangent 1 1") == Status::Ok &&
                  p29_has(ga.json(), "\"graph_sketch_count\":7"), "Graph Sketch overlay primitives");
        Framebuffer gf1, gf2;
        gf1.allocate(854, 480); gf2.allocate(854, 480);
        bool graphRenderOk = true;
        for (const char *cmd : {"graph select 1", "graph split off", "graph ineq union", "graph view"}) {
            ga.command(cmd);
            ga.render(gf1); ga.render(gf2);
            for (int i = 0; i < 854 * 480; ++i) if (gf1.data()[i] != gf2.data()[i]) { graphRenderOk = false; break; }
        }
        ga.command("graph split on");
        ga.render(gf1); ga.render(gf2);
        for (int i = 0; i < 854 * 480; ++i) if (gf1.data()[i] != gf2.data()[i]) { graphRenderOk = false; break; }
        ga.command("table -2 1 5");
        ga.render(gf1); ga.render(gf2);
        for (int i = 0; i < 854 * 480; ++i) if (gf1.data()[i] != gf2.data()[i]) { graphRenderOk = false; break; }
        check(graphRenderOk, "Graph function/graph/table-split frames render deterministically");
    }
    // ---- Graph domain restrictions, parameter sweeps and table list domains ----
    {
        Application gd(true);
        check(gd.command("gfunc 5 x^2,[0,2]") == Status::Ok &&
                  p29_has(gd.json(), "\"expression\":\"x^2\"") &&
                  p29_has(gd.json(), "\"message\":\"Domain set\""),
              "Graph domain suffix strips restriction and stores [0,2]");
        check(gd.command("gfunc clear 5") == Status::Ok &&
                  p29_has(gd.json(), "\"message\":\"Slot cleared\""),
              "Graph domain clear via slot clear");
        check(gd.command("gfunc 5 x^2,[-1,3]") == Status::Ok &&
                  p29_has(gd.json(), "\"message\":\"Domain set\"") &&
                  gd.command("gfunc 5 x^2,[2,1]") == Status::Ok &&
                  !p29_has(gd.json(), "\"message\":\"Domain set\""),
              "Graph domain suffix validates bounds and applies [-1,3]");
        gd.command("gfunc 5 x^2");
        check(gd.command("gfunc 6 A*x,[A=1,2,3]") == Status::Ok &&
                  p29_has(gd.json(), "\"expression\":\"A*x\"") &&
                  p29_has(gd.json(), "\"message\":\"Sweep set\""),
              "Graph parameter sweep suffix supports up to four variants");
        check(gd.command("gfunc clear 6") == Status::Ok &&
                  p29_has(gd.json(), "\"message\":\"Slot cleared\"") &&
                  gd.command("gfunc 6 A*x,[A=1,2,3,4,5]") == Status::Ok &&
                  !p29_has(gd.json(), "\"message\":\"Sweep set\""),
              "Graph slot clear and four-value sweep bound");
        gd.command("gfunc 6 A*x");
        gd.command("list clear 1");
        check(gd.command("list seq 1 3 2 2") == Status::Ok &&
                  gd.command("graph plist 6 A 1") == Status::Ok &&
                  p29_has(gd.json(), "parameter list from List 1"),
              "Graph parameter list reads bounded values from List 1");
        check(gd.command("graph plist 6 A 27") == Status::Invalid &&
                  gd.command("graph plist 0 A 1") == Status::Invalid,
              "Graph parameter list validates slot, variable and list");
        gd.command("list clear 1");
        gd.command("list clear 3");
        check(gd.command("list seq 1 3 0 1") == Status::Ok &&
                  gd.command("gfunc 1 x^2") == Status::Ok &&
                  gd.command("graph select 1") == Status::Ok &&
                  gd.command("table list 1") == Status::Ok &&
                  gd.page() == Page::Table,
              "Table domain switches to List 1");
        check(gd.command("table store 1 3") == Status::Ok &&
                  gd.command("list get 3 3") == Status::Ok && gd.result() == "4",
              "Table list domain feeds stored column values");
        check(gd.command("table range") == Status::Ok &&
                  gd.command("table store 1 3") == Status::Ok &&
                  gd.command("list get 3 1") == Status::Ok && gd.result() == "100" &&
                  gd.command("table list 26") == Status::Invalid,
              "Table domain returns to range and rejects empty list");
        Framebuffer df1, df2;
        df1.allocate(854, 480); df2.allocate(854, 480);
        bool domainRender = true;
        for (const char *cmd : {"graph view", "table list 1", "graph select 6", "graph view"}) {
            if (gd.command(cmd) == Status::Invalid) domainRender = false;
            gd.render(df1); gd.render(df2);
            for (int i = 0; i < 854 * 480; ++i)
                if (df1.data()[i] != df2.data()[i]) { domainRender = false; break; }
        }
        check(domainRender, "Graph domain/sweep and list-table frames render deterministically");
        check(gd.command("graph style 1 dash") == Status::Ok &&
                  p29_has(gd.json(), "\"message\":\"Slot 1 style dash\"") &&
                  p29_has(gd.json(), "\"graph_style\":1") &&
                  gd.command("graph style 1 3") == Status::Ok &&
                  p29_has(gd.json(), "\"graph_style\":3") &&
                  gd.command("graph style 1 9") == Status::Invalid &&
                  gd.command("graph style 0 1") == Status::Invalid,
              "Graph line style command validates and sets solid/dash/dot/thick");
        check(gd.command("graph color 1 red") == Status::Ok &&
                  p29_has(gd.json(), "\"message\":\"Slot 1 color red\"") &&
                  p29_has(gd.json(), "\"graph_color\":63488") &&
                  gd.command("graph color 1 blue") == Status::Ok &&
                  p29_has(gd.json(), "\"graph_color\":31") &&
                  gd.command("graph color 1 default") == Status::Ok &&
                  p29_has(gd.json(), "\"message\":\"Slot 1 color default\"") &&
                  gd.command("graph color 1 purple") == Status::Invalid,
              "Graph color menu supports named palette and default reset");
        check(gd.command("graph split on") == Status::Ok &&
                  gd.command("graph select 6") == Status::Ok &&
                  gd.command("table list 1") == Status::Ok &&
                  gd.command("graph link on") == Status::Ok &&
                  p29_has(gd.json(), "\"graph_link\":true") &&
                  p29_has(gd.json(), "\"message\":\"Graph-Link ON\""),
              "Graph-Link enables table-to-graph cursor link");
        gd.command("graph style 1 dot");
        gd.command("graph color 1 green");
        gd.command("graph view");
        gd.render(df1);
        gd.command("graph link off");
        gd.render(df2);
        bool linkDiff = false;
        for (int i = 0; i < 854 * 480; ++i)
            if (df1.data()[i] != df2.data()[i]) { linkDiff = true; break; }
        check(linkDiff && p29_has(gd.json(), "\"graph_link\":false"),
              "Graph-Link crosshair changes split graph/table render");
        check(gd.command("graph preset line 2 2 -1") == Status::Ok &&
                  p29_has(gd.json(), "\"expression\":\"(2)*x+(-1)\"") &&
                  p29_has(gd.json(), "Preset y=Ax+B in Y=2") &&
                  gd.command("graph preset quadratic 3 1 -2 3") == Status::Ok &&
                  p29_has(gd.json(), "(1)*x^2+(-2)*x+(3)") &&
                  gd.command("graph preset vertex 4 2 1 -3") == Status::Ok &&
                  p29_has(gd.json(), "(2)*(x-(1))^2+(-3)") &&
                  gd.command("graph preset cubic 5 1 0 -1 2") == Status::Ok &&
                  p29_has(gd.json(), "(1)*x^3+(0)*x^2+(-1)*x+(2)"),
              "Graph built-in presets cover line, quadratic, vertex and cubic");
        check(gd.command("graph preset sin 6 2 3 4") == Status::Ok &&
                  p29_has(gd.json(), "(2)*sin((3)*x+(4))") &&
                  gd.command("graph preset cos 7 1 2 0") == Status::Ok &&
                  p29_has(gd.json(), "(1)*cos((2)*x+(0))") &&
                  gd.command("graph preset tan 8 1 1 0") == Status::Ok &&
                  p29_has(gd.json(), "(1)*tan((1)*x+(0))") &&
                  gd.command("graph preset bogus 1 1 2") == Status::Invalid &&
                  gd.command("graph preset line 0 1 2") == Status::Invalid,
              "Graph built-in presets cover trig families and validate kind/slot");
        check(gd.command("graph split on") == Status::Ok &&
                  gd.command("graph active table") == Status::Ok &&
                  p29_has(gd.json(), "\"graph_active_window\":1") &&
                  p29_has(gd.json(), "\"message\":\"Active window: table\"") &&
                  gd.command("graph window graph") == Status::Ok &&
                  p29_has(gd.json(), "\"graph_active_window\":0") &&
                  gd.command("graph active sideways") == Status::Invalid,
              "Graph split active-window switching validates graph/table");
        gd.command("table list 1");
        gd.command("graph view");
        gd.command("graph active graph");
        gd.render(df1);
        gd.command("graph active table");
        gd.render(df2);
        bool activeDiff = false;
        for (int i = 0; i < 854 * 480; ++i)
            if (df1.data()[i] != df2.data()[i]) { activeDiff = true; break; }
        check(activeDiff, "Graph active-window border and split hints render distinct states");
        Application tr(true);
        check(tr.command("gfunc 1 x^2") == Status::Ok && tr.command("graph select 1") == Status::Ok &&
                  tr.command("table 0 1 3") == Status::Ok &&
                  p29_has(tr.json(), "\"table_row_count\":3") &&
                  tr.command("table row add 5") == Status::Ok &&
                  p29_has(tr.json(), "\"table_row_count\":4") &&
                  tr.command("table row insert 2 3") == Status::Ok &&
                  p29_has(tr.json(), "\"table_row_count\":5") &&
                  tr.command("table store 1 2") == Status::Ok &&
                  tr.command("list get 2 1") == Status::Ok && tr.result() == "0" &&
                  tr.command("list get 2 2") == Status::Ok && tr.result() == "9" &&
                  tr.command("list get 2 5") == Status::Ok && tr.result() == "25",
              "Graph Table row add/insert materializes custom x rows");
        check(tr.command("table row delete 2") == Status::Ok &&
                  p29_has(tr.json(), "\"table_row_count\":4") &&
                  tr.command("table row edit 2 4") == Status::Ok &&
                  tr.command("table store 1 2") == Status::Ok &&
                  tr.command("list get 2 2") == Status::Ok && tr.result() == "16" &&
                  tr.command("table delete") == Status::Ok &&
                  p29_has(tr.json(), "\"table_row_count\":0") &&
                  tr.command("table row add 7") == Status::Ok &&
                  tr.command("table store 1 2") == Status::Ok &&
                  tr.command("list get 2 1") == Status::Ok && tr.result() == "49",
              "Graph Table row delete/edit/clear/add preserve bounded custom table");
        tr.command("list clear 1"); tr.command("list seq 1 3 0 1");
        check(tr.command("table list 1") == Status::Ok &&
                  p29_has(tr.json(), "\"table_row_count\":3") &&
                  tr.command("table row insert 2 5") == Status::Ok &&
                  tr.command("list get 1 2") == Status::Ok && tr.result() == "5" &&
                  tr.command("table row delete 1") == Status::Ok &&
                  tr.command("list get 1 1") == Status::Ok && tr.result() == "5" &&
                  tr.command("table row edit 1 7") == Status::Ok &&
                  tr.command("list get 1 1") == Status::Ok && tr.result() == "7" &&
                  tr.command("table row add 9") == Status::Ok &&
                  p29_has(tr.json(), "\"table_row_count\":4"),
              "Graph Table row operations edit linked statistics list");
        tr.command("gfunc 1 x^2"); tr.command("graph select 1"); tr.command("graph split on");
        tr.command("graph active graph"); tr.command("viewport -10 10 -10 10");
        tr.command("table 0 1 3");
        p29_tap(tr, 25); // LEFT pans graph when graph active on Table page
        check(p29_has(tr.json(), "\"viewport\":[-12,8,-10,10]"),
              "Graph active-window routes table-page arrows to graph pan");
    }

    // ---- CG100 49-key layout, legends and alternate actions ----
    const auto &dm = default_keymap();
    auto altAction = [&](int sw, int which) -> std::string {
        const auto &k = dm[sw - 1];
        return which == 0 ? k.action : which == 1 ? k.shifted : k.alpha;
    };
    check(altAction(1, 0) == ":HOME" && altAction(1, 1) == ":APPS" &&
              altAction(2, 0) == ":TABPREV" && altAction(3, 0) == ":TABNEXT" &&
              altAction(26, 0) == ":UP" && altAction(26, 1) == ":ZOOMIN" &&
              altAction(6, 0) == ":PAGEUP" &&
              altAction(4, 0) == ":SETTINGS" && altAction(5, 0) == ":BACK" &&
              altAction(25, 0) == ":LEFT" && altAction(27, 0) == ":OK" &&
              altAction(29, 0) == ":RIGHT" && altAction(7, 0) == ":PAGEDOWN" &&
              altAction(8, 0) == ":SHIFT" && altAction(9, 0) == ":ALPHA" &&
              altAction(10, 0) == ":VARIABLE" && altAction(10, 1) == ":STORE" &&
              altAction(28, 0) == ":DOWN" && altAction(11, 0) == ":CATALOG" &&
              altAction(12, 0) == ":TOOLS",
          "CG100 top navigation/modifier rows map to physical SW1-SW12/SW25-SW29");
    bool noOnOrOff = true;
    for (int sw = 1; sw <= 49; ++sw)
        for (int w = 0; w < 3; ++w) {
            const auto a = altAction(sw, w);
            noOnOrOff = noOnOrOff && a != ":ON" && a != ":OFF";
        }
    check(noOnOrOff, "ON/OFF are not keypad buttons; the side button owns wake/sleep");
    check(altAction(13, 0) == "x" && altAction(14, 1) == ":MIXED" &&
              altAction(15, 1) == "root(" && altAction(16, 1) == "logb(" &&
              altAction(17, 0) == "^2" && altAction(18, 1) == "ln(" &&
              altAction(20, 0) == "sin(" && altAction(21, 1) == "acos(" &&
              altAction(22, 1) == "atan(" && altAction(23, 1) == "=" &&
              altAction(30, 1) == "pi" && altAction(31, 1) == ":ANGLE" &&
              altAction(32, 1) == "i" && altAction(33, 1) == ":INSERT" &&
              altAction(34, 1) == ":CLEAR" && altAction(43, 1) == ":DMS" &&
              altAction(45, 1) == ":SELECT" && altAction(46, 1) == ":COPY" &&
              altAction(47, 1) == ":CAPTURE" && altAction(48, 0) == ":EXACT" &&
              altAction(48, 1) == ":EXACT" && altAction(48, 2) == "ans" &&
              altAction(49, 1) == ":APPROX",
          "CG100 function/trig/numeric rows expose SHIFT/ALPHA alternates");
    std::array<int, 26> alphaCounts{};
    int alphaTotal = 0;
    for (int sw = 1; sw <= 49; ++sw) {
        const auto al = altAction(sw, 2);
        if (al.size() == 1 && al[0] >= 'A' && al[0] <= 'Z') {
            ++alphaCounts[static_cast<std::size_t>(al[0] - 'A')];
            ++alphaTotal;
        }
    }
    bool alphaOnce = alphaTotal == 26;
    for (int c : alphaCounts) alphaOnce = alphaOnce && c == 1;
    check(alphaOnce, "CG100 A-Z letters appear once each across the 49-key ALPHA alternates");

    Application kmapp(true);
    kmapp.command("apps");
    p29_tap(kmapp, 2);
    check(p29_has(kmapp.json(), "\"app_page\":2"), "TABPREV cycles HOME app pages");
    p29_tap(kmapp, 3);
    check(p29_has(kmapp.json(), "\"app_page\":0"), "TABNEXT returns HOME app page");
    p29_tap(kmapp, 7);
    check(p29_has(kmapp.json(), "\"app_page\":1"), "PAGEDOWN advances HOME app page");
    p29_tap(kmapp, 6);
    check(p29_has(kmapp.json(), "\"app_page\":0"), "PAGEUP returns HOME app page");
    p29_tap(kmapp, 1);
    check(kmapp.page() == Page::Home, "HOME key returns from Apps");
    p29_tap(kmapp, 10);
    check(kmapp.page() == Page::Variables && p29_has(kmapp.json(), "\"modal_open\":true"),
          "VARIABLE key opens Memory modal");
    p29_tap(kmapp, 1);
    p29_tap(kmapp, 11);
    check(kmapp.page() == Page::Functions, "CATALOG key opens Catalog page");
    p29_tap(kmapp, 1);
    p29_tap(kmapp, 12);
    check(kmapp.page() == Page::Tools && p29_has(kmapp.json(), "\"modal_open\":true"),
          "TOOLS key opens Tools modal");
    p29_tap(kmapp, 1);
    check(kmapp.page() == Page::Apps, "HOME closes Tools modal and opens launcher");
    p29_tap(kmapp, 40);

    kmapp.set_expression("");
    p29_tap(kmapp, 15, true);
    p29_tap(kmapp, 41); p29_tap(kmapp, 30); p29_tap(kmapp, 19);
    p29_tap(kmapp, 42); p29_tap(kmapp, 24); p29_tap(kmapp, 27);
    check(kmapp.result() == "3", "SHIFT+SQRT nth-root template evaluates root(27,3)");
    kmapp.set_expression("");
    p29_tap(kmapp, 16, true);
    p29_tap(kmapp, 31); p29_tap(kmapp, 19); p29_tap(kmapp, 41);
    p29_tap(kmapp, 24); p29_tap(kmapp, 27);
    check(kmapp.result() == "3", "SHIFT+POWER logb template evaluates logb(8,2)");
    kmapp.set_expression("");
    p29_tap(kmapp, 14, true);
    check(kmapp.expression() == "(0)+(0)/(1)", "SHIFT+fraction inserts mixed fraction template");
    kmapp.set_expression("");
    kmapp.command("result auto");
    p29_tap(kmapp, 43, true);
    check(p29_has(kmapp.json(), "\"format_view\":4"), "SHIFT+plus selects DMS format");
    kmapp.set_expression("12+34");
    p29_tap(kmapp, 45, true);
    check(kmapp.message() == "Selected all", "SHIFT+0 selects the expression");
    p29_tap(kmapp, 46, true);
    check(kmapp.message() == "Copied", "SHIFT+dot copies the selection");
    kmapp.set_expression("12");
    p29_tap(kmapp, 25);
    p29_tap(kmapp, 33, true);
    p29_tap(kmapp, 32);
    check(kmapp.expression() == "19", "SHIFT+DEL insert/overwrite replaces next digit");
    kmapp.command("radians");
    p29_tap(kmapp, 31, true);
    check(kmapp.degrees(), "SHIFT+8 cycles angle mode");
    kmapp.command("store T 2");
    kmapp.set_expression("");
    p29_tap(kmapp, 41, true);
    p29_tap(kmapp, 27);
    check(kmapp.result() == "2", "SHIFT+2 theta variable evaluates");
    kmapp.set_expression("");
    p29_tap(kmapp, 32, true);
    p29_tap(kmapp, 27);
    check(kmapp.result() == "i", "SHIFT+9 imaginary unit evaluates through complex fallback");
    p29_tap(kmapp, 47, true);
    check(kmapp.message().find("Capture format") != std::string::npos, "SHIFT+EXP10 cycles screen capture format");
    kmapp.set_expression("");
    kmapp.key({8, KeyType::Press});
    kmapp.key({29, KeyType::Press});
    check(kmapp.expression() == "M", "ALPHA mode inserts printed 7-key alternate M");
    p29_tap(kmapp, 13, true);
    check(kmapp.page() == Page::Converter && p29_has(kmapp.json(), "\"modal_open\":true"),
          "SHIFT+XTHETA opens unit converter from conversion legend");
    Application templ(true);
    check(templ.command("graph template linear 2 4 6") == Status::Ok &&
              templ.page() == Page::Graph && templ.expression() == "(-0.5)*x+(-1.5)" &&
              templ.command("calc (-0.5)*x+(-1.5)") == Status::Ok && templ.result() == "-1.5",
          "Graph linear-equation template ax+by+c=0 inserts bounded Y= expression");
    check(templ.command("graph template point 2 1 3") == Status::Ok &&
              templ.expression() == "(3)*(x-(2))+(1)" &&
              templ.command("calc (3)*(x-(2))+(1)") == Status::Ok && templ.result() == "-5",
          "Graph point-slope template y-y1=m(x-x1) inserts bounded Y= expression");
    check(templ.command("graph template linear 1 0 2") == Status::Invalid,
          "Graph linear-equation template rejects B=0");
}
