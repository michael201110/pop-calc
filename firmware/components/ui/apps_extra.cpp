#include "pc/ui.hpp"
#include "pc/math_helpers.hpp"
#include "pc/apps.hpp"
#include "pc/base_n.hpp"
#include "pc/catalog_data.hpp"
#include "pc/complex_calc.hpp"
#include "pc/conic.hpp"
#include "pc/database_data.hpp"
#include "pc/distributions.hpp"
#include "pc/finance.hpp"
#include "pc/geometry.hpp"
#include "pc/number_theory.hpp"
#include "pc/polynomial.hpp"
#include "pc/stats_extra.hpp"
#include "pc/ui_draw.hpp"
#include "pc/units.hpp"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>
#include "pc/fast_stream.hpp"

namespace pc {
namespace {
using namespace ui;

const AppEntry kApps[] = {
    // International CG100 sequence, followed by pop!calc utilities. Icon IDs are stable.
    {Page::Home, "home", "Calculate", "Calculate", "Calculate", 0},
    {Page::Statistics, "statistics", "Statistics", "Statistics", "Data", 6},
    {Page::Distribution, "distribution", "Distribution", "Distribution", "Statistics", 12},
    {Page::Spreadsheet, "spreadsheet", "Spreadsheet", "Spreadsheet", "Data", 13},
    {Page::Graph, "graph", "Graph & Table", "Graph&Table", "Graph", 1},
    {Page::Dyna, "dyna", "Dyna Graph", "Dyna Graph", "Graph", 14},
    {Page::Conic, "conic", "Conic Graphs", "Conic Graphs", "Graph", 15},
    {Page::Graph3D, "graph3d", "3D Graph", "3D Graph", "Graph", 16},
    {Page::Recursion, "recursion", "Recursion", "Recursion", "Sequences", 17},
    {Page::Equations, "equations", "Equation", "Equation", "Solve", 4},
    {Page::NumIneq, "numineq", "Num Ineq", "Num Ineq", "Solve", 18},
    {Page::Python, "python", "Python", "Python", "Program", 19},
    {Page::BaseN, "basen", "Base-N", "Base-N", "Numbers", 20},
    {Page::Financial, "financial", "Financial", "Financial", "Finance", 21},
    {Page::Geometry, "geometry", "Geometry", "Geometry", "Draw", 22},
    {Page::Database, "database", "Database", "Database", "Reference", 23},
    {Page::ProbSim, "probsim", "Prob Sim", "Prob Sim", "Statistics", 24},
    {Page::ECon5, "econ5", "E-CON5", "E-CON5", "Simulated", 25},
    {Page::Variables, "variables", "Memory", "Memory", "System", 26},
    {Page::Diagnostics, "diagnostics", "System", "System", "Diagnostic", 9},
    {Page::ExamMode, "exammode", "Exam Mode", "Exam Mode", "System", 27},
    {Page::History, "history", "History", "History", "Recall", 2},
    {Page::Functions, "catalog", "Catalog", "Catalog", "Reference", 3},
    {Page::Matrices, "matrices", "Matrix", "Matrix", "Algebra", 5},
    {Page::Settings, "settings", "Settings", "Settings", "System", 7},
    {Page::Keyboard, "keyboard", "Key Test", "Key Test", "Diagnostic", 8},
    {Page::Camera, "camera", "Camera", "Camera", "pop!calc", 10},
    {Page::Photos, "photos", "Photos", "Photos", "pop!calc", 11},
#ifdef __EMSCRIPTEN__
    {Page::Tutor, "tutor", "AI Tutor", "AI Tutor", "Learn", 28},
#endif
};
constexpr int kAppCount = sizeof(kApps) / sizeof(kApps[0]);

const char *fmt_result_angle(const Environment &env) {
    return env.gradian ? "GRA" : env.degrees ? "DEG" : "RAD";
}

std::string dms_string(double value) {
    const bool neg = value < 0;
    value = std::abs(value);
    int deg = static_cast<int>(floor_calc(value));
    double rem = (value - deg) * 60.0;
    int min = static_cast<int>(floor_calc(rem));
    double sec = (rem - min) * 60.0;
    char buf[64];
    std::snprintf(buf, sizeof buf, "%s%dd %02d' %05.2f\"", neg ? "-" : "", deg, min, sec);
    return buf;
}

bool parse_double_full(std::string_view s, double &out) {
    std::string t(s);
    if (t.empty()) return false;
    char *end = nullptr;
    out = parse_double_calc(t.c_str(), &end);
    return end && *end == '\0' && std::isfinite(out);
}

// ---------- spread sheet helpers ----------
int col_index(char c) {
    c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
    return (c >= 'A' && c <= 'Z') ? (c - 'A') : -1;
}
bool parse_cell_ref(std::string_view s, int &row, int &col, bool *absCol = nullptr, bool *absRow = nullptr) {
    if (absCol) *absCol = false;
    if (absRow) *absRow = false;
    std::size_t i = 0;
    if (i < s.size() && s[i] == '$') { if (absCol) *absCol = true; ++i; }
    if (i >= s.size()) return false;
    col = col_index(s[i]);
    if (col < 0) return false;
    ++i;
    if (i < s.size() && s[i] == '$') { if (absRow) *absRow = true; ++i; }
    if (i >= s.size()) return false;
    int r = 0;
    int digits = 0;
    for (; i < s.size(); ++i) {
        if (!std::isdigit(static_cast<unsigned char>(s[i]))) return false;
        r = r * 10 + (s[i] - '0');
        if (++digits > 3 || r > 999) return false;
    }
    if (r < 1 || r > 999) return false;
    row = r - 1;
    return true;
}
bool parse_sheet_range_ref(std::string_view s, int &r1, int &c1, int &r2, int &c2) {
    const auto colon = s.find(':');
    if (colon == std::string_view::npos) {
        if (!parse_cell_ref(s, r1, c1)) return false;
        r2 = r1; c2 = c1;
    } else if (!parse_cell_ref(s.substr(0, colon), r1, c1) ||
               !parse_cell_ref(s.substr(colon + 1), r2, c2)) return false;
    if (r1 > r2) std::swap(r1, r2);
    if (c1 > c2) std::swap(c1, c2);
    return true;
}
bool is_ref_boundary(char c) {
    return !(std::isalnum(static_cast<unsigned char>(c)) || c == '_' || c == '$');
}
DistributionKind distribution_kind_from_index(int i) {
    switch (std::clamp(i, 0, 7)) {
    case 0: return DistributionKind::Normal;
    case 1: return DistributionKind::StudentT;
    case 2: return DistributionKind::ChiSquare;
    case 3: return DistributionKind::F;
    case 4: return DistributionKind::Binomial;
    case 5: return DistributionKind::Poisson;
    case 6: return DistributionKind::Geometric;
    default: return DistributionKind::Hypergeometric;
    }
}
DistributionParams dist_params_native(int kind, const std::array<double, 4> &p) {
    DistributionParams out;
    out.a = p[0]; out.b = p[1]; out.c = p[2]; out.d = p[3];
    if (kind == 6) { out.a = p[0]; } // geometric p
    return out;
}
void geom_measure_icon(Framebuffer &f, int x, int y, int kind, uint16_t c) {
    auto L = [&](int x1, int y1, int x2, int y2) { f.line(x + x1, y + y1, x + x2, y + y2, c); };
    auto R = [&](int x1, int y1, int w, int h) { f.rect(x + x1, y + y1, w, h, c); };
    switch (kind) {
    case 0: L(6, 1, 6, 11); L(1, 6, 11, 6); circle(f, x + 6, y + 6, 2, c, true); break;
    case 1: L(1, 11, 11, 1); L(1, 9, 3, 11); L(9, 1, 11, 3); R(5, 5, 2, 2); break;
    case 2: L(1, 10, 11, 10); L(1, 10, 11, 4); L(1, 7, 4, 7); L(4, 7, 4, 10); break;
    case 3: L(1, 11, 11, 11); L(1, 11, 10, 2); L(4, 9, 6, 9); L(3, 7, 5, 6); break;
    case 4: L(1, 10, 11, 10); L(6, 10, 10, 2); L(3, 8, 5, 9); L(5, 9, 6, 10); break;
    case 5: circle(f, x + 6, y + 6, 4, c, false); L(6, 6, 9, 3); circle(f, x + 6, y + 6, 1, c, true); break;
    case 6: circle(f, x + 6, y + 6, 5, c, false); circle(f, x + 6, y + 6, 3, c, false); break;
    case 7: L(2, 2, 10, 2); L(10, 2, 9, 10); L(9, 10, 2, 8); L(2, 8, 2, 2); break;
    case 8: R(2, 2, 8, 1); R(2, 9, 8, 1); R(2, 2, 1, 8); R(9, 2, 1, 8); L(4, 5, 4, 7); L(7, 4, 7, 8); break;
    case 9: R(1, 2, 10, 1); R(1, 9, 10, 1); R(1, 2, 1, 8); R(10, 2, 1, 8); L(4, 5, 8, 5); L(4, 7, 8, 7); break;
    case 10: L(1, 10, 11, 2); L(1, 10, 11, 10); L(11, 10, 11, 2); L(9, 2, 11, 2); L(11, 4, 11, 2); break;
    case 11: circle(f, x + 6, y + 7, 4, c, false); L(1, 3, 11, 3); L(5, 6, 7, 8); L(7, 8, 9, 6); break;
    case 12: L(1, 3, 5, 3); L(1, 3, 3, 9); L(5, 3, 3, 9); L(7, 3, 11, 3); L(7, 3, 9, 9); L(11, 3, 9, 9); break;
    case 13: L(1, 9, 11, 3); circle(f, x + 6, y + 6, 2, c, true); break;
    case 14: circle(f, x + 6, y + 6, 4, c, false); L(8, 1, 11, 3); L(11, 3, 8, 4); L(3, 6, 6, 8); break;
    case 15: R(1, 8, 3, 3); R(7, 2, 4, 4); L(4, 8, 7, 5); L(6, 3, 7, 5); L(7, 5, 5, 5); break;
    case 16: L(2, 2, 10, 2); L(6, 2, 6, 11); L(8, 5, 10, 5); break;
    case 17: L(1, 10, 11, 10); L(1, 10, 1, 2); L(2, 8, 4, 4); L(4, 4, 6, 7); L(6, 7, 8, 3); L(8, 3, 10, 5); break;
    }
}
bool element_grid_pos(int z, int &col, int &row) {
    if (z < 1 || z > 118) return false;
    if (z == 1) { col = 0; row = 0; return true; }
    if (z == 2) { col = 17; row = 0; return true; }
    if (z <= 4) { col = z - 3; row = 1; return true; }
    if (z <= 10) { col = 12 + (z - 5); row = 1; return true; }
    if (z <= 12) { col = z - 11; row = 2; return true; }
    if (z <= 18) { col = 12 + (z - 13); row = 2; return true; }
    if (z <= 36) { col = z - 19; row = 3; return true; }
    if (z <= 54) { col = z - 37; row = 4; return true; }
    if (z <= 56) { col = z - 55; row = 5; return true; }
    if (z <= 71) { col = 2 + (z - 57); row = 7; return true; }
    if (z <= 86) { col = 3 + (z - 72); row = 5; return true; }
    if (z <= 88) { col = z - 87; row = 6; return true; }
    if (z <= 103) { col = 2 + (z - 89); row = 8; return true; }
    col = 3 + (z - 104); row = 6; return true;
}
int element_at_grid(int col, int row) {
    for (int z = 1; z <= 118; ++z) {
        int c, r; element_grid_pos(z, c, r);
        if (c == col && r == row) return z;
    }
    return 0;
}
std::string prefix_base_literals(const std::string &expr, int base) {
    if (base == 10) return expr;
    const char *prefix = base == 16 ? "0x" : base == 8 ? "0o" : "0b";
    std::string out;
    for (std::size_t i = 0; i < expr.size();) {
        const unsigned char ch = static_cast<unsigned char>(expr[i]);
        if (std::isalnum(ch)) {
            std::size_t j = i;
            while (j < expr.size() && std::isalnum(static_cast<unsigned char>(expr[j]))) ++j;
            std::string tok = expr.substr(i, j - i);
            std::string up = tok;
            for (char &c : up) c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
            static const char *words[] = {"AND", "OR", "XOR", "NOT"};
            bool word = false;
            for (auto w : words) if (up == w) word = true;
            if (word) out += tok;
            else if (up.size() >= 2 && up[0] == '0' && (up[1] == 'X' || up[1] == 'O' || up[1] == 'B')) out += tok;
            else out += prefix + tok;
            i = j;
        } else {
            out += expr[i++];
        }
    }
    return out;
}
uint16_t py_color(int idx) {
    static constexpr uint16_t palette[16] = {
        0x0000, 0xffff, 0xf800, 0x07e0, 0x001f, 0xffe0, 0xf81f, 0x07ff,
        0xfd20, 0x8410, 0x03e0, 0x780f, 0x7be0, 0x0010, 0xffdf, 0x4d5f};
    return palette[idx & 15];
}
std::string unit_label(int cat, int idx) {
    if (idx < 0 || idx >= unit_count(cat)) return "";
    const auto &u = unit_at(cat, idx);
    return u.id ? u.id : u.name;
}
std::string format_ineq_result(const std::vector<double> &coeffs, InequalityRelation rel) {
    auto r = solve_polynomial_inequality(coeffs, rel);
    if (!r.ok) return r.error.empty() ? "Invalid inequality" : r.error;
    return format_inequality_intervals(r, 6);
}
std::string wrap_lines(const std::string &s, int width) {
    std::string out;
    FastIn in(s);
    std::string line;
    while (getline(in, line)) {
        while (static_cast<int>(line.size()) > width) {
            int cut = width;
            while (cut > 0 && line[static_cast<std::size_t>(cut)] != ' ' &&
                   line[static_cast<std::size_t>(cut - 1)] != ' ') --cut;
            if (cut <= 0) cut = width;
            out += line.substr(0, static_cast<std::size_t>(cut)) + "\n";
            line.erase(0, static_cast<std::size_t>(cut));
            while (!line.empty() && line[0] == ' ') line.erase(0, 1);
        }
        out += line + "\n";
    }
    return out;
}

void draw_grid_axes(Framebuffer &f, int x0, int y0, int w, int h, double xmin, double xmax,
                    double ymin, double ymax, bool grid = true) {
    f.rect(x0, y0, w, h, paper());
    if (grid) {
        for (int i = 0; i <= 10; ++i) {
            f.line(x0 + i * (w - 1) / 10, y0, x0 + i * (w - 1) / 10, y0 + h - 1, kCyan);
            f.line(x0, y0 + i * (h - 1) / 10, x0 + w - 1, y0 + i * (h - 1) / 10, kCyan);
        }
    }
    auto mapx = [&](double x) { return x0 + int((x - xmin) / (xmax - xmin) * (w - 1)); };
    auto mapy = [&](double y) { return y0 + int((ymax - y) / (ymax - ymin) * (h - 1)); };
    if (xmin <= 0 && xmax >= 0) f.line(mapx(0), y0, mapx(0), y0 + h - 1, ink());
    if (ymin <= 0 && ymax >= 0) f.line(x0, mapy(0), x0 + w - 1, mapy(0), ink());
}

void draw_polyline(Framebuffer &f, const std::array<std::pair<int, int>, 400> &pts, int n, uint16_t color) {
    for (int i = 1; i < n; ++i) f.line(pts[static_cast<size_t>(i - 1)].first, pts[static_cast<size_t>(i - 1)].second,
                                       pts[static_cast<size_t>(i)].first, pts[static_cast<size_t>(i)].second, color);
}

std::string rec_label(int type) {
    switch (type) {
    case 0: return "Arithmetic  a(n)=a(0)+n*d";
    case 1: return "Geometric  a(n)=a(0)*r^n";
    case 2: return "Linear recurrence  a(n+1)=p*a(n)+q";
    default: return "Fibonacci  a(n+2)=a(n+1)+a(n)";
    }
}
double rec_value(double a0, double p, double q, double b0, int type, int n) {
    (void)b0;
    if (n <= 0) return a0;
    if (type == 0) return a0 + n * p;
    if (type == 1) {
        double v = a0;
        for (int i = 0; i < n && i < 64; ++i) v *= p;
        return v;
    }
    if (type == 2) {
        double v = a0;
        for (int i = 0; i < n && i < 64; ++i) v = p * v + q;
        return v;
    }
    // Fibonacci: params[0] = a(0), params[1] (passed as p) = a(1).
    const double a = a0, b = p;
    if (n == 0) return a;
    if (n == 1) return b;
    double prev = a, cur = b;
    for (int i = 2; i <= n && i < 64; ++i) {
        const double next = prev + cur;
        prev = cur; cur = next;
    }
    return cur;
}

} // namespace

const char *graph_type_label(int type) {
    static const char *names[] = {"Y=", "r=", "X=", "Param", "Y<", "Y>", "Y<=", "Y>=",
                                  "X<", "X>", "X<=", "X>="};
    return names[std::clamp(type, 0, 11)];
}

std::string &Application::graph_expr_ref(int slot) {
    slot = std::clamp(slot, 0, 19);
    return slot < 4 ? functions_[static_cast<std::size_t>(slot)]
                    : graph_more_expr_[static_cast<std::size_t>(slot - 4)];
}
const std::string &Application::graph_expr_ref(int slot) const {
    slot = std::clamp(slot, 0, 19);
    return slot < 4 ? functions_[static_cast<std::size_t>(slot)]
                    : graph_more_expr_[static_cast<std::size_t>(slot - 4)];
}
bool Application::graph_visible_at(int slot) const {
    slot = std::clamp(slot, 0, 19);
    return slot < 4 ? visible_[static_cast<std::size_t>(slot)]
                    : graph_more_visible_[static_cast<std::size_t>(slot - 4)];
}
void Application::graph_set_visible(int slot, bool value) {
    slot = std::clamp(slot, 0, 19);
    if (slot < 4) visible_[static_cast<std::size_t>(slot)] = value;
    else graph_more_visible_[static_cast<std::size_t>(slot - 4)] = value;
}
uint8_t Application::graph_type_at(int slot) const {
    return graph_slot_types_[static_cast<std::size_t>(std::clamp(slot, 0, 19))];
}
void Application::graph_set_type(int slot, uint8_t type) {
    graph_slot_types_[static_cast<std::size_t>(std::clamp(slot, 0, 19))] = static_cast<uint8_t>(type % 12);
}
uint16_t Application::graph_color_at(int slot) const {
    slot = std::clamp(slot, 0, 19);
    if (graph_color_override_[static_cast<std::size_t>(slot)])
        return graph_color_override_[static_cast<std::size_t>(slot)];
    if (slot < 4) return graph_colors_[static_cast<std::size_t>(slot)];
    static const uint16_t extra[] = {0x07ff, 0xfd20, 0xf81f, 0x001f, 0xf800, 0x03e0, 0xffe0, 0x8410};
    return extra[static_cast<std::size_t>((slot - 4) % 8)];
}

void Application::catalog_record_use(int index) {
    if (index < 0 || index >= catalog_count) return;
    int pos = -1;
    for (int i = 0; i < catalog_history_count_; ++i)
        if (catalog_history_[static_cast<std::size_t>(i)] == index) { pos = i; break; }
    if (pos < 0) {
        if (catalog_history_count_ < kCatalogHistoryMax) ++catalog_history_count_;
        pos = catalog_history_count_ - 1;
    }
    for (int i = pos; i > 0; --i)
        catalog_history_[static_cast<std::size_t>(i)] = catalog_history_[static_cast<std::size_t>(i - 1)];
    catalog_history_[0] = index;
}
int Application::catalog_history_at(int slot) const {
    int shown = 0;
    for (int i = 0; i < catalog_count; ++i)
        if ((catalog_pins_ >> i) & 1u) { if (shown == slot) return i; ++shown; }
    for (int i = 0; i < catalog_history_count_; ++i) {
        const int idx = catalog_history_[static_cast<std::size_t>(i)];
        if ((catalog_pins_ >> idx) & 1u) continue;
        if (shown == slot) return idx;
        ++shown;
    }
    return -1;
}
int Application::catalog_history_count() const {
    int shown = 0;
    for (int i = 0; i < catalog_count; ++i) if ((catalog_pins_ >> i) & 1u) ++shown;
    for (int i = 0; i < catalog_history_count_; ++i) {
        const int idx = catalog_history_[static_cast<std::size_t>(i)];
        if (!((catalog_pins_ >> idx) & 1u)) ++shown;
    }
    return shown;
}

int app_count() { return kAppCount; }
int app_page_count() { return 3; }
int app_page_size(int page) {
    if (page < 0 || page >= 3) return 0;
    if (page == 0 || page == 1) return 12;
    return kAppCount - 24;
}
int app_index_for_page(Page p) {
    for (int i = 0; i < kAppCount; ++i) if (kApps[i].page == p) return i;
    return -1;
}
const AppEntry &app_entry(int index) {
    static const AppEntry fallback{Page::Home, "home", "Calculate", "Calculate", "Calculate", 0};
    return index >= 0 && index < kAppCount ? kApps[index] : fallback;
}
const AppEntry *app_entry_for_page(Page p) {
    for (const auto &e : kApps) if (e.page == p) return &e;
    return nullptr;
}

bool Application::exam_page_blocked(Page p) const {
    if (p == Page::Tutor) return restricted_ || exam_guard_ || exam_confirmed_;
    if (!exam_guard_ && !exam_confirmed_) return false;
    if (p == Page::ECon5) return true;
    const std::string &mode = exam_mode_;
    if (mode == "Portugal") return p == Page::Geometry || p == Page::Variables || p == Page::Database || p == Page::ProbSim;
    if (mode == "United Kingdom") return p == Page::Variables || p == Page::Python || p == Page::Database || p == Page::ProbSim;
    if (mode == "Netherlands")
        return p == Page::Geometry || p == Page::Variables || p == Page::Python || p == Page::Database ||
               p == Page::ProbSim || p == Page::Graph3D || p == Page::NumIneq || p == Page::Vector;
    // IB and Texas are the most restrictive modes (Texas adds vector/inequality restrictions).
    if (p == Page::Variables || p == Page::Python || p == Page::Geometry || p == Page::Database ||
        p == Page::ProbSim || p == Page::Graph3D || p == Page::NumIneq) return true;
    if (mode == "Texas" && (p == Page::Vector || p == Page::Financial || p == Page::Converter)) return true;
    return false;
}

void Application::open_modal(Page p) {
    const bool currentIsModal = page_ == Page::Settings || page_ == Page::Tools ||
                                page_ == Page::Variables || page_ == Page::FormatMenu ||
                                page_ == Page::GetStarted || page_ == Page::Help ||
                                page_ == Page::Converter || page_ == Page::Vector ||
                                page_ == Page::CellFormat;
    if (!currentIsModal) modal_background_ = page_;
    modal_open_ = true;
    page_ = p;
}

namespace {
double parse_cell_number(const std::string &s, bool &ok) {
    std::string t = s;
    while (!t.empty() && (t.front() == ' ' || t.front() == '\t')) t.erase(t.begin());
    while (!t.empty() && (t.back() == ' ' || t.back() == '\t')) t.pop_back();
    if (t.empty()) { ok = false; return 0; }
    char *end = nullptr;
    const double v = parse_double_calc(t.c_str(), &end);
    if (end && *end == '\0' && std::isfinite(v)) { ok = true; return v; }
    ok = false;
    return 0;
}
std::string format_sheet_value(double v) {
    if (std::abs(v) < 1e-12) v = 0;
    return format_number(v, 8);
}

// ---------- storage memory + CSV helpers ----------
std::string upper_ascii(std::string_view s) {
    std::string out;
    out.reserve(s.size());
    for (char c : s) out.push_back(static_cast<char>(std::toupper(static_cast<unsigned char>(c))));
    return out;
}
bool ascii_ieq(std::string_view a, std::string_view b) {
    if (a.size() != b.size()) return false;
    for (std::size_t i = 0; i < a.size(); ++i) {
        auto up = [](char c) { return c >= 'a' && c <= 'z' ? static_cast<char>(c - 32) : c; };
        if (up(a[i]) != up(b[i])) return false;
    }
    return true;
}
int parse_onoff(std::string_view s) {
    if (ascii_ieq(s, "ON") || ascii_ieq(s, "TRUE") || s == "1") return 1;
    if (ascii_ieq(s, "OFF") || ascii_ieq(s, "FALSE") || s == "0") return 0;
    return -1;
}
int parse_graph_type_token(std::string_view raw) {
    int type = -1;
    FastIn num{std::string(raw)};
    if (num >> type && num.eof() && type >= 0 && type <= 11) return type;
    static const char *names[] = {"Y=", "R=", "X=", "PARAM", "Y<", "Y>", "Y<=", "Y>=",
                                  "X<", "X>", "X<=", "X>="};
    static const char *bare[] = {"Y", "R", "X", "PARAMETRIC", "Y<", "Y>", "Y<=", "Y>=",
                                 "X<", "X>", "X<=", "X>="};
    for (int i = 0; i < 12; ++i)
        if (ascii_ieq(raw, names[i]) || ascii_ieq(raw, bare[i]) ||
            (i == 3 && ascii_ieq(raw, "PARAM"))) return i;
    return -1;
}
int stats_graph_index_token(std::string_view raw) {
    FastIn num{std::string(raw)};
    int idx = -1;
    if (num >> idx && num.eof() && idx >= 0 && idx <= 9) return idx;
    static const char *names[] = {"BOX", "HISTOGRAM", "BROKEN", "PIE", "BAR",
                                  "NPP", "NDC", "SCATTER", "XYLINE"};
    static const char *aliases[] = {"", "HIST", "LINE", "", "", "NORMALPROB",
                                    "NORMALPDF", "SCATTERPLOT", "XY"};
    for (int i = 0; i < 9; ++i)
        if (ascii_ieq(raw, names[i]) || (aliases[i][0] && ascii_ieq(raw, aliases[i]))) return i;
    return -1;
}

std::string trim_ascii(std::string s) {
    while (!s.empty() && (s.front() == ' ' || s.front() == '\t' || s.front() == '\r' || s.front() == '\n')) s.erase(s.begin());
    while (!s.empty() && (s.back() == ' ' || s.back() == '\t' || s.back() == '\r' || s.back() == '\n')) s.pop_back();
    return s;
}

bool valid_storage_name(std::string_view raw) {
    std::string s = trim_ascii(std::string(raw));
    if (s.empty() || s.size() > 32 || s.front() == '/' || s.back() == '/') return false;
    if (s.find("..") != std::string::npos || s.find("//") != std::string::npos) return false;
    for (unsigned char c : s) {
        if (c < 32 || c > 126 || c == '\\' || c == ':' || c == '*' || c == '?' || c == '"' || c == '<' || c == '>' || c == '|')
            return false;
    }
    return true;
}

std::string normalize_kind(std::string_view name, std::string_view kind) {
    std::string k = upper_ascii(trim_ascii(std::string(kind)));
    if (k.empty()) {
        const auto dot = name.find_last_of('.');
        k = dot == std::string_view::npos ? "TXT" : upper_ascii(name.substr(dot + 1));
    }
    if (k.size() > 8) k.resize(8);
    return k;
}

std::string unescape_command_text(std::string_view s) {
    std::string out;
    for (std::size_t i = 0; i < s.size(); ++i) {
        char c = s[i];
        if (c == '\\' && i + 1 < s.size()) {
            char n = s[++i];
            if (n == 'n') out.push_back('\n');
            else if (n == 'r') out.push_back('\r');
            else if (n == 't') out.push_back('\t');
            else if (n == '\\') out.push_back('\\');
            else if (n == ';') out.push_back(';');
            else if (n == 'x' && i + 2 < s.size() &&
                     std::isxdigit(static_cast<unsigned char>(s[i + 1])) &&
                     std::isxdigit(static_cast<unsigned char>(s[i + 2]))) {
                auto hexVal = [](char h) -> int {
                    if (h >= '0' && h <= '9') return h - '0';
                    if (h >= 'a' && h <= 'f') return h - 'a' + 10;
                    if (h >= 'A' && h <= 'F') return h - 'A' + 10;
                    return 0;
                };
                out.push_back(static_cast<char>((hexVal(s[i + 1]) << 4) | hexVal(s[i + 2])));
                i += 2;
            }
            else { out.push_back('\\'); out.push_back(n); }
        } else out.push_back(c);
    }
    return out;
}

namespace {
constexpr int kFinFieldCount[9] = {3, 4, 4, 4, 2, 2, 2, 4, 4};
const char *finance_param_name(int mode, int field) {
    static const char *names[9][4] = {
        {"Principal", "Annual Rate %", "Years", ""},
        {"Principal", "Annual Rate %", "Years", "Periods / Year"},
        {"Initial Flow", "Rate %", "Repeat Flow", "Periods"},
        {"Principal", "Annual Rate %", "Years", "Payments / Year"},
        {"Nominal APR %", "Compounding n", "", ""},
        {"Cost", "Selling Price", "", ""},
        {"Date1 YYYYMMDD", "Date2 YYYYMMDD", "", ""},
        {"Cost", "Salvage", "Life Years", "Year"},
        {"Face Value", "Coupon %", "Yield %", "Years"}};
    mode = std::clamp(mode, 0, 8);
    return field >= 0 && field < 4 ? names[mode][field] : "";
}

bool finance_eval_mode(int mode, const std::array<double, 4> &p, double &primary, std::string &out) {
    FastOut o;
    bool ok = true;
    primary = 0;
    switch (std::clamp(mode, 0, 8)) {
    case 0: {
        auto r = simple_interest(p[0], p[1], p[2]);
        if (r.ok) { o << "INTEREST = " << format_number(r.interest, 8) << "\nFV = " << format_number(r.futureValue, 8); primary = r.futureValue; }
        else { ok = false; o << r.error; }
        break;
    }
    case 1: {
        auto r = compound_interest(p[0], p[1], p[2], p[3]);
        if (r.ok) { o << "FV = " << format_number(r.futureValue, 8) << "\nINTEREST = " << format_number(r.interest, 8) << "\nEAR% = " << format_number(r.effectiveAnnualRatePct, 8); primary = r.futureValue; }
        else { ok = false; o << r.error; }
        break;
    }
    case 2: {
        const int periods = std::clamp(int(p[3]), 1, 24);
        std::vector<double> flows; flows.push_back(p[0]);
        for (int i = 0; i < periods; ++i) flows.push_back(p[2]);
        auto npv = net_present_value(p[1], flows);
        if (npv.ok) {
            primary = npv.npv;
            o << "NPV = " << format_number(npv.npv, 8);
            auto irr = internal_rate_of_return(flows);
            o << "\nIRR = " << (irr.ok ? format_number(irr.irrPct, 6) : irr.error);
        } else { ok = false; o << npv.error; }
        break;
    }
    case 3: {
        auto r = amortization(p[0], p[1], p[2], p[3]);
        if (r.ok) { primary = r.payment; o << "PAYMENT = " << format_number(r.payment, 8) << "\nTOTAL PAID = " << format_number(r.totalPaid, 8) << "\nTOTAL INTEREST = " << format_number(r.totalInterest, 8); }
        else { ok = false; o << r.error; }
        break;
    }
    case 4: {
        auto r = rate_convert(true, p[0], p[1]);
        if (r.ok) { primary = r.outputRatePct; o << "EFFECTIVE APR% = " << format_number(r.outputRatePct, 8); }
        else { ok = false; o << r.error; }
        break;
    }
    case 5: {
        auto r = cost_sell_margin(p[0], p[1]);
        if (r.ok) { primary = r.marginPct; o << "MARGIN% = " << format_number(r.marginPct, 8) << "\nMARKUP% = " << format_number(r.markupPct, 8) << "\nPROFIT = " << format_number(r.profit, 8); }
        else { ok = false; o << r.error; }
        break;
    }
    case 6: {
        auto split = [](double v, int &y, int &m, int &d) {
            const long long n = static_cast<long long>(llround_calc(v));
            y = int(n / 10000); m = int((n / 100) % 100); d = int(n % 100);
        };
        int y1, m1, d1, y2, m2, d2;
        split(p[0], y1, m1, d1); split(p[1], y2, m2, d2);
        auto r = days_between(y1, m1, d1, y2, m2, d2);
        if (r.ok) { primary = r.days; o << "DAYS = " << r.days; }
        else { ok = false; o << r.error; }
        break;
    }
    case 7: {
        auto r = depreciation(DepreciationMethod::StraightLine, p[0], p[1], p[2], p[3]);
        if (r.ok) { primary = r.depreciation; o << "DEPRECIATION = " << format_number(r.depreciation, 8) << "\nBOOK VALUE = " << format_number(r.bookValue, 8); }
        else { ok = false; o << r.error; }
        break;
    }
    default: {
        auto r = bond_price(p[0], p[1], p[2], p[3], 2);
        if (r.ok) {
            primary = r.price;
            o << "PRICE = " << format_number(r.price, 8) << "\nCOUPON = " << format_number(r.couponPayment, 8)
              << "\nCOUPONS = " << r.numberOfPayments << "\nTOTAL COUPONS = " << format_number(r.totalCoupons, 8)
              << "\nCOUPON PERIOD DAYS = 182.5 (365/2)"
              << "\nPV COUPONS = " << format_number(r.presentValueCoupons, 8)
              << "\nPV FACE = " << format_number(r.presentValueFace, 8);
        } else { ok = false; o << r.error; }
        break;
    }
    }
    out = o.str();
    return ok;
}

bool finance_solve_unknown(int mode, int field, double target, std::array<double, 4> &p, double &solved) {
    mode = std::clamp(mode, 0, 8);
    if (field < 0 || field >= kFinFieldCount[mode] || !std::isfinite(target)) return false;
    double lo = 0, hi = 0;
    switch (mode) {
    case 0: if (field == 0) { lo = 1e-6; hi = 1e12; } else if (field == 1) { lo = -99; hi = 1e4; } else if (field == 2) { lo = 1e-6; hi = 1e4; } else return false; break;
    case 1: if (field == 0) { lo = 1e-6; hi = 1e12; } else if (field == 1) { lo = -99; hi = 1e4; } else if (field == 2) { lo = 1e-6; hi = 1e4; } else if (field == 3) { lo = 1; hi = 365; } else return false; break;
    case 2: if (field == 0) { lo = -1e12; hi = 1e12; } else if (field == 1) { lo = -99; hi = 1e4; } else if (field == 2) { lo = -1e12; hi = 1e12; } else if (field == 3) { lo = 1; hi = 24; } else return false; break;
    case 3: if (field == 0) { lo = 1e-6; hi = 1e12; } else if (field == 1) { lo = 0; hi = 1e4; } else if (field == 2) { lo = 1e-6; hi = 1000; } else if (field == 3) { lo = 1; hi = 365; } else return false; break;
    case 4: if (field == 0) { lo = -99; hi = 1e4; } else if (field == 1) { lo = 1; hi = 365; } else return false; break;
    case 5: if (field == 0) { lo = 1e-6; hi = 1e12; } else if (field == 1) { lo = 1e-6; hi = 1e12; } else return false; break;
    case 6: if (field == 0 || field == 1) { lo = 19000101; hi = 29991231; } else return false; break;
    case 7: if (field == 0) { lo = 1e-6; hi = 1e12; } else if (field == 1) { lo = 0; hi = 1e12; } else if (field == 2) { lo = 1; hi = 100; } else return false; break;
    default: if (field == 0) { lo = 1e-6; hi = 1e12; } else if (field == 1) { lo = 0; hi = 1e4; } else if (field == 2) { lo = -99; hi = 1e4; } else if (field == 3) { lo = 1e-6; hi = 1000; } else return false; break;
    }
    const double orig = p[field];
    auto evalField = [&](double x, double &v) -> bool {
        auto q = p;
        q[static_cast<std::size_t>(field)] = x;
        double prim = 0;
        std::string dummy;
        if (!finance_eval_mode(mode, q, prim, dummy)) return false;
        v = prim - target;
        return std::isfinite(v);
    };
    bool found = false;
    double bestRoot = orig, bestDist = 1e300;
    auto consider = [&](double root) {
        const double dist = std::abs(root - orig);
        if (dist < bestDist) { bestDist = dist; bestRoot = root; found = true; }
    };
    double prevX = 0, prevF = 0;
    bool prevOk = false;
    const int N = 64;
    for (int i = 0; i <= N; ++i) {
        const double x = lo + (hi - lo) * i / N;
        double fv = 0;
        if (!evalField(x, fv)) { prevOk = false; continue; }
        if (std::abs(fv) < 1e-10) consider(x);
        if (prevOk && ((prevF < 0) != (fv < 0))) {
            double a = prevX, b = x, fa = prevF;
            for (int it = 0; it < 70; ++it) {
                const double mid = 0.5 * (a + b);
                double fm = 0;
                if (!evalField(mid, fm)) break;
                if (std::abs(fm) < 1e-10) { a = b = mid; break; }
                if ((fa < 0) != (fm < 0)) { b = mid; }
                else { a = mid; fa = fm; }
            }
            consider(0.5 * (a + b));
        }
        prevX = x; prevF = fv; prevOk = true;
    }
    if (!found) return false;
    p[static_cast<std::size_t>(field)] = bestRoot;
    solved = bestRoot;
    return true;
}
int prob_bin_count(int type, const std::array<double, 3> &params) {
    switch (type) {
    case 0: return 2;
    case 1: return std::clamp(int(params[1]), 2, 12);
    case 2: return std::clamp(int(params[1]), 3, 12);
    case 3: return std::clamp(int(params[1]), 2, 8);
    case 4: return 4;
    default: return std::clamp(int(params[2]), 2, 12);
    }
}
bool db_text_contains(const char *text, std::string_view query) {
    if (query.empty()) return true;
    if (!text) return false;
    return upper_ascii(text).find(upper_ascii(query)) != std::string::npos;
}
bool db_element_matches(const ElementInfo &e, std::string_view query) {
    if (query.empty()) return true;
    if (db_text_contains(e.symbol, query) || db_text_contains(e.name, query) ||
        db_text_contains(e.category, query)) return true;
    return std::to_string(e.z) == std::string(query);
}
bool db_constant_matches(const PhysicalConstantInfo &c, std::string_view query) {
    if (query.empty()) return true;
    return db_text_contains(c.symbol, query) || db_text_contains(c.name, query) ||
           db_text_contains(c.unit, query) || db_text_contains(c.valueText, query);
}
const char *const kDbCats[11] = {"", "Nonmetal", "Noble gas", "Alkali metal",
    "Alkaline earth metal", "Metalloid", "Halogen", "Post-transition metal",
    "Transition metal", "Lanthanide", "Actinide"};
const char *const kDbBlurbs[11] = {
    "IUPAC element category; select an element to inspect its atomic data.",
    "Poor conductors that form acidic oxides; includes H, C, N, O, P and S.",
    "Group 18 monatomic gases with filled valence shells and very low reactivity.",
    "Group 1 soft, highly reactive metals with one valence electron (+1 ions).",
    "Group 2 reactive metals with two valence electrons (+2 ions).",
    "Properties between metals and nonmetals; semiconductors such as B, Si, Ge and As.",
    "Group 17 reactive nonmetals one electron short of a full shell (-1 ions).",
    "Metals right of the transition series; lower melting points and amphoteric oxides.",
    "d-block metals with variable oxidation states and coloured compounds.",
    "Rare-earth f-block metals (Z 57-71) used in magnets, phosphors and lasers.",
    "Radioactive f-block metals (Z 89-103); includes uranium and plutonium."};
int db_cat_id(std::string_view name) {
    for (int i = 1; i < 11; ++i) if (ascii_ieq(name, kDbCats[i])) return i;
    return 0;
}
int db_resolve_cat(std::string_view raw, std::string_view current, bool &ok) {
    ok = true;
    const std::string arg = trim_ascii(std::string(raw));
    const int cur = db_cat_id(current);
    if (arg.empty() || ascii_ieq(arg, "NEXT")) return (cur + 1) % 11;
    if (ascii_ieq(arg, "PREV") || ascii_ieq(arg, "PREVIOUS")) return (cur + 10) % 11;
    if (ascii_ieq(arg, "ALL") || ascii_ieq(arg, "OFF") || ascii_ieq(arg, "CLEAR")) return 0;
    int found = db_cat_id(arg);
    if (!found) {
        if (ascii_ieq(arg, "TRANSITION")) found = 8;
        else if (ascii_ieq(arg, "ALKALI")) found = 3;
        else if (ascii_ieq(arg, "ALKALINE")) found = 4;
        else if (ascii_ieq(arg, "HALOGENS")) found = 6;
        else if (ascii_ieq(arg, "NOBLE") || ascii_ieq(arg, "NOBLE GASES")) found = 2;
        else if (ascii_ieq(arg, "RARE EARTH") || ascii_ieq(arg, "RARE EARTHS")) found = 9;
    }
    if (!found) ok = false;
    return found;
}
const char *db_category_blurb(std::string_view cat) { return kDbBlurbs[db_cat_id(cat)]; }
uint16_t db_category_tint(std::string_view cat) {
    if (cat.find("Noble") != std::string_view::npos) return 0xc71f;
    if (cat.find("Alkali") != std::string_view::npos) return 0xfdc0;
    if (cat.find("Alkaline") != std::string_view::npos) return 0xffe0;
    if (cat.find("Transition") != std::string_view::npos) return 0xce7f;
    if (cat.find("Lanthanide") != std::string_view::npos) return 0xdf7f;
    if (cat.find("Actinide") != std::string_view::npos) return 0xf7bf;
    if (cat.find("Halogen") != std::string_view::npos) return 0xb7ff;
    if (cat.find("Metalloid") != std::string_view::npos) return 0xbf7f;
    return divider();
}
std::string db_mass_text(int z, double mass, bool bracket, int digits = 8) {
    if (bracket && element_bracket_mass(z))
        return "[" + std::to_string(static_cast<int>(llround_calc(mass))) + "]";
    return format_number(mass, digits);
}
std::string db_shells_text(int z) {
    int shells[7] = {};
    const int n = element_shell_counts(z, shells);
    std::string out;
    for (int i = 0; i < n; ++i) {
        if (i) out.push_back(' ');
        out += std::to_string(shells[i]);
    }
    return out;
}
void db_draw_element_visual(Framebuffer &f, const ElementInfo &e, int x, int y, int w, int h) {
    const uint16_t bg = db_category_tint(e.category ? e.category : "");
    rounded_rect(f, x, y, w, h, 8, bg, true, gray());
    const int cx = x + w - 58, cy = y + h / 2;
    int shells[7] = {};
    const int sn = element_shell_counts(e.z, shells);
    for (int i = 0; i < sn; ++i) {
        const int r = 7 + i * 5;
        circle(f, cx, cy, r, kWhite, false);
        const int count = shells[i];
        for (int k = 0; k < count; ++k) {
            const double a = -1.5707963267948966 + 6.283185307179586 * k / std::max(1, count);
            f.rect(cx + static_cast<int>(std::cos(a) * r) - 1,
                   cy + static_cast<int>(std::sin(a) * r) - 1, 2, 2, blue());
        }
    }
    const int sx = x + 10;
    f.text(sx, y + 6, "ELEMENT TILE", muted(), 1, false);
    f.text(sx, y + 22, e.symbol ? e.symbol : "", ink(), 3, false);
    f.text(sx, y + h - 22, ("Z=" + std::to_string(e.z)).c_str(), ink(), 1, false);
}
std::string db_element_prose(int z, double mass, bool bracket = false) {
    const auto *e = find_element(z);
    if (!e) return "";
    const int period = z <= 2 ? 1 : z <= 10 ? 2 : z <= 18 ? 3 : z <= 36 ? 4 : z <= 54 ? 5 : z <= 86 ? 6 : 7;
    const bool fblock = (z >= 57 && z <= 71) || (z >= 89 && z <= 103);
    std::string out = e->symbol ? e->symbol : "";
    out += " ("; out += e->name ? e->name : ""; out += ", Z="; out += std::to_string(z);
    out += ") is a "; out += e->category ? e->category : "chemical element";
    out += " in period "; out += std::to_string(period);
    out += fblock ? " (f-block series). Atomic mass: " : ". Atomic mass: ";
    out += db_mass_text(z, mass, bracket, 8); out += ". ";
    out += db_category_blurb(e->category ? e->category : "");
    return out;
}
} // namespace

// Stored colour indices have a stable meaning across interface themes.
const uint16_t kSheetPalette[10] = {
    0xffff, 0x0000, 0x001f, 0xf800, 0x03e0, 0xf81f, 0x07ff, 0xffe0, 0xfd20, 0xbd96};
const char *const kSheetColorNames[10] = {
    "white", "black", "blue", "red", "green", "magenta", "cyan", "yellow", "orange", "gray"};

int parse_sheet_color(std::string_view raw) {
    if (raw.size() == 1 && raw[0] >= '0' && raw[0] <= '9') return raw[0] - '0';
    const std::string s = trim_ascii(std::string(raw));
    for (int i = 0; i < 10; ++i)
        if (ascii_ieq(s, kSheetColorNames[i])) return i;
    return -1;
}

inline int sheet_fill(uint16_t st) { return st & 0x0F; }
inline int sheet_fg(uint16_t st) { const int fg = (st >> 4) & 0x0F; return fg ? fg : 1; }
inline int sheet_align(uint16_t st) { return (st >> 8) & 0x03; }
inline int sheet_numfmt(uint16_t st) { return (st >> 10) & 0x03; }
inline uint16_t make_sheet_style(int fill, int fg, int align, int numfmt) {
    return static_cast<uint16_t>((fill & 0x0F) | ((fg & 0x0F) << 4) | ((align & 0x03) << 8) |
                                 ((numfmt & 0x03) << 10));
}

std::string csv_escape_field(const std::string &f, char delim) {
    bool quote = false;
    for (char c : f) if (c == delim || c == '"' || c == '\r' || c == '\n') { quote = true; break; }
    if (!quote) return f;
    std::string out = "\"";
    for (char c : f) {
        if (c == '"') out += "\"\"";
        else out.push_back(c);
    }
    out.push_back('"');
    return out;
}

bool parse_csv_text(std::string_view text, char delim, std::vector<std::vector<std::string>> &rows) {
    rows.clear();
    std::vector<std::string> row;
    std::string field;
    bool inQuotes = false;
    bool any = false;
    for (std::size_t i = 0; i < text.size(); ++i) {
        const char c = text[i];
        if (inQuotes) {
            if (c == '"') {
                if (i + 1 < text.size() && text[i + 1] == '"') { field.push_back('"'); ++i; }
                else inQuotes = false;
            } else field.push_back(c);
        } else if (c == '"' && field.empty()) {
            inQuotes = true;
            any = true;
        } else if (c == delim) {
            row.push_back(field);
            field.clear();
            any = true;
        } else if (c == '\r' || c == '\n') {
            if (c == '\r' && i + 1 < text.size() && text[i + 1] == '\n') ++i;
            row.push_back(field);
            field.clear();
            rows.push_back(row);
            row.clear();
            any = false;
        } else {
            field.push_back(c);
            any = true;
        }
    }
    if (inQuotes) return false;
    if (any || !field.empty() || !row.empty()) {
        row.push_back(field);
        rows.push_back(row);
    }
    return true;
}

std::string cell_ref_name(int row, int col) {
    if (row < 0 || row >= 999 || col < 0 || col >= 26) return "?";
    return std::string(1, char('A' + col)) + std::to_string(row + 1);
}
std::string translate_sheet_formula(const std::string &raw, int row, int col, int dr, int dc) {
    (void)row; (void)col;
    if (raw.empty() || raw[0] != '=') return raw;
    std::string out = "=";
    const std::string &src = raw;
    for (std::size_t i = 1; i < src.size();) {
        const std::size_t start = i;
        bool absC = false, absR = false;
        const bool leftOk = i == 0 || is_ref_boundary(src[i - 1]);
        if (src[i] == '$') { absC = true; }
        std::size_t ci = i + (src[i] == '$' ? 1 : 0);
        if (leftOk && ci + 1 < src.size()) {
            const int cc = col_index(src[ci]);
            if (cc >= 0) {
                std::size_t ri = ci + 1;
                bool ar = false;
                if (ri < src.size() && src[ri] == '$') { ar = true; ++ri; }
                std::size_t end = ri;
                while (end < src.size() && std::isdigit(static_cast<unsigned char>(src[end]))) ++end;
                const bool rightOk = end >= src.size() || is_ref_boundary(src[end]);
                if (rightOk && end > ri && end - ri <= 3) {
                    int rr = 0;
                    for (std::size_t k = ri; k < end; ++k) rr = rr * 10 + (src[k] - '0');
                    if (rr >= 1 && rr <= 999) {
                        int nr = absR ? rr - 1 : (rr - 1 + dr);
                        int nc = absC ? cc : (cc + dc);
                        if (nr < 0 || nr >= 999 || nc < 0 || nc >= 26) out += "?";
                        else {
                            if (absC) out += '$';
                            out.push_back(char('A' + nc));
                            if (ar) out += '$';
                            out += std::to_string(nr + 1);
                        }
                        i = end;
                        continue;
                    }
                }
            }
        }
        if (i == start) { out.push_back(src[i]); ++i; }
    }
    return out;
}

bool valid_python_source(const std::string &script) {
    if (script.size() > 8192) return false;
    int lines = 1;
    int lineLength = 0;
    for (char c : script) {
        if (c == '\n') { ++lines; lineLength = 0; if (lines > 300) return false; continue; }
        if (c == '\r') continue;
        if (c != '\t' && static_cast<unsigned char>(c) >= 127) return false;
        if (++lineLength > 255) return false;
    }
    return true;
}

std::string format_sheet_number(double v, int fmt) {
    if (fmt == 1) { char b[64]; std::snprintf(b, sizeof b, "%.2f", v); return b; }
    if (fmt == 2) { char b[64]; std::snprintf(b, sizeof b, "%.4f", v); return b; }
    if (fmt == 3) { char b[64]; std::snprintf(b, sizeof b, "%.2f%%", v * 100.0); return b; }
    return format_sheet_value(v);
}
} // namespace

double Application::db_element_mass(int z) const {
    for (int i = 0; i < db_weight_override_count_; ++i)
        if (db_weight_overrides_[static_cast<std::size_t>(i)].index == z)
            return db_weight_overrides_[static_cast<std::size_t>(i)].value;
    const auto *e = find_element(z);
    return e ? e->atomicMass : 0.0;
}

double Application::db_constant_value(int index) const {
    for (int i = 0; i < db_const_override_count_; ++i)
        if (db_const_overrides_[static_cast<std::size_t>(i)].index == index)
            return db_const_overrides_[static_cast<std::size_t>(i)].value;
    const auto &c = physical_constant(index);
    return c.value;
}

bool Application::db_set_element_mass(int z, double value) {
    if (z < 1 || z > element_count() || !std::isfinite(value) || value <= 0 || std::abs(value) > 1e9)
        return false;
    for (int i = 0; i < db_weight_override_count_; ++i)
        if (db_weight_overrides_[static_cast<std::size_t>(i)].index == z) {
            db_weight_overrides_[static_cast<std::size_t>(i)].value = value;
            return true;
        }
    if (db_weight_override_count_ >= kDbMaxOverrides) return false;
    db_weight_overrides_[static_cast<std::size_t>(db_weight_override_count_++)] = {z, value};
    return true;
}

bool Application::db_set_constant_value(int index, double value) {
    if (index < 0 || index >= physical_constant_count() || !std::isfinite(value) || std::abs(value) > 1e200)
        return false;
    for (int i = 0; i < db_const_override_count_; ++i)
        if (db_const_overrides_[static_cast<std::size_t>(i)].index == index) {
            db_const_overrides_[static_cast<std::size_t>(i)].value = value;
            return true;
        }
    if (db_const_override_count_ >= kDbMaxOverrides) return false;
    db_const_overrides_[static_cast<std::size_t>(db_const_override_count_++)] = {index, value};
    return true;
}

void Application::db_reset_element_mass(int z) {
    for (int i = 0; i < db_weight_override_count_; ++i)
        if (db_weight_overrides_[static_cast<std::size_t>(i)].index == z) {
            for (int j = i; j + 1 < db_weight_override_count_; ++j)
                db_weight_overrides_[static_cast<std::size_t>(j)] = db_weight_overrides_[static_cast<std::size_t>(j + 1)];
            --db_weight_override_count_;
            db_weight_overrides_[static_cast<std::size_t>(db_weight_override_count_)] = {};
            return;
        }
}

void Application::db_reset_constant_value(int index) {
    for (int i = 0; i < db_const_override_count_; ++i)
        if (db_const_overrides_[static_cast<std::size_t>(i)].index == index) {
            for (int j = i; j + 1 < db_const_override_count_; ++j)
                db_const_overrides_[static_cast<std::size_t>(j)] = db_const_overrides_[static_cast<std::size_t>(j + 1)];
            --db_const_override_count_;
            db_const_overrides_[static_cast<std::size_t>(db_const_override_count_)] = {};
            return;
        }
}

bool Application::db_drawer_contains(int item) const {
    for (int i = 0; i < db_drawer_count_; ++i) if (db_drawer_[static_cast<std::size_t>(i)] == item) return true;
    return false;
}

bool Application::db_drawer_add(int item) {
    if (db_drawer_count_ >= kDbDrawerMax || db_drawer_contains(item)) return false;
    db_drawer_[static_cast<std::size_t>(db_drawer_count_++)] = item;
    return true;
}

bool Application::db_drawer_remove(int item) {
    for (int i = 0; i < db_drawer_count_; ++i)
        if (db_drawer_[static_cast<std::size_t>(i)] == item) {
            for (int j = i; j + 1 < db_drawer_count_; ++j)
                db_drawer_[static_cast<std::size_t>(j)] = db_drawer_[static_cast<std::size_t>(j + 1)];
            --db_drawer_count_;
            db_drawer_[static_cast<std::size_t>(db_drawer_count_)] = 0;
            db_drawer_sel_ = std::clamp(db_drawer_sel_, 0, std::max(0, db_drawer_count_ - 1));
            return true;
        }
    return false;
}

bool Application::storage_put(const std::string &rawName, const std::string &rawKind, const std::string &content) {
    const std::string name = upper_ascii(trim_ascii(rawName));
    if (!valid_storage_name(name) || content.size() > kStorageFileMax) return false;
    const std::string kind = normalize_kind(name, rawKind);
    if (kind.empty() || kind.size() > 8) return false;
    int idx = storage_find(name);
    std::size_t before = 0;
    if (idx >= 0) before = storage_files_[static_cast<std::size_t>(idx)].content.size();
    if (idx < 0 && storage_count_ >= kStorageMaxFiles) return false;
    if (storage_used_bytes() - before + content.size() > kStorageContentBudget) return false;
    if (idx < 0) idx = storage_count_++;
    storage_files_[static_cast<std::size_t>(idx)] = {name, kind, content};
    return true;
}

int Application::storage_find(const std::string &rawName) const {
    const std::string name = upper_ascii(trim_ascii(rawName));
    for (int i = 0; i < storage_count_; ++i)
        if (storage_files_[static_cast<std::size_t>(i)].name == name) return i;
    return -1;
}

bool Application::storage_delete(const std::string &rawName) {
    const std::string name = upper_ascii(trim_ascii(rawName));
    const int idx = storage_find(name);
    if (idx < 0) return false;
    if (storage_files_[static_cast<std::size_t>(idx)].kind == "DIR") {
        for (int i = 0; i < storage_count_; ++i)
            if (i != idx && storage_files_[static_cast<std::size_t>(i)].name.rfind(name + "/", 0) == 0) return false;
    }
    for (int i = idx; i + 1 < storage_count_; ++i)
        storage_files_[static_cast<std::size_t>(i)] = storage_files_[static_cast<std::size_t>(i + 1)];
    if (storage_count_ > 0) --storage_count_;
    storage_files_[static_cast<std::size_t>(storage_count_)] = {};
    if (storage_selected_ >= storage_count_) storage_selected_ = std::max(0, storage_count_ - 1);
    return true;
}

int Application::storage_used_bytes() const {
    int total = 0;
    for (int i = 0; i < storage_count_; ++i) total += static_cast<int>(storage_files_[static_cast<std::size_t>(i)].content.size());
    return total;
}

std::string Application::make_backup_payload() const {
    Application temp(*this);
    temp.storage_files_.fill({});
    temp.storage_count_ = 0;
    temp.storage_selected_ = 0;
    temp.memory_tab_ = 0;
    temp.memory_group_selected_ = 0;
    temp.storage_message_.clear();
    temp.modal_open_ = false;
    temp.page_ = Page::Home;
    temp.sheet_edit_ = false;
    temp.message_.clear();
    temp.exam_armed_ = false;
    return temp.session();
}

namespace {
std::string stats_b64_encode(const std::string &bytes) {
    static const char table[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    std::string out;
    out.reserve((bytes.size() + 2) / 3 * 4);
    for (std::size_t i = 0; i < bytes.size(); i += 3) {
        const unsigned b0 = static_cast<unsigned char>(bytes[i]);
        const unsigned b1 = i + 1 < bytes.size() ? static_cast<unsigned char>(bytes[i + 1]) : 0;
        const unsigned b2 = i + 2 < bytes.size() ? static_cast<unsigned char>(bytes[i + 2]) : 0;
        const unsigned v = (b0 << 16) | (b1 << 8) | b2;
        out.push_back(table[(v >> 18) & 63]);
        out.push_back(table[(v >> 12) & 63]);
        out.push_back(i + 1 < bytes.size() ? table[(v >> 6) & 63] : '=');
        out.push_back(i + 2 < bytes.size() ? table[v & 63] : '=');
    }
    return out;
}

bool stats_b64_decode(std::string_view text, std::string &out) {
    out.clear();
    if (text == "-") return true;
    if (text.size() % 4 != 0) return false;
    auto val = [](char c) -> int {
        if (c >= 'A' && c <= 'Z') return c - 'A';
        if (c >= 'a' && c <= 'z') return c - 'a' + 26;
        if (c >= '0' && c <= '9') return c - '0' + 52;
        if (c == '+') return 62;
        if (c == '/') return 63;
        return -1;
    };
    out.reserve(text.size() / 4 * 3);
    for (std::size_t i = 0; i < text.size(); i += 4) {
        const bool last = i + 4 == text.size();
        const int a = val(text[i]), b = val(text[i + 1]);
        if (a < 0 || b < 0) return false;
        const char c3 = text[i + 2], c4 = text[i + 3];
        const int c = c3 == '=' ? 0 : val(c3);
        const int d = c4 == '=' ? 0 : val(c4);
        if (c < 0 || d < 0) return false;
        if (!last && (c3 == '=' || c4 == '=')) return false;
        if (c3 == '=' && c4 != '=') return false;
        if ((c3 == '=' || c4 == '=') && i + 4 != text.size()) return false;
        const unsigned v = unsigned((a << 18) | (b << 12) | (c << 6) | d);
        out.push_back(static_cast<char>((v >> 16) & 255));
        if (c3 != '=') out.push_back(static_cast<char>((v >> 8) & 255));
        if (c4 != '=') out.push_back(static_cast<char>(v & 255));
    }
    return true;
}
} // namespace

Application::StatsList &Application::stats_list_mut(int listIndex) {
    const int file = std::clamp(stats_list_file_, 0, 5);
    const int index = std::clamp(listIndex, 0, kStatsListCount - 1);
    return stats_files_[static_cast<std::size_t>(file)][static_cast<std::size_t>(index)];
}

const Application::StatsList &Application::stats_list_ref(int listIndex) const {
    const int file = std::clamp(stats_list_file_, 0, 5);
    const int index = std::clamp(listIndex, 0, kStatsListCount - 1);
    return stats_files_[static_cast<std::size_t>(file)][static_cast<std::size_t>(index)];
}

const double *Application::stats_list_data(int listIndex) const {
    return stats_list_ref(listIndex).data();
}

unsigned Application::stats_list_size(int listIndex) const {
    if (listIndex < 0 || listIndex >= kStatsListCount) return 0;
    return static_cast<unsigned>(stats_list_ref(listIndex).size());
}

double Application::stats_list_value(int listIndex, unsigned row) const {
    if (listIndex < 0 || listIndex >= kStatsListCount || row >= stats_list_size(listIndex)) return 0.0;
    return stats_list_ref(listIndex)[row];
}

unsigned Application::stats_total_values() const {
    unsigned total = 0;
    for (const auto &file : stats_files_)
        for (const auto &list : file) total += static_cast<unsigned>(list.size());
    return total;
}

bool Application::stats_list_append(int listIndex, double value) {
    if (listIndex < 0 || listIndex >= kStatsListCount || !std::isfinite(value)) return false;
    auto &list = stats_list_mut(listIndex);
    if (list.size() >= static_cast<std::size_t>(kStatsListMax)) return false;
    if (stats_total_values() >= kStatsTotalValueBudget) return false;
    list.push_back(value);
    return true;
}

bool Application::stats_list_set_values(int listIndex, const double *values, unsigned count) {
    if (listIndex < 0 || listIndex >= kStatsListCount || count > static_cast<unsigned>(kStatsListMax)) return false;
    if (count > 0 && !values) return false;
    for (unsigned i = 0; i < count; ++i) if (!std::isfinite(values[i])) return false;
    auto &list = stats_list_mut(listIndex);
    const unsigned oldSize = static_cast<unsigned>(list.size());
    const unsigned total = stats_total_values();
    const unsigned base = total >= oldSize ? total - oldSize : 0;
    const unsigned limit = std::max(kStatsTotalValueBudget, total);
    if (base + count > limit) return false;
    if (count == 0) {
        StatsList empty;
        list.swap(empty);
    } else {
        list.assign(values, values + count);
    }
    return true;
}

bool Application::stats_list_clear_index(int listIndex) {
    if (listIndex < 0 || listIndex >= kStatsListCount) return false;
    StatsList empty;
    stats_list_mut(listIndex).swap(empty);
    return true;
}

bool Application::stats_list_transfer(int src, int dst, bool move) {
    if (src < 0 || dst < 0 || src >= kStatsListCount || dst >= kStatsListCount || src == dst) return false;
    const unsigned n = stats_list_size(src);
    if (n > static_cast<unsigned>(kStatsListMax)) return false;
    const unsigned oldDst = stats_list_size(dst);
    const unsigned total = stats_total_values();
    auto &source = stats_list_mut(src);
    auto &dest = stats_list_mut(dst);
    if (move) {
        dest = std::move(source);
        StatsList empty;
        source.swap(empty);
        return true;
    }
    const unsigned base = total >= oldDst ? total - oldDst : 0;
    const unsigned limit = std::max(kStatsTotalValueBudget, total);
    if (base + n > limit) return false;
    dest = source;
    return true;
}

bool Application::stats_list_swap(int a, int b) {
    if (a < 0 || b < 0 || a >= kStatsListCount || b >= kStatsListCount || a == b) return false;
    std::swap(stats_list_mut(a), stats_list_mut(b));
    return true;
}

void Application::stats_list_select(int listIndex) {
    stats_list_ = std::clamp(listIndex, 0, kStatsListCount - 1);
}

std::string Application::stats_serialize_lists(int file) const {
    const int idx = std::clamp(file < 0 ? stats_list_file_ : file, 0, 5);
    const auto &lists = stats_files_[static_cast<std::size_t>(idx)];
    FastOut l2;
    l2 << "L2 " << setprecision(17) << lists[0].size();
    for (double v : lists[0]) l2 << ' ' << v;
    l2 << ' ' << int(kStatsExtraLists);
    for (int j = 1; j < kStatsListCount; ++j) l2 << ' ' << lists[static_cast<std::size_t>(j)].size();
    for (int j = 1; j < kStatsListCount; ++j)
        for (double v : lists[static_cast<std::size_t>(j)]) l2 << ' ' << v;
    FastOut l3;
    l3 << "L3";
    std::size_t total = 0;
    for (const auto &list : lists) {
        l3 << ' ' << list.size();
        total += list.size();
    }
    std::string raw;
    raw.reserve(total * 8);
    for (const auto &list : lists) {
        for (double v : list) {
            uint64_t bits = 0;
            std::memcpy(&bits, &v, sizeof bits);
            for (int k = 0; k < 8; ++k) raw.push_back(static_cast<char>((bits >> (8 * k)) & 255));
        }
    }
    l3 << ' ' << (raw.empty() ? std::string("-") : stats_b64_encode(raw));
    const std::string text2 = l2.str();
    const std::string text3 = l3.str();
    return text3.size() < text2.size() ? text3 : text2;
}

bool Application::stats_deserialize_lists(std::string_view data, int file) {
    if (data.size() > 32000) return false;
    const int idx = std::clamp(file < 0 ? stats_list_file_ : file, 0, 5);
    std::array<StatsList, kStatsListCount> parsed{};
    if (data.size() >= 2 && data.substr(0, 2) == "L3") {
        FastIn in{std::string(data.substr(3))};
        std::array<unsigned, kStatsListCount> counts{};
        unsigned total = 0;
        for (int j = 0; j < kStatsListCount; ++j) {
            if (!(in >> counts[static_cast<std::size_t>(j)]) ||
                counts[static_cast<std::size_t>(j)] > static_cast<unsigned>(kStatsListMax))
                return false;
            total += counts[static_cast<std::size_t>(j)];
        }
        if (total > static_cast<unsigned>(kStatsListCount * kStatsListMax)) return false;
        std::string b64, tail;
        if (!(in >> b64) || (in >> tail)) return false;
        std::string raw;
        if (!stats_b64_decode(b64, raw)) return false;
        if (raw.size() != static_cast<std::size_t>(total) * 8) return false;
        std::size_t off = 0;
        for (int j = 0; j < kStatsListCount; ++j) {
            auto &list = parsed[static_cast<std::size_t>(j)];
            list.reserve(counts[static_cast<std::size_t>(j)]);
            for (unsigned i = 0; i < counts[static_cast<std::size_t>(j)]; ++i, off += 8) {
                uint64_t bits = 0;
                for (int k = 0; k < 8; ++k)
                    bits |= uint64_t(static_cast<unsigned char>(raw[off + static_cast<std::size_t>(k)])) << (8 * k);
                double v = 0;
                std::memcpy(&v, &bits, sizeof v);
                if (!std::isfinite(v)) return false;
                list.push_back(v);
            }
        }
    } else {
        const bool modern = data.size() >= 3 && data.substr(0, 3) == "L2 ";
        FastIn in{modern ? std::string(data.substr(3)) : std::string(data)};
        unsigned count = 0;
        if (!(in >> count) || count > static_cast<unsigned>(kStatsListMax)) return false;
        parsed[0].resize(count);
        for (unsigned i = 0; i < count; ++i)
            if (!(in >> parsed[0][i]) || !std::isfinite(parsed[0][i])) return false;
        int extraLists = 5;
        if (modern && (!(in >> extraLists) || extraLists != kStatsExtraLists)) return false;
        std::array<unsigned, kStatsExtraLists> counts{};
        for (int j = 0; j < extraLists; ++j)
            if (!(in >> counts[static_cast<std::size_t>(j)]) ||
                counts[static_cast<std::size_t>(j)] > static_cast<unsigned>(kStatsListMax))
                return false;
        for (int j = 0; j < extraLists; ++j) {
            auto &list = parsed[static_cast<std::size_t>(j + 1)];
            list.resize(counts[static_cast<std::size_t>(j)]);
            for (unsigned i = 0; i < counts[static_cast<std::size_t>(j)]; ++i)
                if (!(in >> list[i]) || !std::isfinite(list[i])) return false;
        }
        std::string tail;
        if (in >> tail) return false;
    }
    stats_files_[static_cast<std::size_t>(idx)] = std::move(parsed);
    return true;
}

void Application::stats_switch_file(int file) {
    if (file < 0 || file > 5 || file == stats_list_file_) return;
    stats_list_file_ = file;
    stats_list_ = std::clamp(stats_list_, 0, kStatsListCount - 1);
    stats_x_list_ = std::clamp(stats_x_list_, 0, kStatsListCount - 1);
    stats_y_list_ = std::clamp(stats_y_list_, 0, kStatsListCount - 1);
}

void Application::stats_set_graph_type(int type) {
    stats_graph_type_ = std::clamp(type, 0, 8);
    stats_graph_setups_[static_cast<std::size_t>(std::clamp(stats_graph_setup_, 0, 2))] =
        static_cast<uint8_t>(stats_graph_type_);
}

void Application::stats_select_graph_setup(int setup) {
    setup = std::clamp(setup, 0, 2);
    if (setup == stats_graph_setup_) return;
    stats_graph_setups_[static_cast<std::size_t>(stats_graph_setup_)] = static_cast<uint8_t>(stats_graph_type_);
    stats_graph_setup_ = setup;
    stats_graph_type_ = stats_graph_setups_[static_cast<std::size_t>(setup)];
}

std::string Application::geom_label_display(const GeoShape &shape) const {
    if (shape.expr.empty()) return shape.label;
    Environment e = env_;
    e.x = shape.x[0];
    e.variables[23] = shape.x[0];
    e.variables[24] = shape.y[0];
    if (geom_slider_on_) e.variables[18] = geom_slider_value_; // local S slider value
    auto r = calc_.evaluate(shape.expr, e);
    const std::string val = r ? format_number(r.value, 6) : "ERR";
    if (shape.label.empty()) return val;
    return shape.label + "=" + val;
}

namespace {
struct PngBits {
    const unsigned char *data = nullptr;
    std::size_t size = 0;
    std::size_t pos = 0;
    unsigned bitbuf = 0;
    int bitcnt = 0;
    bool bit(unsigned &out) {
        if (bitcnt == 0) {
            if (pos >= size) return false;
            bitbuf = data[pos++];
            bitcnt = 8;
        }
        out = bitbuf & 1u;
        bitbuf >>= 1;
        --bitcnt;
        return true;
    }
    bool bits(int n, unsigned &out) {
        out = 0;
        for (int i = 0; i < n; ++i) {
            unsigned b = 0;
            if (!bit(b)) return false;
            out |= b << i;
        }
        return true;
    }
    void align() { bitbuf = 0; bitcnt = 0; }
    bool byte(unsigned char &out) {
        if (bitcnt > 0) align();
        if (pos >= size) return false;
        out = data[pos++];
        return true;
    }
};
struct PngHuff {
    int counts[16]{};
    int symbols[288]{};
    int num = 0;
    bool build(const uint8_t *lengths, int n) {
        if (n <= 0 || n > 288) return false;
        std::memset(counts, 0, sizeof counts);
        for (int i = 0; i < n; ++i) {
            if (lengths[i] > 15) return false;
            if (lengths[i] > 0) ++counts[lengths[i]];
        }
        int offs[16]{};
        int total = 0;
        for (int l = 1; l <= 15; ++l) { offs[l] = total; total += counts[l]; }
        if (total == 0) return false;
        for (int i = 0; i < n; ++i)
            if (lengths[i] > 0) symbols[offs[lengths[i]]++] = i;
        num = n;
        return true;
    }
    bool decode(PngBits &br, int &sym) const {
        int code = 0, first = 0, index = 0;
        for (int len = 1; len <= 15; ++len) {
            unsigned b = 0;
            if (!br.bit(b)) return false;
            code |= int(b);
            const int count = counts[len];
            if (code - count < first) {
                const int idx = index + (code - first);
                if (idx < 0 || idx >= num) return false;
                sym = symbols[idx];
                return true;
            }
            index += count;
            first = (first + count) << 1;
            code <<= 1;
        }
        return false;
    }
};
bool png_inflate(const std::string &in, std::vector<uint8_t> &out, std::size_t expected) {
    if (in.size() < 6 || expected > 40000) return false;
    const unsigned cmf = static_cast<unsigned char>(in[0]);
    const unsigned flg = static_cast<unsigned char>(in[1]);
    if ((cmf & 0x0f) != 8 || (((cmf << 8) | flg) % 31) != 0 || (flg & 0x20)) return false;
    PngBits br{reinterpret_cast<const unsigned char *>(in.data()) + 2, in.size() - 2, 0, 0, 0};
    out.clear();
    out.reserve(expected);
    auto emit = [&](unsigned char c) -> bool {
        if (out.size() >= expected) return false;
        out.push_back(c);
        return true;
    };
    static const int lenBase[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31,
                                    35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258};
    static const int lenExtra[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3,
                                     4, 4, 4, 4, 5, 5, 5, 5, 0};
    static const int distBase[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193,
                                     257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145,
                                     8193, 12289, 16385, 24577};
    static const int distExtra[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8,
                                      9, 9, 10, 10, 11, 11, 12, 12, 13, 13};
    bool finalBlock = false;
    while (!finalBlock) {
        unsigned bf = 0, bt = 0;
        if (!br.bits(1, bf) || !br.bits(2, bt)) return false;
        finalBlock = bf != 0;
        if (bt == 0) {
            br.align();
            unsigned char b0, b1, b2, b3;
            if (!br.byte(b0) || !br.byte(b1) || !br.byte(b2) || !br.byte(b3)) return false;
            const unsigned len = unsigned(b0) | (unsigned(b1) << 8);
            const unsigned nlen = unsigned(b2) | (unsigned(b3) << 8);
            if ((len ^ 0xffffu) != nlen) return false;
            for (unsigned i = 0; i < len; ++i) {
                unsigned char c;
                if (!br.byte(c) || !emit(c)) return false;
            }
        } else if (bt == 1 || bt == 2) {
            PngHuff lit, dist;
            if (bt == 1) {
                uint8_t ll[288], dl[32];
                for (int i = 0; i < 288; ++i) ll[i] = i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8;
                for (int i = 0; i < 32; ++i) dl[i] = 5;
                if (!lit.build(ll, 288) || !dist.build(dl, 32)) return false;
            } else {
                unsigned hlit = 0, hdist = 0, hclen = 0;
                if (!br.bits(5, hlit) || !br.bits(5, hdist) || !br.bits(4, hclen)) return false;
                const int nl = int(hlit) + 257, nd = int(hdist) + 1, nc = int(hclen) + 4;
                if (nl > 286 || nd > 30 || nc > 19) return false;
                static const int order[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
                uint8_t clens[19]{};
                for (int i = 0; i < nc; ++i) {
                    unsigned v = 0;
                    if (!br.bits(3, v)) return false;
                    clens[order[i]] = static_cast<uint8_t>(v);
                }
                PngHuff clh;
                if (!clh.build(clens, 19)) return false;
                std::vector<uint8_t> lens(static_cast<std::size_t>(nl + nd), 0);
                int idx = 0;
                while (idx < nl + nd) {
                    int sym = 0;
                    if (!clh.decode(br, sym)) return false;
                    if (sym < 16) {
                        lens[static_cast<std::size_t>(idx++)] = static_cast<uint8_t>(sym);
                    } else if (sym == 16) {
                        if (idx == 0) return false;
                        unsigned r = 0;
                        if (!br.bits(2, r)) return false;
                        int rep = 3 + int(r);
                        if (idx + rep > nl + nd) return false;
                        const uint8_t prev = lens[static_cast<std::size_t>(idx - 1)];
                        while (rep--) lens[static_cast<std::size_t>(idx++)] = prev;
                    } else if (sym == 17) {
                        unsigned r = 0;
                        if (!br.bits(3, r)) return false;
                        int rep = 3 + int(r);
                        if (idx + rep > nl + nd) return false;
                        while (rep--) lens[static_cast<std::size_t>(idx++)] = 0;
                    } else if (sym == 18) {
                        unsigned r = 0;
                        if (!br.bits(7, r)) return false;
                        int rep = 11 + int(r);
                        if (idx + rep > nl + nd) return false;
                        while (rep--) lens[static_cast<std::size_t>(idx++)] = 0;
                    } else return false;
                }
                if (!lit.build(lens.data(), nl) || !dist.build(lens.data() + nl, nd)) return false;
            }
            while (true) {
                int sym = 0;
                if (!lit.decode(br, sym)) return false;
                if (sym < 256) {
                    if (!emit(static_cast<unsigned char>(sym))) return false;
                } else if (sym == 256) {
                    break;
                } else if (sym <= 285) {
                    const int li = sym - 257;
                    unsigned e = 0;
                    if (lenExtra[li] && !br.bits(lenExtra[li], e)) return false;
                    const int length = lenBase[li] + int(e);
                    int d = 0;
                    if (!dist.decode(br, d) || d >= 30) return false;
                    unsigned de = 0;
                    if (distExtra[d] && !br.bits(distExtra[d], de)) return false;
                    const int distance = distBase[d] + int(de);
                    if (distance <= 0 || distance > static_cast<int>(out.size())) return false;
                    for (int k = 0; k < length; ++k) {
                        if (out.size() >= expected) return false;
                        out.push_back(out[out.size() - static_cast<std::size_t>(distance)]);
                    }
                } else return false;
            }
        } else return false;
    }
    return out.size() == expected;
}

bool decode_png_image(std::string_view text, int &w, int &h, std::array<uint8_t, 4096> &src) {
    static const unsigned char sig[8] = {0x89, 'P', 'N', 'G', 0x0d, 0x0a, 0x1a, 0x0a};
    if (text.size() < 33 || std::memcmp(text.data(), sig, 8) != 0) return false;
    auto be32 = [&](std::size_t off) -> uint32_t {
        return (uint32_t(static_cast<unsigned char>(text[off])) << 24) |
               (uint32_t(static_cast<unsigned char>(text[off + 1])) << 16) |
               (uint32_t(static_cast<unsigned char>(text[off + 2])) << 8) |
               uint32_t(static_cast<unsigned char>(text[off + 3]));
    };
    std::size_t pos = 8;
    bool gotIHDR = false;
    int bitDepth = 0, colorType = -1, interlace = 0;
    std::vector<uint8_t> idat, palette;
    bool gotEnd = false;
    while (pos + 12 <= text.size()) {
        const uint32_t len = be32(pos);
        if (len > text.size() - pos - 12) return false;
        const std::string_view type = text.substr(pos + 4, 4);
        const unsigned char *data = reinterpret_cast<const unsigned char *>(text.data() + pos + 8);
        if (type == "IHDR") {
            if (len != 13 || gotIHDR) return false;
            const uint32_t pw = (uint32_t(data[0]) << 24) | (uint32_t(data[1]) << 16) | (uint32_t(data[2]) << 8) | data[3];
            const uint32_t ph = (uint32_t(data[4]) << 24) | (uint32_t(data[5]) << 16) | (uint32_t(data[6]) << 8) | data[7];
            if (pw < 1 || pw > 64 || ph < 1 || ph > 64 || pw * ph > 4096) return false;
            w = int(pw); h = int(ph);
            bitDepth = data[8]; colorType = data[9];
            if (data[10] != 0 || data[11] != 0 || (data[12] != 0 && data[12] != 1)) return false;
            if (colorType != 0 && colorType != 2 && colorType != 3 && colorType != 4 && colorType != 6) return false;
            if (bitDepth != 1 && bitDepth != 2 && bitDepth != 4 && bitDepth != 8 && bitDepth != 16) return false;
            if (colorType != 0 && colorType != 3 && bitDepth < 8) return false;
            if (colorType == 3 && bitDepth == 16) return false;
            interlace = data[12];
            gotIHDR = true;
        } else if (type == "PLTE") {
            if (len == 0 || len % 3 != 0 || len > 768) return false;
            palette.assign(data, data + len);
        } else if (type == "IDAT") {
            if (!gotIHDR) return false;
            if (idat.size() + len > 6144) return false;
            idat.insert(idat.end(), data, data + len);
        } else if (type == "IEND") {
            gotEnd = true;
            break;
        }
        pos += 12 + len;
    }
    if (!gotIHDR || !gotEnd || idat.empty()) return false;
    const int channels = colorType == 0 || colorType == 3 ? 1 : colorType == 2 ? 3 : colorType == 4 ? 2 : 4;
    if (colorType == 3 && palette.empty()) return false;
    const int pixelBytes = channels * (bitDepth / 8);
    const int filterBpp = std::max(1, pixelBytes);
    const int bitsPerPixel = channels * bitDepth;
    static const int passX[7] = {0, 4, 0, 2, 0, 1, 0};
    static const int passY[7] = {0, 0, 4, 0, 2, 0, 1};
    static const int passDX[7] = {8, 8, 4, 4, 2, 2, 1};
    static const int passDY[7] = {8, 8, 8, 4, 4, 2, 2};
    const int passes = interlace ? 7 : 1;
    int pw[7]{}, ph[7]{};
    std::size_t expected = 0;
    for (int p = 0; p < passes; ++p) {
        if (interlace) {
            pw[p] = w > passX[p] ? (w - passX[p] + passDX[p] - 1) / passDX[p] : 0;
            ph[p] = h > passY[p] ? (h - passY[p] + passDY[p] - 1) / passDY[p] : 0;
        } else {
            pw[p] = w; ph[p] = h;
        }
        if (pw[p] > 0 && ph[p] > 0) {
            const int stride = (pw[p] * bitsPerPixel + 7) / 8;
            expected += static_cast<std::size_t>(ph[p]) * (static_cast<std::size_t>(stride) + 1);
        }
    }
    std::vector<uint8_t> raw;
    if (!png_inflate(std::string(reinterpret_cast<const char *>(idat.data()), idat.size()), raw, expected))
        return false;
    auto paeth = [](int a, int b, int c) -> int {
        const int p = a + b - c;
        const int pa = std::abs(p - a), pb = std::abs(p - b), pc = std::abs(p - c);
        if (pa <= pb && pa <= pc) return a;
        if (pb <= pc) return b;
        return c;
    };
    std::size_t rawPos = 0;
    for (int p = 0; p < passes; ++p) {
        if (pw[p] <= 0 || ph[p] <= 0) continue;
        const int stride = (pw[p] * bitsPerPixel + 7) / 8;
        std::vector<uint8_t> cur(static_cast<std::size_t>(stride), 0), prev(static_cast<std::size_t>(stride), 0);
        const int ox = interlace ? passX[p] : 0, oy = interlace ? passY[p] : 0;
        const int sx = interlace ? passDX[p] : 1, sy = interlace ? passDY[p] : 1;
        for (int py = 0; py < ph[p]; ++py) {
            if (rawPos >= raw.size()) return false;
            const int ft = raw[rawPos++];
            if (ft < 0 || ft > 4) return false;
            for (int i = 0; i < stride; ++i) {
                const int a = i >= filterBpp ? int(cur[static_cast<std::size_t>(i - filterBpp)]) : 0;
                const int b = prev[static_cast<std::size_t>(i)];
                const int c = i >= filterBpp ? int(prev[static_cast<std::size_t>(i - filterBpp)]) : 0;
                if (rawPos >= raw.size()) return false;
                int v = raw[rawPos++];
                if (ft == 1) v += a;
                else if (ft == 2) v += b;
                else if (ft == 3) v += (a + b) / 2;
                else if (ft == 4) v += paeth(a, b, c);
                cur[static_cast<std::size_t>(i)] = static_cast<uint8_t>(v & 255);
            }
            const int y = oy + py * sy;
            for (int px = 0; px < pw[p]; ++px) {
                int r = 0, g = 0, bl = 0;
                if (bitDepth < 8) {
                    const int bit = px * bitDepth;
                    const unsigned mask = (1u << bitDepth) - 1u;
                    const unsigned idx =
                        (static_cast<unsigned>(cur[static_cast<std::size_t>(bit >> 3)]) >>
                         (8 - bitDepth - (bit & 7))) & mask;
                    if (colorType == 3) {
                        if (static_cast<std::size_t>(idx) * 3 + 2 >= palette.size()) return false;
                        r = palette[idx * 3]; g = palette[idx * 3 + 1]; bl = palette[idx * 3 + 2];
                    } else {
                        r = g = bl = static_cast<int>(idx * 255u / mask);
                    }
                } else {
                    const std::size_t at = static_cast<std::size_t>(px) * static_cast<std::size_t>(pixelBytes);
                    auto sample = [&](int ch) -> int {
                        return cur[at + static_cast<std::size_t>(ch) * (bitDepth == 16 ? 2u : 1u)];
                    };
                    if (colorType == 0 || colorType == 4) {
                        r = g = bl = sample(0);
                    } else if (colorType == 2 || colorType == 6) {
                        r = sample(0); g = sample(1); bl = sample(2);
                    } else {
                        const unsigned idx = cur[at];
                        if (static_cast<std::size_t>(idx) * 3 + 2 >= palette.size()) return false;
                        r = palette[idx * 3]; g = palette[idx * 3 + 1]; bl = palette[idx * 3 + 2];
                    }
                }
                const int x = ox + px * sx;
                src[static_cast<std::size_t>(y * w + x)] =
                    static_cast<uint8_t>(std::clamp((r * 299 + g * 587 + bl * 114) / 1000, 0, 255));
            }
            prev = cur;
        }
    }
    return rawPos == expected;
}

bool hex_decode_text(std::string_view s, std::string &out) {
    if (s.size() % 2 != 0) return false;
    auto hexVal = [](char h) -> int {
        if (h >= '0' && h <= '9') return h - '0';
        if (h >= 'a' && h <= 'f') return h - 'a' + 10;
        if (h >= 'A' && h <= 'F') return h - 'A' + 10;
        return -1;
    };
    out.clear();
    out.reserve(s.size() / 2);
    for (std::size_t i = 0; i < s.size(); i += 2) {
        const int a = hexVal(s[i]), b = hexVal(s[i + 1]);
        if (a < 0 || b < 0) return false;
        out.push_back(static_cast<char>((a << 4) | b));
    }
    return true;
}
} // namespace

unsigned Application::geom_measure_icon_mask() const {
    if (geom_selected_ < 0 || geom_selected_ >= geom_scene_.count) return 0;
    const auto &s = geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)];
    unsigned m = 0;
    auto bit = [&](int i) { m |= 1u << i; };
    if (!s.label.empty()) bit(16);
    if (!s.expr.empty()) bit(17);
    if (s.kind == 0) { bit(0); }
    else if (s.kind >= 1 && s.kind <= 4) {
        bit(0); bit(1); bit(2);
        if (s.kind == 4) bit(10);
    } else if (s.kind == 5) {
        bit(0); bit(5); bit(6); bit(8);
    } else if (s.kind == 6) {
        bit(7); bit(8);
    } else if (s.kind == 7) {
        bit(0); bit(1);
    }
    return m;
}

void Application::geom_timeline_reset() {
    geom_anim_active_ = false;
    geom_anim_paused_ = false;
    geom_anim_loop_ = false;
    geom_anim_speed_ = 1;
    geom_anim_shape_ = -1;
    geom_anim_steps_ = 0;
    geom_anim_frame_ = 0;
    geom_anim_dx_ = 0;
    geom_anim_dy_ = 0;
    geom_track_count_ = 0;
    geom_track_sel_ = 0;
    geom_tracks_.fill(GeomAnimTrack{});
}

void Application::geom_timeline_sync_legacy() {
    if (geom_track_count_ <= 0) {
        geom_anim_shape_ = -1;
        geom_anim_dx_ = 0;
        geom_anim_dy_ = 0;
        return;
    }
    const auto &t = geom_tracks_[0];
    geom_anim_shape_ = t.shape;
    if (t.keyCount > 0) {
        geom_anim_dx_ = t.keys[static_cast<std::size_t>(t.keyCount - 1)].dx;
        geom_anim_dy_ = t.keys[static_cast<std::size_t>(t.keyCount - 1)].dy;
    }
}

void Application::geom_track_eval(const GeomAnimTrack &t, int frame, double &dx, double &dy) const {
    dx = 0;
    dy = 0;
    if (t.keyCount <= 0) return;
    if (t.keyCount == 1 || frame <= t.keys[0].frame) {
        dx = t.keys[0].dx;
        dy = t.keys[0].dy;
        return;
    }
    for (int i = 0; i + 1 < t.keyCount; ++i) {
        const auto &a = t.keys[static_cast<std::size_t>(i)];
        const auto &b = t.keys[static_cast<std::size_t>(i + 1)];
        if (frame <= b.frame) {
            const int span = b.frame - a.frame;
            double u = span > 0 ? std::clamp(double(frame - a.frame) / double(span), 0.0, 1.0) : 1.0;
            if (t.easing == 1) u = u * u;
            else if (t.easing == 2) u = 1.0 - (1.0 - u) * (1.0 - u);
            else if (t.easing == 3) u = u < 0.5 ? 2.0 * u * u : 1.0 - 2.0 * (1.0 - u) * (1.0 - u);
            else if (t.easing == 4) u = u >= 1.0 ? 1.0 : 0.0;
            dx = a.dx + (b.dx - a.dx) * u;
            dy = a.dy + (b.dy - a.dy) * u;
            return;
        }
    }
    dx = t.keys[static_cast<std::size_t>(t.keyCount - 1)].dx;
    dy = t.keys[static_cast<std::size_t>(t.keyCount - 1)].dy;
}

bool Application::geom_timeline_apply(int target) {
    if (target < 0 || target > geom_anim_steps_ || geom_track_count_ <= 0 ||
        geom_track_count_ > kGeomTrackMax) return false;
    for (int i = 0; i < geom_track_count_; ++i) {
        const auto &t = geom_tracks_[static_cast<std::size_t>(i)];
        if (t.shape < 0 || t.shape >= geom_scene_.count || t.keyCount <= 0) return false;
        if (geom_scene_.shapes[static_cast<std::size_t>(t.shape)].locked) return false;
    }
    for (int i = 0; i < geom_track_count_; ++i) {
        auto &t = geom_tracks_[static_cast<std::size_t>(i)];
        double ndx = 0, ndy = 0;
        geom_track_eval(t, target, ndx, ndy);
        const double ddx = ndx - t.curDx, ddy = ndy - t.curDy;
        if (ddx != 0 || ddy != 0) {
            if (!geo_translate(geom_scene_, t.shape, ddx, ddy)) return false;
            t.curDx = ndx;
            t.curDy = ndy;
        }
    }
    geom_anim_frame_ = target;
    const int sel = std::clamp(geom_track_sel_, 0, geom_track_count_ - 1);
    geom_selected_ = geom_tracks_[static_cast<std::size_t>(sel)].shape;
    return true;
}

bool Application::geom_import_background(std::string_view text) {
    if (text.empty() || text.size() > 6144) return false;
    int w = 0, h = 0;
    std::array<uint8_t, 4096> src{};
    auto luminance = [](int r, int g, int b) -> uint8_t {
        return static_cast<uint8_t>(std::clamp((r * 299 + g * 587 + b * 114) / 1000, 0, 255));
    };
    auto finish = [&]() -> bool {
        if (w < 1 || h < 1 || w > 64 || h > 64 || w * h > 4096) return false;
        const int ow = std::min(w, 32), oh = std::min(h, 32);
        std::array<uint8_t, 32 * 32> out{};
        for (int y = 0; y < oh; ++y)
            for (int x = 0; x < ow; ++x) {
                const int sx = x * w / ow, sy = y * h / oh;
                out[static_cast<std::size_t>(y * 32 + x)] = src[static_cast<std::size_t>(sy * w + sx)];
            }
        geom_bg_pixels_ = out;
        geom_bg_w_ = ow;
        geom_bg_h_ = oh;
        geom_bg_crop_ = {0, 0, 1, 1};
        geom_bg_rot_ = 0;
        geom_bg_angle_ = 0;
        geom_bg_scale_x_ = geom_bg_scale_y_ = 1;
        geom_bg_shear_x_ = geom_bg_shear_y_ = 0;
        geom_bg_pan_x_ = geom_bg_pan_y_ = 0;
        geom_bg_flip_h_ = false;
        geom_bg_flip_v_ = false;
        return true;
    };
    // Baseline JPEG via the existing bounded preview decoder (RGB565 -> luma).
    if (text.size() >= 2 && static_cast<unsigned char>(text[0]) == 0xff &&
        static_cast<unsigned char>(text[1]) == 0xd8) {
        JpegPreview preview;
        JpegPreviewLimits limits;
        limits.max_width = 64;
        limits.max_height = 64;
        limits.max_input_bytes = 6144;
        limits.max_source_pixels = 4096;
        limits.max_decode_ms = 2000;
        const auto decoded = decode_jpeg_preview(text, preview, limits);
        if (decoded.status != Status::Ok || preview.width < 1 || preview.height < 1 ||
            preview.pixel_count == 0 || preview.pixel_count > 4096 || !preview.pixels)
            return false;
        w = preview.width;
        h = preview.height;
        for (std::size_t i = 0; i < preview.pixel_count; ++i) {
            const uint16_t p = preview.pixels[i];
            const int r = ((p >> 11) & 31) * 255 / 31;
            const int g = ((p >> 5) & 63) * 255 / 63;
            const int b = (p & 31) * 255 / 31;
            src[i] = luminance(r, g, b);
        }
        return finish();
    }
    // PNG: 1/2/4-bit gray/indexed plus 8/16-bit gray/RGB/RGBA, Adam7, zlib bounded.
    if (text.size() >= 8 && static_cast<unsigned char>(text[0]) == 0x89 &&
        text.substr(1, 3) == "PNG") {
        if (!decode_png_image(text, w, h, src)) return false;
        return finish();
    }
    // Uncompressed 24/32-bit BMP (bottom-up or top-down).
    if (text.size() >= 54 && text[0] == 'B' && text[1] == 'M') {
        auto rdU16 = [&](std::size_t off) -> unsigned {
            return static_cast<unsigned char>(text[off]) |
                   (static_cast<unsigned>(static_cast<unsigned char>(text[off + 1])) << 8);
        };
        auto rdU32 = [&](std::size_t off) -> uint32_t {
            return static_cast<uint32_t>(static_cast<unsigned char>(text[off])) |
                   (static_cast<uint32_t>(static_cast<unsigned char>(text[off + 1])) << 8) |
                   (static_cast<uint32_t>(static_cast<unsigned char>(text[off + 2])) << 16) |
                   (static_cast<uint32_t>(static_cast<unsigned char>(text[off + 3])) << 24);
        };
        const uint32_t offset = rdU32(10), dib = rdU32(14);
        const int bw = static_cast<int>(rdU32(18));
        const int bhRaw = static_cast<int>(rdU32(22));
        const unsigned planes = rdU16(26), bpp = rdU16(28), comp = rdU32(30);
        if (dib < 40 || planes != 1 || comp != 0 || (bpp != 24 && bpp != 32) ||
            bw < 1 || bw > 64 || bhRaw == 0 || std::abs(bhRaw) > 64)
            return false;
        const int ah = std::abs(bhRaw);
        const bool topDown = bhRaw < 0;
        const std::size_t rowStride = ((static_cast<std::size_t>(bw) * bpp + 31) / 32) * 4;
        if (static_cast<std::size_t>(offset) > text.size() ||
            rowStride * static_cast<std::size_t>(ah) > text.size() - offset)
            return false;
        w = bw; h = ah;
        for (int y = 0; y < ah; ++y) {
            const int srcRow = topDown ? y : (ah - 1 - y);
            const std::size_t rowStart = offset + static_cast<std::size_t>(srcRow) * rowStride;
            for (int x = 0; x < bw; ++x) {
                const std::size_t at = rowStart + static_cast<std::size_t>(x) * (bpp / 8);
                src[static_cast<std::size_t>(y * bw + x)] =
                    luminance(text[at + 2] & 0xff, text[at + 1] & 0xff, text[at] & 0xff);
            }
        }
        return finish();
    }
    std::size_t pos = 0;
    auto nextToken = [&](std::string_view &tokOut) -> bool {
        while (pos < text.size()) {
            const unsigned char c = static_cast<unsigned char>(text[pos]);
            if (c == '#') {
                while (pos < text.size() && text[pos] != '\n') ++pos;
                continue;
            }
            if (std::isspace(c)) { ++pos; continue; }
            break;
        }
        if (pos >= text.size()) return false;
        const std::size_t start = pos;
        while (pos < text.size()) {
            const unsigned char c = static_cast<unsigned char>(text[pos]);
            if (std::isspace(c) || c == '#') break;
            ++pos;
        }
        tokOut = text.substr(start, pos - start);
        return true;
    };
    auto readInt = [&](int &v) -> bool {
        std::string_view tok;
        if (!nextToken(tok)) return false;
        FastIn in{std::string(tok)};
        if (!(in >> v) || !in.eof()) return false;
        return true;
    };
    std::string_view magic;
    if (!nextToken(magic) || (magic != "P2" && magic != "P3" && magic != "P5" && magic != "P6")) return false;
    int maxv = 0;
    if (!readInt(w) || !readInt(h) || !readInt(maxv)) return false;
    if (w < 1 || h < 1 || w > 64 || h > 64 || w * h > 4096 || maxv < 1 || maxv > 255) return false;
    const bool binary = magic == "P5" || magic == "P6";
    const int channels = (magic == "P3" || magic == "P6") ? 3 : 1;
    if (!binary) {
        for (int i = 0; i < w * h; ++i) {
            int r = 0, g = 0, b = 0;
            if (channels == 1) {
                if (!readInt(r) || r < 0 || r > maxv) return false;
                r = g = b = r * 255 / maxv;
            } else {
                if (!readInt(r) || !readInt(g) || !readInt(b) ||
                    r < 0 || r > maxv || g < 0 || g > maxv || b < 0 || b > maxv)
                    return false;
                r = r * 255 / maxv; g = g * 255 / maxv; b = b * 255 / maxv;
            }
            src[static_cast<std::size_t>(i)] = luminance(r, g, b);
        }
        std::string_view extra;
        if (nextToken(extra)) return false;
    } else {
        if (pos >= text.size()) return false;
        if (text[pos] == '\r' && pos + 1 < text.size() && text[pos + 1] == '\n') pos += 2;
        else if (std::isspace(static_cast<unsigned char>(text[pos]))) ++pos;
        else return false;
        const std::size_t need = static_cast<std::size_t>(w) * h * channels;
        if (pos > text.size() || text.size() - pos != need) return false;
        const auto *raw = reinterpret_cast<const unsigned char *>(text.data() + pos);
        for (int i = 0; i < w * h; ++i) {
            int r = 0, g = 0, b = 0;
            if (channels == 1) {
                r = raw[static_cast<std::size_t>(i)];
                if (r > maxv) return false;
                r = g = b = r * 255 / maxv;
            } else {
                r = raw[static_cast<std::size_t>(i) * 3];
                g = raw[static_cast<std::size_t>(i) * 3 + 1];
                b = raw[static_cast<std::size_t>(i) * 3 + 2];
                if (r > maxv || g > maxv || b > maxv) return false;
                r = r * 255 / maxv; g = g * 255 / maxv; b = b * 255 / maxv;
            }
            src[static_cast<std::size_t>(i)] = luminance(r, g, b);
        }
    }
    return finish();
}

void Application::geom_record_undo(const GeometryScene &prev, int prevSel) {
    const int cap = static_cast<int>(geom_undo_.size());
    if (geom_undo_count_ >= cap) {
        for (int i = 1; i < cap; ++i) {
            geom_undo_[static_cast<std::size_t>(i - 1)] = geom_undo_[static_cast<std::size_t>(i)];
            geom_undo_sel_[static_cast<std::size_t>(i - 1)] = geom_undo_sel_[static_cast<std::size_t>(i)];
        }
        geom_undo_count_ = cap - 1;
    }
    geom_undo_[static_cast<std::size_t>(geom_undo_count_)] = prev;
    geom_undo_sel_[static_cast<std::size_t>(geom_undo_count_)] = prevSel;
    ++geom_undo_count_;
    geom_redo_count_ = 0;
}

bool Application::geom_undo_step() {
    if (geom_undo_count_ <= 0) return false;
    const int rcap = static_cast<int>(geom_redo_.size());
    if (geom_redo_count_ >= rcap) {
        for (int i = 1; i < rcap; ++i) {
            geom_redo_[static_cast<std::size_t>(i - 1)] = geom_redo_[static_cast<std::size_t>(i)];
            geom_redo_sel_[static_cast<std::size_t>(i - 1)] = geom_redo_sel_[static_cast<std::size_t>(i)];
        }
        geom_redo_count_ = rcap - 1;
    }
    geom_redo_[static_cast<std::size_t>(geom_redo_count_)] = geom_scene_;
    geom_redo_sel_[static_cast<std::size_t>(geom_redo_count_)] = geom_selected_;
    ++geom_redo_count_;
    --geom_undo_count_;
    geom_scene_ = geom_undo_[static_cast<std::size_t>(geom_undo_count_)];
    geom_selected_ = geom_undo_sel_[static_cast<std::size_t>(geom_undo_count_)];
    geom_selected_ = geom_scene_.count > 0 ? std::clamp(geom_selected_, 0, geom_scene_.count - 1) : 0;
    return true;
}

bool Application::geom_redo_step() {
    if (geom_redo_count_ <= 0) return false;
    const int ucap = static_cast<int>(geom_undo_.size());
    if (geom_undo_count_ >= ucap) {
        for (int i = 1; i < ucap; ++i) {
            geom_undo_[static_cast<std::size_t>(i - 1)] = geom_undo_[static_cast<std::size_t>(i)];
            geom_undo_sel_[static_cast<std::size_t>(i - 1)] = geom_undo_sel_[static_cast<std::size_t>(i)];
        }
        geom_undo_count_ = ucap - 1;
    }
    geom_undo_[static_cast<std::size_t>(geom_undo_count_)] = geom_scene_;
    geom_undo_sel_[static_cast<std::size_t>(geom_undo_count_)] = geom_selected_;
    ++geom_undo_count_;
    --geom_redo_count_;
    geom_scene_ = geom_redo_[static_cast<std::size_t>(geom_redo_count_)];
    geom_selected_ = geom_redo_sel_[static_cast<std::size_t>(geom_redo_count_)];
    geom_selected_ = geom_scene_.count > 0 ? std::clamp(geom_selected_, 0, geom_scene_.count - 1) : 0;
    return true;
}

int Application::sheet_find(int row, int col) const {
    int lo = 0, hi = sheet_cell_count_;
    while (lo < hi) {
        const int mid = lo + (hi - lo) / 2;
        const auto &c = sheet_cells_[static_cast<std::size_t>(mid)];
        if (c.row < row || (c.row == row && c.col < col)) lo = mid + 1;
        else hi = mid;
    }
    if (lo < sheet_cell_count_) {
        const auto &c = sheet_cells_[static_cast<std::size_t>(lo)];
        if (c.row == row && c.col == col) return lo;
    }
    return -1;
}

std::string Application::sheet_raw_at(int row, int col) const {
    const int idx = sheet_find(row, col);
    return idx >= 0 ? sheet_cells_[static_cast<std::size_t>(idx)].raw : std::string();
}

uint16_t Application::sheet_style_at(int row, int col) const {
    const int idx = sheet_find(row, col);
    return idx >= 0 ? sheet_cells_[static_cast<std::size_t>(idx)].style : 0;
}

std::size_t Application::sheet_text_used() const {
    std::size_t total = 0;
    for (const auto &cell : sheet_cells_) total += cell.raw.size();
    return total;
}

void Application::sheet_clear_all() {
    std::vector<SheetCell>().swap(sheet_cells_);
    sheet_cell_count_ = 0;
    sheet_calc_cache_.clear();
}

bool Application::sheet_set_cell(int row, int col, const std::string &raw, uint16_t style) {
    if (row < 0 || row >= kSheetRows || col < 0 || col >= kSheetCols || raw.size() > 128) return false;
    int lo = 0, hi = sheet_cell_count_;
    while (lo < hi) {
        const int mid = lo + (hi - lo) / 2;
        const auto &c = sheet_cells_[static_cast<std::size_t>(mid)];
        if (c.row < row || (c.row == row && c.col < col)) lo = mid + 1;
        else hi = mid;
    }
    const bool exists = lo < sheet_cell_count_ &&
                        sheet_cells_[static_cast<std::size_t>(lo)].row == row &&
                        sheet_cells_[static_cast<std::size_t>(lo)].col == col;
    if (raw.empty() && style == 0) {
        if (exists) {
            sheet_cells_.erase(sheet_cells_.begin() + lo);
            sheet_cell_count_ = static_cast<int>(sheet_cells_.size());
        }
        return true;
    }
    const std::size_t otherText = sheet_text_used() -
        (exists ? sheet_cells_[static_cast<std::size_t>(lo)].raw.size() : 0);
    if (otherText + raw.size() > kSheetTextBudget) return false;
    if (exists) {
        sheet_cells_[static_cast<std::size_t>(lo)].raw = raw;
        sheet_cells_[static_cast<std::size_t>(lo)].style = style;
        return true;
    }
    if (sheet_cell_count_ >= kSheetMaxCells) return false;
    SheetCell cell;
    cell.row = row;
    cell.col = col;
    cell.raw = raw;
    cell.style = style;
    sheet_cells_.insert(sheet_cells_.begin() + lo, std::move(cell));
    sheet_cell_count_ = static_cast<int>(sheet_cells_.size());
    return true;
}

bool Application::sheet_set_raw(int row, int col, const std::string &raw) {
    return sheet_set_cell(row, col, raw, sheet_style_at(row, col));
}

bool Application::sheet_set_style(int row, int col, uint16_t style) {
    return sheet_set_cell(row, col, sheet_raw_at(row, col), style);
}

void Application::sheet_select_cell(int row, int col) {
    if (row < 0 || row >= kSheetRows || col < 0 || col >= kSheetCols) return;
    sheet_row_ = row;
    sheet_col_ = col;
    sheet_sel_r1_ = sheet_sel_r2_ = row;
    sheet_sel_c1_ = sheet_sel_c2_ = col;
}

bool Application::sheet_set_range(int r1, int c1, int r2, int c2) {
    if (r1 < 0 || r1 >= kSheetRows || c1 < 0 || c1 >= kSheetCols ||
        r2 < 0 || r2 >= kSheetRows || c2 < 0 || c2 >= kSheetCols)
        return false;
    if (r1 > r2) std::swap(r1, r2);
    if (c1 > c2) std::swap(c1, c2);
    sheet_sel_r1_ = r1; sheet_sel_c1_ = c1;
    sheet_sel_r2_ = r2; sheet_sel_c2_ = c2;
    sheet_row_ = r1; sheet_col_ = c1;
    return true;
}

std::string Application::sheet_export_csv(char delim) const {
    int maxR = -1, maxC = -1;
    for (int i = 0; i < sheet_cell_count_; ++i) {
        const auto &c = sheet_cells_[static_cast<std::size_t>(i)];
        if (c.raw.empty()) continue;
        maxR = std::max(maxR, c.row);
        maxC = std::max(maxC, c.col);
    }
    if (maxR < 0) return "";
    FastOut out;
    for (int r = 0; r <= maxR; ++r) {
        for (int c = 0; c <= maxC; ++c) {
            if (c) out << delim;
            const int idx = sheet_find(r, c);
            std::string field;
            if (idx >= 0) {
                const std::string &raw = sheet_cells_[static_cast<std::size_t>(idx)].raw;
                if (raw.empty()) field.clear();
                else if (raw[0] == '"') field = raw.substr(1);
                else if (raw[0] == '=') {
                    const std::string shown = sheet_formula_display(r, c);
                    if (shown == "ERR" || shown == "CIRC") field.clear();
                    else field = shown;
                } else field = raw;
            }
            out << csv_escape_field(field, delim);
        }
        out << "\r\n";
    }
    return out.str();
}

bool Application::sheet_import_csv(std::string_view csv, char delim) {
    std::vector<std::vector<std::string>> rows;
    if (!parse_csv_text(csv, delim, rows)) return false;
    if (rows.size() > static_cast<std::size_t>(kSheetRows)) return false;
    int nonEmpty = 0;
    std::size_t textTotal = 0;
    for (const auto &row : rows) {
        if (row.size() > static_cast<std::size_t>(kSheetCols)) return false;
        for (const auto &f : row) {
            if (f.empty()) continue;
            bool numeric = false;
            parse_cell_number(f, numeric);
            const std::size_t rawSize = numeric ? trim_ascii(f).size() : (f.size() + 1);
            if (rawSize > 128) return false;
            textTotal += rawSize;
            if (textTotal > kSheetTextBudget) return false;
            if (++nonEmpty > kSheetMaxCells) return false;
        }
    }
    sheet_clear_all();
    sheet_select_cell(0, 0);
    sheet_edit_ = false;
    sheet_entry_.clear();
    for (std::size_t r = 0; r < rows.size(); ++r) {
        for (std::size_t c = 0; c < rows[r].size(); ++c) {
            const std::string &f = rows[r][c];
            if (f.empty()) continue;
            bool ok = false;
            parse_cell_number(f, ok);
            const std::string raw = ok ? trim_ascii(f) : ("\"" + f);
            if (!sheet_set_cell(static_cast<int>(r), static_cast<int>(c), raw, 0)) return false;
        }
    }
    return true;
}

std::string Application::sheet_serialize_native() const {
    FastOut out;
    out << "SHEET 2\n" << quoted(sheet_name_) << '\n';
    out << sheet_cell_count_ << '\n';
    for (int i = 0; i < sheet_cell_count_; ++i) {
        const auto &cell = sheet_cells_[static_cast<std::size_t>(i)];
        out << cell.row << ' ' << cell.col << ' ' << quoted(cell.raw) << ' ' << cell.style << '\n';
    }
    return out.str();
}

bool Application::sheet_load_native(std::string_view data) {
    FastIn in{std::string(data)};
    std::string magic;
    int version = 0, count = 0;
    std::string name;
    if (!(in >> magic >> version >> quoted(name)) || magic != "SHEET" ||
        (version != 1 && version != 2) || !valid_storage_name(name) || !(in >> count))
        return false;
    if (version == 1) {
        if (count < 0 || count > 96) return false;
    } else if (count < 0 || count > kSheetMaxCells) return false;
    std::vector<SheetCell> cells;
    cells.reserve(static_cast<std::size_t>(std::max(0, count)));
    std::size_t textTotal = 0;
    for (int i = 0; i < count; ++i) {
        int r = 0, c = 0, st = 0;
        std::string raw;
        if (!(in >> r >> c >> quoted(raw) >> st)) return false;
        if (version == 1) {
            if (r < 0 || r >= 12 || c < 0 || c >= 8 || raw.empty() || raw.size() > 128 || st < 0 || st > 4095)
                return false;
        } else {
            if (r < 0 || r >= kSheetRows || c < 0 || c >= kSheetCols || raw.size() > 128 ||
                st < 0 || st > 4095 || (raw.empty() && st == 0))
                return false;
        }
        textTotal += raw.size();
        if (textTotal > kSheetTextBudget) return false;
        SheetCell cell;
        cell.row = r; cell.col = c; cell.raw = std::move(raw); cell.style = static_cast<uint16_t>(st);
        cells.push_back(std::move(cell));
    }
    std::string tail;
    if (in >> tail) return false;
    std::sort(cells.begin(), cells.end(), [](const SheetCell &a, const SheetCell &b) {
        return a.row < b.row || (a.row == b.row && a.col < b.col);
    });
    for (std::size_t i = 1; i < cells.size(); ++i)
        if (cells[i - 1].row == cells[i].row && cells[i - 1].col == cells[i].col) return false;
    sheet_cells_ = std::move(cells);
    sheet_cell_count_ = static_cast<int>(sheet_cells_.size());
    sheet_calc_cache_.clear();
    sheet_name_ = upper_ascii(name);
    sheet_edit_ = false;
    sheet_entry_.clear();
    sheet_select_cell(0, 0);
    return true;
}

std::string Application::sheet_serialize_session() const {
    std::string raw;
    auto appendVar = [&](unsigned v) {
        do {
            unsigned char b = static_cast<unsigned char>(v & 0x7fu);
            v >>= 7;
            if (v) b |= 0x80u;
            raw.push_back(static_cast<char>(b));
        } while (v);
    };
    int prevRow = 0;
    for (const auto &cell : sheet_cells_) {
        appendVar(static_cast<unsigned>(cell.row - prevRow));
        prevRow = cell.row;
        raw.push_back(static_cast<char>(cell.col & 0xff));
        appendVar(cell.style);
        appendVar(static_cast<unsigned>(cell.raw.size()));
        raw += cell.raw;
    }
    FastOut out;
    out << "S4 " << sheet_cell_count_ << ' '
        << (raw.empty() ? std::string("-") : stats_b64_encode(raw));
    return out.str();
}

std::size_t Application::sheet_session_bytes() const {
    auto varLen = [](unsigned v) {
        std::size_t n = 1;
        while (v >= 128) { v >>= 7; ++n; }
        return n;
    };
    std::size_t rawBytes = 0;
    int prevRow = 0;
    for (const auto &cell : sheet_cells_) {
        rawBytes += varLen(static_cast<unsigned>(cell.row - prevRow)) + 1 +
                    varLen(cell.style) + varLen(static_cast<unsigned>(cell.raw.size())) + cell.raw.size();
        prevRow = cell.row;
    }
    const std::size_t b64 = rawBytes == 0 ? 1 : ((rawBytes + 2) / 3) * 4;
    const std::size_t digits = std::to_string(sheet_cell_count_).size();
    return 3 + 1 + digits + 1 + b64;
}

bool Application::sheet_deserialize_session(std::string_view data) {
    if (data.size() < 4 || data.substr(0, 3) != "S4 ") return false;
    FastIn in{std::string(data.substr(3))};
    unsigned count = 0;
    std::string b64, tail;
    if (!(in >> count) || count > static_cast<unsigned>(kSheetMaxCells) ||
        !(in >> b64) || (in >> tail))
        return false;
    std::string raw;
    if (!stats_b64_decode(b64, raw)) return false;
    auto readVar = [&](std::size_t &pos, unsigned &value) -> bool {
        value = 0;
        unsigned shift = 0;
        for (int i = 0; i < 5; ++i) {
            if (pos >= raw.size()) return false;
            const unsigned char byte = static_cast<unsigned char>(raw[pos++]);
            value |= unsigned(byte & 0x7fu) << shift;
            if (!(byte & 0x80u)) return true;
            shift += 7;
        }
        return false;
    };
    std::vector<SheetCell> parsed;
    parsed.reserve(count);
    std::size_t pos = 0;
    std::size_t textTotal = 0;
    int prevRow = 0, prevCol = -1;
    bool havePrev = false;
    for (unsigned i = 0; i < count; ++i) {
        unsigned rowDelta = 0, style = 0, len = 0;
        if (!readVar(pos, rowDelta) || pos >= raw.size()) return false;
        const unsigned col = static_cast<unsigned char>(raw[pos++]);
        if (!readVar(pos, style) || !readVar(pos, len)) return false;
        if (style > 4095 || len > 128 || pos + len > raw.size()) return false;
        if (rowDelta > static_cast<unsigned>(kSheetRows)) return false;
        const int row = prevRow + static_cast<int>(rowDelta);
        if (row < 0 || row >= kSheetRows || col >= static_cast<unsigned>(kSheetCols)) return false;
        if (havePrev && !(row > prevRow || (row == prevRow && int(col) > prevCol))) return false;
        std::string cellRaw(raw.data() + pos, len);
        pos += len;
        if (cellRaw.empty() && style == 0) return false;
        textTotal += cellRaw.size();
        if (textTotal > kSheetTextBudget) return false;
        SheetCell cell;
        cell.row = row;
        cell.col = static_cast<int>(col);
        cell.raw = std::move(cellRaw);
        cell.style = static_cast<uint16_t>(style);
        parsed.push_back(std::move(cell));
        prevRow = row;
        prevCol = static_cast<int>(col);
        havePrev = true;
    }
    if (pos != raw.size()) return false;
    sheet_cells_ = std::move(parsed);
    sheet_cell_count_ = static_cast<int>(sheet_cells_.size());
    sheet_calc_cache_.clear();
    return true;
}

std::string Application::sheet_eval_formula(int row, int col, int depth) const {
    if (row < 0 || row >= kSheetRows || col < 0 || col >= kSheetCols) return "";
    if (depth > 8) return "CIRC";
    const std::string raw = sheet_raw_at(row, col);
    if (raw.empty()) return "";
    if (raw[0] == '"') return raw.substr(1);
    if (raw[0] != '=') return raw;
    std::string expr = raw.substr(1);
    if (expr.empty()) return "";
    auto cell_number = [&](int r, int c) -> double {
        if (r < 0 || r >= kSheetRows || c < 0 || c >= kSheetCols) return 0;
        const std::string txt = sheet_eval_formula(r, c, depth + 1);
        bool ok = false; const double v = parse_cell_number(txt, ok);
        return ok ? v : 0.0;
    };
    // Expand range functions SUM/AVERAGE/MIN/MAX/COUNT and Cell* aliases from left to right.
    const char *fns[] = {"CELLAVERAGE", "CELLMEDIAN", "CELLCOUNT", "CELLSUM", "CELLMEAN", "CELLMIN",
                         "CELLMAX", "CELLPROD", "AVERAGE", "COUNT", "MIN", "MAX", "SUM"};
    auto ieq_at = [&](std::size_t at, const char *token, std::size_t len) {
        for (std::size_t i = 0; i < len; ++i)
            if (std::toupper(static_cast<unsigned char>(expr[at + i])) !=
                static_cast<unsigned char>(token[i])) return false;
        return true;
    };
    // Expand CellIf(condition, trueExpr, falseExpr) from innermost/leftmost.
    for (int cguard = 0; cguard < 12; ++cguard) {
        std::size_t pos = std::string::npos;
        for (std::size_t i = 0; i + 7 < expr.size(); ++i)
            if (ieq_at(i, "CELLIF", 6) && expr[i + 6] == '(') { pos = i; break; }
        if (pos == std::string::npos) break;
        std::vector<std::string> args;
        std::string cur;
        int depth = 0;
        std::size_t close = std::string::npos;
        for (std::size_t k = pos + 7; k < expr.size(); ++k) {
            const char ch = expr[k];
            if (ch == '(') { ++depth; cur.push_back(ch); }
            else if (ch == ')') {
                if (depth == 0) { args.push_back(cur); close = k; break; }
                --depth; cur.push_back(ch);
            } else if (ch == ',' && depth == 0) { args.push_back(cur); cur.clear(); }
            else cur.push_back(ch);
        }
        if (close == std::string::npos || args.size() != 3) break;
        auto operand = [&](std::string tok, bool &isNum, double &num, std::string &text) {
            tok = trim_ascii(tok);
            int rr = 0, cc = 0;
            if (parse_cell_ref(tok, rr, cc)) {
                text = sheet_eval_formula(rr, cc, depth + 1);
                if (!text.empty() && text[0] == '"') text.erase(0, 1);
                isNum = false;
                num = parse_cell_number(text, isNum);
            } else {
                if (tok.size() >= 2 && tok.front() == '"' && tok.back() == '"')
                    tok = tok.substr(1, tok.size() - 2);
                text = tok;
                isNum = false;
                num = parse_cell_number(tok, isNum);
            }
        };
        const std::string cond = trim_ascii(args[0]);
        std::string op;
        std::size_t at = std::string::npos;
        for (std::size_t k = 0; k < cond.size(); ++k) {
            if (k + 1 < cond.size() && (cond.compare(k, 2, "<=") == 0 || cond.compare(k, 2, ">=") == 0 ||
                                        cond.compare(k, 2, "<>") == 0 || cond.compare(k, 2, "!=") == 0)) {
                op = cond.substr(k, 2); at = k; break;
            }
            if (cond[k] == '<' || cond[k] == '>' || cond[k] == '=') { op.assign(1, cond[k]); at = k; break; }
        }
        bool take = false;
        if (at != std::string::npos) {
            bool nl = false, nr = false;
            double vl = 0, vr = 0;
            std::string tl, tr;
            operand(cond.substr(0, at), nl, vl, tl);
            operand(cond.substr(at + op.size()), nr, vr, tr);
            if (nl && nr) {
                if (op == "<") take = vl < vr; else if (op == ">") take = vl > vr;
                else if (op == "<=") take = vl <= vr; else if (op == ">=") take = vl >= vr;
                else if (op == "=") take = std::abs(vl - vr) < 1e-12;
                else take = std::abs(vl - vr) >= 1e-12;
            } else {
                const std::string a = upper_ascii(tl), b = upper_ascii(tr);
                if (op == "=") take = a == b; else if (op == "<>") take = a != b;
                else if (op == "<") take = a < b; else if (op == ">") take = a > b;
                else if (op == "<=") take = a <= b; else if (op == ">=") take = a >= b;
            }
        } else {
            bool isn = false; double v = 0; std::string t;
            operand(cond, isn, v, t);
            take = isn ? v != 0 : !t.empty();
        }
        const std::string chosen = trim_ascii(take ? args[1] : args[2]);
        if (!chosen.empty() && chosen[0] == '"') {
            // A string branch is only meaningful as the whole formula result; return it directly.
            std::string wrap = trim_ascii(expr.substr(0, pos));
            std::string tail = trim_ascii(expr.substr(close + 1));
            while (!wrap.empty() && wrap.front() == '(') wrap.erase(wrap.begin());
            while (!tail.empty() && tail.back() == ')') tail.pop_back();
            if (wrap.empty() && tail.empty()) {
                std::string out = chosen;
                if (out.size() >= 2 && out.back() == '"') out.pop_back();
                return out.substr(1);
            }
            // Inside arithmetic, fall back to the branch text as a number/identifier.
        }
        expr.replace(pos, close - pos + 1, "(" + chosen + ")");
    }
    for (int guard = 0; guard < 24; ++guard) {
        bool changed = false;
        for (const char *fn : fns) {
            const std::size_t fnlen = std::strlen(fn);
            std::size_t pos = 0;
            while (true) {
                pos = std::string::npos;
                for (std::size_t i = 0; i + fnlen < expr.size(); ++i) {
                    if (ieq_at(i, fn, fnlen) && expr[i + fnlen] == '(') { pos = i; break; }
                }
                if (pos == std::string::npos) break;
                const auto close = expr.find(')', pos + fnlen + 1);
                if (close == std::string::npos) break;
                const std::string arg = expr.substr(pos + fnlen + 1, close - pos - fnlen - 1);
                const auto colon = arg.find(':');
                double acc = 0, prod = 1; int count = 0; double mn = 0, mx = 0;
                std::vector<double> values;
                if (colon != std::string::npos) {
                    int r1 = 0, c1 = 0, r2 = 0, c2 = 0;
                    if (!parse_cell_ref(arg.substr(0, colon), r1, c1) ||
                        !parse_cell_ref(arg.substr(colon + 1), r2, c2)) { pos += fnlen; continue; }
                    if (r1 > r2) std::swap(r1, r2);
                    if (c1 > c2) std::swap(c1, c2);
                    for (int ci = 0; ci < sheet_cell_count_; ++ci) {
                        const int rr = sheet_cells_[static_cast<std::size_t>(ci)].row;
                        const int cc = sheet_cells_[static_cast<std::size_t>(ci)].col;
                        if (rr < r1 || rr > r2 || cc < c1 || cc > c2) continue;
                        const std::string cell_txt = sheet_eval_formula(rr, cc, depth + 1);
                        bool ok = false; const double v = parse_cell_number(cell_txt, ok);
                        if (!ok) continue;
                        if (!count) { mn = mx = v; }
                        mn = std::min(mn, v); mx = std::max(mx, v);
                        acc += v; prod *= v; ++count;
                        values.push_back(v);
                    }
                }
                if (!count) { pos += fnlen; continue; }
                const std::string fname = (fn[0] == 'C' && std::strncmp(fn, "CELL", 4) == 0) ? std::string(fn + 4) : std::string(fn);
                double value = acc;
                if (fname == "AVERAGE" || fname == "MEAN") value = acc / count;
                else if (fname == "MIN") value = mn;
                else if (fname == "MAX") value = mx;
                else if (fname == "COUNT") value = count;
                else if (fname == "PROD") value = prod;
                else if (fname == "MEDIAN") {
                    std::sort(values.begin(), values.end());
                    value = (values.size() & 1) ? values[values.size() / 2]
                                               : (values[values.size() / 2 - 1] + values[values.size() / 2]) / 2.0;
                }
                const std::string rep = format_sheet_value(value);
                expr.replace(pos, close - pos + 1, "(" + rep + ")");
                changed = true;
                break;
            }
            if (changed) break;
        }
        if (!changed) break;
    }
    // Replace remaining cell references (including $ absolute markers) with their display values.
    std::string expanded;
    for (std::size_t i = 0; i < expr.size();) {
        const bool leftOk = i == 0 || is_ref_boundary(expr[i - 1]);
        if (leftOk && (expr[i] == '$' || std::isalpha(static_cast<unsigned char>(expr[i])))) {
            std::size_t j = i;
            if (expr[j] == '$') ++j;
            if (j < expr.size() && col_index(expr[j]) >= 0) {
                ++j;
                if (j < expr.size() && expr[j] == '$') ++j;
                const std::size_t digits = j;
                while (j < expr.size() && std::isdigit(static_cast<unsigned char>(expr[j]))) ++j;
                const bool rightOk = j >= expr.size() || is_ref_boundary(expr[j]);
                if (rightOk && j > digits && j - digits <= 3) {
                    int rr = 0, cc = 0;
                    if (parse_cell_ref(expr.substr(i, j - i), rr, cc)) {
                        expanded += "(" + format_sheet_value(cell_number(rr, cc)) + ")";
                        i = j;
                        continue;
                    }
                }
            }
        }
        expanded += expr[i];
        ++i;
    }
    auto r = evaluate(expanded);
    if (!r) return "ERR";
    return format_sheet_value(r.value);
}

std::string Application::sheet_formula_display(int row, int col, int depth) const {
    if (sheet_auto_recalc_) return sheet_eval_formula(row, col, depth);
    const int idx = sheet_find(row, col);
    if (idx < 0) return "";
    const auto &cell = sheet_cells_[static_cast<std::size_t>(idx)];
    if (cell.raw.empty()) return "";
    if (cell.raw[0] != '=') return cell.raw[0] == '"' ? cell.raw.substr(1) : cell.raw;
    int lo = 0, hi = static_cast<int>(sheet_calc_cache_.size());
    while (lo < hi) {
        const int mid = lo + (hi - lo) / 2;
        const auto &c = sheet_calc_cache_[static_cast<std::size_t>(mid)];
        if (c.row < row || (c.row == row && c.col < col)) lo = mid + 1;
        else hi = mid;
    }
    if (lo < static_cast<int>(sheet_calc_cache_.size())) {
        const auto &c = sheet_calc_cache_[static_cast<std::size_t>(lo)];
        if (c.row == row && c.col == col) return c.text;
    }
    return cell.raw;
}
void Application::sheet_recalc_all() {
    sheet_calc_cache_.clear();
    for (const auto &cell : sheet_cells_) {
        if (cell.raw.empty() || cell.raw[0] != '=') continue;
        SheetCalcCache c;
        c.row = cell.row; c.col = cell.col;
        c.text = sheet_eval_formula(cell.row, cell.col);
        sheet_calc_cache_.push_back(std::move(c));
    }
}

std::string Application::formatted_result() const {
    if (format_view_ == 0) return result_;
    if (format_view_ == 2 || format_view_ == 3) {
        // Mixed / improper fraction from exact rational result text.
        std::string s = result_;
        bool neg = false;
        if (!s.empty() && s[0] == '-') { neg = true; s.erase(0, 1); }
        auto slash = s.find('/');
        if (slash != std::string::npos) {
            auto parseDigits = [](std::string_view part, long long &out) -> bool {
                if (part.empty()) return false;
                long long v = 0;
                constexpr long long lim = std::numeric_limits<long long>::max();
                for (char c : part) {
                    if (c < '0' || c > '9') return false;
                    const long long d = c - '0';
                    if (v > (lim - d) / 10) return false;
                    v = v * 10 + d;
                }
                out = v;
                return true;
            };
            long long num = 0, den = 0;
            if (parseDigits(std::string_view(s).substr(0, slash), num) &&
                parseDigits(std::string_view(s).substr(slash + 1), den) && den > 1) {
                if (format_view_ == 3) return (neg ? "-" : "") + std::to_string(num) + "/" + std::to_string(den);
                const long long whole = num / den, rem = num % den;
                if (rem == 0) return (neg ? "-" : "") + std::to_string(whole);
                return (neg ? "-" : "") + std::to_string(whole) + " " + std::to_string(rem) + "/" + std::to_string(den);
            }
        }
        return result_;
    }
    double v = 0;
    bool have = parse_double_full(result_, v);
    if (!have && !expr_.empty()) {
        auto r = evaluate(expr_);
        if (r) { v = r.value; have = true; }
    }
    if (!have) return result_;
    if (format_view_ == 1) return format_number(v, precision_, number_format_);
    if (format_view_ == 4) return dms_string(v);
    if (format_view_ == 5) return format_number(v, precision_, NumberFormat::Engineering);
    if (format_view_ == 6) {
        // Reverse engineering: shift exponent by 3 manually.
        if (v == 0) return "0";
        const int exp = static_cast<int>(floor_calc(log10_calc(std::abs(v))));
        const int rev = exp - ((exp % 3 + 3) % 3) + 3;
        const double mant = v / pow_calc(10.0, rev);
        char buf[64];
        std::snprintf(buf, sizeof buf, "%.*ge%+03d", std::clamp(precision_ - 1, 1, 12), mant, rev);
        return buf;
    }
    return result_;
}

int Application::table_row_limit() const {
    if (table_list_ >= 1 && table_list_ <= kStatsListCount)
        return static_cast<int>(stats_list_size(table_list_ - 1));
    if (table_custom_on_) return static_cast<int>(table_custom_x_.size());
    return std::max(1, table_rows_);
}

double Application::table_x_value(int effectiveRow) const {
    if (table_list_ >= 1 && table_list_ <= kStatsListCount) {
        if (effectiveRow < 0 || effectiveRow >= static_cast<int>(stats_list_size(table_list_ - 1)))
            return std::numeric_limits<double>::quiet_NaN();
        return stats_list_value(table_list_ - 1, static_cast<unsigned>(effectiveRow));
    }
    if (table_custom_on_) {
        if (effectiveRow < 0 || effectiveRow >= static_cast<int>(table_custom_x_.size()))
            return std::numeric_limits<double>::quiet_NaN();
        return table_custom_x_[static_cast<std::size_t>(effectiveRow)];
    }
    return table_start_ + effectiveRow * table_step_;
}

void Application::table_materialize_rows() {
    if (table_custom_on_ || (table_list_ >= 1 && table_list_ <= kStatsListCount)) return;
    table_custom_x_.clear();
    const int n = std::clamp(std::max(1, table_rows_), 0, kTableCustomMax);
    table_custom_x_.reserve(static_cast<std::size_t>(n));
    for (int i = 0; i < n; ++i) table_custom_x_.push_back(table_start_ + i * table_step_);
    table_custom_on_ = true;
}

bool Application::graph_apply_suffix(int slot, std::string &expression) {
    if (slot < 0 || slot >= 20 || expression.size() < 4 || expression.back() != ']') return false;
    const auto lb = expression.rfind('[');
    if (lb == std::string::npos || lb < 2) return false;
    std::size_t comma = lb;
    while (comma > 0 && expression[comma - 1] == ' ') --comma;
    if (comma == 0 || expression[comma - 1] != ',') return false;
    --comma;
    const std::string body = trim_ascii(expression.substr(lb + 1, expression.size() - lb - 2));
    const std::string base = trim_ascii(expression.substr(0, comma));
    if (body.empty() || base.empty()) return false;
    const auto eq = body.find('=');
    if (eq != std::string::npos) {
        const std::string vname = trim_ascii(body.substr(0, eq));
        if (vname.size() != 1 || !std::isalpha(static_cast<unsigned char>(vname[0]))) return false;
        const char vc = static_cast<char>(std::toupper(static_cast<unsigned char>(vname[0])));
        std::array<double, 4> vals{};
        int cnt = 0;
        const std::string rest = body.substr(eq + 1);
        for (std::size_t pos = 0; pos <= rest.size() && cnt < 5;) {
            const auto next = rest.find(',', pos);
            double v = 0;
            if (!parse_double_full(trim_ascii(rest.substr(pos, next == std::string::npos ? std::string::npos : next - pos)), v) ||
                cnt >= 4) return false;
            vals[static_cast<std::size_t>(cnt++)] = v;
            if (next == std::string::npos) break;
            pos = next + 1;
        }
        if (cnt < 1) return false;
        expression = base;
        graph_param_var_[static_cast<std::size_t>(slot)] = static_cast<uint8_t>(vc - 'A' + 1);
        graph_param_count_[static_cast<std::size_t>(slot)] = static_cast<uint8_t>(cnt);
        graph_param_vals_[static_cast<std::size_t>(slot)] = vals;
        return true;
    }
    const auto c2 = body.find(',');
    if (c2 == std::string::npos || body.find(',', c2 + 1) != std::string::npos) return false;
    double lo = 0, hi = 0;
    if (!parse_double_full(trim_ascii(body.substr(0, c2)), lo) ||
        !parse_double_full(trim_ascii(body.substr(c2 + 1)), hi) ||
        lo >= hi || std::abs(lo) > 1e9 || std::abs(hi) > 1e9) return false;
    expression = base;
    graph_dom_on_[static_cast<std::size_t>(slot)] = 1;
    graph_dom_lo_[static_cast<std::size_t>(slot)] = lo;
    graph_dom_hi_[static_cast<std::size_t>(slot)] = hi;
    return true;
}

static long long gcd_ll(long long a, long long b) {
    if (a < 0) a = -a;
    if (b < 0) b = -b;
    while (b) { const long long t = a % b; a = b; b = t; }
    return a ? a : 1;
}
static std::string frac_ll(long long num, long long den) {
    if (den < 0) { num = -num; den = -den; }
    const long long g = gcd_ll(num, den);
    num /= g; den /= g;
    return den == 1 ? std::to_string(num) : std::to_string(num) + "/" + std::to_string(den);
}
static std::string exact_quadratic_line(const std::vector<double> &coeff) {
    if (coeff.size() != 3) return "";
    double a = coeff[0], b = coeff[1], c = coeff[2];
    if (!std::isfinite(a) || !std::isfinite(b) || !std::isfinite(c)) return "";
    long long A = 0, B = 0, C = 0;
    bool ok = false;
    double scale = 1;
    for (int k = 0; k <= 4 && scale <= 10000; ++k, scale *= 10) {
        const double sa = a * scale, sb = b * scale, sc = c * scale;
        auto nearInt = [](double v) {
            const long long r = static_cast<long long>(v + (v >= 0 ? 0.5 : -0.5));
            return std::abs(v - double(r)) <= 1e-7 * std::max(1.0, std::abs(v));
        };
        if (nearInt(sa) && nearInt(sb) && nearInt(sc)) {
            auto toInt = [](double v) { return static_cast<long long>(v + (v >= 0 ? 0.5 : -0.5)); };
            A = toInt(sa); B = toInt(sb); C = toInt(sc);
            if (std::abs(A) <= 10000 && std::abs(B) <= 10000 && std::abs(C) <= 10000) { ok = true; break; }
        }
    }
    if (!ok) return "";
    if (A == 0) return B == 0 ? "" : "EXACT: X = " + frac_ll(-C, B);
    const long long g = gcd_ll(std::abs(A), gcd_ll(std::abs(B), std::abs(C)));
    A /= g; B /= g; C /= g;
    const long long D = B * B - 4 * A * C;
    if (D == 0) return "EXACT: X = " + frac_ll(-B, 2 * A);
    auto factorSqrt = [](long long n, long long &s, long long &q) {
        s = 1; q = n;
        for (long long f = 2; f * f <= q; ++f)
            while (q % (f * f) == 0) { q /= f * f; s *= f; }
    };
    if (D > 0) {
        long long s = 1, q = 1;
        factorSqrt(D, s, q);
        if (q == 1)
            return "EXACT: X1 = " + frac_ll(-B - s, 2 * A) + "; X2 = " + frac_ll(-B + s, 2 * A);
        long long p = -B, den = 2 * A;
        if (den < 0) { p = -p; den = -den; }
        const long long gg = gcd_ll(gcd_ll(std::abs(p), s), den);
        p /= gg; s /= gg; den /= gg;
        const std::string rad = (s == 1 ? "" : std::to_string(s)) + "sqrt(" + std::to_string(q) + ")";
        auto rootExpr = [&](bool plus) {
            std::string num = p == 0 ? (plus ? rad : "-" + rad)
                : std::to_string(p) + (plus ? " + " : " - ") + rad;
            return den == 1 ? num : "(" + num + ")/" + std::to_string(den);
        };
        return "EXACT: X1 = " + rootExpr(false) + "; X2 = " + rootExpr(true);
    }
    long long s = 1, q = 1;
    factorSqrt(-D, s, q);
    long long p = -B, den = 2 * A;
    if (den < 0) { p = -p; den = -den; }
    const long long gg = gcd_ll(gcd_ll(std::abs(p), s), den);
    p /= gg; s /= gg; den /= gg;
    const std::string rad = q == 1
        ? (s == 1 ? std::string("i") : std::to_string(s) + "i")
        : (s == 1 ? "" : std::to_string(s)) + "sqrt(" + std::to_string(q) + ")i";
    auto rootExpr = [&](bool plus) {
        std::string num = p == 0 ? (plus ? rad : "-" + rad)
            : std::to_string(p) + (plus ? " + " : " - ") + rad;
        return den == 1 ? num : "(" + num + ")/" + std::to_string(den);
    };
    return "EXACT: X1 = " + rootExpr(false) + "; X2 = " + rootExpr(true);
}

Status Application::solve_equations() {
    eq_mode_ = std::clamp(eq_mode_, 0, 2);
    page_ = Page::Equations; modal_open_ = false; eq_selected_ = 0;
    auto fail = [&](const char *why) {
        tool_output_ = why; tool_conditions_.clear();
        return Status::Invalid;
    };
    if (eq_mode_ == 0) {
        const int n = std::clamp(eq_dim_, 2, 6);
        std::vector<std::vector<double>> aug(static_cast<std::size_t>(n),
                                             std::vector<double>(static_cast<std::size_t>(n + 1)));
        for (int r = 0; r < n; ++r)
            for (int c = 0; c <= n; ++c)
                aug[static_cast<std::size_t>(r)][static_cast<std::size_t>(c)] =
                    eq_coeff_[static_cast<std::size_t>(r * (n + 1) + c)];
        const auto lr = solve_linear_system(aug);
        eq_tab_ = 3;
        if (!lr.ok) {
            tool_output_ = lr.error.find("Singular") != std::string::npos ? "Infinitely Many Solutions" : lr.error;
            tool_conditions_ = "Simultaneous linear system";
            return Status::Invalid;
        }
        static const char names[] = "XYZWUV";
        FastOut out;
        for (int i = 0; i < lr.n; ++i) {
            if (i) out << "\n";
            out << names[std::clamp(i, 0, 5)] << " = " << format_number(lr.solution[static_cast<std::size_t>(i)], 10);
        }
        tool_output_ = out.str();
        tool_conditions_ = std::to_string(n) + "-unknown linear system / Gauss-Jordan";
        return Status::Ok;
    }
    if (eq_mode_ == 1) {
        const int d = std::clamp(eq_dim_, 2, 6);
        std::vector<double> coeff(static_cast<std::size_t>(d + 1));
        for (int i = 0; i <= d; ++i) coeff[static_cast<std::size_t>(i)] = eq_coeff_[static_cast<std::size_t>(i)];
        const auto pr = solve_polynomial(coeff);
        eq_tab_ = 3;
        if (!pr.ok) return fail(pr.error.c_str());
        FastOut out;
        int idx = 0;
        for (std::size_t i = 0; i < pr.roots.size();) {
            std::size_t j = i + 1;
            const double tol = 1e-5 * std::max(1.0, std::abs(pr.roots[i]));
            while (j < pr.roots.size() && std::abs(pr.roots[j] - pr.roots[i]) <= tol) ++j;
            const int cnt = static_cast<int>(j - i);
            std::complex<double> z = pr.roots[i];
            if (cnt > 1 && std::abs(z.imag()) <= 1e-7 * std::max(1.0, std::abs(z.real())))
                z = std::complex<double>(z.real(), 0.0);
            if (idx) out << "\n";
            out << "X" << (++idx) << " = "
                << format_complex(z, cnt > 1 ? 5 : precision_, number_format_,
                                  complex_mode_ == 2, env_.degrees);
            if (cnt > 1) out << " (MULT " << cnt << ")";
            i = j;
        }
        tool_output_ = out.str();
        if (d == 2) {
            const double disc = coeff[0] == 0 ? std::numeric_limits<double>::quiet_NaN()
                                              : coeff[1] * coeff[1] - 4.0 * coeff[0] * coeff[2];
            const std::string exact = exact_quadratic_line(coeff);
            tool_output_ = "DISC = " +
                (std::isfinite(disc) ? format_number(disc, precision_, number_format_) : std::string("ERROR")) +
                "\n" + (exact.empty() ? std::string() : exact + "\n") + tool_output_;
        }
        tool_conditions_ = "Polynomial degree " + std::to_string(pr.degree) + " / MULT grouped";
        return Status::Ok;
    }
    eq_tab_ = 2;
    const std::string equation = trim_ascii(expr_);
    if (equation.empty()) return fail("Can't Solve!");
    const auto eqpos = equation.find('=');
    const std::string lhs = trim_ascii(eqpos == std::string::npos ? equation : equation.substr(0, eqpos));
    const std::string rhs = trim_ascii(eqpos == std::string::npos ? "0" : equation.substr(eqpos + 1));
    char var = static_cast<char>(std::toupper(static_cast<unsigned char>(eq_var_)));
    if (var < 'A' || var > 'Z') var = 'X';
    eq_var_ = var;
    if (lhs.empty() || rhs.empty()) return fail("Can't Solve!");
    if (!std::isfinite(eq_lo_) || !std::isfinite(eq_hi_) || eq_lo_ >= eq_hi_ ||
        std::abs(eq_lo_) > 1e9 || std::abs(eq_hi_) > 1e9) return fail("Can't Solve!");
    auto evalSide = [&](const std::string &src, double xv, double &v) -> bool {
        Environment e = env_;
        e.variables[static_cast<std::size_t>(var - 'A')] = xv;
        if (var == 'X') e.x = xv;
        const auto r = calc_.evaluate(src, e);
        if (!r || !std::isfinite(r.value)) return false;
        v = r.value;
        return true;
    };
    const double lo = eq_lo_, hi = eq_hi_;
    double x = std::isfinite(eq_guess_) ? std::clamp(eq_guess_, lo, hi) : 0.5 * (lo + hi);
    double lft = 0, rgt = 0;
    bool converged = false;
    for (int it = 0; it < 50; ++it) {
        if (!evalSide(lhs, x, lft) || !evalSide(rhs, x, rgt)) return fail("Can't Solve!");
        const double f = lft - rgt;
        const double scale = std::max(1.0, std::max(std::abs(lft), std::abs(rgt)));
        if (std::abs(f) <= 1e-11 * scale) { converged = true; break; }
        const double h = 1e-5 * std::max(1.0, std::abs(x));
        double l1 = 0, r1 = 0, l2 = 0, r2 = 0;
        if (!evalSide(lhs, x + h, l1) || !evalSide(rhs, x + h, r1) ||
            !evalSide(lhs, x - h, l2) || !evalSide(rhs, x - h, r2)) break;
        const double deriv = ((l1 - r1) - (l2 - r2)) / (2.0 * h);
        if (!std::isfinite(deriv) || std::abs(deriv) < 1e-14) break;
        const double nx = x - f / deriv;
        if (!std::isfinite(nx)) break;
        if (std::abs(nx - x) <= 1e-12 * std::max(1.0, std::abs(nx))) { x = nx; break; }
        x = std::clamp(nx, lo, hi);
    }
    if (!evalSide(lhs, x, lft) || !evalSide(rhs, x, rgt)) return fail("Can't Solve!");
    const double f = lft - rgt;
    const double scale = std::max(1.0, std::max(std::abs(lft), std::abs(rgt)));
    if (std::abs(f) <= 1e-11 * scale) converged = true;
    const bool poor = !converged || !std::isfinite(f) || std::abs(f) > 1e-6 * scale;
    FastOut out;
    out << var << " = " << format_number(x, 10, number_format_)
        << "\nLft = " << format_number(lft, 10, number_format_)
        << "\nRgt = " << format_number(rgt, 10, number_format_)
        << (poor ? "\nWARNING: CONVERGENCE INSUFFICIENT" : "\nCONVERGED");
    tool_output_ = out.str();
    tool_conditions_ = poor ? "Newton solver: convergence insufficient" : "Newton solver converged";
    return poor ? Status::Invalid : Status::Ok;
}

Status Application::extra_command(std::string_view cmd) {
    if (cmd.substr(0, 6) == "openapp") return Status::Invalid;
    if (cmd.size() > 512) return Status::Invalid;
    message_.clear();
    if (cmd == "eq" || cmd.substr(0, 3) == "eq ") {
        FastIn in{std::string(cmd.size() > 3 ? cmd.substr(3) : "")};
        std::string op;
        if (!(in >> op)) return Status::Invalid;
        page_ = Page::Equations; modal_open_ = false;
        if (op == "type") {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
            int mode = ascii_ieq(arg, "SIMULTANEOUS") ? 0 : ascii_ieq(arg, "POLYNOMIAL") ? 1 :
                       ascii_ieq(arg, "SOLVER") ? 2 : -1;
            if (mode < 0) return Status::Invalid;
            eq_mode_ = mode; eq_tab_ = 0; eq_selected_ = 0;
            expr_.clear(); cursor_ = anchor_ = 0;
            return Status::Ok;
        }
        if (op == "dim" || op == "degree" || op == "unknowns") {
            int n = 0;
            if (!(in >> n) || n < 2 || n > 6) return Status::Invalid;
            eq_dim_ = n; eq_selected_ = 0;
            if (op == "degree") eq_mode_ = 1;
            else if (op == "unknowns") eq_mode_ = 0;
            eq_tab_ = 1;
            expr_.clear(); cursor_ = anchor_ = 0;
            return Status::Ok;
        }
        if (op == "cell") {
            int r = 0, c = 0; double v = 0;
            if (!(in >> r >> c >> v) || !std::isfinite(v) || std::abs(v) > 1e12 || eq_mode_ == 2)
                return Status::Invalid;
            const int n = std::clamp(eq_dim_, 2, 6);
            const int rows = eq_mode_ == 1 ? 1 : n;
            if (r < 1 || r > rows || c < 1 || c > n + 1) return Status::Invalid;
            eq_coeff_[static_cast<std::size_t>((r - 1) * (n + 1) + (c - 1))] = v;
            return Status::Ok;
        }
        if (op == "solve") return solve_equations();
        if (op == "var") {
            std::string s; if (!(in >> s)) return Status::Invalid;
            if (ascii_ieq(s, "AUTO")) {
                char found = 0;
                const std::string &src = expr_;
                for (std::size_t i = 0; i < src.size();) {
                    const unsigned char ch = static_cast<unsigned char>(src[i]);
                    if (std::isalpha(ch)) {
                        std::size_t j = i + 1;
                        while (j < src.size() &&
                               (std::isalnum(static_cast<unsigned char>(src[j])) || src[j] == '_')) ++j;
                        if (j - i == 1) {
                            char c = src[i];
                            if (std::islower(static_cast<unsigned char>(c))) {
                                c = (c == 'x' || c == 'y' || c == 'z')
                                    ? static_cast<char>(std::toupper(static_cast<unsigned char>(c))) : 0;
                            } else if (c < 'A' || c > 'Z') c = 0;
                            if (c) {
                                if (!found || (found != 'X' && c == 'X')) found = c;
                            }
                        }
                        i = j;
                    } else ++i;
                }
                if (!found) return Status::Invalid;
                eq_var_ = found;
                eq_mode_ = 2; eq_tab_ = 1;
                message_ = std::string("Solve for ") + found;
                return Status::Ok;
            }
            if (s.size() != 1 || !std::isalpha(static_cast<unsigned char>(s[0]))) return Status::Invalid;
            eq_var_ = static_cast<char>(std::toupper(static_cast<unsigned char>(s[0])));
            eq_mode_ = 2; eq_tab_ = 1;
            return Status::Ok;
        }
        if (op == "bounds") {
            double lo = 0, hi = 0;
            if (!(in >> lo >> hi) || !std::isfinite(lo) || !std::isfinite(hi) ||
                lo >= hi || std::abs(lo) > 1e9 || std::abs(hi) > 1e9) return Status::Invalid;
            eq_lo_ = lo; eq_hi_ = hi;
            eq_mode_ = 2; eq_tab_ = 1;
            return Status::Ok;
        }
        if (op == "guess") {
            double g = 0;
            if (!(in >> g) || !std::isfinite(g) || std::abs(g) > 1e9) return Status::Invalid;
            eq_guess_ = g;
            eq_mode_ = 2; eq_tab_ = 1;
            return Status::Ok;
        }
        return Status::Invalid;
    }
    if (cmd.rfind("graph style", 0) == 0) {
        FastIn in{std::string(cmd.size() > 11 ? cmd.substr(11) : "")};
        int slot = 0;
        std::string val;
        if (!(in >> slot >> val) || slot < 1 || slot > 20) return Status::Invalid;
        static const char *names[4] = {"solid", "dash", "dot", "thick"};
        int style = -1;
        for (int i = 0; i < 4; ++i) if (ascii_ieq(val, names[i])) style = i;
        if (style < 0) {
            FastIn n(val); int nv = -1;
            if ((n >> nv) && n.eof() && nv >= 0 && nv <= 3) style = nv;
        }
        if (style < 0) return Status::Invalid;
        graph_styles_[static_cast<std::size_t>(slot - 1)] = static_cast<uint8_t>(style);
        graph_selected_ = slot - 1;
        graph_dirty_ = true;
        message_ = "Slot " + std::to_string(slot) + " style " + names[style];
        return Status::Ok;
    }
    if (cmd.rfind("graph color", 0) == 0) {
        FastIn in{std::string(cmd.size() > 11 ? cmd.substr(11) : "")};
        int slot = 0;
        std::string val;
        if (!(in >> slot >> val) || slot < 1 || slot > 20) return Status::Invalid;
        static const uint16_t colors[8] = {0x001f, 0xf800, 0x03e0, 0xf81f, 0xfd20, 0x07ff, 0xffe0, 0x8410};
        static const char *names[8] = {"blue", "red", "green", "magenta", "orange", "cyan", "yellow", "gray"};
        int idx = -1;
        for (int i = 0; i < 8; ++i) if (ascii_ieq(val, names[i])) idx = i;
        if (idx < 0) {
            FastIn n(val); int nv = -1;
            if ((n >> nv) && n.eof() && nv >= 0 && nv <= 7) idx = nv;
        }
        if (idx >= 0) {
            graph_color_override_[static_cast<std::size_t>(slot - 1)] = colors[idx];
            message_ = "Slot " + std::to_string(slot) + " color " + names[idx];
        } else if (ascii_ieq(val, "DEFAULT") || ascii_ieq(val, "CLEAR")) {
            graph_color_override_[static_cast<std::size_t>(slot - 1)] = 0;
            message_ = "Slot " + std::to_string(slot) + " color default";
        } else return Status::Invalid;
        graph_selected_ = slot - 1;
        graph_dirty_ = true;
        return Status::Ok;
    }
    if (cmd.rfind("graph link", 0) == 0) {
        FastIn in{std::string(cmd.size() > 10 ? cmd.substr(10) : "")};
        std::string val;
        in >> val;
        const int on = val.empty() ? -1 : parse_onoff(val);
        if (!val.empty() && on < 0) return Status::Invalid;
        graph_link_ = on < 0 ? !graph_link_ : on != 0;
        graph_dirty_ = true;
        message_ = graph_link_ ? "Graph-Link ON" : "Graph-Link OFF";
        return Status::Ok;
    }
    if (cmd.rfind("graph plist", 0) == 0) {
        FastIn in{std::string(cmd.size() > 11 ? cmd.substr(11) : "")};
        int slot = 0, listNo = 0; std::string vs;
        if (!(in >> slot >> vs >> listNo) || slot < 1 || slot > 20 || listNo < 1 || listNo > kStatsListCount ||
            vs.size() != 1 || !std::isalpha(static_cast<unsigned char>(vs[0]))) return Status::Invalid;
        const unsigned n = std::min<unsigned>(4, stats_list_size(listNo - 1));
        if (!n) return Status::Invalid;
        std::array<double, 4> vals{};
        for (unsigned i = 0; i < n; ++i) vals[i] = stats_list_value(listNo - 1, i);
        const char vc = static_cast<char>(std::toupper(static_cast<unsigned char>(vs[0])));
        graph_param_var_[static_cast<std::size_t>(slot - 1)] = static_cast<uint8_t>(vc - 'A' + 1);
        graph_param_count_[static_cast<std::size_t>(slot - 1)] = static_cast<uint8_t>(n);
        graph_param_vals_[static_cast<std::size_t>(slot - 1)] = vals;
        graph_selected_ = slot - 1;
        graph_dirty_ = true;
        page_ = Page::Graph; graph_tab_ = 0;
        message_ = "Slot " + std::to_string(slot) + " parameter list from List " + std::to_string(listNo);
        return Status::Ok;
    }
    if (cmd == "distribution" || cmd == "spreadsheet" || cmd == "dyna" || cmd == "conic" ||
        cmd == "graph3d" || cmd == "recursion" || cmd == "numineq" || cmd == "python" ||
        cmd == "basen" || cmd == "financial" || cmd == "geometry" || cmd == "database" ||
        cmd == "probsim" || cmd == "econ5" || cmd == "exammode") {
        Page p = Page::Home;
        if (cmd == "distribution") p = Page::Distribution;
        else if (cmd == "spreadsheet") p = Page::Spreadsheet;
        else if (cmd == "dyna") p = Page::Dyna;
        else if (cmd == "conic") p = Page::Conic;
        else if (cmd == "graph3d") p = Page::Graph3D;
        else if (cmd == "recursion") p = Page::Recursion;
        else if (cmd == "numineq") p = Page::NumIneq;
        else if (cmd == "python") p = Page::Python;
        else if (cmd == "basen") p = Page::BaseN;
        else if (cmd == "financial") p = Page::Financial;
        else if (cmd == "geometry") p = Page::Geometry;
        else if (cmd == "database") p = Page::Database;
        else if (cmd == "probsim") p = Page::ProbSim;
        else if (cmd == "econ5") p = Page::ECon5;
        else if (cmd == "exammode") p = Page::ExamMode;
        if (exam_page_blocked(p)) { message_ = "App blocked in Exam Mode"; return Status::Blocked; }
        if (p != Page::Photos) clear_photo_preview();
        expr_.clear(); cursor_ = anchor_ = 0; result_.clear(); message_.clear();
        modal_open_ = false;
        page_ = p;
        return Status::Ok;
    }
    if (cmd == "getstarted") { open_modal(Page::GetStarted); return Status::Ok; }
    if (cmd == "wizard" || cmd == "initial setup") {
        wizard_active_ = true; wizard_step_ = 0; wizard_selected_ = 0;
        open_modal(Page::GetStarted);
        return Status::Ok;
    }
    if (cmd == "help") { open_modal(Page::Help); return Status::Ok; }
    if (cmd == "converter" || cmd == "unit converter") { open_modal(Page::Converter); return Status::Ok; }
    if (cmd == "format menu") { open_modal(Page::FormatMenu); return Status::Ok; }
    if (cmd == "apps next" || cmd == "apps page next") {
        app_page_ = (app_page_ + 1) % app_page_count();
        app_selected_ = std::min(app_selected_, app_page_size(app_page_) - 1);
        page_ = Page::Apps;
        return Status::Ok;
    }
    // ---------- Extended Graph & Table (20 mixed slots, solve, sketch, modify, split) ----------
    if (cmd.rfind("graph preset", 0) == 0) {
        FastIn in{std::string(cmd.size() > 12 ? cmd.substr(12) : "")};
        std::string kind;
        int slot = 0;
        if (!(in >> kind >> slot) || slot < 1 || slot > 20) return Status::Invalid;
        double a = 0, b = 0, c = 0, d = 0;
        std::string expr, label;
        auto fmt = [](double v) { return format_number(v, 12); };
        auto readN = [&](int n) -> bool {
            double *dst[4] = {&a, &b, &c, &d};
            for (int i = 0; i < n; ++i) if (!(in >> *dst[i]) || !std::isfinite(*dst[i])) return false;
            return true;
        };
        if (ascii_ieq(kind, "LINE")) {
            if (!readN(2)) return Status::Invalid;
            expr = "(" + fmt(a) + ")*x+(" + fmt(b) + ")"; label = "y=Ax+B";
        } else if (ascii_ieq(kind, "QUADRATIC") || ascii_ieq(kind, "QUAD")) {
            if (!readN(3)) return Status::Invalid;
            expr = "(" + fmt(a) + ")*x^2+(" + fmt(b) + ")*x+(" + fmt(c) + ")"; label = "y=Ax^2+Bx+C";
        } else if (ascii_ieq(kind, "VERTEX")) {
            if (!readN(3)) return Status::Invalid;
            expr = "(" + fmt(a) + ")*(x-(" + fmt(b) + "))^2+(" + fmt(c) + ")"; label = "y=A(x-B)^2+C";
        } else if (ascii_ieq(kind, "CUBIC")) {
            if (!readN(4)) return Status::Invalid;
            expr = "(" + fmt(a) + ")*x^3+(" + fmt(b) + ")*x^2+(" + fmt(c) + ")*x+(" + fmt(d) + ")";
            label = "y=Ax^3+Bx^2+Cx+D";
        } else if (ascii_ieq(kind, "SIN") || ascii_ieq(kind, "COS") || ascii_ieq(kind, "TAN")) {
            if (!readN(3)) return Status::Invalid;
            const char *fn = ascii_ieq(kind, "SIN") ? "sin" : ascii_ieq(kind, "COS") ? "cos" : "tan";
            expr = "(" + fmt(a) + ")*" + fn + "((" + fmt(b) + ")*x+(" + fmt(c) + "))";
            label = std::string("y=A") + fn + "(Bx+C)";
        } else return Status::Invalid;
        if (std::abs(a) > 1e6 || std::abs(b) > 1e6 || std::abs(c) > 1e6 || std::abs(d) > 1e6 ||
            expr.size() > 256) return Status::Invalid;
        graph_set_type(slot - 1, 0);
        graph_set_visible(slot - 1, true);
        graph_dom_on_[static_cast<std::size_t>(slot - 1)] = 0;
        graph_param_var_[static_cast<std::size_t>(slot - 1)] = 0;
        graph_param_count_[static_cast<std::size_t>(slot - 1)] = 0;
        graph_expr_ref(slot - 1) = expr;
        graph_selected_ = slot - 1;
        function_ = expr;
        expr_ = expr;
        cursor_ = anchor_ = expr_.size();
        graph_dirty_ = true;
        page_ = Page::Graph; graph_tab_ = 0; modal_open_ = false;
        message_ = "Preset " + label + " in Y=" + std::to_string(slot);
        return Status::Ok;
    }
    if (cmd.rfind("graph template linear ", 0) == 0 || cmd.rfind("graph template point ", 0) == 0) {
        const bool point = cmd.rfind("graph template point ", 0) == 0;
        FastIn in{std::string(cmd.substr(point ? 21 : 22))};
        double p1 = 0, p2 = 0, p3 = 0;
        if (!(in >> p1 >> p2 >> p3) || !std::isfinite(p1) || !std::isfinite(p2) || !std::isfinite(p3))
            return Status::Invalid;
        std::string expr;
        auto fmt = [](double v) { return format_number(v, 12); };
        if (point) {
            expr = "(" + fmt(p3) + ")*(x-(" + fmt(p1) + "))+(" + fmt(p2) + ")";
        } else {
            if (p2 == 0) return Status::Invalid;
            expr = "(" + fmt(-p1 / p2) + ")*x+(" + fmt(-p3 / p2) + ")";
        }
        graph_set_type(graph_selected_, 0);
        graph_set_visible(graph_selected_, true);
        graph_expr_ref(graph_selected_) = expr;
        function_ = expr;
        expr_ = expr;
        cursor_ = anchor_ = expr_.size();
        graph_dirty_ = true;
        page_ = Page::Graph; graph_tab_ = 0; modal_open_ = false;
        message_ = point ? "Point-slope template stored in Y=" : "Linear ax+by+c=0 template stored in Y=";
        return Status::Ok;
    }
    if (cmd.substr(0, 6) == "gfunc ") {
        FastIn in{std::string(cmd.substr(6))};
        std::string first;
        if (!(in >> first)) return Status::Invalid;
        if (first == "type") {
            int slot = 0;
            std::string typeName;
            if (!(in >> slot >> typeName) || slot < 1 || slot > 20) return Status::Invalid;
            const int type = parse_graph_type_token(typeName);
            if (type < 0) return Status::Invalid;
            graph_set_type(slot - 1, static_cast<uint8_t>(type));
            graph_dirty_ = true;
            message_ = "Slot " + std::to_string(slot) + " type " + graph_type_label(type);
            return Status::Ok;
        }
        if (first == "show") {
            int slot = 0, value = 0;
            if (!(in >> slot >> value) || slot < 1 || slot > 20 || (value != 0 && value != 1)) return Status::Invalid;
            graph_set_visible(slot - 1, value != 0);
            graph_dirty_ = true;
            return Status::Ok;
        }
        if (first == "clear") {
            int slot = 0;
            if (!(in >> slot) || slot < 1 || slot > 20) return Status::Invalid;
            graph_expr_ref(slot - 1).clear();
            graph_dom_on_[static_cast<std::size_t>(slot - 1)] = 0;
            graph_param_var_[static_cast<std::size_t>(slot - 1)] = 0;
            graph_param_count_[static_cast<std::size_t>(slot - 1)] = 0;
            graph_dirty_ = true;
            message_ = "Slot cleared";
            return Status::Ok;
        }
        int slot = 0;
        if (first.empty() || first.size() > 2 ||
            !std::all_of(first.begin(), first.end(), [](unsigned char c) { return std::isdigit(c); }))
            return Status::Invalid;
        slot = first[0] - '0';
        if (first.size() == 2) slot = slot * 10 + (first[1] - '0');
        if (slot < 1 || slot > 20) return Status::Invalid;
        std::string expression;
        getline(in, expression);
        if (!expression.empty() && expression[0] == ' ') expression.erase(0, 1);
        if (graph_apply_suffix(slot - 1, expression))
            message_ = graph_dom_on_[static_cast<std::size_t>(slot - 1)] ? "Domain set" : "Sweep set";
        if (expression.size() > 256) return Status::Invalid;
        graph_expr_ref(slot - 1) = expression;
        if (!expression.empty()) graph_set_visible(slot - 1, true);
        graph_selected_ = slot - 1;
        expr_ = expression;
        cursor_ = anchor_ = expr_.size();
        graph_dirty_ = true;
        page_ = Page::Graph; graph_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "graph type ") {
        const std::string arg = trim_ascii(std::string(cmd.substr(11)));
        if (ascii_ieq(arg, "NEXT")) {
            graph_set_type(graph_selected_, static_cast<uint8_t>((graph_type_at(graph_selected_) + 1) % 12));
        } else {
            const int type = parse_graph_type_token(arg);
            if (type < 0) return Status::Invalid;
            graph_set_type(graph_selected_, static_cast<uint8_t>(type));
        }
        graph_dirty_ = true;
        message_ = std::string("Slot type ") + graph_type_label(graph_type_at(graph_selected_));
        page_ = Page::Graph; graph_tab_ = 0;
        return Status::Ok;
    }
    if (cmd == "graph view" || cmd == "graph draw") { page_ = Page::Graph; graph_tab_ = 1; modal_open_ = false; return Status::Ok; }
    if (cmd == "graph split on") { graph_split_ = true; message_ = "Table with Graph ON"; return Status::Ok; }
    if (cmd == "graph split off") { graph_split_ = false; message_ = "Table with Graph OFF"; return Status::Ok; }
    if (cmd == "graph active" || cmd.rfind("graph active ", 0) == 0 ||
        cmd == "graph window" || cmd.rfind("graph window ", 0) == 0) {
        const std::string val = trim_ascii(cmd.size() > 12 ? std::string(cmd.substr(12)) : std::string());
        if (val.empty()) graph_active_window_ = graph_active_window_ ? 0 : 1;
        else if (ascii_ieq(val, "GRAPH") || ascii_ieq(val, "LEFT") || val == "0") graph_active_window_ = 0;
        else if (ascii_ieq(val, "TABLE") || ascii_ieq(val, "RIGHT") || val == "1") graph_active_window_ = 1;
        else return Status::Invalid;
        graph_dirty_ = true;
        message_ = graph_active_window_ ? "Active window: table" : "Active window: graph";
        return Status::Ok;
    }
    if (cmd == "graph ineq union") { graph_ineq_mode_ = 0; return Status::Ok; }
    if (cmd == "graph ineq intersection") { graph_ineq_mode_ = 1; return Status::Ok; }
    if (cmd == "graph modify" || cmd.substr(0, 13) == "graph modify ") {
        FastIn in{std::string(cmd.substr(12))};
        char var = 0; std::string valueText;
        if (!(in >> var)) return Status::Invalid;
        getline(in, valueText);
        valueText = trim_ascii(valueText);
        if (var < 'A' || var > 'Z' || valueText.empty()) return Status::Invalid;
        auto r = evaluate(valueText);
        if (!r) return Status::Invalid;
        env_.variables[static_cast<std::size_t>(var - 'A')] = r.value;
        exact_variables_[static_cast<std::size_t>(var - 'A')].clear();
        graph_dirty_ = true;
        page_ = Page::Graph; graph_tab_ = 1;
        tool_output_ = std::string(1, var) + " = " + format_number(r.value, 8);
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "graph solve") {
        FastIn in{std::string(cmd.size() > 12 ? cmd.substr(12) : "")};
        std::string op;
        if (!(in >> op)) return Status::Invalid;
        const int slot = graph_selected_;
        if (slot < 0 || slot >= 20 || graph_expr_ref(slot).empty()) return Status::Invalid;
        auto evalSlot = [&](int idx, double xv) -> double {
            Environment e = env_; e.x = xv;
            auto r = calc_.evaluate(graph_expr_ref(idx), e);
            return r ? r.value : std::numeric_limits<double>::quiet_NaN();
        };
        auto eval = [&](double xv) { return evalSlot(slot, xv); };
        FastOut out;
        bool ok = false;
        if (op == "root" || op == "roots") {
            int found = 0;
            double lastRoot = 0;
            const int N = 400;
            const double dx = (viewport_.xmax - viewport_.xmin) / N;
            double px = viewport_.xmin, pv = eval(px);
            for (int i = 1; i <= N && found < 8; ++i) {
                const double x = viewport_.xmin + dx * i, v = eval(x);
                if (std::isfinite(pv) && std::isfinite(v) && std::abs(v) < 1e-12) {
                    if (found == 0 || std::abs(x - lastRoot) > dx * 0.5) {
                        out << (found ? "\n" : "") << "ROOT: x = " << format_number(x, 8) << "  y = 0";
                        lastRoot = x; ++found; ok = true;
                    }
                } else if (std::isfinite(pv) && std::isfinite(v) && ((pv < 0) != (v < 0))) {
                    double lo = px, hi = x, flo = pv;
                    for (int it = 0; it < 60; ++it) {
                        const double mid = 0.5 * (lo + hi), fm = eval(mid);
                        if (!std::isfinite(fm)) break;
                        if ((flo < 0) != (fm < 0)) hi = mid; else { lo = mid; flo = fm; }
                    }
                    const double root = 0.5 * (lo + hi);
                    if (found == 0 || std::abs(root - lastRoot) > dx * 0.5) {
                        out << (found ? "\n" : "") << "ROOT: x = " << format_number(root, 8) << "  y = 0";
                        lastRoot = root; ++found; ok = true;
                    }
                }
                px = x; pv = v;
            }
        } else if (op == "min" || op == "max") {
            const bool wantMax = op == "max";
            const int N = 400;
            const double dx = (viewport_.xmax - viewport_.xmin) / N;
            double bestX = viewport_.xmin, bestY = wantMax ? -1e300 : 1e300;
            for (int i = 0; i <= N; ++i) {
                const double x = viewport_.xmin + dx * i, v = eval(x);
                if (!std::isfinite(v)) continue;
                if (wantMax ? (v > bestY) : (v < bestY)) { bestY = v; bestX = x; }
            }
            if (std::isfinite(bestY)) {
                double a = std::max(viewport_.xmin, bestX - 2 * dx), b = std::min(viewport_.xmax, bestX + 2 * dx);
                for (int it = 0; it < 50; ++it) {
                    const double m1 = a + (b - a) / 3, m2 = b - (b - a) / 3;
                    const double v1 = eval(m1), v2 = eval(m2);
                    if (!std::isfinite(v1) || !std::isfinite(v2)) break;
                    if (wantMax ? v1 < v2 : v1 > v2) a = m1; else b = m2;
                }
                bestX = 0.5 * (a + b); bestY = eval(bestX);
                if (std::isfinite(bestY)) {
                    out << (wantMax ? "MAXIMUM" : "MINIMUM") << ": x = " << format_number(bestX, 8)
                        << "  y = " << format_number(bestY, 8);
                    ok = true;
                }
            }
        } else if (op == "intersect") {
            int other = -1;
            if (!(in >> other)) {
                for (int i = 0; i < 20; ++i)
                    if (i != slot && graph_type_at(i) == 0 && graph_visible_at(i) && !graph_expr_ref(i).empty()) {
                        other = i + 1; break;
                    }
                if (other > 0) --other;
            } else { other -= 1; if (other < 0 || other >= 20 || other == slot) return Status::Invalid; }
            if (other < 0) return Status::Invalid;
            const int N = 400;
            const double dx = (viewport_.xmax - viewport_.xmin) / N;
            auto diff = [&](double xv) { return evalSlot(slot, xv) - evalSlot(other, xv); };
            double px = viewport_.xmin, pv = diff(px);
            int found = 0;
            for (int i = 1; i <= N && found < 4; ++i) {
                const double x = viewport_.xmin + dx * i, v = diff(x);
                if (std::isfinite(pv) && std::isfinite(v) && ((pv < 0) != (v < 0))) {
                    double lo = px, hi = x, flo = pv;
                    for (int it = 0; it < 60; ++it) {
                        const double mid = 0.5 * (lo + hi), fm = diff(mid);
                        if (!std::isfinite(fm)) break;
                        if ((flo < 0) != (fm < 0)) hi = mid; else { lo = mid; flo = fm; }
                    }
                    const double xr = 0.5 * (lo + hi), yr = eval(xr);
                    out << (found ? "\n" : "") << "INTERSECT: (" << format_number(xr, 7) << ", "
                        << format_number(yr, 7) << ")";
                    ++found; ok = true;
                }
                px = x; pv = v;
            }
        } else if (op == "integral" || op == "dx") {
            double a = viewport_.xmin, b = viewport_.xmax;
            if (in >> a >> b) { if (!std::isfinite(a) || !std::isfinite(b) || !(b > a)) return Status::Invalid; }
            const int N = 200;
            const double h = (b - a) / N;
            double sum = 0;
            for (int i = 0; i <= N; ++i) {
                const double v = eval(a + h * i);
                if (!std::isfinite(v)) { sum = std::numeric_limits<double>::quiet_NaN(); break; }
                sum += v * (i == 0 || i == N ? 1 : (i & 1 ? 4 : 2));
            }
            if (std::isfinite(sum)) {
                out << "INTEGRAL: x = " << format_number(a, 7) << " .. " << format_number(b, 7)
                    << "\nVALUE = " << format_number(sum * h / 3.0, 9);
                ok = true;
            }
        } else if (op == "yint" || op == "y-intercept") {
            const double v = eval(0.0);
            if (std::isfinite(v)) { out << "Y-INTERCEPT: (0, " << format_number(v, 9) << ")"; ok = true; }
        } else if (op == "xcal") {
            double yTarget = 0;
            if (!(in >> yTarget) || !std::isfinite(yTarget)) return Status::Invalid;
            const int N = 400;
            const double dx = (viewport_.xmax - viewport_.xmin) / N;
            auto diff = [&](double xv) { return eval(xv) - yTarget; };
            double px = viewport_.xmin, pv = diff(px);
            for (int i = 0; i <= N && !ok; ++i) {
                const double x = viewport_.xmin + dx * i;
                const double v = diff(x);
                if (std::isfinite(v) && std::abs(v) < 1e-9) {
                    out << "X-CAL: x = " << format_number(x, 9); ok = true; break;
                }
                if (std::isfinite(pv) && std::isfinite(v) && ((pv < 0) != (v < 0))) {
                    double lo = px, hi = x, flo = pv;
                    for (int it = 0; it < 60; ++it) {
                        const double mid = 0.5 * (lo + hi), fm = diff(mid);
                        if (!std::isfinite(fm)) break;
                        if ((flo < 0) != (fm < 0)) hi = mid; else { lo = mid; flo = fm; }
                    }
                    out << "X-CAL: x = " << format_number(0.5 * (lo + hi), 9); ok = true; break;
                }
                px = x; pv = v;
            }
        } else return Status::Invalid;
        if (!ok) return Status::Invalid;
        tool_output_ = out.str();
        graph_solve_result_ = tool_output_;
        tool_conditions_.clear();
        page_ = Page::Graph; graph_tab_ = 1; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "graph sketch") {
        FastIn in{std::string(cmd.size() > 13 ? cmd.substr(13) : "")};
        std::string op;
        if (!(in >> op)) return Status::Invalid;
        if (op == "clear") { graph_sketch_count_ = 0; page_ = Page::Graph; graph_tab_ = 1; return Status::Ok; }
        if (graph_sketch_count_ >= int(graph_sketches_.size())) return Status::Blocked;
        Application::GraphSketch item;
        if (op == "point" || op == "line" || op == "circle" || op == "text" || op == "tangent" || op == "normal") {
            if (op == "tangent" || op == "normal") {
                double x = 0; int slot = graph_selected_ + 1;
                if (!(in >> x)) return Status::Invalid;
                if (in >> slot) { if (slot < 1 || slot > 20) return Status::Invalid; slot -= 1; }
                auto e = env_; e.x = x;
                auto f0 = calc_.evaluate(graph_expr_ref(slot), e);
                e.x = x + 1e-4; auto fp = calc_.evaluate(graph_expr_ref(slot), e);
                e.x = x - 1e-4; auto fm = calc_.evaluate(graph_expr_ref(slot), e);
                if (!f0 || !fp || !fm) return Status::Invalid;
                double slope = (fp.value - fm.value) / 2e-4;
                if (op == "normal") slope = std::abs(slope) < 1e-12 ? 1e12 : -1.0 / slope;
                item.kind = 6; item.v[0] = x; item.v[1] = f0.value; item.v[2] = slope;
            } else if (op == "point") {
                if (!(in >> item.v[0] >> item.v[1])) return Status::Invalid;
                item.kind = 0;
            } else if (op == "line") {
                if (!(in >> item.v[0] >> item.v[1] >> item.v[2] >> item.v[3])) return Status::Invalid;
                item.kind = 1;
            } else if (op == "circle") {
                if (!(in >> item.v[0] >> item.v[1] >> item.v[2]) || item.v[2] <= 0) return Status::Invalid;
                item.kind = 2;
            } else {
                if (!(in >> item.v[0] >> item.v[1])) return Status::Invalid;
                getline(in, item.text);
                item.text = trim_ascii(item.text);
                if (item.text.empty() || item.text.size() > 32) return Status::Invalid;
                item.kind = 5;
            }
        } else if (op == "vline") {
            if (!(in >> item.v[0])) return Status::Invalid;
            item.kind = 3;
        } else if (op == "hline") {
            if (!(in >> item.v[0])) return Status::Invalid;
            item.kind = 4;
        } else return Status::Invalid;
        graph_sketches_[static_cast<std::size_t>(graph_sketch_count_++)] = item;
        page_ = Page::Graph; graph_tab_ = 1; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 13) == "graph select ") {
        FastIn in{std::string(cmd.substr(13))};
        int slot = 0;
        if (!(in >> slot) || slot < 1 || slot > 20) return Status::Invalid;
        graph_selected_ = slot - 1;
        expr_ = graph_expr_ref(slot - 1);
        cursor_ = anchor_ = expr_.size();
        page_ = Page::Graph; graph_tab_ = 0;
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "table store") {
        FastIn in{std::string(cmd.size() > 12 ? cmd.substr(12) : "")};
        int slot = 1, listNo = 2;
        if (!(in >> slot >> listNo) || slot < 1 || slot > 20 || listNo < 2 || listNo > kStatsListCount) return Status::Invalid;
        if (graph_type_at(slot - 1) != 0 || graph_expr_ref(slot - 1).empty()) return Status::Invalid;
        const int avail = table_row_limit() - table_offset_;
        if (avail <= 0) return Status::Invalid;
        const unsigned rows = std::min(static_cast<unsigned>(avail), 999u);
        std::vector<double> values(rows);
        for (unsigned i = 0; i < rows; ++i) {
            Environment e = env_;
            e.x = table_x_value(static_cast<int>(i) + table_offset_);
            if (!std::isfinite(e.x)) return Status::Invalid;
            const uint8_t pv = graph_param_var_[static_cast<std::size_t>(slot - 1)];
            if (pv >= 1 && pv <= 26) e.variables[static_cast<std::size_t>(pv - 1)] =
                graph_param_vals_[static_cast<std::size_t>(slot - 1)][0];
            auto r = calc_.evaluate(graph_expr_ref(slot - 1), e);
            if (!r) return Status::Invalid;
            values[i] = r.value;
        }
        if (!stats_list_set_values(listNo - 1, values.data(), rows)) {
            message_ = "Statistics storage budget full";
            return Status::Blocked;
        }
        message_ = "Stored " + std::to_string(rows) + " values in List " + std::to_string(listNo);
        return Status::Ok;
    }

    // ---------- Memory / storage file manager commands ----------
    if (cmd == "memory" || cmd == "memory app" || cmd == "memory main") {
        if (page_ != Page::Variables) open_modal(Page::Variables);
        memory_tab_ = 1; modal_open_ = true;
        return Status::Ok;
    }
    if (cmd == "memory storage") {
        if (page_ != Page::Variables) open_modal(Page::Variables);
        memory_tab_ = 2; modal_open_ = true;
        return Status::Ok;
    }
    if (cmd == "memory vars") {
        if (page_ != Page::Variables) open_modal(Page::Variables);
        memory_tab_ = 0; modal_open_ = true;
        return Status::Ok;
    }
    if (cmd == "memory backup") {
        if (restricted_) return Status::Blocked;
        const std::string payload = make_backup_payload();
        if (payload.empty() || !storage_put("BACKUP.G4M", "G4M", payload)) {
            storage_message_ = "Storage full / backup failed";
            message_ = storage_message_;
            return Status::Unavailable;
        }
        storage_message_ = "Backup saved: BACKUP.G4M (" + std::to_string(payload.size()) + " bytes)";
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd == "memory restore" || cmd.substr(0, 15) == "memory restore ") {
        std::string name = cmd.size() > 15 ? trim_ascii(std::string(cmd.substr(15))) : std::string("BACKUP.G4M");
        if (name.empty()) name = "BACKUP.G4M";
        int idx = storage_find(name);
        if (idx < 0) idx = storage_find(name + ".G4M");
        if (idx < 0) return Status::Invalid;
        const auto file = storage_files_[static_cast<std::size_t>(idx)];
        if (file.kind != "G4M") return Status::Invalid;
        const auto savedFiles = storage_files_;
        const int savedCount = storage_count_;
        const int savedSel = storage_selected_;
        if (!restore_session(file.content)) {
            storage_message_ = "Backup invalid";
            message_ = storage_message_;
            return Status::Invalid;
        }
        storage_files_ = savedFiles;
        storage_count_ = savedCount;
        storage_selected_ = savedSel;
        const int keep = storage_find(file.name);
        storage_selected_ = keep >= 0 ? keep : std::clamp(storage_selected_, 0, std::max(0, storage_count_ - 1));
        storage_message_ = "Backup restored: " + file.name;
        message_ = storage_message_;
        modal_open_ = false;
        page_ = Page::Home;
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "memory cat ") {
        const int idx = storage_find(std::string(cmd.substr(11)));
        if (idx < 0) return Status::Invalid;
        result_ = storage_files_[static_cast<std::size_t>(idx)].content;
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "memory delete ") {
        if (!storage_delete(std::string(cmd.substr(14)))) {
            storage_message_ = "Delete failed (missing / folder not empty)";
            message_ = storage_message_;
            return Status::Invalid;
        }
        storage_message_ = "Deleted";
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd.substr(0, 13) == "memory mkdir ") {
        const std::string name = upper_ascii(trim_ascii(std::string(cmd.substr(13))));
        if (!valid_storage_name(name) || name.find('/') != std::string::npos) return Status::Invalid;
        if (!storage_put(name, "DIR", "")) return Status::Unavailable;
        storage_message_ = "Folder created: " + name + "/";
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "memory rename ") {
        FastIn in{std::string(cmd.substr(14))};
        std::string oldName, newName;
        if (!(in >> oldName >> newName)) return Status::Invalid;
        const int idx = storage_find(oldName);
        if (idx < 0 || storage_find(newName) >= 0) return Status::Invalid;
        const auto file = storage_files_[static_cast<std::size_t>(idx)];
        const std::string norm = upper_ascii(trim_ascii(newName));
        if (!valid_storage_name(norm)) return Status::Invalid;
        if (!storage_put(norm, file.kind, file.content)) return Status::Unavailable;
        storage_delete(file.name);
        storage_message_ = "Renamed: " + file.name + " -> " + norm;
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "memory save ") {
        FastIn in{std::string(cmd.substr(12))};
        std::string name, kind;
        if (!(in >> name >> kind)) return Status::Invalid;
        std::string content;
        getline(in, content);
        if (!content.empty() && content[0] == ' ') content.erase(0, 1);
        content = unescape_command_text(content);
        if (!storage_put(name, kind, content)) {
            storage_message_ = "Save failed (name/size/capacity)";
            message_ = storage_message_;
            return Status::Unavailable;
        }
        storage_message_ = "Saved: " + upper_ascii(name);
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd.rfind("memory savehex ", 0) == 0) {
        FastIn in{std::string(cmd.substr(15))};
        std::string name, kind, hex;
        if (!(in >> name >> kind >> hex)) return Status::Invalid;
        std::string bin;
        if (!hex_decode_text(hex, bin)) return Status::Invalid;
        if (!storage_put(name, kind, bin)) {
            storage_message_ = "Save failed (name/size/capacity)";
            message_ = storage_message_;
            return Status::Unavailable;
        }
        storage_message_ = "Saved binary: " + upper_ascii(name);
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd.rfind("memory appendhex ", 0) == 0) {
        FastIn in{std::string(cmd.substr(17))};
        std::string name, hex;
        if (!(in >> name >> hex)) return Status::Invalid;
        const int idx = storage_find(name);
        if (idx < 0) return Status::Invalid;
        std::string bin;
        if (!hex_decode_text(hex, bin)) return Status::Invalid;
        const StoredFile original = storage_files_[static_cast<std::size_t>(idx)];
        if (!storage_put(original.name, original.kind, original.content + bin)) {
            storage_message_ = "Append failed (size/capacity)";
            message_ = storage_message_;
            return Status::Unavailable;
        }
        storage_message_ = "Appended binary: " + original.name;
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "memory load ") {
        std::string name = trim_ascii(std::string(cmd.substr(12)));
        int idx = storage_find(name);
        if (idx < 0) idx = storage_find(name + ".CSV");
        if (idx < 0) idx = storage_find(name + ".SHEET");
        if (idx < 0) idx = storage_find(name + ".PY");
        if (idx < 0) idx = storage_find(name + ".G4M");
        if (idx < 0) return Status::Invalid;
        const auto file = storage_files_[static_cast<std::size_t>(idx)];
        if (file.kind == "CSV") {
            sheet_csv_ = file.content;
            if (!sheet_import_csv(file.content, ',')) return Status::Invalid;
            sheet_name_ = file.name.substr(0, file.name.find('.'));
            page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
            message_ = "CSV loaded: " + file.name;
            return Status::Ok;
        }
        if (file.kind == "SHEET") {
            if (!sheet_load_native(file.content)) return Status::Invalid;
            page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
            message_ = "Spreadsheet opened: " + file.name;
            return Status::Ok;
        }
        if (file.kind == "PY") {
            if (file.content.size() > 8192) return Status::Invalid;
            py_script_ = file.content;
            page_ = Page::Python; py_tab_ = 0; modal_open_ = false;
            message_ = "Python file loaded: " + file.name;
            return Status::Ok;
        }
        if (file.kind == "G4M") {
            const auto savedFiles = storage_files_;
            const int savedCount = storage_count_;
            const int savedSel = storage_selected_;
            if (!restore_session(file.content)) return Status::Invalid;
            storage_files_ = savedFiles;
            storage_count_ = savedCount;
            storage_selected_ = savedSel;
            storage_message_ = "Backup loaded: " + file.name;
            message_ = storage_message_;
            return Status::Ok;
        }
        if (file.kind == "DIR") {
            storage_message_ = "Folder: " + file.name + "/";
            return Status::Ok;
        }
        result_ = file.content;
        message_ = "File loaded: " + file.name;
        return Status::Ok;
    }
    if (cmd == "memory list") {
        storage_message_ = std::to_string(storage_count_) + " files / " + std::to_string(storage_used_bytes()) + " bytes";
        message_ = storage_message_;
        return Status::Ok;
    }

    if (cmd == "spreadsheet demo" || cmd == "sheet demo") {
        sheet_clear_all();
        sheet_select_cell(0, 0);
        sheet_name_ = "SHEET";
        sheet_clip_count_ = 0; sheet_clip_rows_ = sheet_clip_cols_ = 0; sheet_clip_row_ = -1;
        sheet_set_cell(0, 0, "5", 0);
        sheet_set_cell(1, 0, "12", 0);
        sheet_set_cell(2, 0, "7", 0);
        sheet_set_cell(0, 3, "=SUM(A1:A3)", make_sheet_style(0, 1, 3, 1));
        sheet_set_cell(1, 3, "=AVERAGE(A1:A3)", 0);
        sheet_set_cell(2, 3, "=MAX(A1:A3)", 0);
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "sheet clear") {
        sheet_clear_all();
        sheet_select_cell(0, 0);
        sheet_edit_ = false;
        sheet_entry_.clear();
        sheet_csv_.clear();
        return Status::Ok;
    }
    if (cmd.substr(0, 15) == "sheet insertrow" || cmd.substr(0, 15) == "sheet deleterow" ||
        cmd.substr(0, 15) == "sheet insertcol" || cmd.substr(0, 15) == "sheet deletecol") {
        const bool isRow = cmd.find("row") != std::string::npos;
        const bool isInsert = cmd.find("insert") != std::string::npos;
        FastIn in{std::string(cmd.size() > 15 ? cmd.substr(15) : "")};
        std::string tok;
        if (!(in >> tok)) return Status::Invalid;
        int idx = -1;
        if (isRow) {
            int r = 0;
            FastIn ri(tok);
            if (!(ri >> r) || r < 1 || r > kSheetRows) return Status::Invalid;
            idx = r - 1;
        } else {
            if (tok.size() == 1 && std::isalpha(static_cast<unsigned char>(tok[0]))) {
                idx = col_index(tok[0]);
            } else {
                int c = 0; FastIn ci(tok);
                if (ci >> c && c >= 1 && c <= kSheetCols) idx = c - 1;
            }
            if (idx < 0 || idx >= kSheetCols) return Status::Invalid;
        }
        auto dropAt = [&](int i) {
            sheet_cells_.erase(sheet_cells_.begin() + i);
            sheet_cell_count_ = static_cast<int>(sheet_cells_.size());
        };
        if (isRow) {
            if (isInsert) {
                for (int i = 0; i < sheet_cell_count_;) {
                    if (sheet_cells_[static_cast<std::size_t>(i)].row >= idx) {
                        if (sheet_cells_[static_cast<std::size_t>(i)].row + 1 >= kSheetRows) { dropAt(i); continue; }
                        ++sheet_cells_[static_cast<std::size_t>(i)].row;
                    }
                    ++i;
                }
            } else {
                for (int i = 0; i < sheet_cell_count_;) {
                    if (sheet_cells_[static_cast<std::size_t>(i)].row == idx) { dropAt(i); continue; }
                    if (sheet_cells_[static_cast<std::size_t>(i)].row > idx) --sheet_cells_[static_cast<std::size_t>(i)].row;
                    ++i;
                }
            }
        } else {
            if (isInsert) {
                for (int i = 0; i < sheet_cell_count_;) {
                    if (sheet_cells_[static_cast<std::size_t>(i)].col >= idx) {
                        if (sheet_cells_[static_cast<std::size_t>(i)].col + 1 >= kSheetCols) { dropAt(i); continue; }
                        ++sheet_cells_[static_cast<std::size_t>(i)].col;
                    }
                    ++i;
                }
            } else {
                for (int i = 0; i < sheet_cell_count_;) {
                    if (sheet_cells_[static_cast<std::size_t>(i)].col == idx) { dropAt(i); continue; }
                    if (sheet_cells_[static_cast<std::size_t>(i)].col > idx) --sheet_cells_[static_cast<std::size_t>(i)].col;
                    ++i;
                }
            }
        }
        if (sheet_row_ >= kSheetRows) sheet_row_ = kSheetRows - 1;
        sheet_set_range(sheet_row_, sheet_col_, sheet_row_, sheet_col_);
        sheet_calc_cache_.clear();
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = isInsert ? "Row/column inserted" : "Row/column deleted";
        return Status::Ok;
    }
    if (cmd.substr(0, 10) == "sheet sort") {
        FastIn in{std::string(cmd.size() > 11 ? cmd.substr(11) : "")};
        std::string range, order;
        if (!(in >> range)) return Status::Invalid;
        in >> order;
        const bool desc = ascii_ieq(order, "DESC") || order == "-1";
        const auto colon = range.find(':');
        if (colon == std::string::npos) return Status::Invalid;
        int r1 = 0, c1 = 0, r2 = 0, c2 = 0;
        if (!parse_cell_ref(range.substr(0, colon), r1, c1) ||
            !parse_cell_ref(range.substr(colon + 1), r2, c2)) return Status::Invalid;
        if (r1 > r2) std::swap(r1, r2);
        if (c1 > c2) std::swap(c1, c2);
        if (r1 != r2 && c1 != c2) return Status::Invalid;
        const int len = (r2 - r1 + 1) * (c2 - c1 + 1);
        if (len > kSheetMaxCells) return Status::Blocked;
        std::vector<std::pair<int, int>> pos;
        std::vector<std::string> raws;
        std::vector<uint16_t> styles;
        std::vector<std::string> displays;
        for (int r = r1; r <= r2; ++r)
            for (int c = c1; c <= c2; ++c) {
                pos.push_back({r, c});
                raws.push_back(sheet_raw_at(r, c));
                styles.push_back(sheet_style_at(r, c));
                displays.push_back(sheet_formula_display(r, c));
            }
        std::vector<int> orderIdx(pos.size());
        for (std::size_t k = 0; k < orderIdx.size(); ++k) orderIdx[k] = static_cast<int>(k);
        std::stable_sort(orderIdx.begin(), orderIdx.end(), [&](int ia, int ib) {
            bool na = false, nb = false;
            const double va = parse_cell_number(displays[static_cast<std::size_t>(ia)], na);
            const double vb = parse_cell_number(displays[static_cast<std::size_t>(ib)], nb);
            if (na && nb) return desc ? va > vb : va < vb;
            const std::string ua = upper_ascii(displays[static_cast<std::size_t>(ia)]);
            const std::string ub = upper_ascii(displays[static_cast<std::size_t>(ib)]);
            return desc ? ua > ub : ua < ub;
        });
        for (const auto &p : pos) sheet_set_cell(p.first, p.second, "", 0);
        for (std::size_t k = 0; k < pos.size(); ++k) {
            const std::size_t src = static_cast<std::size_t>(orderIdx[k]);
            if (!sheet_set_cell(pos[k].first, pos[k].second, raws[src], styles[src])) return Status::Blocked;
        }
        sheet_set_range(r1, c1, r2, c2);
        sheet_calc_cache_.clear();
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "Range sorted";
        return Status::Ok;
    }
    if (cmd == "sheet show" || cmd.substr(0, 11) == "sheet show ") {
        const std::string opt = trim_ascii(std::string(cmd.size() > 11 ? cmd.substr(11) : "toggle"));
        if (ascii_ieq(opt, "FORMULA") || ascii_ieq(opt, "FORMULAS")) sheet_show_formula_ = true;
        else if (ascii_ieq(opt, "VALUE") || ascii_ieq(opt, "VALUES")) sheet_show_formula_ = false;
        else if (ascii_ieq(opt, "TOGGLE")) sheet_show_formula_ = !sheet_show_formula_;
        else return Status::Invalid;
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = sheet_show_formula_ ? "Showing formulas" : "Showing values";
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "sheet store ") {
        FastIn in{std::string(cmd.substr(12))};
        std::string ref, var;
        if (!(in >> ref >> var) || var.size() != 1) return Status::Invalid;
        int r = 0, c = 0;
        if (!parse_cell_ref(ref, r, c)) return Status::Invalid;
        char v = static_cast<char>(std::toupper(static_cast<unsigned char>(var[0])));
        if (v < 'A' || v > 'Z') return Status::Invalid;
        const std::string txt = sheet_formula_display(r, c);
        bool ok = false;
        const double value = parse_cell_number(txt, ok);
        if (!ok) return Status::Invalid;
        set_variable(v - 'A', value);
        message_ = std::string("Stored cell ") + ref + " in " + v;
        return Status::Ok;
    }
    if (cmd.substr(0, 13) == "sheet recall ") {
        FastIn in{std::string(cmd.substr(13))};
        std::string var, ref;
        if (!(in >> var >> ref) || var.size() != 1) return Status::Invalid;
        int r = 0, c = 0;
        if (!parse_cell_ref(ref, r, c)) return Status::Invalid;
        char v = static_cast<char>(std::toupper(static_cast<unsigned char>(var[0])));
        if (v < 'A' || v > 'Z') return Status::Invalid;
        if (!sheet_set_raw(r, c, format_sheet_value(env_.variables[static_cast<std::size_t>(v - 'A')])))
            return Status::Blocked;
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = std::string("Recalled ") + v + " into " + ref;
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "sheet grab ") {
        int r = 0, c = 0;
        std::string token = trim_ascii(std::string(cmd.substr(11)));
        if (!parse_cell_ref(token, r, c)) return Status::Invalid;
        result_ = cell_ref_name(r, c);
        message_ = "Cell reference grabbed";
        return Status::Ok;
    }
    if (cmd == "sheet new" || cmd.substr(0, 10) == "sheet new ") {
        sheet_clear_all();
        sheet_select_cell(0, 0);
        sheet_edit_ = false;
        sheet_entry_.clear();
        sheet_clip_count_ = 0; sheet_clip_rows_ = sheet_clip_cols_ = 0; sheet_clip_row_ = -1;
        sheet_name_ = cmd.size() > 10 ? upper_ascii(trim_ascii(std::string(cmd.substr(10)))) : "SHEET";
        if (sheet_name_.empty()) sheet_name_ = "SHEET";
        if (!valid_storage_name(sheet_name_)) return Status::Invalid;
        page_ = Page::Spreadsheet;
        sheet_tab_ = 0;
        modal_open_ = false;
        message_ = "New sheet: " + sheet_name_;
        return Status::Ok;
    }
    if (cmd == "sheet csv export" || cmd.substr(0, 17) == "sheet csv export ") {
        char delim = ',';
        const std::string opt = cmd.size() > 17 ? trim_ascii(std::string(cmd.substr(17))) : "";
        if (ascii_ieq(opt, "SEMICOLON") || opt == ";") delim = ';';
        else if (!opt.empty() && !ascii_ieq(opt, "COMMA") && opt != ",") return Status::Invalid;
        const std::string csv = sheet_export_csv(delim);
        if (csv.size() > kStorageFileMax) {
            message_ = "CSV exceeds storage file cap";
            return Status::Blocked;
        }
        sheet_csv_ = csv;
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "CSV ready (" + std::to_string(sheet_csv_.size()) + " bytes)";
        return Status::Ok;
    }
    if (cmd.substr(0, 15) == "sheet csv save ") {
        FastIn in{std::string(cmd.substr(15))};
        std::string name, opt;
        if (!(in >> name)) return Status::Invalid;
        in >> opt;
        if (!opt.empty() && !ascii_ieq(opt, "SEMICOLON") && !ascii_ieq(opt, "COMMA") && opt != ";" && opt != ",")
            return Status::Invalid;
        char delim = (ascii_ieq(opt, "SEMICOLON") || opt == ";") ? ';' : ',';
        if (name.find('.') == std::string::npos) name += ".CSV";
        const std::string csv = sheet_export_csv(delim);
        if (csv.size() > kStorageFileMax) {
            storage_message_ = "CSV exceeds file cap";
            message_ = storage_message_;
            return Status::Unavailable;
        }
        sheet_csv_ = csv;
        if (!storage_put(name, "CSV", sheet_csv_)) {
            storage_message_ = "Storage full / invalid name";
            message_ = storage_message_;
            return Status::Unavailable;
        }
        storage_message_ = "CSV saved: " + upper_ascii(name);
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd.substr(0, 15) == "sheet csv load ") {
        std::string name = trim_ascii(std::string(cmd.substr(15)));
        int idx = storage_find(name);
        if (idx < 0) idx = storage_find(name + ".CSV");
        if (idx < 0) return Status::Invalid;
        const auto file = storage_files_[static_cast<std::size_t>(idx)];
        if (!sheet_import_csv(file.content, ',')) {
            message_ = "CSV import failed";
            return Status::Invalid;
        }
        sheet_csv_ = file.content;
        sheet_name_ = file.name.substr(0, file.name.find('.'));
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "CSV loaded: " + file.name;
        return Status::Ok;
    }
    if (cmd.substr(0, 17) == "sheet csv import ") {
        std::string text = std::string(cmd.substr(17));
        char delim = ',';
        if (text.rfind("semicolon|", 0) == 0) { delim = ';'; text.erase(0, 10); }
        text = unescape_command_text(text);
        if (!sheet_import_csv(text, delim)) {
            message_ = "CSV import failed";
            return Status::Invalid;
        }
        sheet_csv_ = text;
        sheet_name_ = "SHEET";
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "CSV imported";
        return Status::Ok;
    }
    if (cmd == "sheet format menu" || cmd == "sheet format dialog" || cmd == "sheet cell format") {
        page_ = Page::Spreadsheet; sheet_tab_ = 0;
        const uint16_t st = sheet_style_at(sheet_row_, sheet_col_);
        cell_format_row_ = 0;
        cell_format_fill_ = sheet_fill(st);
        cell_format_fg_ = sheet_fg(st);
        cell_format_align_ = sheet_align(st);
        cell_format_num_ = sheet_numfmt(st);
        open_modal(Page::CellFormat);
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "sheet format" || cmd.substr(0, 11) == "sheet style") {
        const bool fmt = cmd.rfind("sheet format", 0) == 0;
        const std::string rest = trim_ascii(std::string(cmd.substr(fmt ? 12u : 11u)));
        if (rest.empty()) return Status::Invalid;
        FastIn in(rest);
        std::string first;
        in >> first;
        int r1 = sheet_sel_r1_, c1 = sheet_sel_c1_, r2 = sheet_sel_r2_, c2 = sheet_sel_c2_;
        if (r1 > r2) std::swap(r1, r2);
        if (c1 > c2) std::swap(c1, c2);
        int er1 = r1, ec1 = c1, er2 = r2, ec2 = c2;
        int setFill = -1, setFg = -1, setAlign = -1, setNum = -1, cycle = -1;
        if (first == "next") cycle = 0;
        else if (first == "align") cycle = 1;
        else if (first == "number") cycle = 2;
        else if (first == "reset") cycle = 3;
        if (cycle < 0) {
            if (first != "current" && first.find('=') == std::string::npos) {
                if (!parse_sheet_range_ref(first, er1, ec1, er2, ec2)) return Status::Invalid;
            }
            bool any = false;
            static const char *alignNames[4] = {"AUTO", "LEFT", "CENTER", "RIGHT"};
            static const char *numNames[4] = {"AUTO", "FIXED2", "FIXED4", "PERCENT"};
            auto parseToken = [&](const std::string &tok) -> bool {
                const auto eq = tok.find('=');
                if (eq == std::string::npos) return false;
                const std::string_view key = std::string_view(tok).substr(0, eq);
                const std::string val = tok.substr(eq + 1);
                if (ascii_ieq(key, "FILL")) { setFill = parse_sheet_color(val); return setFill >= 0; }
                if (ascii_ieq(key, "FG")) { setFg = parse_sheet_color(val); return setFg > 0; }
                const char *const *names = nullptr;
                int *dst = nullptr;
                if (ascii_ieq(key, "ALIGN")) { names = alignNames; dst = &setAlign; }
                else if (ascii_ieq(key, "NUM") || ascii_ieq(key, "NUMBER")) { names = numNames; dst = &setNum; }
                else return false;
                for (int i = 0; i < 4; ++i)
                    if (ascii_ieq(val, names[i]) || (val.size() == 1 && val[0] == char('0' + i))) {
                        *dst = i; return true;
                    }
                return false;
            };
            if (first.find('=') != std::string::npos) {
                if (!parseToken(first)) return Status::Invalid;
                any = true;
            }
            std::string tok;
            while (in >> tok) {
                if (!parseToken(tok)) return Status::Invalid;
                any = true;
            }
            if (!any) return Status::Invalid;
        }
        for (int rr = er1; rr <= er2; ++rr)
            for (int cc = ec1; cc <= ec2; ++cc) {
                const uint16_t st = sheet_style_at(rr, cc);
                int fill = sheet_fill(st), fg = sheet_fg(st), align = sheet_align(st), num = sheet_numfmt(st);
                if (cycle == 0) fill = (fill + 1) % 10;
                else if (cycle == 1) align = (align + 1) % 4;
                else if (cycle == 2) num = (num + 1) % 4;
                else if (cycle == 3) fill = fg = align = num = 0;
                else {
                    if (setFill >= 0) fill = setFill;
                    if (setFg >= 0) fg = setFg;
                    if (setAlign >= 0) align = setAlign;
                    if (setNum >= 0) num = setNum;
                }
                if (!sheet_set_style(rr, cc, make_sheet_style(fill, fg, align, num))) {
                    message_ = "Sheet cell limit reached";
                    return Status::Blocked;
                }
            }
        if (er1 == er2 && ec1 == ec2) sheet_select_cell(er1, ec1);
        else sheet_set_range(er1, ec1, er2, ec2);
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = cycle == 0 ? "Fill color cycled" : cycle == 1 ? "Alignment cycled" :
                   cycle == 2 ? "Number format cycled" : cycle == 3 ? "Cell format reset" :
                   (er1 == er2 && ec1 == ec2) ? "Cell format updated" : "Range format updated";
        return Status::Ok;
    }
    if (cmd == "sheet range" || cmd.substr(0, 12) == "sheet range ") {
        FastIn in{std::string(cmd.size() > 12 ? cmd.substr(12) : "")};
        std::string range;
        if (!(in >> range)) return Status::Invalid;
        int r1 = 0, c1 = 0, r2 = 0, c2 = 0;
        if (!parse_sheet_range_ref(range, r1, c1, r2, c2) ||
            !sheet_set_range(r1, c1, r2, c2)) return Status::Invalid;
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "Range " + cell_ref_name(sheet_sel_r1_, sheet_sel_c1_) + ":" +
                   cell_ref_name(sheet_sel_r2_, sheet_sel_c2_) + " selected";
        return Status::Ok;
    }
    if (cmd == "sheet copy" || cmd.substr(0, 11) == "sheet copy " ||
        cmd == "sheet cut" || cmd.substr(0, 10) == "sheet cut ") {
        const bool cut = cmd.rfind("sheet cut", 0) == 0;
        const std::string rest = trim_ascii(std::string(cmd.size() > (cut ? 9u : 10u)
                                                        ? cmd.substr(cut ? 9 : 10) : ""));
        int r1 = sheet_sel_r1_, c1 = sheet_sel_c1_, r2 = sheet_sel_r2_, c2 = sheet_sel_c2_;
        if (!rest.empty()) {
            FastIn in(rest);
            std::string rng, extra;
            if (!(in >> rng) || (in >> extra)) return Status::Invalid;
            if (!parse_sheet_range_ref(rng, r1, c1, r2, c2)) return Status::Invalid;
        }
        if (r1 > r2) std::swap(r1, r2);
        if (c1 > c2) std::swap(c1, c2);
        const int rows = r2 - r1 + 1, cols = c2 - c1 + 1;
        if (rows * cols > kSheetClipMaxCells) {
            message_ = "Copy range exceeds 128-cell clipboard";
            return Status::Blocked;
        }
        sheet_clip_count_ = 0;
        sheet_clip_rows_ = rows; sheet_clip_cols_ = cols;
        sheet_clip_row_ = r1; sheet_clip_col_ = c1;
        for (int rr = r1; rr <= r2; ++rr)
            for (int cc = c1; cc <= c2; ++cc) {
                const int idx = sheet_find(rr, cc);
                if (idx < 0) continue;
                const auto &src = sheet_cells_[static_cast<std::size_t>(idx)];
                if (src.raw.empty() && src.style == 0) continue;
                if (sheet_clip_count_ >= kSheetClipMaxCells) return Status::Blocked;
                sheet_clip_cells_[static_cast<std::size_t>(sheet_clip_count_++)] = {rr - r1, cc - c1, src.raw, src.style};
            }
        if (cut) {
            for (int rr = r1; rr <= r2; ++rr)
                for (int cc = c1; cc <= c2; ++cc) sheet_set_cell(rr, cc, "", 0);
        }
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = std::string(cut ? "Cut " : "Copied ") +
                   (rows == 1 && cols == 1 ? cell_ref_name(r1, c1)
                                           : cell_ref_name(r1, c1) + ":" + cell_ref_name(r2, c2));
        return Status::Ok;
    }
    if (cmd == "sheet paste") {
        if (sheet_clip_row_ < 0 || sheet_clip_rows_ <= 0 || sheet_clip_cols_ <= 0) return Status::Invalid;
        const int destR = sheet_row_, destC = sheet_col_;
        if (destR + sheet_clip_rows_ > kSheetRows || destC + sheet_clip_cols_ > kSheetCols) return Status::Blocked;
        int existing = 0;
        for (int rr = 0; rr < sheet_clip_rows_; ++rr)
            for (int cc = 0; cc < sheet_clip_cols_; ++cc)
                if (sheet_find(destR + rr, destC + cc) >= 0) ++existing;
        if (sheet_cell_count_ - existing + sheet_clip_count_ > kSheetMaxCells) {
            message_ = "Sheet cell limit reached";
            return Status::Blocked;
        }
        const int dr = destR - sheet_clip_row_, dc = destC - sheet_clip_col_;
        for (int rr = 0; rr < sheet_clip_rows_; ++rr)
            for (int cc = 0; cc < sheet_clip_cols_; ++cc)
                sheet_set_cell(destR + rr, destC + cc, "", 0);
        for (int i = 0; i < sheet_clip_count_; ++i) {
            const auto &src = sheet_clip_cells_[static_cast<std::size_t>(i)];
            const int rr = destR + src.row, cc = destC + src.col;
            const std::string translated = translate_sheet_formula(src.raw, rr, cc, dr, dc);
            if (!sheet_set_cell(rr, cc, translated, src.style)) {
                message_ = "Sheet cell limit reached";
                return Status::Blocked;
            }
        }
        sheet_set_range(destR, destC, destR + sheet_clip_rows_ - 1, destC + sheet_clip_cols_ - 1);
        sheet_calc_cache_.clear();
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = (sheet_clip_rows_ == 1 && sheet_clip_cols_ == 1) ? "Pasted cell" : "Pasted block";
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "sheet fill " || cmd.substr(0, 15) == "sheet sequence ") {
        const bool sequence = cmd.rfind("sheet sequence ", 0) == 0;
        FastIn in{std::string(cmd.substr(sequence ? 15 : 11))};
        std::string range, rest;
        in >> range;
        getline(in, rest);
        rest = trim_ascii(rest);
        const auto colon = range.find(':');
        if (colon == std::string::npos || rest.empty()) return Status::Invalid;
        int r1 = 0, c1 = 0, r2 = 0, c2 = 0;
        if (!parse_cell_ref(range.substr(0, colon), r1, c1) ||
            !parse_cell_ref(range.substr(colon + 1), r2, c2)) return Status::Invalid;
        if (r1 > r2) std::swap(r1, r2);
        if (c1 > c2) std::swap(c1, c2);
        const int area = (r2 - r1 + 1) * (c2 - c1 + 1);
        if (area > kSheetMaxCells) return Status::Blocked;
        if (sequence) {
            FastIn nums(rest);
            double start = 0, step = 1;
            if (!(nums >> start)) return Status::Invalid;
            if (!(nums >> step)) step = 1;
            int k = 0;
            for (int r = r1; r <= r2; ++r)
                for (int c = c1; c <= c2; ++c)
                    if (!sheet_set_raw(r, c, format_sheet_value(start + step * k++))) return Status::Blocked;
        } else {
            if (rest.size() > 128) return Status::Invalid;
            for (int r = r1; r <= r2; ++r)
                for (int c = c1; c <= c2; ++c)
                    if (!sheet_set_raw(r, c, translate_sheet_formula(rest, r1, c1, r - r1, c - c1)))
                        return Status::Blocked;
        }
        sheet_set_range(r1, c1, r2, c2);
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = sequence ? "Sequence filled" : "Range filled";
        return Status::Ok;
    }
    if (cmd == "sheet recalc") {
        sheet_recalc_all();
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "Sheet recalculated";
        return Status::Ok;
    }
    if (cmd.rfind("sheet auto", 0) == 0 || cmd.rfind("sheet cursor", 0) == 0) {
        const bool autoMode = cmd.rfind("sheet auto", 0) == 0;
        const std::size_t base = autoMode ? 10u : 12u;
        std::string arg = trim_ascii(std::string(cmd.size() > base ? cmd.substr(base) : ""));
        const char *skip = autoMode ? "RECALC" : "MOVE";
        const std::size_t skipLen = autoMode ? 6u : 4u;
        if (arg.size() >= skipLen && ascii_ieq(std::string_view(arg).substr(0, skipLen), skip))
            arg = trim_ascii(std::string(arg.substr(skipLen)));
        bool *flag = autoMode ? &sheet_auto_recalc_ : &sheet_cursor_move_;
        const int on = arg.empty() ? -1 : parse_onoff(arg);
        if (!arg.empty() && !ascii_ieq(arg, "TOGGLE") && on < 0) return Status::Invalid;
        *flag = on < 0 ? !*flag : on != 0;
        if (autoMode) {
            if (sheet_auto_recalc_) sheet_calc_cache_.clear();
            else sheet_recalc_all();
        }
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = autoMode ? (sheet_auto_recalc_ ? "Auto recalculation ON" : "Auto recalculation OFF")
                            : (sheet_cursor_move_ ? "Cursor move ON" : "Cursor move OFF");
        return Status::Ok;
    }
    if (cmd.substr(0, 13) == "sheet saveas " || cmd.substr(0, 11) == "sheet save ") {
        const std::size_t nameStart = cmd.substr(0, 13) == "sheet saveas " ? 13 : 11;
        std::string name = trim_ascii(std::string(cmd.substr(nameStart)));
        if (name.find('.') == std::string::npos) name += ".SHEET";
        const std::string data = sheet_serialize_native();
        if (!storage_put(name, "SHEET", data)) {
            message_ = "Sheet save failed";
            return Status::Unavailable;
        }
        storage_message_ = "Sheet saved: " + upper_ascii(name);
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "sheet open ") {
        std::string name = trim_ascii(std::string(cmd.substr(11)));
        int idx = storage_find(name);
        if (idx < 0) idx = storage_find(name + ".SHEET");
        if (idx < 0) return Status::Invalid;
        if (!sheet_load_native(storage_files_[static_cast<std::size_t>(idx)].content)) return Status::Invalid;
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "Sheet opened";
        return Status::Ok;
    }
    if (cmd.substr(0, 13) == "sheet delete ") {
        if (!storage_delete(std::string(cmd.substr(13)))) return Status::Invalid;
        message_ = "Sheet file deleted";
        return Status::Ok;
    }
    if (cmd.substr(0, 13) == "sheet select ") {
        FastIn in{std::string(cmd.substr(13))};
        std::string range;
        if (!(in >> range)) return Status::Invalid;
        int r1 = 0, c1 = 0, r2 = 0, c2 = 0;
        if (!parse_sheet_range_ref(range, r1, c1, r2, c2) ||
            !sheet_set_range(r1, c1, r2, c2)) return Status::Invalid;
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        message_ = "Sheet cell selected";
        return Status::Ok;
    }
    if (cmd.substr(0, 10) == "sheet get ") {
        int r = 0, c = 0;
        std::string token = trim_ascii(std::string(cmd.substr(10)));
        if (!parse_cell_ref(token, r, c)) return Status::Invalid;
        result_ = sheet_formula_display(r, c);
        message_ = "Sheet cell read";
        return Status::Ok;
    }
    if (cmd == "sheet get") {
        result_ = sheet_formula_display(sheet_row_, sheet_col_);
        return Status::Ok;
    }
    if (cmd.substr(0, 6) == "sheet ") {
        FastIn in{std::string(cmd.substr(6))};
        std::string op, ref, val;
        in >> op;
        if (op == "set") in >> ref;
        else ref = op;
        getline(in, val);
        if (!val.empty() && val[0] == ' ') val.erase(0, 1);
        int r = 0, c = 0;
        if (!parse_cell_ref(ref, r, c) || val.empty() || val.size() > 128) return Status::Invalid;
        if (!sheet_set_raw(r, c, val)) { message_ = "Sheet cell limit reached"; return Status::Blocked; }
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "dyna ") {
        FastIn in{std::string(cmd.substr(5))};
        std::string first;
        if (!(in >> first)) return Status::Invalid;
        if (ascii_ieq(first, "PLAY") || ascii_ieq(first, "STOP") || ascii_ieq(first, "LOOP") ||
            ascii_ieq(first, "SPEED") || ascii_ieq(first, "TICK")) {
            if (ascii_ieq(first, "PLAY")) { dyna_playing_ = true; dyna_tab_ = 2; message_ = "Dyna auto-play"; }
            else if (ascii_ieq(first, "STOP")) { dyna_playing_ = false; message_ = "Dyna stopped"; }
            else if (ascii_ieq(first, "LOOP")) {
                std::string arg; if (!(in >> arg)) return Status::Invalid;
                const int on = parse_onoff(arg);
                if (on < 0) return Status::Invalid;
                dyna_loop_ = on != 0;
                message_ = dyna_loop_ ? "Dyna loop on" : "Dyna loop off";
            } else if (ascii_ieq(first, "SPEED")) {
                int speed = 0;
                if (!(in >> speed) || speed < 1 || speed > 4) return Status::Invalid;
                dyna_speed_ = speed;
                message_ = "Dyna speed x" + std::to_string(speed);
            } else {
                int n = 1;
                if (in >> n) { if (n < 1 || n > 64) return Status::Invalid; } else n = 1;
                if (!(dyna_end_ > dyna_start_) || !(dyna_step_ > 0)) return Status::Invalid;
                const int todo = n * std::clamp(dyna_speed_, 1, 4);
                for (int k = 0; k < todo; ++k) {
                    dyna_current_ += dyna_step_;
                    if (dyna_current_ > dyna_end_ + 1e-9) {
                        if (dyna_loop_) dyna_current_ = dyna_start_;
                        else { dyna_current_ = dyna_end_; dyna_playing_ = false; break; }
                    }
                }
                dyna_tab_ = 2;
                message_ = std::string("Dyna ") + char('A' + std::clamp(dyna_var_, 0, 2)) + "=" +
                           format_number(dyna_current_, 6) + (dyna_playing_ ? " PLAY" : "");
            }
            page_ = Page::Dyna; modal_open_ = false;
            return Status::Ok;
        }
        FastIn nums{std::string(cmd.substr(5))};
        double a, b, c, start, end, step;
        if (nums >> a >> b >> c >> start >> end >> step && std::isfinite(a) && std::isfinite(b) && std::isfinite(c)) {
            dyna_coeff_ = {a, b, c};
            if (step > 0 && end > start) { dyna_start_ = start; dyna_end_ = end; dyna_step_ = step; dyna_current_ = start; }
            page_ = Page::Dyna; dyna_tab_ = 2;
            return Status::Ok;
        }
        return Status::Invalid;
    }
    if (cmd == "conic solve" || cmd == "conic graph solve") {
        auto info = analyze_conic(conic_type_, conic_params_);
        if (!info.ok) {
            conic_solve_ = "ERROR: " + info.error;
            message_ = info.error;
            return Status::Invalid;
        }
        conic_solve_ = info.text;
        page_ = Page::Conic;
        conic_tab_ = 2;
        modal_open_ = false;
        message_ = "Graph Solve ready";
        return Status::Ok;
    }
    if (cmd.substr(0, 6) == "conic ") {
        FastIn in{std::string(cmd.substr(6))};
        int type = 0;
        if (!(in >> type) || type < 0 || type > 3) return Status::Invalid;
        std::vector<double> v;
        double d = 0;
        while (in >> d) v.push_back(d);
        if (!v.empty()) {
            for (double x : v) if (!std::isfinite(x)) return Status::Invalid;
            if (type == 0) {
                if (v.size() == 3) conic_params_ = {v[0], 0, v[1], v[2]};
                else if (v.size() == 4) conic_params_ = {v[0], v[1], v[2], v[3]};
                else return Status::Invalid;
            } else if (type == 2) {
                if (v.size() == 3) conic_params_ = {v[0], v[1], v[2], 0};
                else if (v.size() == 4) conic_params_ = {v[0], v[1], v[2], 0};
                else return Status::Invalid;
            } else {
                if (v.size() != 4) return Status::Invalid;
                conic_params_ = {v[0], v[1], v[2], v[3]};
            }
        }
        conic_type_ = type;
        conic_solve_.clear();
        page_ = Page::Conic; conic_tab_ = 1;
        return Status::Ok;
    }
    if (cmd == "graph3d" || cmd.rfind("graph3d ", 0) == 0) {
        auto parseTemplate = [](const std::string &raw) -> int {
            if (ascii_ieq(raw, "FUNCTION") || ascii_ieq(raw, "FUNC") || ascii_ieq(raw, "F") || raw == "0") return 0;
            if (ascii_ieq(raw, "SPHERE") || raw == "1") return 1;
            if (ascii_ieq(raw, "CONE") || raw == "2") return 2;
            if (ascii_ieq(raw, "SADDLE") || raw == "3") return 3;
            if (ascii_ieq(raw, "CYLINDER") || raw == "4") return 4;
            if (ascii_ieq(raw, "PLANE") || raw == "5") return 5;
            FastIn num(raw); int v = -1;
            if (num >> v && num.eof() && v >= 0 && v <= 5) return v;
            return -1;
        };
        auto sectionText = [&](int tmpl, int axis, double k) -> std::string {
            const char *an = axis == 1 ? "z" : axis == 2 ? "x" : "y";
            const double eps = 1e-9;
            FastOut out;
            if (tmpl == 1) {
                if (std::abs(k) > 1.0 + eps) { out << "SPHERE SECTION " << an << "=" << format_number(k, 6) << "\nNO INTERSECTION (|" << an << "|>1)"; return out.str(); }
                const double r = std::sqrt(std::max(0.0, 1.0 - k * k));
                out << "SPHERE SECTION " << an << "=" << format_number(k, 6) << "\nCIRCLE RADIUS " << format_number(r, 6);
                if (axis == 1) out << "\nCENTER (0, 0, " << format_number(k, 6) << ")";
                else if (axis == 2) out << "\nCENTER (" << format_number(k, 6) << ", 0, 0)";
                else out << "\nCENTER (0, " << format_number(k, 6) << ", 0)";
                if (r < 1e-7) out << "\nTANGENT POINT";
                return out.str();
            }
            if (tmpl == 2) {
                if (axis == 1) {
                    if (k < -eps) { out << "CONE SECTION z=" << format_number(k, 6) << "\nNO INTERSECTION (UPPER NAPPE)"; return out.str(); }
                    out << "CONE SECTION z=" << format_number(k, 6) << "\nCIRCLE RADIUS " << format_number(std::max(0.0, k), 6);
                } else {
                    out << "CONE SECTION " << an << "=" << format_number(k, 6) << "\nHYPERBOLA BRANCH\nz^2 - "
                        << (axis == 2 ? "y" : "x") << "^2 = " << format_number(k * k, 6);
                }
                return out.str();
            }
            if (tmpl == 3) {
                if (axis == 1) {
                    out << "SADDLE SECTION z=" << format_number(k, 6) << "\n";
                    if (std::abs(k) < eps) out << "TWO INTERSECTING LINES y=+/-x";
                    else if (k > 0) out << "HYPERBOLA x^2 - y^2 = " << format_number(k, 6) << " (OPENS X)";
                    else out << "HYPERBOLA y^2 - x^2 = " << format_number(-k, 6) << " (OPENS Y)";
                } else if (axis == 2) {
                    out << "SADDLE SECTION x=" << format_number(k, 6) << "\nPARABOLA z = " << format_number(k * k, 6) << " - y^2";
                } else {
                    out << "SADDLE SECTION y=" << format_number(k, 6) << "\nPARABOLA z = x^2 - " << format_number(k * k, 6);
                }
                return out.str();
            }
            if (tmpl == 4) {
                if (axis == 1) {
                    if (std::abs(k) > 1.5 + eps) { out << "CYLINDER SECTION z=" << format_number(k, 6) << "\nNO INTERSECTION (HEIGHT +/-1.5)"; return out.str(); }
                    out << "CYLINDER SECTION z=" << format_number(k, 6) << "\nCIRCLE RADIUS 1";
                } else {
                    if (std::abs(k) > 1.0 + eps) { out << "CYLINDER SECTION " << an << "=" << format_number(k, 6) << "\nNO INTERSECTION (|" << an << "|>1)"; return out.str(); }
                    const double r = std::sqrt(std::max(0.0, 1.0 - k * k));
                    if (r < 1e-7) out << "CYLINDER SECTION " << an << "=" << format_number(k, 6) << "\nTANGENT VERTICAL LINE";
                    else out << "CYLINDER SECTION " << an << "=" << format_number(k, 6) << "\nTWO VERTICAL LINES "
                             << (axis == 2 ? "y" : "x") << "=+/-" << format_number(r, 6);
                }
                return out.str();
            }
            if (tmpl == 5) {
                out << "PLANE SECTION " << an << "=" << format_number(k, 6) << "\nLINE IN SECTION PLANE";
                return out.str();
            }
            if (axis == 1) out << "CURVE f(x,y)=" << format_number(k, 6) << "\nCONTOUR (MARCHING SQUARES)";
            else if (axis == 2) out << "CURVE z=f(" << format_number(k, 6) << ", y)\nSECTION SAMPLE";
            else out << "CURVE z=f(x, " << format_number(k, 6) << ")\nSECTION SAMPLE";
            return out.str();
        };
        auto intersectText = [&](int a, int b) -> std::string {
            if (a == b) return "SAME SURFACE\nCOINCIDENT / NO DISTINCT INTERSECTION";
            auto has = [&](int x, int y) { return (a == x && b == y) || (a == y && b == x); };
            if (has(1, 2)) return "SPHERE + CONE\nCIRCLE z=0.707107 RADIUS 0.707107\n(UPPER NAPPE; MIRRORED LOWER CIRCLE)";
            if (has(1, 4)) return "SPHERE + CYLINDER\nCIRCLE z=0 RADIUS 1";
            if (has(2, 4)) return "CONE + CYLINDER\nCIRCLE z=1 RADIUS 1";
            if (has(1, 5)) return "SPHERE + PLANE\nCIRCLE RADIUS 1 THROUGH ORIGIN";
            if (has(2, 5)) return "CONE + PLANE\nCONIC SECTION (BOUNDED)";
            if (has(4, 5)) return "CYLINDER + PLANE\nELLIPSE (BOUNDED)";
            if (has(1, 3)) return "SPHERE + SADDLE\nCLOSED CURVE (NUMERIC GRID SAMPLE)";
            if (has(2, 3)) return "CONE + SADDLE\nCURVE (NUMERIC GRID SAMPLE)";
            if (has(3, 4)) return "SADDLE + CYLINDER\nCURVE (NUMERIC GRID SAMPLE)";
            if (has(3, 5)) return "SADDLE + PLANE\nPARABOLA / HYPERBOLA (BOUNDED)";
            return "SURFACES INTERSECT\nCURVE (BOUNDED NUMERIC SAMPLE)";
        };
        auto evalXY = [&](const std::string &expr, double x, double y) -> double {
            Environment e = env_;
            e.x = x; e.variables[23] = x; e.variables[24] = y;
            auto r = calc_.evaluate(expr, e);
            return (r && std::isfinite(r.value)) ? r.value : std::numeric_limits<double>::quiet_NaN();
        };
        auto evalXYZ = [&](const std::string &expr, double x, double y, double z) -> double {
            Environment e = env_;
            e.x = x; e.variables[23] = x; e.variables[24] = y; e.variables[25] = z;
            auto r = calc_.evaluate(expr, e);
            return (r && std::isfinite(r.value)) ? r.value : std::numeric_limits<double>::quiet_NaN();
        };
        auto heightfield = [&](int tmpl, const std::string &overrideExpr, bool useOverride,
                               double x, double y) -> double {
            if (useOverride) return evalXY(overrideExpr, x, y);
            if (tmpl == 0) return evalXY(graph3d_expr_, x, y);
            if (tmpl == 2) return std::sqrt(x * x + y * y);
            if (tmpl == 3) return x * x - y * y;
            if (tmpl == 5) return 0.5 * x + 0.25 * y;
            return std::numeric_limits<double>::quiet_NaN();
        };
        auto pushCurveSeg = [&](double x1, double y1, double z1, double x2, double y2, double z2) {
            if (graph3d_curve_count_ >= 64) return;
            graph3d_curve_segments_[static_cast<std::size_t>(graph3d_curve_count_++)] =
                {x1, y1, z1, x2, y2, z2};
        };
        auto addCircleCurve = [&](double cx, double cy, double cz, double r, int axis) {
            graph3d_curve_count_ = 0;
            const int N = 48;
            auto point = [&](int k, double &x, double &y, double &z) {
                const double a = 2 * 3.14159265358979323846 * k / N;
                if (axis == 1) { x = cx + r * std::cos(a); y = cy + r * std::sin(a); z = cz; }
                else if (axis == 2) { x = cx; y = cy + r * std::cos(a); z = cz + r * std::sin(a); }
                else { x = cx + r * std::cos(a); y = cy; z = cz + r * std::sin(a); }
            };
            for (int k = 0; k < N && graph3d_curve_count_ < 64; ++k) {
                double x1, y1, z1, x2, y2, z2;
                point(k, x1, y1, z1); point((k + 1) % N, x2, y2, z2);
                pushCurveSeg(x1, y1, z1, x2, y2, z2);
            }
        };
        auto addPlaneCircleCurve = [&](double radius) {
            graph3d_curve_count_ = 0;
            // Plane z = 0.5x + 0.25y -> normal (-0.5,-0.25,1)
            double nx = -0.5, ny = -0.25, nz = 1.0;
            const double nl = std::sqrt(nx * nx + ny * ny + nz * nz);
            nx /= nl; ny /= nl; nz /= nl;
            double ux = ny, uy = -nx, uz = 0.0;
            const double ul = std::sqrt(ux * ux + uy * uy);
            if (ul < 1e-9) { ux = 1; uy = 0; uz = 0; } else { ux /= ul; uy /= ul; }
            const double vx = ny * uz - nz * uy, vy = nz * ux - nx * uz, vz = nx * uy - ny * ux;
            const int N = 48;
            auto pt = [&](int k, double &x, double &y, double &z) {
                const double a = 2 * 3.14159265358979323846 * k / N;
                const double ca = std::cos(a) * radius, sa = std::sin(a) * radius;
                x = ca * ux + sa * vx; y = ca * uy + sa * vy; z = ca * uz + sa * vz;
            };
            for (int k = 0; k < N && graph3d_curve_count_ < 64; ++k) {
                double x1, y1, z1, x2, y2, z2;
                pt(k, x1, y1, z1); pt((k + 1) % N, x2, y2, z2);
                pushCurveSeg(x1, y1, z1, x2, y2, z2);
            }
        };
        auto contourBetween = [&](int a, int b, const std::string &exprA, bool useA,
                                  const std::string &exprB, bool useB) -> std::string {
            graph3d_curve_count_ = 0;
            const int GN = 20;
            const double lim = 2.0;
            std::array<std::array<double, 21>, 21> diff{};
            for (int i = 0; i <= GN; ++i)
                for (int j = 0; j <= GN; ++j) {
                    const double x = -lim + 2 * lim * i / GN;
                    const double y = -lim + 2 * lim * j / GN;
                    const double va = heightfield(a, exprA, useA, x, y);
                    const double vb = heightfield(b, exprB, useB, x, y);
                    diff[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)] =
                        (std::isfinite(va) && std::isfinite(vb)) ? (va - vb) : 1e9;
                }
            int found = 0;
            double minx = 1e9, maxx = -1e9, miny = 1e9, maxy = -1e9, minz = 1e9, maxz = -1e9;
            auto edgePoint = [&](double x1, double y1, double v1, double x2, double y2, double v2,
                                 double out[3]) -> bool {
                if ((v1 <= 0) == (v2 <= 0)) return false;
                const double t = (std::abs(v1) + std::abs(v2) > 1e-15) ? v1 / (v1 - v2) : 0.5;
                out[0] = x1 + t * (x2 - x1);
                out[1] = y1 + t * (y2 - y1);
                const double za = heightfield(a, exprA, useA, out[0], out[1]);
                const double zb = heightfield(b, exprB, useB, out[0], out[1]);
                out[2] = (std::isfinite(za) && std::isfinite(zb)) ? 0.5 * (za + zb) :
                         (std::isfinite(za) ? za : (std::isfinite(zb) ? zb : 0.0));
                return true;
            };
            for (int i = 0; i < GN; ++i)
                for (int j = 0; j < GN; ++j) {
                    const double x0 = -lim + 2 * lim * i / GN, x1 = -lim + 2 * lim * (i + 1) / GN;
                    const double y0 = -lim + 2 * lim * j / GN, y1 = -lim + 2 * lim * (j + 1) / GN;
                    const double v00 = diff[static_cast<std::size_t>(i)][static_cast<std::size_t>(j)];
                    const double v10 = diff[static_cast<std::size_t>(i + 1)][static_cast<std::size_t>(j)];
                    const double v11 = diff[static_cast<std::size_t>(i + 1)][static_cast<std::size_t>(j + 1)];
                    const double v01 = diff[static_cast<std::size_t>(i)][static_cast<std::size_t>(j + 1)];
                    std::array<std::array<double, 3>, 4> ep{};
                    int ne = 0;
                    if (edgePoint(x0, y0, v00, x1, y0, v10, ep[static_cast<std::size_t>(ne)].data())) ++ne;
                    if (edgePoint(x1, y0, v10, x1, y1, v11, ep[static_cast<std::size_t>(ne)].data())) ++ne;
                    if (edgePoint(x1, y1, v11, x0, y1, v01, ep[static_cast<std::size_t>(ne)].data())) ++ne;
                    if (edgePoint(x0, y1, v01, x0, y0, v00, ep[static_cast<std::size_t>(ne)].data())) ++ne;
                    auto emit = [&](int p1, int p2) {
                        const auto &A = ep[static_cast<std::size_t>(p1)];
                        const auto &B = ep[static_cast<std::size_t>(p2)];
                        ++found;
                        minx = std::min({minx, A[0], B[0]}); maxx = std::max({maxx, A[0], B[0]});
                        miny = std::min({miny, A[1], B[1]}); maxy = std::max({maxy, A[1], B[1]});
                        minz = std::min({minz, A[2], B[2]}); maxz = std::max({maxz, A[2], B[2]});
                        pushCurveSeg(A[0], A[1], A[2], B[0], B[1], B[2]);
                    };
                    if (ne == 2) emit(0, 1);
                    else if (ne == 4) { emit(0, 1); emit(2, 3); }
                }
            if (found == 0) return "NO INTERSECTION FOUND IN [-2,2] GRID";
            FastOut out;
            out << "INTERSECTION CURVE (NUMERIC GRID 20x20)\nCURVE SEGMENTS: " << found
                << " (STORED " << graph3d_curve_count_ << ")\nX RANGE "
                << format_number(minx, 5) << ".." << format_number(maxx, 5)
                << "\nY RANGE " << format_number(miny, 5) << ".." << format_number(maxy, 5)
                << "\nZ RANGE " << format_number(minz, 5) << ".." << format_number(maxz, 5);
            return out.str();
        };
        auto contourImplicit = [&](const std::string &expr) -> std::string {
            graph3d_curve_count_ = 0;
            int found = 0;
            double minx = 1e9, maxx = -1e9, miny = 1e9, maxy = -1e9, minz = 1e9, maxz = -1e9;
            auto runGrid = [&](int NU, int NV, double u0, double u1, double v0, double v1,
                               auto pointOf) {
                double vals[21][21]{};
                for (int i = 0; i <= NU; ++i)
                    for (int j = 0; j <= NV; ++j) {
                        const double u = u0 + (u1 - u0) * i / NU;
                        const double v = v0 + (v1 - v0) * j / NV;
                        double x = 0, y = 0, z = 0;
                        double fv = 1e9;
                        if (pointOf(u, v, x, y, z)) {
                            const double f = evalXYZ(expr, x, y, z);
                            if (std::isfinite(f)) fv = f;
                        }
                        vals[i][j] = fv;
                    }
                for (int i = 0; i < NU; ++i)
                    for (int j = 0; j < NV; ++j) {
                        const double ua = u0 + (u1 - u0) * i / NU, ub = u0 + (u1 - u0) * (i + 1) / NU;
                        const double va = v0 + (v1 - v0) * j / NV, vb = v0 + (v1 - v0) * (j + 1) / NV;
                        std::array<std::array<double, 2>, 4> euv{};
                        int ne = 0;
                        auto edge = [&](double ux, double vx, double fx, double uy, double vy, double fy) {
                            if ((fx <= 0) == (fy <= 0)) return;
                            const double t = (std::abs(fx) + std::abs(fy) > 1e-15) ? fx / (fx - fy) : 0.5;
                            euv[static_cast<std::size_t>(ne++)] = {ux + t * (uy - ux), vx + t * (vy - vx)};
                        };
                        edge(ua, va, vals[i][j], ub, va, vals[i + 1][j]);
                        edge(ub, va, vals[i + 1][j], ub, vb, vals[i + 1][j + 1]);
                        edge(ub, vb, vals[i + 1][j + 1], ua, vb, vals[i][j + 1]);
                        edge(ua, vb, vals[i][j + 1], ua, va, vals[i][j]);
                        auto emitUV = [&](int p1, int p2) {
                            double x1 = 0, y1 = 0, z1 = 0, x2 = 0, y2 = 0, z2 = 0;
                            if (!pointOf(euv[static_cast<std::size_t>(p1)][0], euv[static_cast<std::size_t>(p1)][1], x1, y1, z1) ||
                                !pointOf(euv[static_cast<std::size_t>(p2)][0], euv[static_cast<std::size_t>(p2)][1], x2, y2, z2))
                                return;
                            ++found;
                            minx = std::min({minx, x1, x2}); maxx = std::max({maxx, x1, x2});
                            miny = std::min({miny, y1, y2}); maxy = std::max({maxy, y1, y2});
                            minz = std::min({minz, z1, z2}); maxz = std::max({maxz, z1, z2});
                            pushCurveSeg(x1, y1, z1, x2, y2, z2);
                        };
                        if (ne == 2) emitUV(0, 1);
                        else if (ne == 4) { emitUV(0, 1); emitUV(2, 3); }
                    }
            };
            const char *surfaceName = "FUNCTION";
            if (graph3d_template_ == 1) {
                surfaceName = "SPHERE";
                const double halfPi = 1.5707963267948966, pi2 = 6.28318530717958647692;
                runGrid(12, 20, -halfPi, halfPi, 0.0, pi2, [](double u, double v, double &x, double &y, double &z) {
                    x = std::cos(u) * std::cos(v);
                    y = std::cos(u) * std::sin(v);
                    z = std::sin(u);
                    return true;
                });
            } else if (graph3d_template_ == 4) {
                surfaceName = "CYLINDER";
                runGrid(16, 8, 0.0, 6.28318530717958647692, -1.5, 1.5, [](double u, double v, double &x, double &y, double &z) {
                    x = std::cos(u); y = std::sin(u); z = v;
                    return true;
                });
            } else {
                if (graph3d_template_ == 2) surfaceName = "CONE";
                else if (graph3d_template_ == 3) surfaceName = "SADDLE";
                else if (graph3d_template_ == 5) surfaceName = "PLANE";
                runGrid(20, 20, -2.0, 2.0, -2.0, 2.0, [&](double u, double v, double &x, double &y, double &z) {
                    const double hv = heightfield(graph3d_template_, "", false, u, v);
                    if (!std::isfinite(hv)) return false;
                    x = u; y = v; z = hv;
                    return true;
                });
            }
            if (found == 0)
                return std::string("IMPLICIT INTERSECTION\nF(x,y,z)=0 ON ") + surfaceName +
                       "\nNO INTERSECTION IN BOUNDED GRID";
            FastOut out;
            out << "IMPLICIT INTERSECTION\nF(x,y,z)=0 ON " << surfaceName << "\nSEGMENTS: " << found
                << " (STORED " << graph3d_curve_count_ << ")\nX " << format_number(minx, 4) << ".."
                << format_number(maxx, 4) << "\nY " << format_number(miny, 4) << ".."
                << format_number(maxy, 4) << "\nZ " << format_number(minz, 4) << ".."
                << format_number(maxz, 4);
            return out.str();
        };
        if (cmd == "graph3d") {
            page_ = Page::Graph3D; graph3d_tab_ = 1; modal_open_ = false;
            return Status::Ok;
        }
        const std::string rest = trim_ascii(std::string(cmd.substr(8)));
        if (rest.empty() || rest.size() > 256) return Status::Invalid;
        FastIn in(rest);
        std::string op; in >> op;
        if (ascii_ieq(op, "LIGHT") || ascii_ieq(op, "LIGHTING")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
                if (ascii_ieq(arg, "STUDIO") || ascii_ieq(arg, "DEFAULT") || ascii_ieq(arg, "0")) graph3d_light_ = 0;
            else if (ascii_ieq(arg, "HEADLIGHT") || ascii_ieq(arg, "HEAD") || ascii_ieq(arg, "1")) graph3d_light_ = 1;
            else if (ascii_ieq(arg, "DIRECTIONAL") || ascii_ieq(arg, "DIRECTION") || ascii_ieq(arg, "2")) graph3d_light_ = 2;
            else if (ascii_ieq(arg, "AMBIENT") || ascii_ieq(arg, "FLAT") || ascii_ieq(arg, "3")) graph3d_light_ = 3;
            else if (ascii_ieq(arg, "RIM") || ascii_ieq(arg, "4")) graph3d_light_ = 4;
            else return Status::Invalid;
            static const char *names[] = {"studio", "headlight", "directional", "ambient", "rim"};
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = std::string("3D lighting: ") + names[graph3d_light_];
            return Status::Ok;
        }
        if (ascii_ieq(op, "SHADOW") || ascii_ieq(op, "SHADOWS")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
            const int on = parse_onoff(arg);
            if (on < 0) return Status::Invalid;
            graph3d_shadow_ = on != 0;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = graph3d_shadow_ ? "3D shadows on" : "3D shadows off";
            return Status::Ok;
        }
        if (ascii_ieq(op, "SELFSHADOW") || ascii_ieq(op, "SELF-SHADOW") || ascii_ieq(op, "SELF_SHADOW")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
            const int on = parse_onoff(arg);
            if (on < 0) return Status::Invalid;
            graph3d_self_shadow_ = on != 0;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = graph3d_self_shadow_ ? "3D self-shadow on" : "3D self-shadow off";
            return Status::Ok;
        }
        if (ascii_ieq(op, "STYLE") || ascii_ieq(op, "SHADING")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
                if (ascii_ieq(arg, "WIRE") || ascii_ieq(arg, "WIREFRAME") || ascii_ieq(arg, "0")) graph3d_style_ = 0;
            else if (ascii_ieq(arg, "SHADE") || ascii_ieq(arg, "SHADED") || ascii_ieq(arg, "1")) graph3d_style_ = 1;
            else if (ascii_ieq(arg, "BOTH") || ascii_ieq(arg, "SHADED+WIRE") || ascii_ieq(arg, "2")) graph3d_style_ = 2;
            else return Status::Invalid;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = graph3d_style_ == 0 ? "3D style: wireframe" :
                       graph3d_style_ == 1 ? "3D style: shaded" : "3D style: shaded + wire";
            return Status::Ok;
        }
        if (ascii_ieq(op, "TEXTURE") || ascii_ieq(op, "TEX")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
                if (ascii_ieq(arg, "NONE") || ascii_ieq(arg, "OFF") || ascii_ieq(arg, "0")) graph3d_texture_ = 0;
            else if (ascii_ieq(arg, "CHECKER") || ascii_ieq(arg, "CHECK") || ascii_ieq(arg, "1")) graph3d_texture_ = 1;
            else if (ascii_ieq(arg, "STRIPES") || ascii_ieq(arg, "STRIPE") || ascii_ieq(arg, "2")) graph3d_texture_ = 2;
            else if (ascii_ieq(arg, "BANDS") || ascii_ieq(arg, "BAND") || ascii_ieq(arg, "3")) graph3d_texture_ = 3;
            else if (ascii_ieq(arg, "RINGS") || ascii_ieq(arg, "RING") || ascii_ieq(arg, "4")) graph3d_texture_ = 4;
            else return Status::Invalid;
            static const char *names[] = {"none", "checker", "stripes", "bands", "rings"};
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = std::string("3D texture: ") + names[graph3d_texture_];
            return Status::Ok;
        }
        if (ascii_ieq(op, "ALPHA") || ascii_ieq(op, "OPACITY")) {
            int alpha = 0;
            if (!(in >> alpha) || alpha < 10 || alpha > 100) return Status::Invalid;
            graph3d_alpha_ = alpha;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = "3D opacity " + std::to_string(alpha) + "%";
            return Status::Ok;
        }
        if (ascii_ieq(op, "TRANSPARENT") || ascii_ieq(op, "TRANSPARENCY")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
            const int on = parse_onoff(arg);
            if (on < 0) return Status::Invalid;
            graph3d_alpha_ = on ? 45 : 100;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = graph3d_alpha_ < 100 ? "3D transparency on" : "3D transparency off";
            return Status::Ok;
        }
        if (ascii_ieq(op, "TEMPLATE")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
            const int tmpl = parseTemplate(arg);
            if (tmpl < 0) return Status::Invalid;
            graph3d_template_ = tmpl;
            graph3d_section_axis_ = 0; graph3d_section_value_ = 0;
            graph3d_trace_on_ = false; graph3d_result_.clear();
            graph3d_curve_count_ = 0;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = "3D template selected";
            return Status::Ok;
        }
        if (ascii_ieq(op, "VIEW")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
                const double halfPi = 1.5707963267948966;
            if (ascii_ieq(arg, "ISO") || ascii_ieq(arg, "ISOMETRIC") || ascii_ieq(arg, "RESET") || ascii_ieq(arg, "DEFAULT")) graph3d_rot_ = {0.6, 0.5, 0};
            else if (ascii_ieq(arg, "FRONT")) graph3d_rot_ = {0.0, 0.0, 0};
            else if (ascii_ieq(arg, "TOP")) graph3d_rot_ = {0.0, halfPi, 0};
            else if (ascii_ieq(arg, "SIDE")) graph3d_rot_ = {halfPi, 0.0, 0};
            else return Status::Invalid;
            graph3d_auto_ = false;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = "3D view preset: " + upper_ascii(arg);
            return Status::Ok;
        }
        if (ascii_ieq(op, "ORBIT")) {
            double dyaw = 0, dpitch = 0;
            if (!(in >> dyaw)) return Status::Invalid;
            if (!(in >> dpitch)) dpitch = 0;
            if (!std::isfinite(dyaw) || !std::isfinite(dpitch)) return Status::Invalid;
            const double pi = 3.14159265358979323846;
            graph3d_rot_[0] = remainder_calc(graph3d_rot_[0] + dyaw * pi / 180.0, 2 * pi);
            graph3d_rot_[1] = std::clamp(graph3d_rot_[1] + dpitch * pi / 180.0, -1.45, 1.45);
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = "3D orbit updated";
            return Status::Ok;
        }
        if (ascii_ieq(op, "AUTO")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
            const int on = parse_onoff(arg);
            if (on < 0) return Status::Invalid;
            graph3d_auto_ = on != 0;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = graph3d_auto_ ? "Auto rotate on" : "Auto rotate off";
            return Status::Ok;
        }
        if (ascii_ieq(op, "TICK")) {
            if (graph3d_auto_) graph3d_rot_[0] += 0.12;
            message_ = graph3d_auto_ ? "Auto rotate tick" : "Auto rotate is off";
            return Status::Ok;
        }
        if (ascii_ieq(op, "SECTION")) {
            std::string axisArg; if (!(in >> axisArg)) return Status::Invalid;
            if (ascii_ieq(axisArg, "OFF") || ascii_ieq(axisArg, "NONE") || axisArg == "0") {
                graph3d_section_axis_ = 0; graph3d_section_value_ = 0; graph3d_result_.clear();
                graph3d_curve_count_ = 0;
                graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
                message_ = "Cross-section off";
                return Status::Ok;
            }
            int axis = -1;
            if (ascii_ieq(axisArg, "Z") || ascii_ieq(axisArg, "1")) axis = 1;
            else if (ascii_ieq(axisArg, "X") || ascii_ieq(axisArg, "2")) axis = 2;
            else if (ascii_ieq(axisArg, "Y") || ascii_ieq(axisArg, "3")) axis = 3;
            if (axis < 0) return Status::Invalid;
            double k = 0;
            if (!(in >> k) || !std::isfinite(k) || std::abs(k) > 100.0) return Status::Invalid;
            graph3d_section_axis_ = axis; graph3d_section_value_ = k;
            graph3d_result_ = sectionText(graph3d_template_, axis, k);
            graph3d_curve_count_ = 0;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = "Cross-section computed";
            return Status::Ok;
        }
        if (ascii_ieq(op, "TRACE")) {
            std::string arg; if (!(in >> arg)) return Status::Invalid;
            if (ascii_ieq(arg, "OFF")) {
                graph3d_trace_on_ = false; graph3d_result_.clear();
                graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
                message_ = "3D trace off";
                return Status::Ok;
            }
            double x = 0, y = 0;
            if (!(FastIn(arg) >> x) || !(in >> y) || !std::isfinite(x) || !std::isfinite(y)) return Status::Invalid;
            double z = 0;
            if (graph3d_template_ == 0) {
                Environment e = env_; e.x = x; e.variables[23] = x; e.variables[24] = y;
                auto r = calc_.evaluate(graph3d_expr_, e);
                z = r ? r.value : 0;
            } else if (graph3d_template_ == 1) z = std::sqrt(std::max(0.0, 1.0 - x * x - y * y));
            else if (graph3d_template_ == 2) z = std::sqrt(x * x + y * y);
            else if (graph3d_template_ == 3) z = x * x - y * y;
            else if (graph3d_template_ == 4) z = 0;
            else z = 0.5 * x + 0.25 * y;
            graph3d_trace_on_ = true; graph3d_trace_x_ = x; graph3d_trace_y_ = y;
            graph3d_result_ = "TRACE (" + format_number(x, 5) + ", " + format_number(y, 5) + ", " + format_number(z, 5) + ")";
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = "3D trace point";
            return Status::Ok;
        }
        if (ascii_ieq(op, "INTERSECT")) {
            std::string aArg;
            if (!(in >> aArg)) return Status::Invalid;
            if (ascii_ieq(aArg, "FN") || ascii_ieq(aArg, "EXPR")) {
                std::string expr; getline(in, expr); expr = trim_ascii(expr);
                if (expr.empty() || expr.size() > 128) return Status::Invalid;
                graph3d_section_axis_ = 0; graph3d_trace_on_ = false;
                graph3d_result_ = contourBetween(0, 0, graph3d_expr_, false, expr, true);
                result_ = graph3d_result_;
                graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
                message_ = "Function intersection curve";
                return Status::Ok;
            }
            if (ascii_ieq(aArg, "IMP") || ascii_ieq(aArg, "IMPLICIT")) {
                std::string expr; getline(in, expr); expr = trim_ascii(expr);
                if (expr.empty() || expr.size() > 128) return Status::Invalid;
                graph3d_section_axis_ = 0; graph3d_trace_on_ = false;
                graph3d_result_ = contourImplicit(expr);
                result_ = graph3d_result_;
                graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
                message_ = "Implicit surface intersection";
                return Status::Ok;
            }
            std::string bArg;
            if (!(in >> bArg)) return Status::Invalid;
            const int a = parseTemplate(aArg), b = parseTemplate(bArg);
            if (a < 0 || b < 0) return Status::Invalid;
            graph3d_section_axis_ = 0; graph3d_trace_on_ = false;
            graph3d_curve_count_ = 0;
            graph3d_result_ = intersectText(a, b);
            auto has = [&](int x, int y) { return (a == x && b == y) || (a == y && b == x); };
            if (has(1, 2)) {
                const double r = std::sqrt(0.5);
                addCircleCurve(0, 0, r, r, 1);
                graph3d_result_ += "\nCURVE SAMPLES: 48 SEGMENTS";
            } else if (has(1, 4)) {
                addCircleCurve(0, 0, 0, 1, 1);
                graph3d_result_ += "\nCURVE SAMPLES: 48 SEGMENTS";
            } else if (has(2, 4)) {
                addCircleCurve(0, 0, 1, 1, 1);
                graph3d_result_ += "\nCURVE SAMPLES: 48 SEGMENTS";
            } else if (has(1, 5)) {
                addPlaneCircleCurve(1.0);
                graph3d_result_ += "\nCURVE SAMPLES: 48 SEGMENTS";
            } else {
                auto isHeight = [](int t) { return t == 0 || t == 2 || t == 3 || t == 5; };
                if (a != b && isHeight(a) && isHeight(b)) {
                    graph3d_result_ = contourBetween(a, b, "", false, "", false);
                }
            }
            result_ = graph3d_result_;
            graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
            message_ = "Surface relationship";
            return Status::Ok;
        }
        if (ascii_ieq(op, "EXPR") || ascii_ieq(op, "FUNCTION")) {
            std::string expr; getline(in, expr); expr = trim_ascii(expr);
            if (expr.empty() || expr.size() > 128) return Status::Invalid;
            graph3d_expr_ = expr;
        } else {
            // Bare expression alias: graph3d sin(x)*cos(y)
            std::string expr = rest;
            if (expr.empty() || expr.size() > 128) return Status::Invalid;
            graph3d_expr_ = expr;
        }
        graph3d_template_ = 0;
        graph3d_section_axis_ = 0; graph3d_section_value_ = 0;
        graph3d_trace_on_ = false; graph3d_result_.clear();
        graph3d_curve_count_ = 0;
        graph3d_tab_ = 1; page_ = Page::Graph3D; modal_open_ = false;
        message_ = "3D function set";
        return Status::Ok;
    }
    if (cmd == "rec" || cmd == "recursion graph" || cmd == "rec graph" || cmd.substr(0, 9) == "rec graph") {
        if (cmd.size() > 10 && cmd.substr(0, 9) == "rec graph") {
            const std::string mode = trim_ascii(std::string(cmd.substr(9)));
            if (ascii_ieq(mode, "POINTS") || mode == "0") rec_graph_mode_ = 0;
            else if (ascii_ieq(mode, "JOINED") || mode == "1") rec_graph_mode_ = 1;
            else if (ascii_ieq(mode, "WEB") || ascii_ieq(mode, "PHASE") || mode == "2") rec_graph_mode_ = 2;
            else return Status::Invalid;
        }
        page_ = Page::Recursion;
        rec_tab_ = 2;
        modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "rec table") { page_ = Page::Recursion; rec_tab_ = 1; return Status::Ok; }
    if (cmd == "rec sequence") { page_ = Page::Recursion; rec_tab_ = 0; return Status::Ok; }
    if (cmd == "rec sum on") { rec_sum_ = true; return Status::Ok; }
    if (cmd == "rec sum off") { rec_sum_ = false; return Status::Ok; }
    if (cmd == "rec mode points") { rec_graph_mode_ = 0; return Status::Ok; }
    if (cmd == "rec mode joined") { rec_graph_mode_ = 1; return Status::Ok; }
    if (cmd == "rec mode web" || cmd == "rec mode phase") { rec_graph_mode_ = 2; return Status::Ok; }
    if (cmd == "rec values" || cmd.substr(0, 11) == "rec values ") {
        int count = std::clamp(rec_terms_, 1, 12);
        if (cmd.size() > 11) {
            FastIn in{std::string(cmd.substr(11))};
            int n = count;
            if (in >> n) count = std::clamp(n, 1, 12);
        }
        FastOut out;
        for (int n = 0; n < count; ++n) {
            if (n) out << ", ";
            out << format_number(rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n), 8);
        }
        result_ = out.str();
        return Status::Ok;
    }
    if (cmd.substr(0, 4) == "rec ") {
        FastIn in{std::string(cmd.substr(4))};
        int type = 0; double a = 1, p = 1, q = 0, b = 0;
        if (!(in >> type) || type < 0 || type > 3) return Status::Invalid;
        if (in >> a >> p >> q >> b) { rec_type_ = type; rec_params_ = {a, p, q, b}; }
        page_ = Page::Recursion; rec_tab_ = 1;
        return Status::Ok;
    }
    if (cmd.substr(0, 8) == "exammode") {
        page_ = Page::ExamMode;
        return Status::Ok;
    }
    if (cmd == "geometry" || cmd == "geometry app") {
        if (geom_scene_.count == 0) geo_template(geom_scene_, geom_shape_);
        page_ = Page::Geometry; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.rfind("geom", 0) == 0 && (cmd == "geom" || (cmd.size() > 4 && cmd[4] == ' '))) {
        auto commit = [&](const GeometryScene &before, int beforeSel) { geom_record_undo(before, beforeSel); };
        auto resetTimeline = [&]() { geom_timeline_reset(); };
        if (cmd == "geom undo") {
            if (!geom_undo_step()) { geom_message_ = "Nothing to undo"; return Status::Invalid; }
            geom_message_ = "Undo";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom redo") {
            if (!geom_redo_step()) { geom_message_ = "Nothing to redo"; return Status::Invalid; }
            geom_message_ = "Redo";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom reset" || cmd == "geom") {
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            geo_template(geom_scene_, geom_shape_);
            commit(before, bs);
            resetTimeline();
            geom_selected_ = 0;
            geom_message_ = "Template scene reset";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom clear") {
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            geo_clear(geom_scene_);
            commit(before, bs);
            resetTimeline();
            geom_selected_ = 0;
            geom_message_ = "Canvas cleared";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 14) == "geom template ") {
            FastIn in{std::string(cmd.substr(14))};
            int shape = 0;
            if (!(in >> shape) || shape < 0 || shape > 3) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            geom_shape_ = shape;
            geo_template(geom_scene_, shape);
            commit(before, bs);
            resetTimeline();
            geom_selected_ = 0;
            geom_message_ = "Template loaded";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 12) == "geom cursor ") {
            FastIn in{std::string(cmd.substr(12))};
            double x = 0, y = 0;
            if (!(in >> x >> y) || !std::isfinite(x) || !std::isfinite(y)) return Status::Invalid;
            geom_cursor_x_ = std::clamp(x, -5.0, 5.0);
            geom_cursor_y_ = std::clamp(y, -3.0, 3.0);
            geom_message_ = "Pointer moved";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom click" || cmd == "geom click add") {
            const bool forceAdd = cmd == "geom click add";
            if (!forceAdd) {
                const int hit = geo_hit_test(geom_scene_, geom_cursor_x_, geom_cursor_y_, 0.35);
                if (hit >= 0) {
                    geom_selected_ = hit;
                    geom_message_ = "Selected object " + std::to_string(hit + 1);
                    result_ = geom_message_;
                    page_ = Page::Geometry; modal_open_ = false;
                    return Status::Ok;
                }
            }
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_add_point(geom_scene_, geom_cursor_x_, geom_cursor_y_)) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Point added at pointer";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 16) == "geom movevertex ") {
            FastIn in{std::string(cmd.substr(16))};
            int vertex = 0; double x = 0, y = 0;
            if (!(in >> vertex >> x >> y) || vertex < 1) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_move_vertex(geom_scene_, geom_selected_, vertex - 1, x, y)) {
                geom_message_ = geom_scene_.count > 0 && geom_selected_ >= 0 && geom_selected_ < geom_scene_.count &&
                                        geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].locked ? "Object locked" : "Vertex move rejected";
                return Status::Invalid;
            }
            commit(before, bs);
            geom_message_ = "Vertex moved";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 11) == "geom label ") {
            const std::string label = trim_ascii(std::string(cmd.substr(11)));
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_set_label(geom_scene_, geom_selected_, label)) return Status::Invalid;
            commit(before, bs);
            geom_message_ = label.empty() ? "Label cleared" : "Label set";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom hide" || cmd == "geom show") {
            const bool hide = cmd == "geom hide";
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_set_hidden(geom_scene_, geom_selected_, hide)) return Status::Invalid;
            commit(before, bs);
            geom_message_ = hide ? "Object hidden" : "Object shown";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 11) == "geom style ") {
            const std::string rest = trim_ascii(std::string(cmd.substr(11)));
            if (geom_scene_.count <= 0 || geom_selected_ < 0 || geom_selected_ >= geom_scene_.count) return Status::Invalid;
            int color = -1;
            if (ascii_ieq(rest, "NEXT")) {
                color = (int(geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].color) + 1) % 10;
            } else color = parse_sheet_color(rest);
            if (color < 0 || color > 9) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_set_color(geom_scene_, geom_selected_, color)) return Status::Invalid;
            commit(before, bs);
            geom_message_ = std::string("Style: ") + kSheetColorNames[color];
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom lock" || cmd == "geom unlock") {
            const bool lock = cmd == "geom lock";
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_set_locked(geom_scene_, geom_selected_, lock)) return Status::Invalid;
            commit(before, bs);
            geom_message_ = lock ? "Object locked" : "Object unlocked";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom drag" || cmd.substr(0, 10) == "geom drag ") {
            FastIn in{std::string(cmd.size() > 10 ? cmd.substr(10) : "")};
            double x1 = 0, y1 = 0, x2 = 0, y2 = 0;
            if (!(in >> x1 >> y1 >> x2 >> y2) || !std::isfinite(x1) || !std::isfinite(y1) ||
                !std::isfinite(x2) || !std::isfinite(y2) ||
                std::abs(x1) > 1e6 || std::abs(y1) > 1e6 || std::abs(x2) > 1e6 || std::abs(y2) > 1e6)
                return Status::Invalid;
            const int hit = geo_hit_test(geom_scene_, x1, y1, 0.35);
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (hit >= 0) {
                if (geom_scene_.shapes[static_cast<std::size_t>(hit)].locked) {
                    geom_message_ = "Drag rejected: object locked";
                    return Status::Invalid;
                }
                if (!geo_translate(geom_scene_, hit, x2 - x1, y2 - y1)) return Status::Invalid;
                commit(before, bs);
                geom_selected_ = hit;
                geom_message_ = "Dragged object " + std::to_string(hit + 1);
            } else {
                if (!geo_add_segment(geom_scene_, x1, y1, x2, y2, 1)) return Status::Invalid;
                commit(before, bs);
                geom_selected_ = geom_scene_.count - 1;
                geom_message_ = "Drag stroke added";
            }
            geom_cursor_x_ = std::clamp(x2, -5.0, 5.0);
            geom_cursor_y_ = std::clamp(y2, -3.0, 3.0);
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom stroke" || cmd.substr(0, 12) == "geom stroke ") {
            FastIn in{std::string(cmd.size() > 12 ? cmd.substr(12) : "")};
            std::array<double, 16> xs{}, ys{};
            int n = 0;
            double x = 0, y = 0;
            while (in >> x) {
                if (n >= 16 || !(in >> y) || !std::isfinite(x) || !std::isfinite(y)) return Status::Invalid;
                xs[static_cast<std::size_t>(n)] = x;
                ys[static_cast<std::size_t>(n)] = y;
                ++n;
            }
            if (!in.eof() || n < 2) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_add_stroke(geom_scene_, xs.data(), ys.data(), n)) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Stroke added (" + std::to_string(n) + " pts)";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom bezier" || cmd.substr(0, 12) == "geom bezier ") {
            FastIn in{std::string(cmd.size() > 12 ? cmd.substr(12) : "")};
            double x0 = 0, y0 = 0, x1 = 0, y1 = 0, x2 = 0, y2 = 0, x3 = 0, y3 = 0;
            std::string extra;
            if (!(in >> x0 >> y0 >> x1 >> y1 >> x2 >> y2 >> x3 >> y3) || (in >> extra))
                return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_add_bezier(geom_scene_, x0, y0, x1, y1, x2, y2, x3, y3)) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Bezier curve added (16 pts)";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom expr" || cmd.substr(0, 10) == "geom expr ") {
            const std::string expr = cmd.size() > 10 ? trim_ascii(std::string(cmd.substr(10))) : std::string();
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_set_expr(geom_scene_, geom_selected_, expr)) return Status::Invalid;
            commit(before, bs);
            geom_message_ = expr.empty() ? "Expression label cleared" : "Expression label set";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom slider" || cmd.substr(0, 12) == "geom slider ") {
            const std::string rest = cmd.size() > 12 ? trim_ascii(std::string(cmd.substr(12))) : std::string();
            FastIn in(rest);
            std::string first;
            if (!(in >> first)) return Status::Invalid;
            if (ascii_ieq(first, "OFF")) {
                geom_slider_on_ = false;
                geom_message_ = "Slider off";
            } else if (ascii_ieq(first, "ON")) {
                geom_slider_on_ = true;
                geom_message_ = "Slider on";
            } else if (ascii_ieq(first, "SET")) {
                double v = 0;
                if (!(in >> v) || !std::isfinite(v)) return Status::Invalid;
                geom_slider_value_ = std::clamp(v, geom_slider_min_, geom_slider_max_);
                geom_slider_on_ = true;
                geom_message_ = "Slider S=" + format_number(geom_slider_value_, 6);
            } else if (ascii_ieq(first, "STEP")) {
                double step = 0;
                if (!(in >> step) || !std::isfinite(step) || step <= 0 || step > 1e6) return Status::Invalid;
                geom_slider_step_ = step;
                geom_message_ = "Slider step " + format_number(step, 6);
            } else if (ascii_ieq(first, "MOVE")) {
                int n = 1;
                if (!(in >> n)) n = 1;
                if (n < -1000 || n > 1000) return Status::Invalid;
                geom_slider_value_ = std::clamp(geom_slider_value_ + geom_slider_step_ * n,
                                                geom_slider_min_, geom_slider_max_);
                geom_message_ = "Slider S=" + format_number(geom_slider_value_, 6);
            } else {
                FastIn nums(rest);
                double mn = 0, mx = 0, value = 0, step = 0;
                if (!(nums >> mn >> mx >> value) || !std::isfinite(mn) || !std::isfinite(mx) ||
                    !std::isfinite(value) || mn >= mx || std::abs(mn) > 1e6 || std::abs(mx) > 1e6)
                    return Status::Invalid;
                if (nums >> step) {
                    if (!std::isfinite(step) || step <= 0 || step > 1e6) return Status::Invalid;
                } else step = std::max(1e-6, (mx - mn) / 100.0);
                geom_slider_min_ = mn;
                geom_slider_max_ = mx;
                geom_slider_value_ = std::clamp(value, mn, mx);
                geom_slider_step_ = step;
                geom_slider_on_ = true;
                geom_message_ = "Slider S=" + format_number(geom_slider_value_, 6);
            }
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom track" || cmd.substr(0, 11) == "geom track ") {
            const std::string rest = cmd.size() > 11 ? trim_ascii(std::string(cmd.substr(11))) : std::string();
            FastIn in(rest);
            std::string op;
            if (!(in >> op)) return Status::Invalid;
            static const char *easeNames[] = {"LINEAR", "EASE-IN", "EASE-OUT", "EASE-IN-OUT", "STEP"};
            if (ascii_ieq(op, "TABLE") || ascii_ieq(op, "KEYS")) {
                int slot = 0;
                if (!(in >> slot)) slot = geom_track_sel_ + 1;
                if (slot < 1 || slot > geom_track_count_) return Status::Invalid;
                const auto &t = geom_tracks_[static_cast<std::size_t>(slot - 1)];
                FastOut out;
                out << "KEYFRAME TABLE T" << slot << " OBJ " << (t.shape + 1) << "\nEASING "
                    << easeNames[std::clamp(t.easing, 0, 4)] << "\n";
                for (int k = 0; k < t.keyCount; ++k) {
                    const auto &key = t.keys[static_cast<std::size_t>(k)];
                    out << "F" << key.frame << " DX " << format_number(key.dx, 6) << " DY "
                        << format_number(key.dy, 6) << "\n";
                }
                result_ = out.str();
                geom_message_ = "Track table T" + std::to_string(slot);
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(op, "CLEAR")) {
                geom_timeline_reset();
                geom_message_ = "Tracks cleared";
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(op, "SELECT")) {
                int slot = 0;
                if (!(in >> slot) || slot < 1 || slot > geom_track_count_) return Status::Invalid;
                geom_track_sel_ = slot - 1;
                geom_selected_ = geom_tracks_[static_cast<std::size_t>(geom_track_sel_)].shape;
                geom_message_ = "Track selected " + std::to_string(slot);
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(op, "REMOVE")) {
                int slot = 0;
                if (!(in >> slot) || slot < 1 || slot > geom_track_count_) return Status::Invalid;
                for (int i = slot - 1; i + 1 < geom_track_count_; ++i)
                    geom_tracks_[static_cast<std::size_t>(i)] = geom_tracks_[static_cast<std::size_t>(i + 1)];
                geom_tracks_[static_cast<std::size_t>(--geom_track_count_)] = GeomAnimTrack{};
                if (geom_track_count_ == 0) geom_timeline_reset();
                else {
                    geom_track_sel_ = std::clamp(geom_track_sel_, 0, geom_track_count_ - 1);
                    geom_timeline_sync_legacy();
                }
                geom_message_ = "Track removed";
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (geom_anim_frame_ != 0) {
                geom_message_ = "Seek frame 0 to edit tracks";
                return Status::Invalid;
            }
            if (ascii_ieq(op, "EASING") || ascii_ieq(op, "EASE")) {
                int slot = 0;
                std::string mode;
                if (!(in >> slot >> mode) || slot < 1 || slot > geom_track_count_) return Status::Invalid;
                int e = -1;
                if (ascii_ieq(mode, "LINEAR") || ascii_ieq(mode, "LIN") || ascii_ieq(mode, "0")) e = 0;
                else if (ascii_ieq(mode, "IN") || ascii_ieq(mode, "EASEIN") || ascii_ieq(mode, "EASE-IN") || ascii_ieq(mode, "1")) e = 1;
                else if (ascii_ieq(mode, "OUT") || ascii_ieq(mode, "EASEOUT") || ascii_ieq(mode, "EASE-OUT") || ascii_ieq(mode, "2")) e = 2;
                else if (ascii_ieq(mode, "INOUT") || ascii_ieq(mode, "EASEINOUT") || ascii_ieq(mode, "EASE-IN-OUT") || ascii_ieq(mode, "3")) e = 3;
                else if (ascii_ieq(mode, "STEP") || ascii_ieq(mode, "HOLD") || ascii_ieq(mode, "4")) e = 4;
                if (e < 0) return Status::Invalid;
                geom_tracks_[static_cast<std::size_t>(slot - 1)].easing = e;
                geom_track_sel_ = slot - 1;
                geom_timeline_sync_legacy();
                geom_selected_ = geom_tracks_[static_cast<std::size_t>(geom_track_sel_)].shape;
                geom_message_ = "Track " + std::to_string(slot) + " " + easeNames[e];
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(op, "ADD")) {
                int obj = 0, steps = 0;
                double dx = 0, dy = 0;
                if (!(in >> obj >> steps >> dx >> dy) || obj < 1 || obj > geom_scene_.count ||
                    steps < 1 || steps > 64 || !std::isfinite(dx) || !std::isfinite(dy) ||
                    std::abs(dx) > 1e6 || std::abs(dy) > 1e6) return Status::Invalid;
                if (geom_track_count_ >= kGeomTrackMax) {
                    geom_message_ = "Track limit 4";
                    return Status::Blocked;
                }
                if (geom_anim_steps_ != 0 && steps != geom_anim_steps_) {
                    geom_message_ = "Timeline length mismatch";
                    return Status::Invalid;
                }
                const int shape = obj - 1;
                if (geom_scene_.shapes[static_cast<std::size_t>(shape)].locked) {
                    geom_message_ = "Track rejected: object locked";
                    return Status::Invalid;
                }
                for (int i = 0; i < geom_track_count_; ++i)
                    if (geom_tracks_[static_cast<std::size_t>(i)].shape == shape) return Status::Invalid;
                if (geom_track_count_ == 0) {
                    geom_anim_steps_ = steps;
                    geom_anim_frame_ = 0;
                    geom_anim_active_ = true;
                    geom_anim_paused_ = false;
                    geom_anim_loop_ = false;
                    geom_anim_speed_ = 1;
                }
                auto &t = geom_tracks_[static_cast<std::size_t>(geom_track_count_++)];
                t = GeomAnimTrack{};
                t.shape = shape;
                t.keyCount = 2;
                t.keys[0] = GeomKeyframe{0, 0, 0};
                t.keys[1] = GeomKeyframe{steps, dx, dy};
                geom_track_sel_ = geom_track_count_ - 1;
                geom_anim_active_ = true;
                geom_timeline_sync_legacy();
                geom_selected_ = shape;
                geom_message_ = "Track " + std::to_string(geom_track_count_) + " added";
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(op, "KEY")) {
                int slot = 0, frame = 0;
                double dx = 0, dy = 0;
                if (!(in >> slot >> frame >> dx >> dy) || slot < 1 || slot > geom_track_count_ ||
                    frame < 0 || frame > geom_anim_steps_ || !std::isfinite(dx) || !std::isfinite(dy) ||
                    std::abs(dx) > 1e6 || std::abs(dy) > 1e6) return Status::Invalid;
                auto &t = geom_tracks_[static_cast<std::size_t>(slot - 1)];
                int found = -1;
                for (int i = 0; i < t.keyCount; ++i)
                    if (t.keys[static_cast<std::size_t>(i)].frame == frame) found = i;
                if (found >= 0) {
                    t.keys[static_cast<std::size_t>(found)].dx = dx;
                    t.keys[static_cast<std::size_t>(found)].dy = dy;
                } else {
                    if (t.keyCount >= kGeomTrackKeys) {
                        geom_message_ = "Keyframe limit 3";
                        return Status::Blocked;
                    }
                    int pos = t.keyCount;
                    while (pos > 0 && t.keys[static_cast<std::size_t>(pos - 1)].frame > frame) {
                        t.keys[static_cast<std::size_t>(pos)] = t.keys[static_cast<std::size_t>(pos - 1)];
                        --pos;
                    }
                    t.keys[static_cast<std::size_t>(pos)] = GeomKeyframe{frame, dx, dy};
                    ++t.keyCount;
                }
                geom_track_sel_ = slot - 1;
                geom_timeline_sync_legacy();
                geom_selected_ = t.shape;
                geom_message_ = "Key f" + std::to_string(frame) + " T" + std::to_string(slot);
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            return Status::Invalid;
        }
        if (cmd == "geom animate" || cmd.substr(0, 13) == "geom animate ") {
            FastIn in{std::string(cmd.size() > 13 ? cmd.substr(13) : "")};
            double dx = 0, dy = 0;
            int steps = 0;
            if (!(in >> dx >> dy >> steps) || !std::isfinite(dx) || !std::isfinite(dy) ||
                steps < 1 || steps > 64 || std::abs(dx) > 1e6 || std::abs(dy) > 1e6)
                return Status::Invalid;
            if (geom_selected_ < 0 || geom_selected_ >= geom_scene_.count) return Status::Invalid;
            if (geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].locked) {
                geom_message_ = "Animation rejected: object locked";
                return Status::Invalid;
            }
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            commit(before, bs);
            geom_timeline_reset();
            geom_anim_active_ = true;
            geom_anim_shape_ = geom_selected_;
            geom_anim_steps_ = steps;
            geom_anim_dx_ = dx;
            geom_anim_dy_ = dy;
            auto &t = geom_tracks_[0];
            t.shape = geom_selected_;
            t.keyCount = 2;
            t.keys[0] = GeomKeyframe{0, 0, 0};
            t.keys[1] = GeomKeyframe{steps, dx, dy};
            geom_track_count_ = 1;
            geom_track_sel_ = 0;
            geom_message_ = "Animation started 0/" + std::to_string(steps);
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom anim" || cmd.substr(0, 10) == "geom anim ") {
            const std::string rest = cmd.size() > 10 ? trim_ascii(std::string(cmd.substr(10))) : std::string();
            FastIn in(rest);
            std::string sub;
            auto timelineReady = [&]() -> bool {
                if (geom_track_count_ <= 0 || geom_anim_steps_ <= 0) return false;
                for (int i = 0; i < geom_track_count_; ++i) {
                    const int s = geom_tracks_[static_cast<std::size_t>(i)].shape;
                    if (s < 0 || s >= geom_scene_.count || geom_tracks_[static_cast<std::size_t>(i)].keyCount <= 0)
                        return false;
                }
                return true;
            };
            if (!(in >> sub)) {
                if (!timelineReady()) {
                    geom_message_ = "No active animation";
                } else {
                    geom_message_ = std::string(geom_anim_active_ ? "Animation active " : "Timeline ") +
                                    std::to_string(geom_anim_frame_) + "/" + std::to_string(geom_anim_steps_) +
                                    (geom_anim_paused_ ? " paused" : "") + (geom_anim_loop_ ? " loop" : "") +
                                    " x" + std::to_string(geom_anim_speed_) + " T" + std::to_string(geom_track_count_);
                }
                return Status::Ok;
            }
            if (ascii_ieq(sub, "STOP")) {
                geom_anim_active_ = false;
                geom_anim_paused_ = false;
                geom_message_ = "Animation stopped";
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(sub, "PAUSE")) {
                if (!timelineReady()) return Status::Invalid;
                geom_anim_paused_ = true;
                geom_message_ = "Animation paused";
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(sub, "RESUME")) {
                if (!timelineReady()) return Status::Invalid;
                geom_anim_paused_ = false;
                geom_anim_active_ = geom_anim_frame_ < geom_anim_steps_ || geom_anim_loop_;
                geom_message_ = "Animation resumed";
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(sub, "LOOP")) {
                if (!timelineReady()) return Status::Invalid;
                std::string val;
                if (!(in >> val)) return Status::Invalid;
                const int on = parse_onoff(val);
                if (on < 0) return Status::Invalid;
                geom_anim_loop_ = on != 0;
                if (geom_anim_loop_ && geom_anim_frame_ < geom_anim_steps_) geom_anim_active_ = true;
                geom_message_ = std::string("Loop ") + (geom_anim_loop_ ? "on" : "off");
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(sub, "SPEED")) {
                int speed = 0;
                if (!(in >> speed) || speed < 1 || speed > 8) return Status::Invalid;
                geom_anim_speed_ = speed;
                geom_message_ = "Animation speed x" + std::to_string(speed);
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (ascii_ieq(sub, "STEP") || ascii_ieq(sub, "SEEK")) {
                if (!timelineReady()) return Status::Invalid;
                int arg = 0;
                if (!(in >> arg) || arg < -64 || arg > 64) return Status::Invalid;
                const int target = ascii_ieq(sub, "SEEK") ? arg : std::clamp(geom_anim_frame_ + arg, 0, geom_anim_steps_);
                if (target < 0 || target > geom_anim_steps_) return Status::Invalid;
                if (target != geom_anim_frame_) {
                    if (!geom_timeline_apply(target)) {
                        geom_message_ = "Timeline blocked: object locked";
                        return Status::Invalid;
                    }
                }
                geom_anim_active_ = geom_anim_frame_ < geom_anim_steps_ || geom_anim_loop_;
                geom_message_ = "Timeline frame " + std::to_string(geom_anim_frame_) + "/" +
                                std::to_string(geom_anim_steps_);
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            if (!ascii_ieq(sub, "TICK")) return Status::Invalid;
            if (!geom_anim_active_) {
                geom_message_ = "No active animation";
                return Status::Invalid;
            }
            if (geom_anim_paused_) {
                geom_message_ = "Animation paused at " + std::to_string(geom_anim_frame_) + "/" +
                                std::to_string(geom_anim_steps_);
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
            int count = 1;
            if (!(in >> count)) count = 1;
            if (count < 1 || count > 64) return Status::Invalid;
            if (!timelineReady()) {
                geom_anim_active_ = false;
                return Status::Invalid;
            }
            const int todo = count * std::clamp(geom_anim_speed_, 1, 8);
            for (int k = 0; k < todo; ++k) {
                if (geom_anim_frame_ >= geom_anim_steps_) {
                    if (!geom_anim_loop_) {
                        geom_anim_active_ = false;
                        break;
                    }
                    if (!geom_timeline_apply(0)) {
                        geom_anim_active_ = false;
                        geom_message_ = "Animation stopped (object locked)";
                        return Status::Invalid;
                    }
                }
                if (!geom_timeline_apply(geom_anim_frame_ + 1)) {
                    geom_anim_active_ = false;
                    geom_message_ = "Animation stopped (object locked)";
                    return Status::Invalid;
                }
                if (geom_anim_frame_ >= geom_anim_steps_ && !geom_anim_loop_) {
                    geom_anim_active_ = false;
                    break;
                }
            }
            geom_message_ = "Animation frame " + std::to_string(geom_anim_frame_) + "/" +
                            std::to_string(geom_anim_steps_);
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom bg" || cmd.substr(0, 8) == "geom bg ") {
            const std::string rest = cmd.size() > 8 ? trim_ascii(std::string(cmd.substr(8))) : std::string();
            FastIn in(rest);
            std::string sub;
            if (!(in >> sub)) return Status::Invalid;
            if (ascii_ieq(sub, "GRID")) {
                geom_bg_mode_ = 0;
                geom_message_ = "Background: grid";
            } else if (ascii_ieq(sub, "OFF") || ascii_ieq(sub, "BLANK")) {
                geom_bg_mode_ = 1;
                geom_message_ = "Background: off";
            } else if (ascii_ieq(sub, "IMAGE")) {
                if (geom_bg_w_ <= 0 || geom_bg_h_ <= 0) return Status::Invalid;
                geom_bg_mode_ = 2;
                geom_message_ = "Background: image";
            } else if (ascii_ieq(sub, "IMAGEGRID")) {
                if (geom_bg_w_ <= 0 || geom_bg_h_ <= 0) return Status::Invalid;
                geom_bg_mode_ = 3;
                geom_message_ = "Background: image+grid";
            } else if (ascii_ieq(sub, "TONE")) {
                std::string tone;
                if (!(in >> tone)) return Status::Invalid;
                if (ascii_ieq(tone, "LIGHT") || ascii_ieq(tone, "0")) geom_bg_tone_ = 0;
                else if (ascii_ieq(tone, "MEDIUM") || ascii_ieq(tone, "1")) geom_bg_tone_ = 1;
                else if (ascii_ieq(tone, "DARK") || ascii_ieq(tone, "2")) geom_bg_tone_ = 2;
                else return Status::Invalid;
                geom_message_ = "Background tone " + std::to_string(geom_bg_tone_);
            } else if (ascii_ieq(sub, "CROP")) {
                FastIn nums(rest);
                std::string tag, first;
                nums >> tag;
                if (!(nums >> first)) return Status::Invalid;
                if (ascii_ieq(first, "RESET")) {
                    geom_bg_crop_ = {0, 0, 1, 1};
                    geom_message_ = "Background crop reset";
                } else {
                    if (geom_bg_w_ <= 0 || geom_bg_h_ <= 0) return Status::Invalid;
                    FastIn f(first);
                    double x0 = 0, y0 = 0, x1 = 0, y1 = 0;
                    if (!(f >> x0) || !(nums >> y0 >> x1 >> y1) || !std::isfinite(x0) ||
                        !std::isfinite(y0) || !std::isfinite(x1) || !std::isfinite(y1) ||
                        x0 < 0 || y0 < 0 || x1 > 1 || y1 > 1 || x1 - x0 < 0.03125 || y1 - y0 < 0.03125)
                        return Status::Invalid;
                    geom_bg_crop_ = {x0, y0, x1, y1};
                    geom_message_ = "Background cropped";
                }
            } else if (ascii_ieq(sub, "ROTATE")) {
                std::string arg;
                if (!(in >> arg)) return Status::Invalid;
                if (ascii_ieq(arg, "RESET")) {
                    geom_bg_rot_ = 0;
                    geom_message_ = "Background rotation reset";
                } else {
                    if (geom_bg_w_ <= 0 || geom_bg_h_ <= 0) return Status::Invalid;
                    FastIn f(arg);
                    int deg = 0;
                    if (!(f >> deg) || (deg != 0 && deg != 90 && deg != 180 && deg != 270))
                        return Status::Invalid;
                    geom_bg_rot_ = deg / 90;
                    geom_message_ = "Background rotated " + std::to_string(deg);
                }
            } else if (ascii_ieq(sub, "FLIP")) {
                std::string arg;
                if (!(in >> arg)) return Status::Invalid;
                if (ascii_ieq(arg, "RESET")) {
                    geom_bg_flip_h_ = geom_bg_flip_v_ = false;
                    geom_message_ = "Background flips reset";
                } else {
                    if (geom_bg_w_ <= 0 || geom_bg_h_ <= 0) return Status::Invalid;
                    if (ascii_ieq(arg, "H")) geom_bg_flip_h_ = !geom_bg_flip_h_;
                    else if (ascii_ieq(arg, "V")) geom_bg_flip_v_ = !geom_bg_flip_v_;
                    else if (ascii_ieq(arg, "BOTH")) {
                        geom_bg_flip_h_ = !geom_bg_flip_h_;
                        geom_bg_flip_v_ = !geom_bg_flip_v_;
                    } else return Status::Invalid;
                    geom_message_ = "Background flipped";
                }
            } else if (ascii_ieq(sub, "ANGLE")) {
                std::string arg;
                if (!(in >> arg)) return Status::Invalid;
                if (ascii_ieq(arg, "RESET")) {
                    geom_bg_angle_ = 0;
                    geom_message_ = "Background angle reset";
                } else {
                    if (geom_bg_w_ <= 0 || geom_bg_h_ <= 0) return Status::Invalid;
                    FastIn f(arg);
                    double deg = 0;
                    if (!(f >> deg) || !std::isfinite(deg) || deg < -360.0 || deg > 360.0)
                        return Status::Invalid;
                    geom_bg_angle_ = deg;
                    geom_message_ = "Background angle " + format_number(deg, 6);
                }
            } else if (ascii_ieq(sub, "SCALE") || ascii_ieq(sub, "SHEAR") || ascii_ieq(sub, "PAN")) {
                std::string a, b;
                if (!(in >> a)) return Status::Invalid;
                if (ascii_ieq(a, "RESET")) {
                    if (ascii_ieq(sub, "SCALE")) geom_bg_scale_x_ = geom_bg_scale_y_ = 1;
                    else if (ascii_ieq(sub, "SHEAR")) geom_bg_shear_x_ = geom_bg_shear_y_ = 0;
                    else geom_bg_pan_x_ = geom_bg_pan_y_ = 0;
                    geom_message_ = "Background reset";
                } else {
                    if (geom_bg_w_ <= 0 || geom_bg_h_ <= 0) return Status::Invalid;
                    FastIn f(a);
                    double x = 0, y = 0;
                    if (!(f >> x) || !std::isfinite(x)) return Status::Invalid;
                    if (in >> b) {
                        FastIn g(b);
                        if (!(g >> y) || !std::isfinite(y)) return Status::Invalid;
                    } else y = ascii_ieq(sub, "SCALE") ? x : 0.0;
                    if (ascii_ieq(sub, "SCALE")) {
                        if (x < 0.125 || x > 8.0 || y < 0.125 || y > 8.0) return Status::Invalid;
                        geom_bg_scale_x_ = x;
                        geom_bg_scale_y_ = y;
                    } else if (ascii_ieq(sub, "SHEAR")) {
                        if (x < -1.0 || x > 1.0 || y < -1.0 || y > 1.0 || 1.0 - x * y < 0.25)
                            return Status::Invalid;
                        geom_bg_shear_x_ = x;
                        geom_bg_shear_y_ = y;
                    } else {
                        if (x < -1.0 || x > 1.0 || y < -1.0 || y > 1.0) return Status::Invalid;
                        geom_bg_pan_x_ = x;
                        geom_bg_pan_y_ = y;
                    }
                    geom_message_ = "Background transform updated";
                }
            } else if (ascii_ieq(sub, "TRANSFORM")) {
                std::string arg;
                if (!(in >> arg) || !ascii_ieq(arg, "RESET")) return Status::Invalid;
                geom_bg_crop_ = {0, 0, 1, 1};
                geom_bg_rot_ = 0;
                geom_bg_angle_ = 0;
                geom_bg_scale_x_ = geom_bg_scale_y_ = 1;
                geom_bg_shear_x_ = geom_bg_shear_y_ = 0;
                geom_bg_pan_x_ = geom_bg_pan_y_ = 0;
                geom_bg_flip_h_ = geom_bg_flip_v_ = false;
                geom_message_ = "Background transform reset";
            } else if (ascii_ieq(sub, "IMPORT")) {
                std::string name;
                if (!(in >> name)) return Status::Invalid;
                int idx = storage_find(name);
                if (idx < 0) idx = storage_find(name + ".IMG");
                if (idx < 0) idx = storage_find(name + ".PGM");
                if (idx < 0) idx = storage_find(name + ".PPM");
                if (idx < 0) idx = storage_find(name + ".BMP");
                if (idx < 0) idx = storage_find(name + ".JPG");
                if (idx < 0) idx = storage_find(name + ".JPEG");
                if (idx < 0) idx = storage_find(name + ".PNG");
                if (idx < 0) return Status::Invalid;
                const auto& file = storage_files_[static_cast<std::size_t>(idx)];
                if (!geom_import_background(file.content)) {
                    geom_message_ = "Background image parse failed (P2/P3/P5/P6/BMP/PNG/JPEG max 64x64)";
                    return Status::Invalid;
                }
                geom_bg_name_ = file.name;
                geom_bg_mode_ = 2;
                geom_message_ = "Image imported " + std::to_string(geom_bg_w_) + "x" + std::to_string(geom_bg_h_);
                result_ = geom_message_;
            } else if (ascii_ieq(sub, "CLEAR")) {
                geom_bg_pixels_.fill(0);
                geom_bg_w_ = geom_bg_h_ = 0;
                geom_bg_name_.clear();
                geom_bg_mode_ = 0;
                geom_bg_tone_ = 0;
                geom_bg_crop_ = {0, 0, 1, 1};
                geom_bg_rot_ = 0;
                geom_bg_angle_ = 0;
                geom_bg_scale_x_ = geom_bg_scale_y_ = 1;
                geom_bg_shear_x_ = geom_bg_shear_y_ = 0;
                geom_bg_pan_x_ = geom_bg_pan_y_ = 0;
                geom_bg_flip_h_ = geom_bg_flip_v_ = false;
                geom_message_ = "Background image cleared";
            } else return Status::Invalid;
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 10) == "geom point") {
            FastIn in{std::string(cmd.substr(10))};
            double x = 0, y = 0;
            if (!(in >> x >> y)) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_add_point(geom_scene_, x, y)) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Point added";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        for (const auto &entry : {std::pair<const char *, int>{"segment", 1}, {"line", 2}, {"ray", 3}, {"vector", 4}}) {
            const std::string prefix = std::string("geom ") + entry.first;
            if (cmd == prefix || cmd.rfind(prefix + " ", 0) == 0) {
                FastIn in{std::string(cmd.substr(prefix.size()))};
                double x1 = 0, y1 = 0, x2 = 0, y2 = 0;
                if (!(in >> x1 >> y1 >> x2 >> y2)) return Status::Invalid;
                GeometryScene before = geom_scene_; const int bs = geom_selected_;
                if (!geo_add_segment(geom_scene_, x1, y1, x2, y2, entry.second)) return Status::Invalid;
                commit(before, bs);
                geom_selected_ = geom_scene_.count - 1;
                geom_message_ = std::string(entry.first) + " added";
                page_ = Page::Geometry; modal_open_ = false;
                return Status::Ok;
            }
        }
        if (cmd.substr(0, 11) == "geom circle") {
            FastIn in{std::string(cmd.substr(11))};
            std::vector<double> v;
            double d = 0;
            while (in >> d) v.push_back(d);
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            bool ok = false;
            if (v.size() == 3) ok = geo_add_circle(geom_scene_, v[0], v[1], v[2]);
            else if (v.size() == 4) ok = geo_add_circle_through(geom_scene_, v[0], v[1], v[2], v[3]);
            if (!ok) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Circle added";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 12) == "geom polygon") {
            FastIn in{std::string(cmd.substr(12))};
            std::vector<double> v;
            double d = 0;
            while (in >> d) v.push_back(d);
            if (v.size() < 6 || v.size() > 16 || (v.size() & 1)) return Status::Invalid;
            std::array<double, 8> xs{}, ys{};
            const int n = static_cast<int>(v.size() / 2);
            for (int i = 0; i < n; ++i) { xs[static_cast<std::size_t>(i)] = v[static_cast<std::size_t>(2 * i)]; ys[static_cast<std::size_t>(i)] = v[static_cast<std::size_t>(2 * i + 1)]; }
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_add_polygon(geom_scene_, xs.data(), ys.data(), n)) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Polygon added";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 19) == "geom regularpolygon") {
            FastIn in{std::string(cmd.substr(19))};
            double cx = 0, cy = 0, r = 0; int n = 0;
            if (!(in >> cx >> cy >> r >> n)) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_add_regular_polygon(geom_scene_, cx, cy, r, n)) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Regular polygon added";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 11) == "geom select") {
            FastIn in{std::string(cmd.substr(11))};
            int idx = 0;
            if (!(in >> idx) || idx < 1 || idx > geom_scene_.count) return Status::Invalid;
            geom_selected_ = idx - 1;
            geom_message_ = "Selected object " + std::to_string(idx);
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom midpoint" || cmd == "geom perpbisector") {
            if (geom_selected_ < 0 || geom_selected_ >= geom_scene_.count) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            const int countBefore = geom_scene_.count;
            const bool ok = cmd == "geom midpoint" ? geo_add_midpoint(geom_scene_, geom_selected_)
                                                    : geo_add_perpendicular_bisector(geom_scene_, geom_selected_);
            if (!ok) return Status::Invalid;
            commit(before, bs);
            if (geom_scene_.count > countBefore) geom_selected_ = geom_scene_.count - 1;
            geom_message_ = cmd == "geom midpoint" ? "Midpoint constructed" : "Perpendicular bisector constructed";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 13) == "geom parallel" || cmd.substr(0, 18) == "geom perpendicular") {
            const bool parallel = cmd.rfind("geom parallel", 0) == 0;
            FastIn in{std::string(cmd.substr(parallel ? 13 : 18))};
            double px = 0, py = 0;
            if (!(in >> px >> py)) return Status::Invalid;
            if (geom_selected_ < 0 || geom_selected_ >= geom_scene_.count) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            const bool ok = parallel ? geo_add_parallel(geom_scene_, geom_selected_, px, py)
                                     : geo_add_perpendicular(geom_scene_, geom_selected_, px, py);
            if (!ok) return Status::Invalid;
            commit(before, bs);
            geom_selected_ = geom_scene_.count - 1;
            geom_message_ = parallel ? "Parallel line constructed" : "Perpendicular line constructed";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 17) == "geom intersection") {
            FastIn in{std::string(cmd.substr(17))};
            int a = 0, b = 0;
            if (!(in >> a >> b) || a < 1 || b < 1 || a > geom_scene_.count || b > geom_scene_.count) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            const int countBefore = geom_scene_.count;
            if (!geo_add_intersections(geom_scene_, a - 1, b - 1)) return Status::Invalid;
            commit(before, bs);
            if (geom_scene_.count > countBefore) geom_selected_ = geom_scene_.count - 1;
            geom_message_ = "Intersection point added";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 14) == "geom translate") {
            FastIn in{std::string(cmd.substr(14))};
            double dx = 0, dy = 0;
            if (!(in >> dx >> dy)) return Status::Invalid;
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_translate(geom_scene_, geom_selected_, dx, dy)) {
                geom_message_ = "Translate rejected (locked or invalid)";
                return Status::Invalid;
            }
            commit(before, bs);
            geom_message_ = "Translated";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 12) == "geom reflect") {
            std::string axis = trim_ascii(std::string(cmd.substr(12)));
            char c = axis.empty() ? '?' : static_cast<char>(std::toupper(static_cast<unsigned char>(axis[0])));
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_reflect(geom_scene_, geom_selected_, c)) {
                geom_message_ = "Reflect rejected (locked or invalid)";
                return Status::Invalid;
            }
            commit(before, bs);
            geom_message_ = "Reflected";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 11) == "geom rotate") {
            FastIn in{std::string(cmd.substr(11))};
            double deg = 0, cx = 0, cy = 0;
            if (!(in >> deg)) return Status::Invalid;
            if (!(in >> cx >> cy)) { cx = 0; cy = 0; }
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_rotate(geom_scene_, geom_selected_, deg, cx, cy)) {
                geom_message_ = "Rotate rejected (locked or invalid)";
                return Status::Invalid;
            }
            commit(before, bs);
            geom_message_ = "Rotated";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd.substr(0, 11) == "geom dilate") {
            FastIn in{std::string(cmd.substr(11))};
            double factor = 1, cx = 0, cy = 0;
            if (!(in >> factor)) return Status::Invalid;
            if (!(in >> cx >> cy)) { cx = 0; cy = 0; }
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_dilate(geom_scene_, geom_selected_, factor, cx, cy)) {
                geom_message_ = "Dilate rejected (locked or invalid)";
                return Status::Invalid;
            }
            commit(before, bs);
            geom_message_ = "Dilated";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom delete") {
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            if (!geo_delete(geom_scene_, geom_selected_)) {
                geom_message_ = "Delete rejected (locked or empty)";
                return Status::Invalid;
            }
            commit(before, bs);
            if (geom_selected_ >= geom_scene_.count) geom_selected_ = std::max(0, geom_scene_.count - 1);
            geom_message_ = "Deleted selected object";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom measure") {
            if (geom_selected_ < 0 || geom_selected_ >= geom_scene_.count) return Status::Invalid;
            geom_message_ = geo_measure(geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)], geom_selected_);
            result_ = geom_message_;
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        if (cmd == "geom key help") {
            geom_message_ = "Pointer: arrows move, OK click/select/add, BACK undo, GRAPH redo, TOOLS stroke/bezier/timeline/expr/slider/bg";
            page_ = Page::Geometry; modal_open_ = false;
            return Status::Ok;
        }
        return Status::Invalid;
    }
    if (cmd.rfind("dist list ",0)==0) {
        FastIn in{std::string(cmd.substr(10))};
        int index;
        std::string extra;
        if (!(in >> index) || index<1 || index>kStatsListCount || (in >> extra)) return Status::Invalid;
        dist_source_=index;
        dist_first_=0;
        page_=Page::Distribution;
        modal_open_=false;
        dist_tab_=2;
        return distribution_page();
    }
    if (cmd == "dist compute") {
        dist_source_=dist_tail_=dist_first_=0;
        const auto kind = distribution_kind_from_index(dist_kind_);
        auto params = dist_params_native(dist_kind_, dist_params_);
        double pdf = 0, cdf = 0;
        std::string err, err2;
        const bool okpdf = distribution_pdf(kind, params, dist_x_, pdf, err);
        const bool okcdf = distribution_cdf(kind, params, dist_x_, cdf, err2);
        FastOut out;
        out << distribution_name(kind) << "\n";
        for (int i = 0; i < distribution_param_count(kind); ++i) {
            if (out.tellp() > 0) out << "";
            out << distribution_param_name(kind, i) << " = " << format_number(dist_params_[static_cast<std::size_t>(i)], 8) << "  ";
        }
        out << "\nx = " << format_number(dist_x_, 8);
        out << "\nPDF/PMF = " << (okpdf ? format_number(pdf, 8) : err);
        out << "\nCDF = " << (okcdf ? format_number(cdf, 8) : err2);
        if (okcdf) {
            double below = cdf;
            if (dist_kind_ < 4 || distribution_cdf(kind,params,std::ceil(dist_x_)-1,below,err2))
                out << "\nP(X >= x) = " << format_number(1.0-below,8);
        }
        if (okcdf && cdf > 0 && cdf < 1) {
            double inv = 0; std::string err3;
            if (distribution_inv(kind, params, std::clamp(cdf, 1e-12, 1 - 1e-12), inv, err3))
                out << "\nCDF^-1(CDF) = " << format_number(inv, 8);
        }
        dist_result_ = out.str();
        return (okpdf || okcdf) ? Status::Ok : Status::Invalid;
    }
    if (cmd.rfind("dist store ", 0) == 0) {
        FastIn in{std::string(cmd.substr(11))};
        int list = 1, count = 0;
        double start = 0, step = 0;
        if (!(in >> list >> start >> step >> count) || list < 1 || list > kStatsListCount ||
            count < 1 || count > 200 || !std::isfinite(start) || !std::isfinite(step) || step == 0)
            return Status::Invalid;
        const auto kind = distribution_kind_from_index(dist_kind_);
        const auto params = dist_params_native(dist_kind_, dist_params_);
        std::array<double, 200> vals{};
        for (int i = 0; i < count; ++i) {
            std::string err;
            if (!distribution_pdf(kind, params, start + step * i, vals[static_cast<std::size_t>(i)], err)) {
                message_ = err.empty() ? "Probability unavailable for x" : err;
                return Status::Invalid;
            }
        }
        if (!stats_list_set_values(list - 1, vals.data(), static_cast<unsigned>(count))) {
            message_ = "Statistics storage budget full (2048 values)";
            return Status::Blocked;
        }
        dist_source_ = dist_tail_ = dist_first_ = 0; dist_tab_ = 2; page_ = Page::Distribution; modal_open_ = false;
        message_ = "Stored " + std::to_string(count) + " probabilities in List " + std::to_string(list);
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "dist ") {
        FastIn in{std::string(cmd.substr(5))};
        int kind = 0;
        if (!(in >> kind) || kind < 0 || kind > 7) return Status::Invalid;
        dist_kind_ = kind; dist_selected_ = dist_source_ = dist_tail_ = 0; dist_tab_ = 2;
        std::array<double, 5> v{};
        int n = 0; while (n < 5 && (in >> v[static_cast<std::size_t>(n)])) ++n;
        for (int i = 0; i < 4; ++i) dist_params_[static_cast<std::size_t>(i)] = v[static_cast<std::size_t>(i)];
        if (n >= 5) dist_x_ = v[4];
        page_ = Page::Distribution; modal_open_ = false;
        return extra_command("dist compute");
    }
    if (cmd == "ineq solve") {
        std::vector<double> coeffs;
        for (int i = 0; i <= ineq_degree_; ++i) coeffs.push_back(ineq_coeff_[static_cast<std::size_t>(i)]);
        static constexpr InequalityRelation rels[] = {InequalityRelation::LT, InequalityRelation::LE,
                                                      InequalityRelation::GT, InequalityRelation::GE};
        ineq_result_ = format_ineq_result(coeffs, rels[std::clamp(ineq_relation_, 0, 3)]);
        return ineq_result_.rfind("Invalid", 0) == 0 ? Status::Invalid : Status::Ok;
    }
    if (cmd.substr(0, 5) == "ineq ") {
        FastIn in{std::string(cmd.substr(5))};
        int degree = 2, relation = 0;
        if (!(in >> degree >> relation) || degree < 1 || degree > 4 || relation < 0 || relation > 3)
            return Status::Invalid;
        double c = 0;
        ineq_coeff_.fill(0);
        for (int i = 0; i <= degree; ++i) {
            if (!(in >> c) || !std::isfinite(c)) return Status::Invalid;
            ineq_coeff_[static_cast<std::size_t>(i)] = c;
        }
        ineq_degree_ = degree; ineq_relation_ = relation; ineq_tab_ = 1;
        page_ = Page::NumIneq; modal_open_ = false;
        return extra_command("ineq solve");
    }
    if (cmd == "finance solve") {
        double primary = 0;
        std::string out;
        const bool ok = finance_eval_mode(fin_mode_, fin_params_, primary, out);
        fin_result_ = out;
        return ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.rfind("finance solvefor ", 0) == 0) {
        FastIn in{std::string(cmd.substr(17))};
        int field = -1;
        double target = 0;
        if (!(in >> field >> target) || field < 0 ||
            field >= kFinFieldCount[std::clamp(fin_mode_, 0, 8)] || !std::isfinite(target) ||
            std::abs(target) > 1e12)
            return Status::Invalid;
        double solved = 0;
        if (!finance_solve_unknown(fin_mode_, field, target, fin_params_, solved)) {
            fin_result_ = "NO SOLUTION FOUND IN BOUNDS";
            fin_tab_ = 1; page_ = Page::Financial; modal_open_ = false;
            return Status::Invalid;
        }
        double primary = 0;
        std::string out;
        finance_eval_mode(fin_mode_, fin_params_, primary, out);
        fin_result_ = std::string("SOLVED ") + finance_param_name(fin_mode_, field) + " = " +
                      format_number(solved, 10) + "\n" + out;
        fin_solve_field_ = -1;
        fin_tab_ = 1; page_ = Page::Financial; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "finance table" || cmd.rfind("finance table ", 0) == 0) {
        int tablePage = 1;
        if (cmd.size() > 14) {
            FastIn in{std::string(cmd.substr(14))};
            if (!(in >> tablePage) || tablePage < 1) return Status::Invalid;
        }
        fin_table_page_ = tablePage - 1;
        fin_tab_ = 3; page_ = Page::Financial; modal_open_ = false;
        message_ = "Amortization table";
        return Status::Ok;
    }
    if (cmd == "finance bond memo" || cmd.rfind("finance bond memo ", 0) == 0) {
        fin_mode_ = 8;
        FastIn in{std::string(cmd.size() > 18 ? cmd.substr(18) : "")};
        for (int i = 0; i < 4; ++i) { double v = 0; if (in >> v) fin_params_[static_cast<std::size_t>(i)] = v; }
        fin_tab_ = 1; page_ = Page::Financial; modal_open_ = false;
        return extra_command("finance solve");
    }
    if (cmd.rfind("finance coupon days", 0) == 0) {
        FastIn in{std::string(cmd.size() > 19 ? cmd.substr(19) : "2")};
        double ppy = 2;
        if (!(in >> ppy) || !std::isfinite(ppy) || ppy < 1 || ppy > 365) return Status::Invalid;
        FastOut out;
        out << "COUPON PERIOD DAYS = " << format_number(365.0 / ppy, 8)
            << "\n30/360 DAYS = " << format_number(360.0 / ppy, 8);
        fin_result_ = out.str();
        fin_tab_ = 1; page_ = Page::Financial; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 8) == "finance ") {
        FastIn in{std::string(cmd.substr(8))};
        int mode = 0;
        if (!(in >> mode) || mode < 0 || mode > 8) return Status::Invalid;
        fin_mode_ = mode; fin_tab_ = 0; fin_solve_field_ = -1;
        for (int i = 0; i < 4; ++i) { double v = 0; if (in >> v) fin_params_[static_cast<std::size_t>(i)] = v; }
        page_ = Page::Financial; modal_open_ = false;
        return extra_command("finance solve");
    }
    if (cmd == "probsim run" || cmd == "probsim tick" || cmd.rfind("probsim tick ", 0) == 0) {
        const bool tick = cmd != "probsim run";
        int chunks = 1;
        if (tick && cmd.size() > 12) {
            FastIn in{std::string(cmd.substr(13))};
            if (!(in >> chunks) || chunks < 1 || chunks > 64) return Status::Invalid;
        }
        auto next_rand = [&]() -> uint32_t {
            uint32_t x = rng_state_ ? rng_state_ : 0x12345678u;
            x ^= x << 13; x ^= x >> 17; x ^= x << 5;
            rng_state_ = x;
            return x;
        };
        const int bins = prob_bin_count(prob_type_, prob_params_);
        if (!tick) prob_counts_.fill(0);
        const int trials = tick ? chunks * std::clamp(prob_refresh_, 1, 10) : prob_trials_;
        for (int t = 0; t < trials; ++t) {
            int idx = 0;
            if (prob_type_ == 0) {
                const double u = double(next_rand()) / 4294967296.0;
                idx = u < std::clamp(prob_params_[0], 0.0, 1.0) ? 0 : 1;
            } else {
                idx = int(next_rand() % static_cast<uint32_t>(bins));
            }
            prob_counts_[static_cast<std::size_t>(std::clamp(idx, 0, bins - 1))]++;
        }
        int total = 0; for (int i = 0; i < bins; ++i) total += prob_counts_[static_cast<std::size_t>(i)];
        prob_message_ = (tick ? ("TICK +" + std::to_string(trials) + " TOTAL " + std::to_string(total))
                              : ("TRIALS " + std::to_string(trials) + " COMPLETE")) +
                        " / seed " + std::to_string(prob_seed_) + " refresh x" + std::to_string(prob_refresh_);
        return Status::Ok;
    }
    if (cmd.rfind("probsim seed ", 0) == 0) {
        FastIn in{std::string(cmd.substr(13))};
        unsigned long long seed = 0;
        if (!(in >> seed) || seed > 0xffffffffull) return Status::Invalid;
        prob_seed_ = static_cast<uint32_t>(seed ? seed : 0x12345678u);
        rng_state_ = prob_seed_;
        prob_message_ = "Seed set " + std::to_string(prob_seed_);
        return Status::Ok;
    }
    if (cmd.rfind("probsim refresh ", 0) == 0) {
        FastIn in{std::string(cmd.substr(16))};
        int refresh = 0;
        if (!(in >> refresh) || refresh < 1 || refresh > 10) return Status::Invalid;
        prob_refresh_ = refresh;
        prob_message_ = "Refresh x" + std::to_string(refresh);
        return Status::Ok;
    }
    if (cmd.rfind("probsim bias ", 0) == 0) {
        FastIn in{std::string(cmd.substr(13))};
        double bias = 0;
        if (!(in >> bias) || !std::isfinite(bias) || bias < 0 || bias > 1) return Status::Invalid;
        prob_params_[0] = bias;
        prob_message_ = "Bias " + format_number(bias, 6);
        return Status::Ok;
    }
    if (cmd.rfind("probsim outcomes ", 0) == 0) {
        FastIn in{std::string(cmd.substr(17))};
        int n = 0;
        if (!(in >> n)) return Status::Invalid;
        const int lo = prob_type_ == 2 ? 3 : 2;
        const int hi = prob_type_ == 3 ? 8 : 12;
        if (n < lo || n > hi) return Status::Invalid;
        if (prob_type_ == 5) prob_params_[2] = n;
        else if (prob_type_ >= 1 && prob_type_ <= 3) prob_params_[1] = n;
        else return Status::Invalid;
        prob_message_ = "Outcomes " + std::to_string(n);
        return Status::Ok;
    }
    if (cmd.substr(0, 8) == "probsim ") {
        FastIn in{std::string(cmd.substr(8))};
        int type = 0, trials = 20;
        if (!(in >> type >> trials) || type < 0 || type > 5 || trials < 1 || trials > 999) return Status::Invalid;
        prob_type_ = type; prob_trials_ = trials; prob_tab_ = 2;
        page_ = Page::ProbSim; modal_open_ = false;
        return extra_command("probsim run");
    }
    if (cmd == "econ simulate") {
        econ_samples_ = std::clamp(econ_count_, 8, 48);
        econ_data_.fill(0);
        for (int i = 0; i < econ_samples_; ++i) {
            const double t = double(i) / std::max(1, econ_samples_ - 1);
            double v = 0;
            if (econ_mode_ == 0) v = 5.0 + 3.5 * std::sin(2 * 3.14159265358979323846 * 2.0 * t);
            else if (econ_mode_ == 1) v = 1.0 + 8.0 * exp_calc(-3.0 * t);
            else v = (t > 0.30 && t < 0.48) || (t > 0.65 && t < 0.80) ? 8.5 : 0.8;
            econ_data_[static_cast<std::size_t>(i)] = v;
        }
        econ_message_ = "SIMULATED DATA / NO DATA LOGGER HARDWARE DETECTED";
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "econ ") {
        FastIn in{std::string(cmd.substr(5))};
        int mode = 0, count = 24;
        if (!(in >> mode) || mode < 0 || mode > 2) return Status::Invalid;
        if (in >> count) econ_count_ = std::clamp(count, 8, 48);
        econ_mode_ = mode; econ_tab_ = 1;
        page_ = Page::ECon5; modal_open_ = false;
        return extra_command("econ simulate");
    }
    if (cmd == "python run") {
        if (!valid_python_source(py_script_)) {
            py_error_ = "File exceeds 300 lines / 255 chars / ASCII / 8192 bytes";
            message_ = "Python file limit";
            return Status::Invalid;
        }
        auto result = run_pylite(py_script_, 20000, 4096, 2000);
        py_output_ = result.output;
        py_error_ = result.ok ? "" : (result.error.empty() ? "RuntimeError" : result.error);
        py_draw_ = std::move(result.draw);
        py_steps_ = result.steps;
        py_tab_ = 1;
        page_ = Page::Python; modal_open_ = false;
        message_ = result.ok ? "Python script finished" : "Python error";
        return result.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd == "python reset") {
        py_script_ = "print(\"Hello from Python!\")\nx = 0\nfor i in range(5):\n    x += i\nprint(x)\nclear_screen()\nfor i in range(6):\n    draw_circle(96, 192, 18 + i*15, i + 1)\ndraw_string(54, 34, \"PyLite\", 2)";
        py_output_.clear(); py_error_.clear(); py_draw_.clear(); py_steps_ = 0; py_tab_ = 0;
        page_ = Page::Python; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "python new") {
        py_script_.clear(); py_output_.clear(); py_error_.clear(); py_draw_.clear(); py_steps_ = 0; py_tab_ = 0;
        page_ = Page::Python; modal_open_ = false;
        message_ = "New module.py";
        return Status::Ok;
    }
    if (cmd == "python save" || cmd.substr(0, 12) == "python save ") {
        std::string name = cmd.size() > 12 ? trim_ascii(std::string(cmd.substr(12))) : std::string("MODULE.PY");
        if (name.empty()) name = "MODULE.PY";
        if (name.find('.') == std::string::npos) name += ".PY";
        if (!valid_python_source(py_script_) || !storage_put(name, "PY", py_script_)) {
            message_ = "Python save failed (name/limits/storage)";
            return Status::Invalid;
        }
        storage_message_ = "Python saved: " + upper_ascii(name);
        message_ = storage_message_;
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "python open ") {
        std::string name = trim_ascii(std::string(cmd.substr(12)));
        int idx = storage_find(name);
        if (idx < 0) idx = storage_find(name + ".PY");
        if (idx < 0) return Status::Invalid;
        const auto &file = storage_files_[static_cast<std::size_t>(idx)];
        if (file.kind != "PY" || !valid_python_source(file.content)) return Status::Invalid;
        py_script_ = file.content;
        py_output_.clear(); py_error_.clear(); py_draw_.clear(); py_steps_ = 0; py_tab_ = 0;
        page_ = Page::Python; modal_open_ = false;
        message_ = "Python file opened: " + file.name;
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "python delete ") {
        std::string name = trim_ascii(std::string(cmd.substr(14)));
        int idx = storage_find(name);
        if (idx < 0) idx = storage_find(name + ".PY");
        if (idx < 0 || storage_files_[static_cast<std::size_t>(idx)].kind != "PY") return Status::Invalid;
        storage_delete(storage_files_[static_cast<std::size_t>(idx)].name);
        message_ = "Python file deleted";
        return Status::Ok;
    }
    if (cmd == "python var get" || cmd.substr(0, 15) == "python var get ") {
        // Bridge: expose one calculator variable to the next script run as a Python global.
        FastIn in{std::string(cmd.size() > 15 ? cmd.substr(15) : "A")};
        char var = 'A';
        if (!(in >> var) || var < 'A' || var > 'Z') return Status::Invalid;
        const int idx = var - 'A';
        char buf[64];
        std::snprintf(buf, sizeof buf, "%.17g", env_.variables[static_cast<std::size_t>(idx)]);
        const std::string line = std::string(1, var) + " = " + buf + "\n";
        if (py_script_.rfind(line, 0) == 0) py_script_.erase(0, line.size());
        if (py_script_.size() + line.size() > 8192) return Status::Invalid;
        py_script_ = line + py_script_;
        message_ = std::string("Script reads calculator variable ") + var;
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "python script ") {
        std::string script(cmd.substr(14));
        if (script.size() > 8192) return Status::Invalid;
        for (std::size_t i = 0; i + 1 < script.size(); ++i) {
            if (script[i] == '\\' && script[i + 1] == 'n') { script.replace(i, 2, "\n"); }
            if (script[i] == '\\' && script[i + 1] == 't') { script.replace(i, 2, "    "); }
        }
        if (!valid_python_source(script)) return Status::Invalid;
        py_script_ = script; py_output_.clear(); py_error_.clear(); py_draw_.clear(); py_tab_ = 0; py_steps_ = 0;
        page_ = Page::Python; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 9) == "db const " && cmd.rfind("db const set", 0) != 0 &&
        cmd.rfind("db const reset", 0) != 0) {
        FastIn in{std::string(cmd.substr(9))};
        int idx = 0;
        if (!(in >> idx) || idx < 0 || idx >= physical_constant_count()) return Status::Invalid;
        db_const_sel_ = idx; db_tab_ = 1; page_ = Page::Database; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 9) == "database ") {
        FastIn in{std::string(cmd.substr(9))};
        std::string sym;
        if (in >> sym) {
            const auto *e = find_element_symbol(sym);
            if (!e) e = find_element_name(sym);
            if (!e) return Status::Invalid;
            db_z_ = e->z; db_tab_ = 0;
        }
        page_ = Page::Database; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "basen eval") {
        const std::string expanded = prefix_base_literals(base_entry_, base_input_);
        const bool ok = evaluate_base_n(expanded, base_value_, base_error_);
        if (!ok && base_error_.empty()) base_error_ = "Invalid expression";
        if (ok) base_error_.clear();
        return ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 6) == "basen ") {
        FastIn in{std::string(cmd.substr(6))};
        std::string expr; int base = 10;
        if (!(in >> expr)) return Status::Invalid;
        if (!(in >> base)) base = base_input_;
        if (base != 10 && base != 16 && base != 8 && base != 2) return Status::Invalid;
        base_entry_ = expr; base_input_ = base; base_tab_ = 0;
        page_ = Page::BaseN; modal_open_ = false;
        return extra_command("basen eval");
    }
    if (cmd.substr(0, 8) == "convert ") {
        FastIn in{std::string(cmd.substr(8))};
        std::string value_expr, cat_name, from_name, to_name;
        if (!(in >> value_expr >> cat_name >> from_name >> to_name)) return Status::Invalid;
        auto v = evaluate(value_expr);
        if (!v) return Status::Invalid;
        const int cat = find_unit_category(cat_name);
        if (cat < 0) return Status::Invalid;
        const int from = find_unit(cat, from_name), to = find_unit(cat, to_name);
        if (from < 0 || to < 0) return Status::Invalid;
        double out = 0; std::string err;
        if (!convert_unit(v.value, cat, from, to, out, err)) { unit_result_ = err; return Status::Invalid; }
        unit_cat_ = cat; unit_from_ = from; unit_to_ = to;
        unit_entry_ = value_expr;
        unit_result_ = format_unit_result(out, 10) + " " + unit_label(cat, to);
        return Status::Ok;
    }
    if (cmd == "factor current") {
        std::string source = expr_.empty() ? result_ : expr_;
        auto r = evaluate(source);
        if (!r) return Status::Invalid;
        const double v = r.value;
        if (!std::isfinite(v) || v < 2 || v > 9007199254740992.0 || std::abs(v - round_calc(v)) > 1e-9)
            return Status::Invalid;
        const uint64_t n = static_cast<uint64_t>(llround_calc(v));
        auto text = prime_factorization_text(n);
        if (text.empty()) return Status::Invalid;
        result_ = text;
        message_ = source + " = " + text;
        if (history_count_ < 32) history_[history_count_++] = {source + " (factor)", text};
        page_ = Page::Home; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 7) == "factor ") {
        auto r = evaluate(cmd.substr(7));
        if (!r) return Status::Invalid;
        const double v = r.value;
        if (!std::isfinite(v) || v < 2 || v > 9007199254740992.0 || std::abs(v - round_calc(v)) > 1e-9)
            return Status::Invalid;
        const auto text = prime_factorization_text(static_cast<uint64_t>(llround_calc(v)));
        if (text.empty()) return Status::Invalid;
        set_expression(cmd.substr(7));
        result_ = text;
        message_ = std::string(cmd.substr(7)) + " = " + text;
        page_ = Page::Home;
        return Status::Ok;
    }
    if (cmd == "db blurb" || cmd == "db description") {
        const auto *cur = find_element(db_z_);
        db_message_ = cur ? db_element_prose(cur->z, db_element_mass(cur->z), db_bracket_) : "No element selected";
        page_ = Page::Database; db_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "db bracket" || cmd.rfind("db bracket ", 0) == 0) {
        const std::string arg = trim_ascii(cmd.size() > 10 ? std::string(cmd.substr(10)) : std::string());
        if (arg.empty() || ascii_ieq(arg, "TOGGLE")) db_bracket_ = !db_bracket_;
        else {
            const int on = parse_onoff(arg);
            if (on < 0) return Status::Invalid;
            db_bracket_ = on != 0;
        }
        db_message_ = db_bracket_ ? "Mass brackets ON" : "Mass brackets OFF";
        page_ = Page::Database; db_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "db series" || cmd.rfind("db series ", 0) == 0) {
        bool ok = false;
        const int cur = db_resolve_cat(cmd.size() > 10 ? cmd.substr(10) : std::string_view(),
                                       db_series_, ok);
        if (!ok) return Status::Invalid;
        db_series_ = kDbCats[cur];
        db_message_ = db_series_.empty() ? "Series highlight cleared" : "Highlight series: " + db_series_;
        page_ = Page::Database; db_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "db zoom" || cmd.rfind("db zoom ", 0) == 0) {
        const std::string arg = trim_ascii(cmd.size() > 7 ? std::string(cmd.substr(7)) : std::string());
        if (arg.empty() || ascii_ieq(arg, "TOGGLE")) db_zoom_ = db_zoom_ ? 0 : 1;
        else if (ascii_ieq(arg, "ON") || ascii_ieq(arg, "IN") || arg == "1") db_zoom_ = 1;
        else if (ascii_ieq(arg, "OFF") || ascii_ieq(arg, "OUT") || ascii_ieq(arg, "RESET") || arg == "0") db_zoom_ = 0;
        else return Status::Invalid;
        db_message_ = db_zoom_ ? "Periodic table zoom ON" : "Periodic table zoom OFF";
        page_ = Page::Database; db_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "db category" || cmd.rfind("db category ", 0) == 0) {
        bool ok = false;
        const int cur = db_resolve_cat(cmd.size() > 12 ? cmd.substr(12) : std::string_view(),
                                       db_category_, ok);
        if (!ok) return Status::Invalid;
        db_category_ = kDbCats[cur];
        if (!db_category_.empty()) {
            db_search_.clear();
            int first = 0, count = 0;
            for (int z = 1; z <= element_count(); ++z) {
                const auto &e = element_by_index(z - 1);
                if (e.category && db_category_ == e.category) {
                    if (!first) first = z;
                    ++count;
                }
            }
            if (first) db_z_ = first;
            db_message_ = "Category: " + db_category_ + " (" + std::to_string(count) + ")";
        } else {
            db_message_ = "Category filter cleared";
        }
        db_tab_ = 0; page_ = Page::Database; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.rfind("db search", 0) == 0 || cmd.rfind("db filter", 0) == 0) {
        std::string q = trim_ascii(std::string(cmd.substr(9)));
        if (q.empty() || ascii_ieq(q, "CLEAR")) {
            db_search_.clear();
            db_message_ = "Search filter cleared";
            page_ = Page::Database; modal_open_ = false;
            return Status::Ok;
        }
        if (q.size() > 32) return Status::Invalid;
        for (unsigned char ch : q) if (ch < 32 || ch > 126) return Status::Invalid;
        db_search_ = q;
        int em = 0, cm = 0, firstElem = 0, firstConst = -1;
        for (int z = 1; z <= element_count(); ++z) {
            const auto &e = element_by_index(z - 1);
            if (db_element_matches(e, q) && (db_category_.empty() ||
                (e.category && db_category_ == e.category))) {
                if (!firstElem) firstElem = z;
                ++em;
            }
        }
        for (int i = 0; i < physical_constant_count(); ++i) {
            if (db_constant_matches(physical_constant(i), q)) { if (firstConst < 0) firstConst = i; ++cm; }
        }
        if (db_tab_ == 1 && cm > 0) {
            db_const_sel_ = firstConst;
        } else if (em > 0) {
            db_z_ = firstElem; db_tab_ = 0;
        } else if (cm > 0) {
            db_const_sel_ = firstConst; db_tab_ = 1;
        }
        db_message_ = "Search: " + std::to_string(em) + " elements / " + std::to_string(cm) + " constants";
        page_ = Page::Database; modal_open_ = false;
        return (em + cm) > 0 ? Status::Ok : Status::Unavailable;
    }
    if (cmd == "db next" || cmd.rfind("db next ", 0) == 0) {
        if (db_search_.empty() && db_category_.empty()) return Status::Invalid;
        int dir = 1;
        if (cmd.size() > 8) { FastIn in{std::string(cmd.substr(8))}; if (!(in >> dir)) return Status::Invalid; }
        if (dir == 0) dir = 1;
        if (db_tab_ == 0) {
            for (int step = 1; step <= element_count(); ++step) {
                int z = ((db_z_ - 1 + dir * step) % element_count() + element_count()) % element_count() + 1;
                const auto &e = element_by_index(z - 1);
                if (db_element_matches(e, db_search_) &&
                    (db_category_.empty() || (e.category && db_category_ == e.category))) { db_z_ = z; break; }
            }
        } else if (db_tab_ == 1) {
            const int n = physical_constant_count();
            for (int step = 1; step <= n; ++step) {
                int idx = ((db_const_sel_ + dir * step) % n + n) % n;
                if (db_constant_matches(physical_constant(idx), db_search_)) { db_const_sel_ = idx; break; }
            }
        } else return Status::Invalid;
        page_ = Page::Database; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "db weight" || cmd.rfind("db weight ", 0) == 0) {
        const std::string arg = cmd.size() > 10 ? trim_ascii(std::string(cmd.substr(10))) : std::string();
        if (ascii_ieq(arg, "RESET")) {
            db_reset_element_mass(db_z_);
            db_message_ = "Element weight reset";
        } else {
            FastIn in{arg};
            double v = 0;
            if (!(in >> v) || !std::isfinite(v)) return Status::Invalid;
            if (!db_set_element_mass(db_z_, v)) return Status::Blocked;
            db_message_ = "Element weight updated";
        }
        page_ = Page::Database; db_tab_ = 0; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.rfind("db const set", 0) == 0 || cmd == "db const reset") {
        const int idx = std::clamp(db_const_sel_, 0, std::max(0, physical_constant_count() - 1));
        if (cmd == "db const reset") {
            db_reset_constant_value(idx);
            db_message_ = "Constant value reset";
        } else {
            FastIn in{std::string(cmd.size() > 13 ? cmd.substr(13) : "")};
            double v = 0;
            if (!(in >> v) || !std::isfinite(v)) return Status::Invalid;
            if (!db_set_constant_value(idx, v)) return Status::Blocked;
            db_message_ = "Constant value updated";
        }
        page_ = Page::Database; db_tab_ = 1; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "db pin" || cmd == "db unpin" || cmd == "db drawer" || cmd == "db mydrawer") {
        if (cmd == "db drawer" || cmd == "db mydrawer") {
            db_tab_ = 2; page_ = Page::Database; modal_open_ = false;
            db_message_ = "My Drawer";
            return Status::Ok;
        }
        int item = db_tab_ == 1 ? 1000 + std::clamp(db_const_sel_, 0, std::max(0, physical_constant_count() - 1))
                                : db_z_ * 2; // element z encoded as even 2..236, constants as 1000+idx
        if (db_tab_ == 0) item = db_z_ * 2;
        if (cmd == "db pin") {
            if (db_tab_ == 2) return Status::Invalid;
            if (!db_drawer_add(item)) {
                db_message_ = db_drawer_contains(item) ? "Already pinned" : "My Drawer full (12)";
                return Status::Blocked;
            }
            db_drawer_sel_ = db_drawer_count_ - 1;
            db_message_ = "Pinned to My Drawer";
        } else {
            if (db_tab_ == 2) {
                if (db_drawer_count_ <= 0) return Status::Invalid;
                db_drawer_[static_cast<std::size_t>(std::clamp(db_drawer_sel_, 0, db_drawer_count_ - 1))] = 0;
                const int sel = std::clamp(db_drawer_sel_, 0, db_drawer_count_ - 1);
                for (int j = sel; j + 1 < db_drawer_count_; ++j)
                    db_drawer_[static_cast<std::size_t>(j)] = db_drawer_[static_cast<std::size_t>(j + 1)];
                --db_drawer_count_;
                db_drawer_[static_cast<std::size_t>(db_drawer_count_)] = 0;
                db_drawer_sel_ = std::clamp(db_drawer_sel_, 0, std::max(0, db_drawer_count_ - 1));
                db_message_ = "Unpinned";
            } else {
                if (!db_drawer_remove(item)) return Status::Invalid;
                db_message_ = "Unpinned";
            }
        }
        page_ = Page::Database; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.rfind("db open ", 0) == 0) {
        FastIn in{std::string(cmd.substr(8))};
        int slot = 0;
        if (!(in >> slot) || slot < 1 || slot > db_drawer_count_) return Status::Invalid;
        const int item = db_drawer_[static_cast<std::size_t>(slot - 1)];
        if (item >= 1000) {
            const int idx = item - 1000;
            if (idx < 0 || idx >= physical_constant_count()) return Status::Invalid;
            db_const_sel_ = idx; db_tab_ = 1;
        } else {
            const int z = item / 2;
            if (z < 1 || z > element_count()) return Status::Invalid;
            db_z_ = z; db_tab_ = 0;
        }
        db_drawer_sel_ = slot - 1;
        page_ = Page::Database; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.rfind("db export", 0) == 0) {
        const std::string arg = trim_ascii(std::string(cmd.substr(9)));
        const bool wantElements = (ascii_ieq(arg, "ELEMENTS") || ascii_ieq(arg, "ELEMENT") || arg.empty()) ? (db_tab_ != 1) : false;
        const bool wantConstants = ascii_ieq(arg, "CONSTANTS") || ascii_ieq(arg, "CONSTANT") ||
            ((arg.empty() || ascii_ieq(arg, "SHEET")) && !wantElements);
        if (!wantElements && !wantConstants) return Status::Invalid;
        sheet_clear_all();
        sheet_select_cell(0, 0);
        sheet_show_formula_ = false;
        int cells = 0;
        auto setText = [&](int r, int c, const std::string &text) -> bool {
            if (!sheet_set_cell(r, c, "\"" + text, 0)) return false;
            ++cells; return true;
        };
        auto setNum = [&](int r, int c, const std::string &text) -> bool {
            if (!sheet_set_cell(r, c, text, 0)) return false;
            ++cells; return true;
        };
        bool ok = true;
        if (wantElements) {
            sheet_name_ = "PERIODIC";
            const char *heads[5] = {"Z", "Symbol", "Name", "Atomic Mass", "Category"};
            for (int c = 0; c < 5 && ok; ++c) ok = setText(0, c, heads[c]);
            for (int z = 1; z <= element_count() && ok; ++z) {
                const auto &e = element_by_index(z - 1);
                const int r = z;
                ok = setNum(r, 0, std::to_string(e.z)) &&
                     setText(r, 1, e.symbol ? e.symbol : "") &&
                     setText(r, 2, e.name ? e.name : "") &&
                     setNum(r, 3, format_sheet_value(db_element_mass(z))) &&
                     setText(r, 4, e.category ? e.category : "");
            }
        } else {
            sheet_name_ = "CONSTANTS";
            const char *heads[4] = {"Symbol", "Name", "Value", "Unit"};
            for (int c = 0; c < 4 && ok; ++c) ok = setText(0, c, heads[c]);
            for (int i = 0; i < physical_constant_count() && ok; ++i) {
                const auto &c = physical_constant(i);
                const int r = i + 1;
                ok = setText(r, 0, c.symbol ? c.symbol : "") &&
                     setText(r, 1, c.name ? c.name : "") &&
                     setNum(r, 2, format_sheet_value(db_constant_value(i))) &&
                     setText(r, 3, c.unit ? c.unit : "");
            }
        }
        if (!ok) {
            sheet_clear_all();
            db_message_ = "Export blocked: sheet cell/text budget";
            return Status::Blocked;
        }
        page_ = Page::Spreadsheet; sheet_tab_ = 0; modal_open_ = false;
        sheet_set_range(0, 0, wantElements ? element_count() : physical_constant_count(),
                        wantElements ? 4 : 3);
        db_message_ = "Exported " + std::to_string(cells) + " cells to sheet " + sheet_name_;
        message_ = db_message_;
        return Status::Ok;
    }
    if (cmd.substr(0, 16) == "db store element") {
        FastIn in{std::string(cmd.substr(16))};
        char var = 'A'; in >> var;
        if (var < 'A' || var > 'Z') return Status::Invalid;
        const auto *e = find_element(db_z_);
        if (!e) return Status::Invalid;
        set_variable(var - 'A', db_element_mass(db_z_));
        db_message_ = std::string("Stored ") + e->symbol + " mass in " + var;
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "db store const") {
        FastIn in{std::string(cmd.substr(14))};
        char var = 'A'; in >> var;
        if (var < 'A' || var > 'Z') return Status::Invalid;
        const int idx = std::clamp(db_const_sel_, 0, std::max(0, physical_constant_count() - 1));
        const auto &c = physical_constant(idx);
        if (c.symbol[0] == 0) return Status::Invalid;
        set_variable(var - 'A', db_constant_value(idx));
        db_message_ = std::string("Stored ") + c.symbol + " in " + var;
        return Status::Ok;
    }
    if (cmd == "vector" || cmd == "vector tab") {
        expr_.clear();
        open_modal(Page::Vector);
        return Status::Ok;
    }
    if (cmd.substr(0, 7) == "vector ") {
        auto op = cmd.substr(7);
        auto norm = [](const std::array<double, 3> &v) { return std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); };
        if (op == "dot") {
            const double d = vct_a_[0] * vct_b_[0] + vct_a_[1] * vct_b_[1] + vct_a_[2] * vct_b_[2];
            vector_result_ = "A . B = " + format_number(d, 10);
        } else if (op == "cross") {
            const std::array<double, 3> c{{vct_a_[1] * vct_b_[2] - vct_a_[2] * vct_b_[1],
                                           vct_a_[2] * vct_b_[0] - vct_a_[0] * vct_b_[2],
                                           vct_a_[0] * vct_b_[1] - vct_a_[1] * vct_b_[0]}};
            vector_result_ = "A x B = (" + format_number(c[0], 7) + ", " + format_number(c[1], 7) + ", " + format_number(c[2], 7) + ")";
        } else if (op == "norm") {
            vector_result_ = "|A|=" + format_number(norm(vct_a_), 8) + "  |B|=" + format_number(norm(vct_b_), 8);
        } else if (op == "angle") {
            const double na = norm(vct_a_), nb = norm(vct_b_);
            if (na < 1e-12 || nb < 1e-12) { vector_result_ = "Angle undefined: zero vector"; return Status::Invalid; }
            const double dot = vct_a_[0] * vct_b_[0] + vct_a_[1] * vct_b_[1] + vct_a_[2] * vct_b_[2];
            const double cs = std::clamp(dot / (na * nb), -1.0, 1.0);
            const double ang = acos_calc(cs) * (env_.degrees ? 180.0 / 3.14159265358979323846 : 1.0);
            vector_result_ = std::string("Angle = ") + format_number(ang, 8) + (env_.degrees ? " deg" : " rad");
        } else if (op.substr(0, 5) == "set a") {
            FastIn in{std::string(op.substr(5))};
            double x, y, z;
            if (!(in >> x >> y >> z)) return Status::Invalid;
            vct_a_ = {x, y, z};
        } else if (op.substr(0, 5) == "set b") {
            FastIn in{std::string(op.substr(5))};
            double x, y, z;
            if (!(in >> x >> y >> z)) return Status::Invalid;
            vct_b_ = {x, y, z};
        } else return Status::Invalid;
        if (!modal_open_) { modal_background_ = Page::Home; modal_open_ = true; }
        expr_.clear();
        page_ = Page::Vector;
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "list ") {
        FastIn in{std::string(cmd.substr(5))};
        std::string op; in >> op;
        auto validList = [](int n) { return n >= 1 && n <= Application::kStatsListCount; };
        if (op == "select") {
            int n = 1; if (!(in >> n) || !validList(n)) return Status::Invalid;
            stats_list_select(n - 1);
            stats_tab_ = 0; page_ = Page::Statistics;
            message_ = "List " + std::to_string(n) + " selected";
            return Status::Ok;
        }
        if (op == "get") {
            int n = 1, row = 0;
            if (!(in >> n >> row) || !validList(n) || row < 1) return Status::Invalid;
            if (row > int(stats_list_size(n - 1))) return Status::Invalid;
            result_ = format_sheet_value(stats_list_value(n - 1, static_cast<unsigned>(row - 1)));
            return Status::Ok;
        }
        if (op == "clear") {
            int n = 1; in >> n; if (!validList(n)) return Status::Invalid;
            stats_list_clear_index(n - 1);
            page_ = Page::Statistics; stats_tab_ = 0;
            message_ = "List " + std::to_string(n) + " cleared";
            return Status::Ok;
        }
        if (op == "sort") {
            int n = 1; if (!(in >> n) || !validList(n)) return Status::Invalid;
            std::string order; in >> order;
            const bool desc = ascii_ieq(order, "DESC") || order == "-1";
            auto &list = stats_list_mut(n - 1);
            std::stable_sort(list.begin(), list.end(),
                             [desc](double a, double b) { return desc ? a > b : a < b; });
            page_ = Page::Statistics; stats_tab_ = 0;
            message_ = "List sorted " + std::string(desc ? "descending" : "ascending");
            return Status::Ok;
        }
        if (op == "delete") {
            int n = 1, row = 0;
            if (!(in >> n >> row) || !validList(n) || row < 1) return Status::Invalid;
            auto &list = stats_list_mut(n - 1);
            if (row > int(list.size())) return Status::Invalid;
            list.erase(list.begin() + (row - 1));
            page_ = Page::Statistics; stats_tab_ = 0;
            message_ = "List row deleted";
            return Status::Ok;
        }
        if (op == "copy" || op == "transfer" || op == "move") {
            int src = 0, dst = 0;
            if (!(in >> src >> dst) || !validList(src) || !validList(dst)) return Status::Invalid;
            if (src == dst) return Status::Invalid;
            const bool move = op == "move";
            if (!stats_list_transfer(src - 1, dst - 1, move)) {
                message_ = "Transfer blocked: list cap 999 or statistics budget full";
                return Status::Blocked;
            }
            page_ = Page::Statistics; stats_tab_ = 0;
            message_ = "List " + std::to_string(src) + (move ? " moved to " : " copied to ") +
                       "List " + std::to_string(dst);
            return Status::Ok;
        }
        if (op == "swap") {
            int a = 0, b = 0;
            if (!(in >> a >> b) || !validList(a) || !validList(b)) return Status::Invalid;
            if (a == b) return Status::Invalid;
            stats_list_swap(a - 1, b - 1);
            page_ = Page::Statistics; stats_tab_ = 0;
            message_ = "List " + std::to_string(a) + " swapped with List " + std::to_string(b);
            return Status::Ok;
        }
        if (op == "seq") {
            int n = 1, count = 0;
            double start = 0, step = 0;
            if (!(in >> n >> count >> start >> step) || !validList(n) || count < 1 || count > kStatsListMax ||
                !std::isfinite(start) || !std::isfinite(step))
                return Status::Invalid;
            std::vector<double> values(static_cast<std::size_t>(count));
            for (int i = 0; i < count; ++i) values[static_cast<std::size_t>(i)] = start + step * i;
            if (!stats_list_set_values(n - 1, values.data(), static_cast<unsigned>(count))) {
                message_ = "Statistics storage budget full (2048 values)";
                return Status::Blocked;
            }
            page_ = Page::Statistics; stats_tab_ = 0;
            message_ = "List " + std::to_string(n) + " filled with " + std::to_string(count) + " values";
            return Status::Ok;
        }
        if (op == "add" || op == "set") {
            int n = 1; if (!(in >> n) || !validList(n)) return Status::Invalid;
            int row = 0; if (op == "set" && !(in >> row)) return Status::Invalid;
            std::string expr;
            getline(in, expr); if (!expr.empty() && expr[0] == ' ') expr.erase(0, 1);
            auto r = evaluate(expr);
            if (!r || !std::isfinite(r.value)) return Status::Invalid;
            if (op == "add") {
                if (!stats_list_append(n - 1, r.value)) {
                    message_ = stats_list_size(n - 1) >= static_cast<unsigned>(kStatsListMax)
                                   ? "List " + std::to_string(n) + " full (999 values)"
                                   : "Statistics storage budget full (2048 values)";
                    return Status::Blocked;
                }
            } else {
                if (row < 1 || row > int(stats_list_size(n - 1))) return Status::Invalid;
                stats_list_mut(n - 1)[static_cast<std::size_t>(row - 1)] = r.value;
            }
            page_ = Page::Statistics; stats_tab_ = 0;
            return Status::Ok;
        }
        return Status::Invalid;
    }
    if (cmd.substr(0, 7) == "simul2 ") {
        FastIn in{std::string(cmd.substr(7))};
        double a,b,c,d,e,f;
        if (!(in >> a >> b >> c >> d >> e >> f)) return Status::Invalid;
        auto lr = solve_linear_system({{a,b,c},{d,e,f}});
        if (!lr.ok) { tool_output_ = lr.error; tool_conditions_.clear(); eq_tab_=3; eq_mode_=0; page_=Page::Equations; return Status::Invalid; }
        tool_output_ = "X = " + format_number(lr.solution[0], 10) + "\nY = " + format_number(lr.solution[1], 10);
        tool_conditions_ = "2x2 linear system / Gauss-Jordan partial pivoting";
        eq_tab_ = 3; eq_mode_ = 0; page_ = Page::Equations; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd.substr(0, 6) == "poly3 ") {
        FastIn in{std::string(cmd.substr(6))};
        double a,b,c,d;
        if (!(in >> a >> b >> c >> d)) return Status::Invalid;
        auto pr = solve_polynomial({a,b,c,d});
        if (!pr.ok) { tool_output_ = pr.error; tool_conditions_.clear(); eq_tab_=3; eq_mode_=1; page_=Page::Equations; return Status::Invalid; }
        FastOut out;
        for (std::size_t i = 0; i < pr.roots.size(); ++i) {
            out << "X" << (i + 1) << " = " << format_complex(pr.roots[i], precision_, number_format_);
            if (i + 1 < pr.roots.size()) out << "\n";
        }
        tool_output_ = out.str();
        tool_conditions_ = "Cubic roots via bounded Durand-Kerner (double precision)";
        eq_tab_ = 3; eq_mode_ = 1; page_ = Page::Equations; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "data clear confirm") { stats_list_clear_index(0); tool_output_.clear(); return Status::Ok; }
    if (cmd == "stats row" || cmd.substr(0, 10) == "stats row ") {
        FastIn in{std::string(cmd.size() > 10 ? cmd.substr(10) : "1")};
        int row = 1;
        if (!(in >> row) || row < 1 || row > kStatsListMax) return Status::Invalid;
        stats_row_ = row - 1;
        stats_tab_ = 0; page_ = Page::Statistics; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "stats tab" || cmd.substr(0, 10) == "stats tab ") {
        FastIn in{std::string(cmd.size() > 10 ? cmd.substr(10) : "0")};
        int tab = 0;
        if (!(in >> tab) || tab < 0 || tab > 3) return Status::Invalid;
        stats_tab_ = tab;
        page_ = Page::Statistics; modal_open_ = false;
        return Status::Ok;
    }
    if (cmd == "stats file" || cmd.substr(0, 11) == "stats file " ||
        cmd == "stats listfile" || cmd.substr(0, 15) == "stats listfile ") {
        const bool longName = cmd.rfind("stats listfile", 0) == 0;
        FastIn in{std::string(cmd.substr(longName ? 15 : 11))};
        int file = 0;
        if (!(in >> file) || file < 1 || file > 6) return Status::Invalid;
        stats_switch_file(file - 1);
        message_ = "List file " + std::to_string(file);
        page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "stats subname ") {
        FastIn in{std::string(cmd.substr(14))};
        int listNo = 0;
        if (!(in >> listNo) || listNo < 1 || listNo > kStatsListCount) return Status::Invalid;
        std::string text;
        getline(in, text);
        text = trim_ascii(text);
        if (text.empty() || text.size() > 16) return Status::Invalid;
        for (unsigned char c : text) if (c < 32 || c > 126) return Status::Invalid;
        stats_subnames_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(listNo - 1)] = text;
        message_ = "List " + std::to_string(listNo) + " sub-name set";
        return Status::Ok;
    }
    if (cmd.rfind("stats color", 0) == 0 || cmd.rfind("stats colour", 0) == 0) {
        const bool longName = cmd.rfind("stats colour", 0) == 0;
        FastIn in{std::string(cmd.size() > (longName ? 12u : 11u) ? cmd.substr(longName ? 12 : 11) : "")};
        int listNo = 0;
        std::string colorName;
        if (!(in >> listNo >> colorName) || listNo < 1 || listNo > kStatsListCount) return Status::Invalid;
        const int color = parse_sheet_color(colorName);
        if (color < 0 || color > 9) return Status::Invalid;
        stats_list_colors_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(listNo - 1)] =
            static_cast<uint8_t>(color);
        message_ = "List " + std::to_string(listNo) + " color set";
        return Status::Ok;
    }
    if (cmd.substr(0, 11) == "stats xlist" || cmd.substr(0, 11) == "stats ylist") {
        const bool yList = cmd.rfind("stats ylist", 0) == 0;
        FastIn in{std::string(cmd.size() > 11 ? cmd.substr(11) : "")};
        int listNo = 0;
        if (!(in >> listNo) || listNo < 1 || listNo > kStatsListCount) return Status::Invalid;
        if (yList) stats_y_list_ = listNo - 1;
        else stats_x_list_ = listNo - 1;
        stats_tab_ = 1; page_ = Page::Statistics; modal_open_ = false;
        message_ = std::string(yList ? "Y list" : "X list") + ": List " + std::to_string(listNo);
        return Status::Ok;
    }
    if (cmd == "stats graph" || cmd.substr(0, 12) == "stats graph ") {
        const std::string arg = trim_ascii(std::string(cmd.size() > 12 ? cmd.substr(12) : ""));
        if (arg.empty()) stats_set_graph_type(std::clamp(stats_graph_type_, 0, 8));
        else if (ascii_ieq(arg, "NEXT")) stats_set_graph_type((stats_graph_type_ + 1) % 9);
        else {
            const int idx = stats_graph_index_token(arg);
            if (idx < 0 || idx > 8) return Status::Invalid;
            stats_set_graph_type(idx);
        }
        stats_tab_ = 2; page_ = Page::Statistics; modal_open_ = false;
        message_ = "Statistics graph";
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "stats gsetup") {
        FastIn in{std::string(cmd.size() > 12 ? cmd.substr(12) : "")};
        int setup = 1;
        if (!(in >> setup) || setup < 1 || setup > 3) return Status::Invalid;
        stats_select_graph_setup(setup - 1);
        std::string arg;
        if (in >> arg) {
            int idx = stats_graph_index_token(arg);
            if (idx < 0) return Status::Invalid;
            if (idx == 9) idx = stats_graph_type_;
            stats_set_graph_type(idx);
        }
        stats_tab_ = 2; page_ = Page::Statistics; modal_open_ = false;
        message_ = "Graph setup " + std::to_string(stats_graph_setup_ + 1);
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "stats savefunc" || cmd.substr(0, 15) == "stats savefunc ") {
        FastIn in{std::string(cmd.substr(14))};
        int slot = 1;
        if (cmd.size() > 14) { if (!(in >> slot)) return Status::Invalid; }
        if (slot < 1 || slot > 4) return Status::Invalid;
        const unsigned n = std::min(stats_list_size(stats_x_list_), stats_list_size(stats_y_list_));
        if (n < 2) return Status::Invalid;
        const double *xs = stats_list_data(stats_x_list_);
        const double *ys = stats_list_data(stats_y_list_);
        auto reg = regression_fit(RegressionModel::Linear, xs, ys, n);
        if (!reg.ok) return Status::Invalid;
        FastOut expr;
        expr << setprecision(12) << reg.a << (reg.b >= 0 ? "+" : "") << reg.b << "*x";
        functions_[static_cast<std::size_t>(slot - 1)] = expr.str();
        visible_[static_cast<std::size_t>(slot - 1)] = true;
        graph_dirty_ = true;
        message_ = "Regression saved in Y" + std::to_string(slot);
        return Status::Ok;
    }
    if (cmd.substr(0, 14) == "stats residual") {
        FastIn in{std::string(cmd.substr(14))};
        int listNo = 2;
        if (cmd.size() > 14) { if (!(in >> listNo)) return Status::Invalid; }
        if (listNo < 2 || listNo > kStatsListCount) return Status::Invalid;
        const unsigned n = std::min(stats_list_size(stats_x_list_), stats_list_size(stats_y_list_));
        if (n < 2 || n > static_cast<unsigned>(kStatsListMax)) return Status::Invalid;
        const double *xs = stats_list_data(stats_x_list_);
        const double *ys = stats_list_data(stats_y_list_);
        auto reg = regression_fit(RegressionModel::Linear, xs, ys, n);
        if (!reg.ok) return Status::Invalid;
        std::vector<double> residuals(n);
        for (unsigned i = 0; i < n; ++i) residuals[i] = ys[i] - (reg.a + reg.b * xs[i]);
        if (!stats_list_set_values(listNo - 1, residuals.data(), n)) {
            message_ = "Statistics storage budget full (2048 values)";
            return Status::Blocked;
        }
        message_ = "Residuals stored in List " + std::to_string(listNo);
        return Status::Ok;
    }
    if (cmd == "anova2" || cmd.substr(0, 7) == "anova2 ") {
        FastIn in{std::string(cmd.size() > 7 ? cmd.substr(7) : "2 2 2")};
        int A = 2, B = 2, R = 2;
        if (!(in >> A >> B >> R) || A < 2 || B < 2 || R < 2 || A > 6 || B > 6 || R > 8) return Status::Invalid;
        const int n = A * B * R;
        if (n > int(stats_list_size(0))) return Status::Invalid;
        const double *list1 = stats_list_data(0);
        std::vector<double> cellMean(static_cast<std::size_t>(A * B), 0);
        for (int a = 0; a < A; ++a)
            for (int b = 0; b < B; ++b) {
                double s = 0;
                for (int r = 0; r < R; ++r) s += list1[static_cast<std::size_t>((a * B + b) * R + r)];
                cellMean[static_cast<std::size_t>(a * B + b)] = s / R;
            }
        std::vector<double> meanA(static_cast<std::size_t>(A), 0), meanB(static_cast<std::size_t>(B), 0);
        double grand = 0;
        for (int a = 0; a < A; ++a)
            for (int b = 0; b < B; ++b) {
                const double cm = cellMean[static_cast<std::size_t>(a * B + b)];
                meanA[static_cast<std::size_t>(a)] += cm / B;
                meanB[static_cast<std::size_t>(b)] += cm / A;
                grand += cm / (A * B);
            }
        double ssa = 0, ssb = 0, ssab = 0, sse = 0;
        for (int a = 0; a < A; ++a) ssa += B * R * (meanA[static_cast<std::size_t>(a)] - grand) * (meanA[static_cast<std::size_t>(a)] - grand);
        for (int b = 0; b < B; ++b) ssb += A * R * (meanB[static_cast<std::size_t>(b)] - grand) * (meanB[static_cast<std::size_t>(b)] - grand);
        for (int a = 0; a < A; ++a)
            for (int b = 0; b < B; ++b) {
                const double cm = cellMean[static_cast<std::size_t>(a * B + b)];
                const double inter = cm - meanA[static_cast<std::size_t>(a)] - meanB[static_cast<std::size_t>(b)] + grand;
                ssab += R * inter * inter;
                for (int r = 0; r < R; ++r) {
                    const double v = list1[static_cast<std::size_t>((a * B + b) * R + r)];
                    sse += (v - cm) * (v - cm);
                }
            }
        const double dfA = A - 1.0, dfB = B - 1.0, dfAB = dfA * dfB, dfE = A * B * (R - 1.0);
        if (!(sse > 0) || !(dfE > 0)) return Status::Invalid;
        const double mse = sse / dfE;
        auto pval = [&](double ss, double df) {
            const double f = (ss / df) / mse;
            DistributionParams dp; dp.a = df; dp.b = dfE;
            double cdf = 0; std::string err;
            if (!distribution_cdf(DistributionKind::F, dp, f, cdf, err)) return 0.0;
            return std::clamp(1.0 - cdf, 0.0, 1.0);
        };
        auto padR = [](std::string text, std::size_t width) {
            if (text.size() < width) text.append(width - text.size(), ' ');
            return text;
        };
        FastOut out;
        out << "TWO-WAY ANOVA (" << A << " X " << B << " X " << R << ")\n"
            << padR("SOURCE", 8) << padR("SS", 8) << padR("DF", 4) << padR("MS", 8) << padR("F", 8) << "P\n";
        auto row = [&](const char *name, double ss, double df) {
            const double ms = ss / df;
            const double f = ms / mse;
            out << padR(name, 8) << padR(format_number(ss, 5), 8) << padR(format_number(df, 0), 4)
                << padR(format_number(ms, 5), 8) << padR(format_number(f, 5), 8) << format_number(pval(ss, df), 5) << "\n";
        };
        row("A", ssa, dfA); row("B", ssb, dfB); row("AB", ssab, dfAB);
        out << padR("ERR", 8) << padR(format_number(sse, 5), 8) << format_number(dfE, 0) << "\n"
            << padR("TOTAL", 8) << padR(format_number(ssa + ssb + ssab + sse, 5), 8) << format_number(A * B * R - 1.0, 0);
        tool_output_ = out.str();
        tool_conditions_ = "Two-way ANOVA with replication using List 1";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    const double *list1_data = stats_list_data(0);
    const unsigned list1_count = stats_list_size(0);
    if (cmd == "ztest" || cmd.substr(0, 6) == "ztest ") {
        if (list1_count < 2) return Status::Invalid;
        double mu0 = 0.0;
        if (cmd.size() > 6) { FastIn in{std::string(cmd.substr(6))}; if (!(in >> mu0)) return Status::Invalid; }
        auto s = statistics(list1_data, list1_count);
        if (!s.ok) return Status::Invalid;
        const double n = double(list1_count);
        const double se = std::sqrt(s.sample_variance / n);
        if (!(se > 0)) return Status::Invalid;
        const double z = (s.mean - mu0) / se;
        DistributionParams dp; dp.a = 0; dp.b = 1;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::Normal, dp, std::abs(z), cdf, err)) return Status::Invalid;
        const double p = std::clamp(2.0 * (1.0 - cdf), 0.0, 1.0);
        FastOut out;
        out << "Z TEST (two-tailed)\nMU0 = " << format_number(mu0, 8) << "  MEAN = " << format_number(s.mean, 8)
            << "\nSD = " << format_number(std::sqrt(s.sample_variance), 8) << "  N = " << list1_count
            << "\nZ = " << format_number(z, 8) << "  P = " << format_number(p, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Z-test using sample SD (normal approximation)";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "ttest" || cmd.substr(0, 6) == "ttest ") {
        if (list1_count < 2) return Status::Invalid;
        double mu0 = 0.0;
        if (cmd.size() > 6) { FastIn in{std::string(cmd.substr(6))}; if (!(in >> mu0)) return Status::Invalid; }
        auto s = statistics(list1_data, list1_count);
        if (!s.ok) return Status::Invalid;
        const double n = double(list1_count);
        const double se = std::sqrt(s.sample_variance / n);
        if (!(se > 0)) return Status::Invalid;
        const double t = (s.mean - mu0) / se;
        DistributionParams dp; dp.a = n - 1.0;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::StudentT, dp, std::abs(t), cdf, err)) return Status::Invalid;
        const double p = std::clamp(2.0 * (1.0 - cdf), 0.0, 1.0);
        FastOut out;
        out << "t TEST (two-tailed)\nMU0 = " << format_number(mu0, 8) << "  MEAN = " << format_number(s.mean, 8)
            << "\nSD = " << format_number(std::sqrt(s.sample_variance), 8) << "  N = " << list1_count
            << "  DF = " << list1_count - 1
            << "\nt = " << format_number(t, 8) << "  P = " << format_number(p, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Student-t test using sample variance";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "cint" || cmd.substr(0, 5) == "cint " || cmd.substr(0, 7) == "interval" ) {
        if (list1_count < 2) return Status::Invalid;
        double conf = 95.0;
        if (cmd.size() > 5) { FastIn in{std::string(cmd.substr(5))}; if (!(in >> conf)) return Status::Invalid; }
        if (conf <= 0 || conf >= 100) return Status::Invalid;
        auto s = statistics(list1_data, list1_count);
        if (!s.ok) return Status::Invalid;
        DistributionParams dp; dp.a = 0; dp.b = 1;
        double zc = 0; std::string err;
        if (!distribution_inv(DistributionKind::Normal, dp, 1.0 - (1.0 - conf / 100.0) / 2.0, zc, err)) return Status::Invalid;
        const double se = std::sqrt(s.sample_variance / double(list1_count));
        const double margin = zc * se;
        FastOut out;
        out << "CONFIDENCE INTERVAL " << format_number(conf, 4) << "%\nMEAN = " << format_number(s.mean, 8)
            << "\nMARGIN = " << format_number(margin, 8)
            << "\nLOWER = " << format_number(s.mean - margin, 8)
            << "\nUPPER = " << format_number(s.mean + margin, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Normal-approximation CI using sample SD";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    auto getList = [&](int listNo, const double *&ptr, unsigned &count) -> bool {
        if (listNo < 1 || listNo > kStatsListCount) return false;
        ptr = stats_list_data(listNo - 1);
        count = stats_list_size(listNo - 1);
        return true;
    };
    if (cmd == "ztest2" || cmd.substr(0, 7) == "ztest2 ") {
        const double *y = nullptr; unsigned ny = 0;
        if (list1_count < 2 || !getList(2, y, ny) || ny < 2) return Status::Invalid;
        double mu0 = 0.0;
        if (cmd.size() > 7) { FastIn in{std::string(cmd.substr(7))}; if (!(in >> mu0)) return Status::Invalid; }
        auto sx = statistics(list1_data, list1_count);
        auto sy = statistics(y, ny);
        if (!sx.ok || !sy.ok) return Status::Invalid;
        const double n1 = list1_count, n2 = ny;
        const double se = std::sqrt(sx.sample_variance / n1 + sy.sample_variance / n2);
        if (!(se > 0)) return Status::Invalid;
        const double z = (sx.mean - sy.mean - mu0) / se;
        DistributionParams dp; dp.a = 0; dp.b = 1;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::Normal, dp, std::abs(z), cdf, err)) return Status::Invalid;
        const double p = std::clamp(2.0 * (1.0 - cdf), 0.0, 1.0);
        FastOut out;
        out << "2-SAMPLE Z TEST (two-tailed)\nMU1-MU2 = " << format_number(mu0, 8)
            << "\nM1 = " << format_number(sx.mean, 8) << "  M2 = " << format_number(sy.mean, 8)
            << "\nN1 = " << list1_count << "  N2 = " << ny
            << "\nZ = " << format_number(z, 8) << "  P = " << format_number(p, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Two-sample Z-test using both sample SDs";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "zprop") {
        FastIn in{std::string(cmd.substr(5))};
        double x1 = 0, n1 = 0, x2 = 0, n2 = 0;
        if (!(in >> x1 >> n1 >> x2 >> n2) || n1 <= 0 || n2 <= 0 || x1 < 0 || x2 < 0 ||
            x1 > n1 || x2 > n2 || floor_calc(x1) != x1 || floor_calc(x2) != x2 ||
            floor_calc(n1) != n1 || floor_calc(n2) != n2)
            return Status::Invalid;
        const double p1 = x1 / n1, p2 = x2 / n2, pp = (x1 + x2) / (n1 + n2);
        const double se = std::sqrt(std::max(0.0, pp * (1.0 - pp) * (1.0 / n1 + 1.0 / n2)));
        if (!(se > 0)) return Status::Invalid;
        const double z = (p1 - p2) / se;
        DistributionParams dp; dp.a = 0; dp.b = 1;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::Normal, dp, std::abs(z), cdf, err)) return Status::Invalid;
        const double p = std::clamp(2.0 * (1.0 - cdf), 0.0, 1.0);
        FastOut out;
        out << "2-PROPORTION Z TEST (two-tailed)\nP1 = " << format_number(p1, 8) << "  P2 = " << format_number(p2, 8)
            << "\nX1 = " << static_cast<long long>(x1) << "  N1 = " << static_cast<long long>(n1)
            << "  X2 = " << static_cast<long long>(x2) << "  N2 = " << static_cast<long long>(n2)
            << "\nZ = " << format_number(z, 8) << "  P = " << format_number(p, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Pooled two-proportion Z-test";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "ttest2" || cmd.substr(0, 7) == "ttest2 ") {
        const double *y = nullptr; unsigned ny = 0;
        if (list1_count < 2 || !getList(2, y, ny) || ny < 2) return Status::Invalid;
        double mu0 = 0.0;
        if (cmd.size() > 7) { FastIn in{std::string(cmd.substr(7))}; if (!(in >> mu0)) return Status::Invalid; }
        auto sx = statistics(list1_data, list1_count);
        auto sy = statistics(y, ny);
        if (!sx.ok || !sy.ok) return Status::Invalid;
        const double n1 = list1_count, n2 = ny;
        const double df = n1 + n2 - 2;
        if (!(df > 0)) return Status::Invalid;
        const double sp2 = ((n1 - 1) * sx.sample_variance + (n2 - 1) * sy.sample_variance) / df;
        const double se = std::sqrt(sp2 * (1.0 / n1 + 1.0 / n2));
        if (!(se > 0)) return Status::Invalid;
        const double t = (sx.mean - sy.mean - mu0) / se;
        DistributionParams dp; dp.a = df;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::StudentT, dp, std::abs(t), cdf, err)) return Status::Invalid;
        const double p = std::clamp(2.0 * (1.0 - cdf), 0.0, 1.0);
        FastOut out;
        out << "2-SAMPLE t TEST (pooled, two-tailed)\nMU1-MU2 = " << format_number(mu0, 8)
            << "\nM1 = " << format_number(sx.mean, 8) << "  M2 = " << format_number(sy.mean, 8)
            << "\nN1 = " << list1_count << "  N2 = " << ny << "  DF = " << format_number(df, 0)
            << "\nPOOLED SD = " << format_number(std::sqrt(sp2), 8)
            << "\nt = " << format_number(t, 8) << "  P = " << format_number(p, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Two-sample t-test with pooled sample variance";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "ftest") {
        const double *y = nullptr; unsigned ny = 0;
        if (list1_count < 2 || !getList(2, y, ny) || ny < 2) return Status::Invalid;
        auto sx = statistics(list1_data, list1_count);
        auto sy = statistics(y, ny);
        if (!sx.ok || !sy.ok || !(sy.sample_variance > 0)) return Status::Invalid;
        const double f = sx.sample_variance / sy.sample_variance;
        const double df1 = list1_count - 1.0, df2 = ny - 1.0;
        DistributionParams dp; dp.a = df1; dp.b = df2;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::F, dp, f, cdf, err)) return Status::Invalid;
        const double p = std::clamp(2.0 * std::min(cdf, 1.0 - cdf), 0.0, 1.0);
        FastOut out;
        out << "2-SAMPLE F TEST (two-tailed)\nS1^2 = " << format_number(sx.sample_variance, 8)
            << "  S2^2 = " << format_number(sy.sample_variance, 8)
            << "\nDF1 = " << format_number(df1, 0) << "  DF2 = " << format_number(df2, 0)
            << "\nF = " << format_number(f, 8) << "  P = " << format_number(p, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Two-tailed F-test on sample variances";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "chigof") {
        const double *obs = nullptr; unsigned nobs = 0;
        if (!getList(1, obs, nobs) || nobs < 2) return Status::Invalid;
        double total = 0;
        for (unsigned i = 0; i < nobs; ++i) {
            if (!(obs[i] >= 0)) return Status::Invalid;
            total += obs[i];
        }
        if (!(total > 0)) return Status::Invalid;
        const double *exp = nullptr; unsigned nexp = 0;
        if (!getList(2, exp, nexp)) return Status::Invalid;
        const unsigned k = nobs;
        double chi2 = 0;
        for (unsigned i = 0; i < k; ++i) {
            const double e = (nexp == k) ? exp[i] : total / k;
            if (!(e > 0)) return Status::Invalid;
            const double d = obs[i] - e;
            chi2 += d * d / e;
        }
        const double df = double(k) - 1.0;
        DistributionParams dp; dp.a = df;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::ChiSquare, dp, chi2, cdf, err)) return Status::Invalid;
        const double p = std::clamp(1.0 - cdf, 0.0, 1.0);
        FastOut out;
        out << "CHI-SQUARE GOODNESS-OF-FIT\nCHI2 = " << format_number(chi2, 8)
            << "\nDF = " << format_number(df, 0) << "  P = " << format_number(p, 8)
            << "\nOBS = " << format_number(total, 8) << "  CELLS = " << k;
        tool_output_ = out.str();
        tool_conditions_ = "Chi-square GOF using List 2 expected values (or uniform)";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd.substr(0, 8) == "chi2way ") {
        FastIn in{std::string(cmd.substr(8))};
        int rows = 0, cols = 0;
        if (!(in >> rows >> cols) || rows < 2 || cols < 2 || rows > 10 || cols > 10) return Status::Invalid;
        std::vector<double> obs(static_cast<std::size_t>(rows * cols));
        double total = 0;
        for (int r = 0; r < rows; ++r)
            for (int c = 0; c < cols; ++c) {
                double v = 0;
                if (!(in >> v) || v < 0) return Status::Invalid;
                obs[static_cast<std::size_t>(r * cols + c)] = v;
                total += v;
            }
        if (!(total > 0)) return Status::Invalid;
        std::vector<double> rowSum(static_cast<std::size_t>(rows), 0), colSum(static_cast<std::size_t>(cols), 0);
        for (int r = 0; r < rows; ++r)
            for (int c = 0; c < cols; ++c) {
                const double v = obs[static_cast<std::size_t>(r * cols + c)];
                rowSum[static_cast<std::size_t>(r)] += v;
                colSum[static_cast<std::size_t>(c)] += v;
            }
        double chi2 = 0;
        for (int r = 0; r < rows; ++r)
            for (int c = 0; c < cols; ++c) {
                const double e = rowSum[static_cast<std::size_t>(r)] * colSum[static_cast<std::size_t>(c)] / total;
                if (!(e > 0)) return Status::Invalid;
                const double d = obs[static_cast<std::size_t>(r * cols + c)] - e;
                chi2 += d * d / e;
            }
        const double df = double((rows - 1) * (cols - 1));
        DistributionParams dp; dp.a = df;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::ChiSquare, dp, chi2, cdf, err)) return Status::Invalid;
        const double p = std::clamp(1.0 - cdf, 0.0, 1.0);
        FastOut out;
        out << "CHI-SQUARE TWO-WAY TEST\nCHI2 = " << format_number(chi2, 8)
            << "\nDF = " << format_number(df, 0) << "  P = " << format_number(p, 8)
            << "\nTABLE " << rows << " X " << cols << "  TOTAL = " << format_number(total, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Chi-square independence test (expected = row*col/total)";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd.substr(0, 6) == "anova1") {
        FastIn in{std::string(cmd.substr(6))};
        int k = 2;
        if (cmd.size() > 6) { if (!(in >> k)) return Status::Invalid; }
        if (k < 2 || k > 6) return Status::Invalid;
        double grandSum = 0;
        int totalN = 0;
        std::array<double, 6> counts{}, sums{}, sumSquares{};
        for (int g = 1; g <= k; ++g) {
            const double *ptr = nullptr; unsigned cnt = 0;
            if (!getList(g, ptr, cnt) || cnt < 1) return Status::Invalid;
            for (unsigned j = 0; j < cnt; ++j) {
                sums[static_cast<std::size_t>(g - 1)] += ptr[j];
                sumSquares[static_cast<std::size_t>(g - 1)] += ptr[j] * ptr[j];
                grandSum += ptr[j];
            }
            counts[static_cast<std::size_t>(g - 1)] = cnt;
            totalN += int(cnt);
        }
        if (totalN <= k) return Status::Invalid;
        const double grandMean = grandSum / totalN;
        double ssb = 0, ssw = 0;
        for (int g = 0; g < k; ++g) {
            const double mean = sums[static_cast<std::size_t>(g)] / counts[static_cast<std::size_t>(g)];
            ssb += counts[static_cast<std::size_t>(g)] * (mean - grandMean) * (mean - grandMean);
            ssw += sumSquares[static_cast<std::size_t>(g)] - counts[static_cast<std::size_t>(g)] * mean * mean;
        }
        const double dfB = k - 1.0, dfW = totalN - k;
        const double msb = ssb / dfB, msw = ssw / dfW;
        if (!(msw > 0)) return Status::Invalid;
        const double f = msb / msw;
        DistributionParams dp; dp.a = dfB; dp.b = dfW;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::F, dp, f, cdf, err)) return Status::Invalid;
        const double p = std::clamp(1.0 - cdf, 0.0, 1.0);
        auto padR = [](std::string text, std::size_t width) {
            if (text.size() < width) text.append(width - text.size(), ' ');
            return text;
        };
        FastOut out;
        out << "ONE-WAY ANOVA (" << k << " LISTS)\n"
            << padR("SOURCE", 9) << padR("SS", 9) << padR("DF", 5) << padR("MS", 9) << padR("F", 9) << "P\n"
            << padR("BETWEEN", 9) << padR(format_number(ssb, 6), 9) << padR(format_number(dfB, 0), 5)
            << padR(format_number(msb, 6), 9) << padR(format_number(f, 6), 9) << format_number(p, 6) << "\n"
            << padR("WITHIN", 9) << padR(format_number(ssw, 6), 9) << padR(format_number(dfW, 0), 5)
            << padR(format_number(msw, 6), 9) << "\n"
            << padR("TOTAL", 9) << padR(format_number(ssb + ssw, 6), 9) << format_number(totalN - 1, 0);
        tool_output_ = out.str();
        tool_conditions_ = "One-way ANOVA using Lists 1..k";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "linttest") {
        const double *y = nullptr; unsigned ny = 0;
        if (list1_count < 3 || !getList(2, y, ny) || ny != list1_count) return Status::Invalid;
        bool cok = false;
        const double r = correlation_coefficient(list1_data, y, list1_count, cok);
        if (!cok || std::abs(r) >= 1.0 - 1e-15) return Status::Invalid;
        const double n = double(list1_count);
        const double t = r * std::sqrt((n - 2.0) / (1.0 - r * r));
        DistributionParams dp; dp.a = n - 2.0;
        double cdf = 0; std::string err;
        if (!distribution_cdf(DistributionKind::StudentT, dp, std::abs(t), cdf, err)) return Status::Invalid;
        const double p = std::clamp(2.0 * (1.0 - cdf), 0.0, 1.0);
        FastOut out;
        out << "LINEAR REGRESSION t TEST\nN = " << list1_count << "  DF = " << format_number(n - 2.0, 0)
            << "\nR = " << format_number(r, 8) << "  R2 = " << format_number(r * r, 8)
            << "\nt = " << format_number(t, 8) << "  P = " << format_number(p, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Linear regression t-test (two-tailed, List 1 X / List 2 Y)";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "tint" || cmd.substr(0, 5) == "tint ") {
        if (list1_count < 2) return Status::Invalid;
        double conf = 95.0;
        if (cmd.size() > 5) { FastIn in{std::string(cmd.substr(5))}; if (!(in >> conf)) return Status::Invalid; }
        if (conf <= 0 || conf >= 100) return Status::Invalid;
        auto s = statistics(list1_data, list1_count);
        if (!s.ok) return Status::Invalid;
        const double n = double(list1_count);
        DistributionParams dp; dp.a = n - 1.0;
        double tcrit = 0; std::string err;
        if (!distribution_inv(DistributionKind::StudentT, dp, 1.0 - (1.0 - conf / 100.0) / 2.0, tcrit, err))
            return Status::Invalid;
        const double se = std::sqrt(s.sample_variance / n);
        const double margin = tcrit * se;
        FastOut out;
        out << "t CONFIDENCE INTERVAL " << format_number(conf, 4) << "%\nMEAN = " << format_number(s.mean, 8)
            << "\nDF = " << format_number(n - 1.0, 0) << "  t* = " << format_number(tcrit, 8)
            << "\nLOWER = " << format_number(s.mean - margin, 8)
            << "\nUPPER = " << format_number(s.mean + margin, 8);
        tool_output_ = out.str();
        tool_conditions_ = "Student-t confidence interval using sample SD";
        stats_tab_ = 3; page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "stats 2var" || cmd.substr(0, 11) == "stats 2var ") {
        const unsigned n = std::min(stats_list_size(stats_x_list_), stats_list_size(stats_y_list_));
        if (n < 2) return Status::Invalid;
        int model = 0;
        if (cmd.size() > 11) { FastIn in{std::string(cmd.substr(11))}; in >> model; }
        static constexpr RegressionModel models[] = {
            RegressionModel::Linear, RegressionModel::Quadratic, RegressionModel::Logarithmic,
            RegressionModel::Exponential, RegressionModel::Power, RegressionModel::Cubic,
            RegressionModel::Quartic, RegressionModel::MedMed, RegressionModel::Sinusoidal,
            RegressionModel::Logistic, RegressionModel::ExponentialBase};
        model = std::clamp(model, 0, 10);
        stats_reg_model_ = model;
        const double *xs = stats_list_data(stats_x_list_);
        const double *ys = stats_list_data(stats_y_list_);
        auto tw = two_variable_summary(xs, ys, n);
        auto reg = regression_fit(models[model], xs, ys, n);
        FastOut out;
        if (tw.ok) {
            out << "MEAN X " << format_number(tw.meanX, 7) << "  MEAN Y " << format_number(tw.meanY, 7)
                << "\nVAR X " << format_number(tw.varX, 7) << "  VAR Y " << format_number(tw.varY, 7)
                << "\nCOV " << format_number(tw.cov, 7) << "\n";
        } else out << tw.error << "\n";
        if (reg.ok) out << "MODEL " << reg.equation << "\nR = " << format_number(reg.r, 8) << "  R2 = " << format_number(reg.r2, 8);
        else out << reg.error;
        tool_output_ = out.str();
        tool_conditions_ = "2-variable summary + regression model " + std::to_string(model) + " (sample statistics)";
        stats_tab_ = 3;
        page_ = Page::Statistics;
        return reg.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 5) == "poly ") {
        FastIn in{std::string(cmd.substr(5))};
        std::vector<double> coeffs; double c = 0;
        while (in >> c) coeffs.push_back(c);
        if (coeffs.size() < 2) return Status::Invalid;
        auto pr = solve_polynomial(coeffs);
        if (pr.ok) {
            FastOut out;
            for (std::size_t i = 0; i < pr.roots.size(); ++i) {
                out << "X" << (i + 1) << " = " << format_complex(pr.roots[i], precision_, number_format_);
                if (i + 1 < pr.roots.size()) out << "\n";
            }
            tool_output_ = out.str();
            tool_conditions_ = "Degree " + std::to_string(pr.degree) + " polynomial roots (numeric double precision)";
        } else { tool_output_ = pr.error; tool_conditions_.clear(); }
        eq_tab_ = 3; eq_mode_ = 1;
        page_ = Page::Equations; modal_open_ = false;
        return pr.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 6) == "simul ") {
        FastIn in{std::string(cmd.substr(6))};
        int n = 0; if (!(in >> n) || n < 1 || n > 6) return Status::Invalid;
        std::vector<std::vector<double>> aug(static_cast<std::size_t>(n), std::vector<double>(static_cast<std::size_t>(n + 1)));
        for (int r = 0; r < n; ++r) for (int c = 0; c <= n; ++c) {
            if (!(in >> aug[static_cast<std::size_t>(r)][static_cast<std::size_t>(c)])) return Status::Invalid;
        }
        auto lr = solve_linear_system(aug);
        FastOut out;
        if (lr.ok) {
            static const char names[] = "XYZWUV";
            for (int i = 0; i < lr.n; ++i) {
                out << names[std::clamp(i, 0, 5)] << " = " << format_number(lr.solution[static_cast<std::size_t>(i)], 10);
                if (i + 1 < lr.n) out << "\n";
            }
            tool_output_ = out.str();
            tool_conditions_ = "Gaussian elimination with scaled partial pivoting";
        } else { tool_output_ = lr.error; tool_conditions_.clear(); }
        eq_tab_ = 3; eq_mode_ = 0;
        page_ = Page::Equations; modal_open_ = false;
        return lr.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 12) == "discriminant") {
        auto source = cmd.size() > 13 ? std::string(cmd.substr(13)) : expr_;
        auto r = evaluate(source);
        if (!r) return Status::Invalid;
        const double d = r.value;
        result_ = format_number(d, precision_, number_format_);
        if (d >= 0) message_ = "Discriminant >= 0: two real roots";
        else message_ = "Discriminant < 0: complex conjugate roots";
        page_ = Page::Home; return Status::Ok;
    }
    if (cmd.substr(0, 10) == "date diff ") {
        FastIn in{std::string(cmd.substr(10))};
        int y1, m1, d1, y2, m2, d2;
        if (!(in >> y1 >> m1 >> d1 >> y2 >> m2 >> d2)) return Status::Invalid;
        auto dr = days_between(y1, m1, d1, y2, m2, d2);
        if (!dr.ok) return Status::Invalid;
        fin_result_ = "DAYS = " + std::to_string(dr.days);
        return Status::Ok;
    }
    if (cmd == "regression" || cmd == "help text") return Status::Invalid;
    return Status::Invalid;
}

// ====================== modal rendering ======================
void Application::render_modal(Framebuffer &f) {
    // Keep the active mode indicators visible above the modal.
    checker_scrim(f, 0, kStatusH, kWidth, kHeight - kStatusH, 8);
    if (page_ == Page::Settings) {
        const int x = 30, y = 74, w = 794, h = 378;
        popup_frame(f, x, y, w, h, "Settings");
        auto row_data = [&](int i, std::string &label, std::string &value, int &toggle, bool &sub) {
            toggle = -1; sub = false;
            switch (i) {
            case 0: label = "Angle Mode"; value = fmt_result_angle(env_); break;
            case 1: label = "Display Format"; value = number_format_ == NumberFormat::General ? "General" : number_format_ == NumberFormat::Scientific ? "Scientific" : "Engineering"; break;
            case 2: label = "Sig. Figures"; value = std::to_string(precision_); break;
            case 3: label = "Exact Mode"; value = exam_guard_ ? "Locked" : (exact_mode_ ? "On" : "Off"); toggle = exact_mode_ ? 1 : 0; break;
            case 4: label = "Save Session"; value = ""; sub = true; break;
            case 5: label = "Reset All"; value = ""; sub = true; break;
            case 6: label = "Get Started"; value = "Setup wizard"; sub = true; break;
            case 7: label = "Auto Power Off"; value = std::to_string(auto_power_off_) + " min"; break;
            case 8: label = "Backlight"; value = backlight_ == 30 ? "30 sec" : backlight_ == 60 ? "1 min" : "3 min"; break;
            case 9: label = "Brightness"; value = std::to_string(brightness_) + "%"; break;
            case 10: label = "Complex Mode"; value = complex_mode_ == 0 ? "Real" : complex_mode_ == 1 ? "a+bi" : "Polar"; break;
            case 11: label = "FORMAT Key"; value = format_key_menu_ ? "Menu" : "Toggle"; toggle = format_key_menu_ ? 1 : 0; break;
            case 12: label = "Show Option Numbers"; value = show_option_numbers_ ? "On" : "Off"; toggle = show_option_numbers_ ? 1 : 0; break;
            case 13: label = "Country"; value = country_; break;
            case 14: label = "Language"; value = language_; break;
            case 15: label = "Battery Type"; value = battery_type_ ? "Ni-MH" : "Alkaline"; break;
            case appearance_setting_: label = "Appearance"; value = dark_theme_ ? "Dark" : "Light"; break;
            default: label = exam_confirmed_ ? "Exam Lock Active" : exam_armed_ ? "Confirm Exam Lock" : "Start Exam Lock"; value = exam_confirmed_ ? (exam_led_healthy_ ? "Active" : "Indicator offline") : ""; sub = !exam_confirmed_; break;
            }
        };
        for (int i = 0; i < settings_count_; ++i) {
            const int col = i / 9, row = i % 9;
            const int cx = x + 14 + col * 384;
            const int cy = y + 48 + row * 33;
            std::string label, value; int toggle = -1; bool sub = false;
            row_data(i, label, value, toggle, sub);
            option_row(f, cx, cy, 372, 32, i + 1, label, value, i == settings_selected_, sub, toggle, 2);
        }
        hint_line(f, x + 16, y + h - 22, "Up / Down   Select      Left / Right   Change      Back   Close", muted());
    } else if (page_ == Page::Tools) {
        const int x = 96, y = 84, w = 662, h = 348;
        popup_frame(f, x, y, w, h, "Tools");
        const int count = tool_count_for(tools_origin_);
        if (tool_field_ >= 0) {
            const char *label = tool_label_for(tools_origin_, tool_selected_);
            f.text(x + 24, y + 54, label, blue(), 2, false);
            const char *prompt = tool_prompt_for(tools_origin_, tool_selected_, tool_field_);
            f.text(x + 24, y + 100, prompt && *prompt ? prompt : "ENTER VALUE", muted(), 2, false);
            rounded_rect(f, x + 24, y + 132, w - 48, 48, 5, paper(), true, muted());
            text_clipped(f, x + 36, y + 146, tool_entry_.empty() ? "_" : (tool_entry_ + "_"), 90, ink(), 2);
            hint_line(f, x + 24, y + 214, "OK/=: next or run   AC: clear field   DEL: delete   HOME: cancel", muted());
            text_clipped(f, x + 24, y + 246, message_, 90, muted(), 2);
        } else {
            const int visible = 8;
            const int begin = std::clamp(tool_selected_ - 3, 0, std::max(0, count - visible));
            for (int i = begin; i < count && i < begin + visible; ++i) {
                const int ry = y + 52 + (i - begin) * 34;
                std::string name = tool_label_for(tools_origin_, i);
                if (name == "FUNCTIONS / SYMBOLS") name = "Functions and symbols";
                else if (name == "VARIABLES / STORE / RECALL") name = "Store or recall variables";
                else if (name == "UNDO") name = "Undo";
                else if (name == "REDO") name = "Redo";
                else if (name == "LEAVE NESTED GROUP") name = "Leave nested group";
                else if (name == "SAVE SESSION") name = "Save session";
                else if (name == "PRIME FACTORIZATION") name = "Prime factorization";
                else if (name == "UNIT CONVERTER") name = "Unit converter";
                option_row(f, x + 16, ry, w - 32, 32, i + 1, name, "",
                           i == tool_selected_, false, -1, 2);
            }
            hint_line(f, x + 18, y + h - 22, "Up / Down   Select      OK   Open      Home   Return", muted());
        }
    } else if (page_ == Page::Variables) {
        const int x = 96, y = 82, w = 662, h = 356;
        const char *titles[] = {"Memory / Variables", "Memory / Main Memory", "Memory / Storage Memory"};
        popup_frame(f, x, y, w, h, titles[std::clamp(memory_tab_, 0, 2)]);
        if (memory_tab_ == 0) {
            const int visible = 8;
            const int begin = std::clamp(variable_selected_ - 3, 0, 26 - visible);
            for (int i = begin; i < begin + visible; ++i) {
                const int ry = y + 52 + (i - begin) * 32;
                const std::string value = std::string(1, char('A' + i)) + " = " +
                    (exact_variables_[static_cast<size_t>(i)].empty() ? format_number(env_.variables[static_cast<size_t>(i)])
                                                                      : exact_variables_[static_cast<size_t>(i)]);
                const bool sel = i == variable_selected_;
                if (sel) f.rect(x + 16, ry, w - 32, 30, bar());
                badge(f, x + 26, ry + 5, i + 10, sel);
                text_clipped(f, x + 58, ry + 6, value, 72, sel ? kWhite : ink(), 2);
            }
            hint_line(f, x + 18, y + h - 34, store_pending_ ? "STO then OK: store ANS  BACK: cancel" :
                      "UP/DN select  OK insert  STO store  SHIFT+LR Main/Storage", muted());
        } else if (memory_tab_ == 1) {
            f.text(x + 22, y + 52, "MAIN MEMORY GROUPS", blue(), 2, false);
            int sheetCount = 0; for (int i = 0; i < sheet_cell_count_; ++i) if (!sheet_cells_[static_cast<std::size_t>(i)].raw.empty()) ++sheetCount;
            std::string groups[8][2] = {
                {"ALPHA MEM", "26 variables"},
                {"HISTORY", std::to_string(history_count_) + " / 32 records"},
                {"Y=DATA / GRAPH", "4 functions"},
                {"LIST DATA", std::to_string(stats_list_size(0)) + " items in List 1"},
                {"S-SHEET", std::to_string(sheetCount) + " / " + std::to_string(kSheetMaxCells) + " cells  " + sheet_name_},
                {"PYTHON", std::to_string(py_script_.size()) + " bytes / 8192"},
                {"STORAGE MEMORY", std::to_string(storage_count_) + " / 12 files  " + std::to_string(storage_used_bytes()) + " B"},
                {"SETUP / EXAM", std::string("angle ") + (env_.degrees ? "DEG" : env_.gradian ? "GRA" : "RAD") + (exam_confirmed_ ? "  LOCK" : "  normal")},
            };
            memory_group_selected_ = std::clamp(memory_group_selected_, 0, 7);
            for (int i = 0; i < 8; ++i) {
                const int ry = y + 78 + i * 25;
                const bool sel = i == memory_group_selected_;
                if (sel) f.rect(x + 16, ry, w - 32, 23, bar());
                option_row(f, x + 16, ry, w - 32, 22, i + 1, groups[i][0], groups[i][1], sel, false, -1, 1);
            }
            text_clipped(f, x + 22, y + 296, (storage_message_.empty() ? std::string("Group summary updates live with app data.") : storage_message_).c_str(),
                         76, accent(), 1);
            hint_line(f, x + 18, y + h - 34, "UP/DN group  STORE: backup  SHIFT+LR Variables/Storage  HOME return", muted());
        } else {
            f.text(x + 22, y + 52, ("STORAGE MEMORY  " + std::to_string(storage_count_) + "/12  " +
                                    std::to_string(storage_used_bytes()) + "/" + std::to_string(kStorageContentBudget) + " B").c_str(),
                   blue(), 2, false);
            if (storage_count_ == 0) {
                f.text(x + 24, y + 128, "NO FILES", ink(), 2, false);
                hint_line(f, x + 24, y + 160, "STORE: create BACKUP.G4M  /  Spreadsheet TOOLS save CSV or SHEET", muted());
                hint_line(f, x + 24, y + 182, "Python can load/save files through Memory storage.", muted());
            } else {
                storage_selected_ = std::clamp(storage_selected_, 0, storage_count_ - 1);
                const int visible = 8;
                const int begin = std::clamp(storage_selected_ - 3, 0, std::max(0, storage_count_ - visible));
                for (int i = begin; i < storage_count_ && i < begin + visible; ++i) {
                    const auto &file = storage_files_[static_cast<std::size_t>(i)];
                    const int ry = y + 82 + (i - begin) * 26;
                    const bool sel = i == storage_selected_;
                    if (sel) f.rect(x + 16, ry, w - 32, 24, bar());
                    badge(f, x + 24, ry + 2, i + 1, sel);
                    const std::string label = file.name + (file.kind == "DIR" ? "/" : "");
                    text_clipped(f, x + 54, ry + 4, label, 28, sel ? kWhite : ink(), 2);
                    const std::string meta = (file.kind == "DIR" ? std::string("FOLDER") : file.kind) + "  " +
                                             std::to_string(file.content.size()) + " B";
                    text_right(f, x + w - 24, ry + 5, meta, sel ? kWhite : blue(), 1);
                }
            }
            text_clipped(f, x + 22, y + 296, (storage_message_.empty() ? std::string("BACKUP.G4M stores core calculator data.") : storage_message_).c_str(),
                         78, accent(), 1);
            hint_line(f, x + 18, y + h - 34, "UP/DN file  OK load  DEL delete  STORE backup  SHIFT+LR tabs", muted());
        }
    } else if (page_ == Page::FormatMenu) {
        const int x = 194, y = 96, w = 466, h = 344;
        popup_frame(f, x, y, w, h, "Format");
        const char *items[] = {"Standard / Decimal (Auto)", "Decimal", "Mixed Fraction", "Improper Fraction",
                               "Sexagesimal (DMS)", "Engineering", "Reverse Engineering"};
        for (int i = 0; i < 7; ++i) {
            const int ry = y + 54 + i * 34;
            option_row(f, x + 16, ry, w - 32, 32, i + 1, items[i], i == format_view_ ? "ACTIVE" : "",
                       i == format_menu_selected_, false, -1, 2);
        }
        hint_line(f, x + 18, y + h - 22, "OK/1-7: apply  UP/DN: select  BACK: close", muted());
    } else if (page_ == Page::CellFormat) {
        const int x = 176, y = 82, w = 502, h = 362;
        popup_frame(f, x, y, w, h, "Format Cells");
        const std::string target = cell_ref_name(sheet_sel_r1_, sheet_sel_c1_) + ":" +
                                   cell_ref_name(sheet_sel_r2_, sheet_sel_c2_);
        f.text(x + 22, y + 46, ("TARGET " + target).c_str(), muted(), 2, false);
        static const char *alignNames[4] = {"Auto", "Left", "Center", "Right"};
        static const char *numNames[4] = {"General", "Fixed 2", "Fixed 4", "Percent"};
        const int fill = ((cell_format_fill_ % 10) + 10) % 10;
        const int fg = std::clamp(cell_format_fg_, 1, 9);
        const int align = std::clamp(cell_format_align_, 0, 3);
        const int num = std::clamp(cell_format_num_, 0, 3);
        const char *labels[5] = {"Fill Color", "Text Color", "Alignment", "Number Format", "Reset Format"};
        for (int i = 0; i < 5; ++i) {
            const int ry = y + 82 + i * 38;
            std::string value;
            if (i == 0) value = kSheetColorNames[fill];
            else if (i == 1) value = kSheetColorNames[fg];
            else if (i == 2) value = alignNames[align];
            else if (i == 3) value = numNames[num];
            else value = "Default";
            option_row(f, x + 16, ry, w - 32, 34, i + 1, labels[i], value,
                       i == cell_format_row_, false, -1, 2);
            if (i <= 1) {
                const int sw = i == 0 ? fill : fg;
                const int sx = x + w - 140, sy = ry + 7;
                f.rect(sx, sy, 24, 20, i == cell_format_row_ ? kWhite : bar());
                f.rect(sx + 2, sy + 2, 20, 16, kSheetPalette[sw]);
            }
        }
        f.line(x + 20, y + 288, x + w - 20, y + 288, gray());
        text_clipped(f, x + 24, y + 300, "Palette: White Black Blue Red Green Magenta Cyan Yellow Orange Gray", 72, muted(), 1);
        hint_line(f, x + 22, y + h - 22, "LEFT/RIGHT change  OK/EXACT apply  BACK cancel 1-5 row", muted());
    } else if (page_ == Page::GetStarted) {
        const int x = 190, y = 72, w = 474, h = 382;
        if (wizard_active_) {
            popup_frame(f, x, y, w, h, "Initial Setup");
            const char *steps[] = {"Language", "Country", "Brightness", "Power Properties", "Battery Settings"};
            f.text(x + 22, y + 52, ("STEP " + std::to_string(wizard_step_ + 1) + " / 5").c_str(), muted(), 2, false);
            f.text(x + 22, y + 88, steps[std::clamp(wizard_step_, 0, 4)], blue(), 3, false);
            std::string value;
            if (wizard_step_ == 0) value = language_;
            else if (wizard_step_ == 1) value = country_;
            else if (wizard_step_ == 2) value = std::to_string(brightness_) + "%";
            else if (wizard_step_ == 3) value = std::to_string(auto_power_off_) + " min auto power off";
            else value = battery_type_ ? "Ni-MH" : "Alkaline";
            option_row(f, x + 22, y + 152, w - 44, 44, 1, "VALUE", value, true, false, -1, 2);
            for (int i = 0; i < 5; ++i)
                circle(f, x + 32 + i * 22, y + 232, 6, i <= wizard_step_ ? blue() : gray(), true);
            hint_line(f, x + 22, y + 286, "LEFT/RIGHT: change value   OK: next   BACK: previous", muted());
            hint_line(f, x + 22, y + 314, "Language/Country/Brightness/Power/Battery are stored locally.", muted());
            hint_line(f, x + 22, y + 342, wizard_step_ == 4 ? "Press OK to finish setup." : "Press OK to continue.", blue());
            return;
        }
        popup_frame(f, x, y, w, h, "Get Started");
        // Decorative QR-like matrix (not a real QR payload; UI placeholder).
        const int qx = x + 28, qy = y + 56, cell = 6, n = 21;
        for (int r = 0; r < n; ++r)
            for (int c = 0; c < n; ++c) {
                bool dark = ((r * 7 + c * 13 + r * c) % 5) < 2;
                if ((r < 7 && c < 7) || (r < 7 && c >= n - 7) || (r >= n - 7 && c < 7)) {
                    const int rr = r < 7 ? r : r - (n - 7);
                    const int cc = c < 7 ? c : c - (n - 7);
                    const int rr2 = r >= n - 7 ? r - (n - 7) : r;
                    const bool border = rr2 == 0 || rr2 == 6 || cc == 0 || cc == 6;
                    const bool inner = rr2 >= 2 && rr2 <= 4 && cc >= 2 && cc <= 4;
                    dark = border || inner;
                    (void)rr;
                }
                if (dark) f.rect(qx + c * cell, qy + r * cell, cell, cell, ink());
                else f.rect(qx + c * cell, qy + r * cell, cell, cell, paper());
            }
        f.text(qx + 150, y + 60, "pop!calc", blue(), 3, false);
        f.text(qx + 150, y + 104, "GET STARTED", ink(), 2, false);
        f.text(qx + 150, y + 136, "OS 2.20.0202 / PC-876", muted(), 2, false);
        f.text(qx + 150, y + 166, "Calculator ID", muted(), 2, false);
        f.text(qx + 150, y + 190, "PC-8760-2026", blue(), 2, false);
        f.text(qx + 150, y + 226, "Quick guide + shortcuts", muted(), 2, false);
        option_row(f, x + 22, y + 288, w - 44, 34, 1, "Brightness", std::to_string(brightness_) + "%", false, false, -1, 2);
        f.rect(x + 220, y + 298, 180, 12, divider());
        f.rect(x + 220, y + 298, (180 * brightness_) / 100, 12, blue());
        hint_line(f, x + 22, y + 342, "LEFT/RIGHT: brightness   BACK/OK: close", muted());
        return;
    } else if (page_ == Page::Help) {
        const int x = 122, y = 82, w = 610, h = 356;
        popup_frame(f, x, y, w, h, "Key Help / Shortcuts");
        const char *lines[] = {
            "HOME: Calculate / top screen",
            "SHIFT+HOME: Main Menu anywhere",
            "Hold HOME: Main Menu any page",
            "TOOLS: contextual actions",
            "SETTINGS: modal (1-9/A-H rows)",
            "SHIFT+LEFT/RIGHT: prev/next tab",
            "UP/DOWN (empty input): history",
            "OK recalls history; EXE copies",
            "FORMAT: exact/decimal toggle",
            "SHIFT+FORMAT: format menu",
            "CATALOG: ALPHA search, OK insert",
            "Camera/Photos: pop!calc hardware",
            "BACK/AC: cancel/clear; OK=confirm",
            "1-9: numbered options directly",
            "TOOLS: units, factor, vector, wizard",
        };
        int y0 = y + 48;
        for (const char *ln : lines) {
            text_clipped(f, x + 22, y0, ln, 48, ink(), 2);
            y0 += 20;
        }
        hint_line(f, x + 22, y + h - 22, "OK / BACK: close   TOOLS: contextual actions", muted());
    } else if (page_ == Page::Converter) {
        const int x = 156, y = 88, w = 542, h = 364;
        popup_frame(f, x, y, w, h, "Unit Converter");
        const int cats = std::max(1, unit_category_count());
        unit_cat_ = std::clamp(unit_cat_, 0, cats - 1);
        const int ucount = std::max(1, unit_count(unit_cat_));
        if (unit_from_ >= ucount) unit_from_ = 0;
        if (unit_to_ >= ucount) unit_to_ = 0;
        const auto &uf = unit_at(unit_cat_, unit_from_);
        const auto &ut = unit_at(unit_cat_, unit_to_);
        option_row(f, x + 20, y + 52, w - 40, 34, 1, "Category", unit_category_name(unit_cat_), unit_field_ == 1, true, -1, 2);
        option_row(f, x + 20, y + 90, w - 40, 34, 2, "From", uf.id ? uf.id : uf.name, unit_field_ == 2, true, -1, 2);
        option_row(f, x + 20, y + 128, w - 40, 34, 3, "To", ut.id ? ut.id : ut.name, unit_field_ == 3, true, -1, 2);
        option_row(f, x + 20, y + 166, w - 40, 34, 4, "Value", unit_entry_ + "_", unit_field_ == 0, false, -1, 2);
        f.line(x + 20, y + 216, x + w - 20, y + 216, gray());
        text_clipped(f, x + 24, y + 230, ("= " + (unit_result_.empty() ? "PRESS OK / = TO CONVERT" : unit_result_)).c_str(),
                     70, blue(), 2);
        text_clipped(f, x + 24, y + 270, (std::string(uf.name) + " -> " + ut.name).c_str(), 70, muted(), 1);
        text_clipped(f, x + 24, y + 292, "12 categories: length/mass/temp/time/speed/area/volume/energy/pressure/power/angle/data", 70, muted(), 1);
        hint_line(f, x + 22, y + h - 20, "UP/DN field  LEFT/RIGHT change  type value  OK/EXACT convert  DEL back  BACK close", muted());
    } else if (page_ == Page::Vector) {
        const int x = 156, y = 86, w = 542, h = 368;
        popup_frame(f, x, y, w, h, "Vector Calculator");
        const char *names[6] = {"Vct A  x", "Vct A  y", "Vct A  z", "Vct B  x", "Vct B  y", "Vct B  z"};
        for (int i = 0; i < 6; ++i) {
            char buf[32];
            const double v = i < 3 ? vct_a_[static_cast<size_t>(i)] : vct_b_[static_cast<size_t>(i - 3)];
            std::snprintf(buf, sizeof buf, "%g", v);
            option_row(f, x + 20, y + 48 + i * 34, w - 40, 32, i + 1, names[i], buf,
                       i == vector_field_, false, -1, 2);
        }
        text_clipped(f, x + 24, y + 262, ("ENTRY: " + expr_ + "_").c_str(), 66, blue(), 2);
        f.line(x + 20, y + 292, x + w - 20, y + 292, gray());
        text_clipped(f, x + 24, y + 302, ("RESULT: " + (vector_result_.empty() ? "use TOOLS (dot/cross/angle/norm)" : vector_result_)).c_str(),
                     66, ink(), 2);
        hint_line(f, x + 22, y + h - 22, "UP/DN field  type value + OK  DEL delete  TOOLS ops  BACK close", muted());
    }
}

// ====================== new app page rendering ======================
// Evaluate only the visible window when the input changes. Rendering never
// walks a full statistics list, and no output overwrites the user's samples.
Status Application::distribution_page() {
    const auto kind = distribution_kind_from_index(dist_kind_);
    const auto params = dist_params_native(dist_kind_,dist_params_);
    const int count = dist_source_ ? int(stats_list_size(dist_source_-1)) : 1;
    if (!count) {
        dist_result_ = "List is empty. Add values in Statistics.";
        return Status::Invalid;
    }
    dist_first_=std::clamp(dist_first_,0,std::max(0,count-1));
    FastOut out;
    bool ok=true;
    for (int row=dist_first_; row<std::min(count,dist_first_+7); ++row) {
        double x = dist_source_ ? stats_list_value(dist_source_-1,row) : dist_x_;
        double result=0, lower=0;
        std::string error;
        const double below = dist_kind_>=4 ? std::ceil(x)-1 : x;
        bool valid=false;
        switch (dist_tail_) {
        case 0: valid=distribution_pdf(kind,params,x,result,error); break;
        case 1: valid=distribution_cdf(kind,params,x,result,error); break;
        case 2:
            valid=distribution_cdf(kind,params,below,lower,error);
            result=1-lower;
            break;
        case 3:
            valid=x<=dist_upper_ && distribution_cdf(kind,params,below,lower,error)
                && distribution_cdf(kind,params,dist_upper_,result,error);
            result=std::max(0.0,result-lower);
            break;
        case 4: valid=distribution_inv(kind,params,x,result,error); break;
        }
        if (!valid || !std::isfinite(result)) { valid=false; ok=false; }
        out << (row+1) << "    " << format_number(x,10) << "    =    "
            << (valid ? format_number(result,12) : error.empty() ? "Invalid bounds" : error) << "\n";
    }
    dist_result_=out.str();
    return ok ? Status::Ok : Status::Invalid;
}

void Application::render_extra_page(Framebuffer &f) {
    if (page_ == Page::Spreadsheet) {
        if (sheet_tab_ == 0) {
            const int x0 = 24, y0 = 100, rowHdr = 48, cw = 96, rh = 32;
            const int visible_rows = 8, visible_cols = 8;
            const int gridW = rowHdr + visible_cols * cw;
            f.text(652, 72, (sheet_name_.substr(0, 8) + (sheet_show_formula_ ? "  FORMULAS" : "") +
                             (sheet_auto_recalc_ ? "" : "  MANUAL") +
                             (sheet_cursor_move_ ? "" : "  NOADV")).c_str(), muted(), 2, false);
            if (sheet_sel_r1_ != sheet_sel_r2_ || sheet_sel_c1_ != sheet_sel_c2_) {
                const std::string selTxt = "SEL " + cell_ref_name(sheet_sel_r1_, sheet_sel_c1_) + ":" +
                                           cell_ref_name(sheet_sel_r2_, sheet_sel_c2_);
                text_clipped(f, 380, 72, selTxt, 20, blue(), 2);
            }
            const int first_row = std::clamp(sheet_row_ - 3, 0, kSheetRows - visible_rows);
            const int first_col = std::clamp(sheet_col_ - 3, 0, kSheetCols - visible_cols);
            f.rect(x0, y0, gridW, 26, selection());
            for (int cc = 0; cc < visible_cols; ++cc) {
                const int c = first_col + cc;
                f.text(x0 + rowHdr + cc * cw + cw / 2 - 6, y0 + 4, std::string(1, char('A' + c)).c_str(), kWhite, 2, false);
            }
            for (int rr = 0; rr < visible_rows; ++rr) {
                const int r = first_row + rr;
                const int y = y0 + 26 + rr * rh;
                if (rr & 1) f.rect(x0, y, gridW, rh, divider());
                f.rect(x0, y, rowHdr - 6, rh, rr & 1 ? divider() : paper());
                f.text(x0 + 4, y + 6, std::to_string(r + 1).c_str(), muted(), 2, false);
                for (int cc = 0; cc < visible_cols; ++cc) {
                    const int c = first_col + cc;
                    const int x = x0 + rowHdr + cc * cw;
                    const int idx = sheet_find(r, c);
                    const uint16_t st = idx >= 0 ? sheet_cells_[static_cast<std::size_t>(idx)].style : 0;
                    const std::string raw = idx >= 0 ? sheet_cells_[static_cast<std::size_t>(idx)].raw : std::string();
                    const int fill = sheet_fill(st), fg = sheet_fg(st), align = sheet_align(st), nf = sheet_numfmt(st);
                    const uint16_t cell_ink = fill==0 && ((st>>4)&15)==0 ? ink() : kSheetPalette[fg];
                    const bool sel = r == sheet_row_ && c == sheet_col_;
                    const bool inRange = r >= sheet_sel_r1_ && r <= sheet_sel_r2_ &&
                                         c >= sheet_sel_c1_ && c <= sheet_sel_c2_;
                    if (fill != 0 && fill < 10) f.rect(x + 1, y + 1, cw - 2, rh - 2, kSheetPalette[fill]);
                    if (cc) f.line(x, y, x, y + rh - 1, gray());
                    if (inRange && !sel) {
                        f.line(x + 2, y + 2, x + cw - 3, y + 2, blue());
                        f.line(x + 2, y + rh - 3, x + cw - 3, y + rh - 3, blue());
                        f.line(x + 2, y + 2, x + 2, y + rh - 3, blue());
                        f.line(x + cw - 3, y + 2, x + cw - 3, y + rh - 3, blue());
                    }
                    if (sel) rounded_rect(f, x + 2, y + 2, cw - 4, rh - 4, 3, selection());
                    const bool isText = !raw.empty() && raw[0] == '"';
                    std::string show = (sheet_show_formula_ && !raw.empty()) ? raw : sheet_formula_display(r, c);
                    bool numeric = false;
                    const double nv = parse_cell_number(show, numeric);
                    if (numeric && !sheet_show_formula_) show = format_sheet_number(nv, nf);
                    const bool right = align == 3 || (align == 0 && numeric && !isText);
                    const bool center = align == 2;
                    const int shownLen = std::min<int>(6, static_cast<int>(show.size()));
                    int tx = x + 6;
                    if (!sel) {
                        if (right) tx = x + cw - 6 - shownLen * 12;
                        else if (center) tx = x + std::max(6, (cw - shownLen * 12) / 2);
                        tx = std::max(x + 6, tx);
                        if (isText) f.rect(x + 2, y + 4, 2, rh - 8, cell_ink);
                    }
                    text_clipped(f, tx, y + 6, show, 6, sel ? kWhite : cell_ink, 2);
                }
                f.line(x0, y + rh, x0 + gridW, y + rh, gray());
            }
            text_clipped(f, 24, 398, ("EDIT " + cell_ref_name(sheet_row_, sheet_col_) + ": " +
                                      (sheet_edit_ ? sheet_entry_ + "_" : "(press OK to edit)")) .c_str(), 80, blue(), 2);
            const std::string info = (message_.empty()
                ? std::string("ARROWS scroll  OK edit  TOOLS: range/copy/paste/insert/sort/CSV")
                : message_) + "  [" + std::to_string(sheet_cell_count_) + "/" +
                std::to_string(kSheetMaxCells) + " cells]";
            hint_line(f, 24, 420, info.substr(0, 110).c_str(), muted());
        } else {
            ui::label(f,24,102,"SPREADSHEET STATISTICS",blue(),ui::Body,806);
            std::array<double, 256> vals{};
            unsigned n = 0, numeric = 0;
            for (int i = 0; i < sheet_cell_count_; ++i) {
                const auto &cell = sheet_cells_[static_cast<std::size_t>(i)];
                if (cell.raw.empty()) continue;
                bool ok = false;
                const double v = parse_cell_number(sheet_formula_display(cell.row, cell.col), ok);
                if (ok) { ++numeric; if (n < vals.size()) vals[n++] = v; }
            }
            auto st = statistics(vals.data(), n);
            f.text(24, 140, ("NUMERIC CELLS " + std::to_string(numeric) + " / POPULATED " +
                             std::to_string(sheet_cell_count_)).c_str(), ink(), 2, false);
            if (st.ok) {
                ui::label(f,24,172,("MEAN " + format_number(st.mean) + "  MEDIAN " + format_number(st.median)).c_str(),ink(),ui::Body,806);
                ui::label(f,24,200,("MIN " + format_number(st.min) + "  MAX " + format_number(st.max)).c_str(),ink(),ui::Body,806);
                ui::label(f,24,228,("SAMPLE SD " + format_number(std::sqrt(st.sample_variance)) + "  N " + std::to_string(n)).c_str(),ink(),ui::Body,806);
            } else {
                ui::label(f,24,172,"NOT ENOUGH NUMERIC DATA",muted(),ui::Body,806);
            }
            hint_line(f, 24, 384, "Use formulas =SUM(A1:A3), =AVERAGE(...), =MAX(...), =MIN(...), =COUNT(...)", muted());
            hint_line(f, 24, 410, "SHIFT+LEFT/RIGHT: switch Sheet / Statistics tab", muted());
        }
    } else if (page_ == Page::Dyna) {
        if (dyna_tab_ == 0) {
            ui::label(f,24,100,"DYNAMIC GRAPH FUNCTION",blue(),ui::Body,806);
            rounded_rect(f, 24, 136, 806, 50, 5, paper(), true, muted());
            text_clipped(f, 38, 151, ("f(x) = " + dyna_expr_).substr(0, 62), 80, ink(), 2);
            ui::label(f,24,216,"Coefficients A, B, C are varied in the Setup tab.",muted(),ui::Body,806);
            ui::label(f,24,246,"A=1.00  B=1.00  C=0.00",muted(),ui::Body,806);
            hint_line(f, 24, 420, "TYPE expression (A/B/C live variables)  DEL delete  AC clear  OK: Setup tab", muted());
        } else if (dyna_tab_ == 1) {
            ui::label(f,24,98,"DYNA SETUP",blue(),ui::Body,806);
            const char *labels[] = {"VARIED VARIABLE", "START VALUE", "END VALUE", "STEP", "CURRENT VALUE",
                                    "AUTO PLAY", "LOOP", "SPEED"};
            char vbuf[8][32];
            std::snprintf(vbuf[0], sizeof vbuf[0], "%c", char('A' + std::clamp(dyna_var_, 0, 2)));
            std::snprintf(vbuf[1], sizeof vbuf[1], "%g", dyna_start_);
            std::snprintf(vbuf[2], sizeof vbuf[2], "%g", dyna_end_);
            std::snprintf(vbuf[3], sizeof vbuf[3], "%g", dyna_step_);
            std::snprintf(vbuf[4], sizeof vbuf[4], "%g", dyna_current_);
            std::snprintf(vbuf[5], sizeof vbuf[5], "%s", dyna_playing_ ? "On" : "Off");
            std::snprintf(vbuf[6], sizeof vbuf[6], "%s", dyna_loop_ ? "On" : "Off");
            std::snprintf(vbuf[7], sizeof vbuf[7], "x%d", std::clamp(dyna_speed_, 1, 4));
            dyna_selected_ = std::clamp(dyna_selected_, 0, 7);
            for (int i = 0; i < 8; ++i) {
                const int y = 124 + i * 31;
                option_row(f, 24, y, 806, 28, i + 1, labels[i], vbuf[i], i == dyna_selected_, i == 0, -1, 2);
            }
            f.text(24, 382, "A/B/C live coefficient stepping; Auto Play ticks in real time", muted(), 1, false);
            hint_line(f, 24, 420, "UP/DN row  LEFT/RIGHT toggle/var  type+OK edit  GRAPH/EXACT view  TOOLS tick", muted());
        } else {
            const int x0 = 54, y0 = 100, w = 760, h = 286;
            const double xmin = viewport_.xmin, xmax = viewport_.xmax, ymin = viewport_.ymin, ymax = viewport_.ymax;
            draw_grid_axes(f, x0, y0, w, h, xmin, xmax, ymin, ymax, grid_);
            Environment e = env_;
            for (int i = 0; i < 3; ++i) e.variables[static_cast<size_t>(i)] = dyna_coeff_[static_cast<size_t>(i)];
            if (dyna_var_ >= 0 && dyna_var_ < 3) e.variables[static_cast<size_t>(dyna_var_)] = dyna_current_;
            std::array<std::pair<int, int>, 400> pts{};
            int n = 0;
            for (int i = 0; i < 320; ++i) {
                e.x = xmin + (xmax - xmin) * i / 319.0;
                auto r = calc_.evaluate(dyna_expr_, e);
                if (r && r.value >= ymin && r.value <= ymax && std::isfinite(r.value)) {
                    const int px = x0 + i * (w - 1) / 319;
                    const int py = y0 + int((ymax - r.value) / (ymax - ymin) * (h - 1));
                    if (n == 0) { pts[0] = {px, py}; n = 1; }
                    else if (std::abs(py - pts[static_cast<size_t>(n - 1)].second) < h / 3) pts[static_cast<size_t>(n++)] = {px, py};
                }
            }
            draw_polyline(f, pts, n, blue());
            f.text(24, 396, ("f(x)=" + dyna_expr_ + "  " + char('A' + dyna_var_) + "=" + format_number(dyna_current_) +
                             (dyna_playing_ ? "  PLAY" : "  STOP") + (dyna_loop_ ? " LOOP" : " ONCE") +
                             " x" + std::to_string(dyna_speed_)).substr(0, 64).c_str(),
                   ink(), 2, false);
            hint_line(f, 24, 420, "OK: tick  EXACT: reset  ARROWS: pan/zoom  TOOLS: play/stop/loop/speed", muted());
        }
    } else if (page_ == Page::Conic) {
        if (conic_tab_ == 0) {
            ui::label(f,24,98,"CONIC GRAPHS SETUP",blue(),ui::Body,806);
            const char *types[] = {"Circle", "Ellipse", "Parabola", "Hyperbola"};
            option_row(f, 24, 132, 806, 36, 1, "TYPE", types[std::clamp(conic_type_, 0, 3)], conic_selected_ == 0, true, -1, 2);
            const char *names[4][4] = {{"Radius r", "Center h", "Center k", ""},
                                       {"Semi-axis a", "Semi-axis b", "Center h", "Center k"},
                                       {"a", "Vertex h", "Vertex k", ""},
                                       {"Semi-axis a", "Semi-axis b", "Center h", "Center k"}};
            for (int i = 0; i < 4; ++i) {
                if (!names[conic_type_][i][0]) break;
                const int slot = (conic_type_ == 0 && i > 0) ? i + 1 : i;
                char buf[32]; std::snprintf(buf, sizeof buf, "%g", conic_params_[static_cast<size_t>(slot)]);
                option_row(f, 24, 174 + i * 40, 806, 34, i + 2, names[conic_type_][i], buf,
                           conic_selected_ == i + 1, false, -1, 2);
            }
            hint_line(f, 24, 360, "UP/DN row  LEFT/RIGHT type/param  type+OK edit  GRAPH/EXACT draw", muted());
            hint_line(f, 24, 392, "SHIFT+LEFT/RIGHT: Setup / Graph / Solve   OK: Graph Solve from Graph tab", muted());
        } else if (conic_tab_ == 1) {
            const int x0 = 54, y0 = 98, w = 760, h = 292;
            draw_grid_axes(f, x0, y0, w, h, viewport_.xmin, viewport_.xmax, viewport_.ymin, viewport_.ymax, grid_);
            auto mapx = [&](double x) { return x0 + int((x - viewport_.xmin) / (viewport_.xmax - viewport_.xmin) * (w - 1)); };
            auto mapy = [&](double y) { return y0 + int((viewport_.ymax - y) / (viewport_.ymax - viewport_.ymin) * (h - 1)); };
            const double a = conic_params_[0], b = conic_params_[1], h0 = conic_params_[2], k0 = conic_params_[3];
            if (conic_type_ == 0) {
                const double r = std::abs(a) < 1e-9 ? 1 : std::abs(a);
                int px = 0, py = 0;
                for (int i = 0; i <= 180; ++i) {
                    const double t = i * 2 * 3.14159265358979323846 / 180.0;
                    const int x = mapx(a == 0 ? h0 + r * std::cos(t) : h0 + r * std::cos(t));
                    const int y = mapy(a == 0 ? k0 + r * std::sin(t) : k0 + r * std::sin(t));
                    if (i) f.line(px, py, x, y, blue());
                    px = x; py = y;
                }
            } else if (conic_type_ == 1) {
                int px = 0, py = 0;
                for (int i = 0; i <= 180; ++i) {
                    const double t = i * 2 * 3.14159265358979323846 / 180.0;
                    const int x = mapx(h0 + (std::abs(a) < 1e-9 ? 1 : a) * std::cos(t));
                    const int y = mapy(k0 + (std::abs(b) < 1e-9 ? 1 : b) * std::sin(t));
                    if (i) f.line(px, py, x, y, blue());
                    px = x; py = y;
                }
            } else if (conic_type_ == 2) {
                int px = 0, py = 0; bool have = false;
                for (int i = 0; i <= 220; ++i) {
                    const double x = viewport_.xmin + (viewport_.xmax - viewport_.xmin) * i / 220.0;
                    // params: a, h, k in slots 0,1,2
                    const double aa = conic_params_[0], hh = conic_params_[1], kk = conic_params_[2];
                    const double y = aa * (x - hh) * (x - hh) + kk;
                    if (y >= viewport_.ymin && y <= viewport_.ymax) {
                        const int sx = mapx(x), sy = mapy(y);
                        if (have) f.line(px, py, sx, sy, blue());
                        px = sx; py = sy; have = true;
                    } else have = false;
                }
            } else {
                for (int branch = -1; branch <= 1; branch += 2) {
                    int px = 0, py = 0; bool have = false;
                    for (int i = -120; i <= 120; ++i) {
                        const double aa = std::abs(a) < 1e-9 ? 1 : a, bb = std::abs(b) < 1e-9 ? 1 : b;
                        const double u = i * 0.05;
                        const double x = h0 + branch * aa * cosh_calc(u);
                        const double y = k0 + bb * sinh_calc(u);
                        if (x >= viewport_.xmin && x <= viewport_.xmax && y >= viewport_.ymin && y <= viewport_.ymax) {
                            const int sx = mapx(x), sy = mapy(y);
                            if (have) f.line(px, py, sx, sy, blue());
                            px = sx; py = sy; have = true;
                        } else have = false;
                    }
                }
            }
            // Graph Solve key markers (foci/vertices/center) in orange.
            const auto info = analyze_conic(conic_type_, conic_params_);
            if (info.ok) {
                for (int i = 0; i < info.marker_count; ++i) {
                    const auto &m = info.markers[static_cast<std::size_t>(i)];
                    if (m.x < viewport_.xmin || m.x > viewport_.xmax || m.y < viewport_.ymin || m.y > viewport_.ymax) continue;
                    circle(f, mapx(m.x), mapy(m.y), 4, kOrange, true);
                    f.text(mapx(m.x) + 6, mapy(m.y) - 8, std::string(1, m.label).c_str(), kOrange, 1, false);
                }
            }
            if (conic_type_ == 2) f.text(24, 396, ("PARABOLA a=" + format_number(conic_params_[0]) + " h=" + format_number(conic_params_[1]) +
                                                    " k=" + format_number(conic_params_[2])).c_str(), ink(), 2, false);
            else if (conic_type_ == 0) ui::label(f,24,396,("CIRCLE r=" + format_number(std::abs(a)) + " h=" + format_number(h0) + " k=" + format_number(k0)).c_str(),ink(),ui::Body,806);
            else ui::label(f,24,396,("CONIC a=" + format_number(a) + " b=" + format_number(b) + " h=" + format_number(h0) + " k=" + format_number(k0)).c_str(),ink(),ui::Body,806);
            hint_line(f, 24, 420, "OK: Graph Solve  ARROWS pan  SHIFT+UP/DN zoom  EXACT reset view", muted());
        } else {
            static const char *types[] = {"CIRCLE", "ELLIPSE", "PARABOLA", "HYPERBOLA"};
            ui::label(f,24,98,(std::string("GRAPH SOLVE / ") + types[std::clamp(conic_type_, 0, 3)]).c_str(),blue(),ui::Body,806);
            const auto info = analyze_conic(conic_type_, conic_params_);
            if (info.ok) conic_solve_ = info.text;
            if (!info.ok) {
                text_clipped(f, 28, 140, ("ERROR: " + info.error).c_str(), 64, warning_ink(), 2);
            } else {
                FastIn lines(info.text);
                std::string ln;
                int y = 132;
                while (getline(lines, ln) && y < 404) {
                    text_clipped(f, 28, y, ln, 64, ink(), 2);
                    y += 20;
                }
            }
            hint_line(f, 24, 416, "OK/BACK: Graph  EXACT: Setup  SHIFT+LEFT/RIGHT: tabs", muted());
        }
    } else if (page_ == Page::Graph3D) {
        static const char *templates[] = {"z = f(x,y)", "Sphere", "Cone", "Saddle", "Cylinder", "Plane"};
        const int tmpl = std::clamp(graph3d_template_, 0, 5);
        if (graph3d_tab_ == 0) {
            ui::label(f,24,98,"3D GRAPH FUNCTION / TEMPLATE",blue(),ui::Body,806);
            option_row(f, 24, 132, 806, 36, 1, "TEMPLATE", templates[tmpl], graph3d_selected_ == 0, true, -1, 2);
            rounded_rect(f, 24, 180, 806, 50, 5, paper(), true, muted());
            text_clipped(f, 38, 195, (tmpl == 0 ? "z = " + graph3d_expr_ : std::string(templates[tmpl])).substr(0, 64),
                         80, ink(), 2);
            ui::label(f,24,256,"Templates: function, sphere, cone, saddle, cylinder, plane",muted(),ui::Body,806);
            ui::label(f,24,286,"Graph tab: rotate, cross-section, trace and surface relationships.",muted(),ui::Body,806);
            hint_line(f, 24, 420, "UP/DN template  TYPE expression  DEL delete  AC clear  OK/GRAPH draw", muted());
        } else {
            const int x0 = 30, y0 = 98, w = 794, h = 310;
            rounded_rect(f, x0, y0, w, h, 4, paper(), true, divider());
            const double yaw = graph3d_rot_[0], pitch = graph3d_rot_[1];
            auto project = [&](double X, double Y, double Z, int &sx, int &sy) {
                const double cyw = std::cos(yaw), syw = std::sin(yaw);
                const double cp = std::cos(pitch), sp = std::sin(pitch);
                const double x1 = X * cyw - Y * syw;
                const double y1 = X * syw + Y * cyw;
                const double z2 = y1 * sp + Z * cp;
                const double scale = 58.0;
                sx = 428 + int(x1 * scale);
                sy = 268 - int(z2 * scale);
            };
            auto fraw = [&](double x, double y) {
                if (tmpl == 0) {
                    Environment e = env_; e.x = x; e.variables[23] = x; e.variables[24] = y;
                    auto r = calc_.evaluate(graph3d_expr_, e);
                    return r ? r.value : 0.0;
                }
                if (tmpl == 1) return 0.0;
                if (tmpl == 2) return std::sqrt(x * x + y * y);
                if (tmpl == 3) return x * x - y * y;
                if (tmpl == 4) return 0.0;
                return 0.5 * x + 0.25 * y;
            };
            auto gline = [&](int ax, int ay, int bx, int by, uint16_t color) {
                const double xmin = x0, xmax = x0 + w - 1, ymin = y0, ymax = y0 + h - 1;
                double t0 = 0.0, t1 = 1.0;
                const double dx = double(bx - ax), dy = double(by - ay);
                auto clip = [&](double p, double q) -> bool {
                    if (std::abs(p) < 1e-12) return q >= 0;
                    const double r = q / p;
                    if (p < 0) { if (r > t1) return false; if (r > t0) t0 = r; }
                    else { if (r < t0) return false; if (r < t1) t1 = r; }
                    return true;
                };
                if (!clip(-dx, ax - xmin) || !clip(dx, xmax - ax) ||
                    !clip(-dy, ay - ymin) || !clip(dy, ymax - ay) || t0 > t1)
                    return;
                f.line(int(ax + dx * t0), int(ay + dy * t0), int(ax + dx * t1), int(ay + dy * t1), color);
            };
            auto texTint = [&](int iu, int iv, int nu, int nv) -> double {
                if (graph3d_texture_ <= 0) return 0.0;
                if (graph3d_texture_ == 1) return ((iu + iv) & 1) ? 0.28 : -0.15;
                if (graph3d_texture_ == 2) return (iu & 1) ? 0.28 : -0.15;
                if (graph3d_texture_ == 3) return (iv & 1) ? 0.28 : -0.15;
                const double u = (iu + 0.5) / std::max(1, nu) - 0.5;
                const double v = (iv + 0.5) / std::max(1, nv) - 0.5;
                return (int(floor_calc(std::sqrt(u * u + v * v) * 26.0)) & 1) ? 0.28 : -0.15;
            };
            auto shadeColor = [&](double nx, double ny, double nz, double tex = 0.0, double occ = 1.0) -> uint16_t {
                const double len = std::sqrt(nx * nx + ny * ny + nz * nz);
                if (len < 1e-9) return 0x0861;
                nx /= len; ny /= len; nz /= len;
                const double cyw = std::cos(yaw), syw = std::sin(yaw);
                const double cp = std::cos(pitch), sp = std::sin(pitch);
                const double nvx = nx * cyw - ny * syw;
                const double ny1 = nx * syw + ny * cyw;
                const double nvy = ny1 * sp + nz * cp;
                const double nvz = -ny1 * cp + nz * sp;
                double vx = nvx, vy = nvy, vz = nvz;
                if (vz < 0) { vx = -vx; vy = -vy; vz = -vz; }
                double lx = -0.45, ly = 0.55, lz = 0.70, amb = 0.22, dif = 0.78, spec = 0.18;
                if (graph3d_light_ == 1) { lx = 0; ly = 0; lz = 1; amb = 0.30; dif = 0.80; spec = 0.24; }
                else if (graph3d_light_ == 2) { lx = -0.72; ly = 0.55; lz = 0.42; amb = 0.14; dif = 0.92; spec = 0.32; }
                else if (graph3d_light_ == 3) { lx = 0; ly = 0; lz = 1; amb = 0.25; dif = 0.55; spec = 0.0; }
                else if (graph3d_light_ == 4) { lx = 0.55; ly = 0.50; lz = 0.67; amb = 0.12; dif = 0.72; spec = 0.50; }
                const double ll = std::sqrt(lx * lx + ly * ly + lz * lz);
                if (ll > 1e-9) { lx /= ll; ly /= ll; lz /= ll; }
                const double d = graph3d_light_ == 3 ? std::clamp(vz, 0.0, 1.0)
                                                     : std::max(0.0, vx * lx + vy * ly + vz * lz) * occ;
                double t = std::clamp(amb + dif * d, 0.0, 1.0);
                double s = 0;
                if (spec > 0 && graph3d_light_ != 3) {
                    double hx = lx, hy = ly, hz = lz + 1.0;
                    const double hl = std::sqrt(hx * hx + hy * hy + hz * hz);
                    if (hl > 1e-9) {
                        hx /= hl; hy /= hl; hz /= hl;
                        const double nh = std::max(0.0, vx * hx + vy * hy + vz * hz);
                        s = pow_calc(nh, 18.0) * spec * occ;
                    }
                }
                if (graph3d_light_ == 4)
                    t = std::clamp(t + pow_calc(std::clamp(1.0 - vz, 0.0, 1.0), 2.0) * 0.35, 0.0, 1.0);
                t = std::clamp(t + tex, 0.0, 1.0);
                const int r = std::clamp(int(3 + 24 * t + 22 * s), 0, 31);
                const int g = std::clamp(int(8 + 48 * t + 38 * s), 0, 63);
                const int b = std::clamp(int(16 + 26 * t + 26 * s), 0, 31);
                return uint16_t((r << 11) | (g << 5) | b);
            };
            struct ShTri { int x1 = 0, y1 = 0, x2 = 0, y2 = 0, x3 = 0, y3 = 0; float depth = 0; uint16_t color = 0; };
            std::array<ShTri, 288> tris{};
            int triCount = 0;
            auto vdepth = [&](double X, double Y, double Z) -> double {
                const double cyw = std::cos(yaw), syw = std::sin(yaw);
                const double cp = std::cos(pitch), sp = std::sin(pitch);
                return -(X * syw + Y * cyw) * cp + Z * sp;
            };
            auto fillTri = [&](const ShTri &t, bool blend = true) {
                const int minY = std::max(y0, std::min({t.y1, t.y2, t.y3}));
                const int maxY = std::min(y0 + h - 1, std::max({t.y1, t.y2, t.y3}));
                if (minY > maxY) return;
                const int vx[3] = {t.x1, t.x2, t.x3}, vy[3] = {t.y1, t.y2, t.y3};
                for (int y = minY; y <= maxY; ++y) {
                    double xs[3]; int n = 0;
                    for (int e = 0; e < 3; ++e) {
                        const int e2 = (e + 1) % 3;
                        const int ya = vy[e], yb = vy[e2];
                        if ((ya <= y && yb > y) || (yb <= y && ya > y)) {
                            const double f = double(y - ya) / double(yb - ya);
                            xs[n++] = double(vx[e]) + f * double(vx[e2] - vx[e]);
                        }
                    }
                    if (n >= 2) {
                        if (xs[0] > xs[1]) std::swap(xs[0], xs[1]);
                        if (n == 3) {
                            if (xs[1] > xs[2]) std::swap(xs[1], xs[2]);
                            if (xs[0] > xs[1]) std::swap(xs[0], xs[1]);
                        }
                        const int xa = std::max(x0, int(ceil_calc(xs[0])));
                        const int xb = std::min(x0 + w - 1, int(floor_calc(xs[n - 1])));
                        if (xb >= xa) {
                            if (!blend || graph3d_alpha_ >= 100) {
                                f.line(xa, y, xb, y, t.color);
                            } else {
                                const int a = std::clamp(graph3d_alpha_, 10, 100), ia = 100 - a;
                                const int sr = (t.color >> 11) & 31, sg = (t.color >> 5) & 63, sb = t.color & 31;
                                for (int x = xa; x <= xb; ++x) {
                                    const uint16_t dst = f.at(x, y);
                                    const int r = (sr * a + int((dst >> 11) & 31) * ia) / 100;
                                    const int g = (sg * a + int((dst >> 5) & 63) * ia) / 100;
                                    const int bl = (sb * a + int(dst & 31) * ia) / 100;
                                    f.pixel(x, y, uint16_t((r << 11) | (g << 5) | bl));
                                }
                            }
                        }
                    }
                }
            };
            auto worldLight = [&]() -> std::array<double, 3> {
                double lx = -0.45, ly = 0.55, lz = 0.70;
                if (graph3d_light_ == 1) { lx = 0; ly = 0; lz = 1; }
                else if (graph3d_light_ == 2) { lx = -0.72; ly = 0.55; lz = 0.42; }
                else if (graph3d_light_ == 4) { lx = 0.55; ly = 0.50; lz = 0.67; }
                const double cyw = std::cos(yaw), syw = std::sin(yaw);
                const double cp = std::cos(pitch), sp = std::sin(pitch);
                const double wx = lx * cyw + ly * syw * sp - lz * syw * cp;
                const double wy = -lx * syw + ly * cyw * sp - lz * cyw * cp;
                const double wz = ly * cp + lz * sp;
                const double wl = std::sqrt(wx * wx + wy * wy + wz * wz);
                if (wl > 1e-9) return {wx / wl, wy / wl, wz / wl};
                return {0.0, 0.0, 1.0};
            };
            const auto selfLight = worldLight();
            auto selfOcc = [&](double px, double py, double pz) -> double {
                if (!graph3d_self_shadow_ || graph3d_light_ == 3 || selfLight[2] <= 0.08) return 1.0;
                const double maxT = (3.15 - pz) / selfLight[2];
                if (maxT <= 0.08) return 1.0;
                const int steps = 12;
                for (int k = 1; k <= steps; ++k) {
                    const double t = maxT * double(k) / steps;
                    const double x = px + selfLight[0] * t;
                    const double y = py + selfLight[1] * t;
                    if (x < -2.0 || x > 2.0 || y < -2.0 || y > 2.0) break;
                    double h = fraw(x, y);
                    if (!std::isfinite(h)) h = 0.0;
                    h = std::clamp(h, -3.0, 3.0);
                    if (pz + selfLight[2] * t < h - 0.02) return 0.30;
                }
                return 1.0;
            };
            auto pushShadow = [&](double ax, double ay, double az, double bx, double by, double bz,
                                  double cx, double cy, double cz) {
                if (!graph3d_shadow_ || graph3d_style_ == 0 || graph3d_light_ == 3) return;
                const auto L = worldLight();
                const double lzSafe = std::max(0.22, L[2]);
                const double floorZ = -2.45;
                auto sp2 = [&](double X, double Y, double Z, double &ox, double &oy) {
                    const double tt = std::max(0.0, (Z - floorZ) / lzSafe);
                    ox = X - L[0] * tt;
                    oy = Y - L[1] * tt;
                };
                double sx1, sy1, sx2, sy2, sx3, sy3;
                sp2(ax, ay, az, sx1, sy1);
                sp2(bx, by, bz, sx2, sy2);
                sp2(cx, cy, cz, sx3, sy3);
                ShTri sh;
                project(sx1, sy1, floorZ, sh.x1, sh.y1);
                project(sx2, sy2, floorZ, sh.x2, sh.y2);
                project(sx3, sy3, floorZ, sh.x3, sh.y3);
                sh.color = 0xc618;
                fillTri(sh, false);
            };
            auto pushShTri = [&](double ax, double ay, double az, double bx, double by, double bz,
                                 double cx, double cy, double cz, uint16_t color) {
                if (triCount >= static_cast<int>(tris.size())) return;
                pushShadow(ax, ay, az, bx, by, bz, cx, cy, cz);
                auto &t = tris[static_cast<std::size_t>(triCount++)];
                project(ax, ay, az, t.x1, t.y1);
                project(bx, by, bz, t.x2, t.y2);
                project(cx, cy, cz, t.x3, t.y3);
                t.depth = static_cast<float>((vdepth(ax, ay, az) + vdepth(bx, by, bz) + vdepth(cx, cy, cz)) / 3.0);
                t.color = color;
            };
            auto drawShaded = [&]() {
                triCount = 0;
                if (tmpl == 1) {
                    const int NU = 8, NV = 12;
                    double vx[9][13], vy[9][13], vz[9][13];
                    for (int iu = 0; iu <= NU; ++iu)
                        for (int iv = 0; iv <= NV; ++iv) {
                            const double u = -1.5707963267948966 + 3.14159265358979323846 * iu / NU;
                            const double v = 2 * 3.14159265358979323846 * iv / NV;
                            vx[iu][iv] = std::cos(u) * std::cos(v);
                            vy[iu][iv] = std::cos(u) * std::sin(v);
                            vz[iu][iv] = std::sin(u);
                        }
                    for (int iu = 0; iu < NU; ++iu)
                        for (int iv = 0; iv < NV; ++iv) {
                            const int iu2 = iu + 1, iv2 = (iv + 1) % NV;
                            const double nx = vx[iu][iv] + vx[iu2][iv] + vx[iu2][iv2] + vx[iu][iv2];
                            const double ny = vy[iu][iv] + vy[iu2][iv] + vy[iu2][iv2] + vy[iu][iv2];
                            const double nz = vz[iu][iv] + vz[iu2][iv] + vz[iu2][iv2] + vz[iu][iv2];
                            const uint16_t col = shadeColor(nx, ny, nz, texTint(iu, iv, NU, NV));
                            pushShTri(vx[iu][iv], vy[iu][iv], vz[iu][iv], vx[iu2][iv], vy[iu2][iv], vz[iu2][iv],
                                      vx[iu2][iv2], vy[iu2][iv2], vz[iu2][iv2], col);
                            pushShTri(vx[iu][iv], vy[iu][iv], vz[iu][iv], vx[iu2][iv2], vy[iu2][iv2], vz[iu2][iv2],
                                      vx[iu][iv2], vy[iu][iv2], vz[iu][iv2], col);
                        }
                } else if (tmpl == 4) {
                    const int NV = 12;
                    const double zs[4] = {-1.5, -0.5, 0.5, 1.5};
                    for (int iz = 0; iz < 3; ++iz)
                        for (int iv = 0; iv < NV; ++iv) {
                            const double a0 = 2 * 3.14159265358979323846 * iv / NV;
                            const double a1 = 2 * 3.14159265358979323846 * (iv + 1) / NV;
                            const double am = 0.5 * (a0 + a1);
                            const uint16_t col = shadeColor(std::cos(am), std::sin(am), 0.0, texTint(iv, iz, NV, 3));
                            const double x0 = std::cos(a0), y0v = std::sin(a0);
                            const double x1 = std::cos(a1), y1v = std::sin(a1);
                            const double zb = zs[iz], zt = zs[iz + 1];
                            pushShTri(x0, y0v, zb, x1, y1v, zb, x1, y1v, zt, col);
                            pushShTri(x0, y0v, zb, x1, y1v, zt, x0, y0v, zt, col);
                        }
                    const uint16_t topCol = shadeColor(0, 0, 1), botCol = shadeColor(0, 0, -1);
                    for (int iv = 0; iv < NV; ++iv) {
                        const double a0 = 2 * 3.14159265358979323846 * iv / NV;
                        const double a1 = 2 * 3.14159265358979323846 * (iv + 1) / NV;
                        const double x0 = std::cos(a0), y0v = std::sin(a0);
                        const double x1 = std::cos(a1), y1v = std::sin(a1);
                        const uint16_t tc = graph3d_texture_ ? shadeColor(0, 0, 1, texTint(iv, 0, NV, 1)) : topCol;
                        const uint16_t bc = graph3d_texture_ ? shadeColor(0, 0, -1, texTint(iv, 1, NV, 1)) : botCol;
                        pushShTri(0, 0, 1.5, x0, y0v, 1.5, x1, y1v, 1.5, tc);
                        pushShTri(0, 0, -1.5, x1, y1v, -1.5, x0, y0v, -1.5, bc);
                    }
                } else {
                    const int N = 10;
                    const double lim = 2.0;
                    struct HV { double X = 0, Y = 0, Z = 0, NX = 0, NY = 0, NZ = 1; };
                    std::array<std::array<HV, 11>, 11> g{};
                    for (int i = 0; i <= N; ++i)
                        for (int j = 0; j <= N; ++j) {
                            const double x = -lim + 2 * lim * i / N;
                            const double y = -lim + 2 * lim * j / N;
                            double z = fraw(x, y);
                            if (!std::isfinite(z)) z = 0;
                            const double e = 1e-3;
                            const double zxp = fraw(x + e, y), zxm = fraw(x - e, y);
                            const double zyp = fraw(x, y + e), zym = fraw(x, y - e);
                            double dzdx = (std::isfinite(zxp) && std::isfinite(zxm)) ? (zxp - zxm) / (2 * e) : 0;
                            double dzdy = (std::isfinite(zyp) && std::isfinite(zym)) ? (zyp - zym) / (2 * e) : 0;
                            if (!std::isfinite(dzdx)) dzdx = 0;
                            if (!std::isfinite(dzdy)) dzdy = 0;
                            dzdx = std::clamp(dzdx, -8.0, 8.0);
                            dzdy = std::clamp(dzdy, -8.0, 8.0);
                            g[i][j] = {x, y, std::clamp(z, -3.0, 3.0), -dzdx, -dzdy, 1.0};
                        }
                    for (int i = 0; i < N; ++i)
                        for (int j = 0; j < N; ++j) {
                            const HV &A = g[i][j], &B = g[i + 1][j], &C = g[i + 1][j + 1], &D = g[i][j + 1];
                            const double occ = selfOcc((A.X + B.X + C.X + D.X) * 0.25,
                                                       (A.Y + B.Y + C.Y + D.Y) * 0.25,
                                                       (A.Z + B.Z + C.Z + D.Z) * 0.25);
                            const uint16_t col = shadeColor(A.NX + B.NX + C.NX + D.NX,
                                                           A.NY + B.NY + C.NY + D.NY,
                                                           A.NZ + B.NZ + C.NZ + D.NZ, texTint(i, j, N, N), occ);
                            pushShTri(A.X, A.Y, A.Z, B.X, B.Y, B.Z, C.X, C.Y, C.Z, col);
                            pushShTri(A.X, A.Y, A.Z, C.X, C.Y, C.Z, D.X, D.Y, D.Z, col);
                        }
                }
                std::sort(tris.begin(), tris.begin() + triCount,
                          [](const ShTri &a, const ShTri &b) { return a.depth < b.depth; });
                for (int i = 0; i < triCount; ++i) fillTri(tris[static_cast<std::size_t>(i)]);
            };
            auto drawWire = [&]() {
            if (tmpl == 1) {
                const int NU = 8, NV = 12;
                int p[9][13][2];
                for (int iu = 0; iu <= NU; ++iu)
                    for (int iv = 0; iv <= NV; ++iv) {
                        const double u = -1.5707963267948966 + 3.14159265358979323846 * iu / NU;
                        const double v = 2 * 3.14159265358979323846 * iv / NV;
                        project(std::cos(u) * std::cos(v), std::cos(u) * std::sin(v), std::sin(u), p[iu][iv][0], p[iu][iv][1]);
                    }
                for (int iu = 0; iu <= NU; ++iu)
                    for (int iv = 0; iv < NV; ++iv)
                        gline(p[iu][iv][0], p[iu][iv][1], p[iu][iv + 1][0], p[iu][iv + 1][1], kCyan);
                for (int iv = 0; iv <= NV; ++iv)
                    for (int iu = 0; iu < NU; ++iu)
                        gline(p[iu][iv][0], p[iu][iv][1], p[iu + 1][iv][0], p[iu + 1][iv][1], blue());
            } else if (tmpl == 4) {
                const int NV = 12;
                const double zs[4] = {-1.5, -0.5, 0.5, 1.5};
                for (int iz = 0; iz < 4; ++iz) {
                    int px = 0, py = 0;
                    for (int iv = 0; iv <= NV; ++iv) {
                        const double a = 2 * 3.14159265358979323846 * iv / NV;
                        int sx, sy;
                        project(std::cos(a), std::sin(a), zs[iz], sx, sy);
                        if (iv) gline(px, py, sx, sy, iz == 0 || iz == 3 ? kCyan : blue());
                        px = sx; py = sy;
                    }
                }
                for (int iv = 0; iv < NV; ++iv) {
                    const double a = 2 * 3.14159265358979323846 * iv / NV;
                    int ax, ay, bx, by;
                    project(std::cos(a), std::sin(a), -1.5, ax, ay);
                    project(std::cos(a), std::sin(a), 1.5, bx, by);
                    gline(ax, ay, bx, by, kCyan);
                }
            } else {
                const int N = 12;
                int pts[13][13][2];
                const double lim = 2.0;
                for (int i = 0; i <= N; ++i)
                    for (int j = 0; j <= N; ++j) {
                        const double x = -lim + 2 * lim * i / N;
                        const double y = -lim + 2 * lim * j / N;
                        double z = fraw(x, y);
                        if (!std::isfinite(z)) z = 0;
                        z = std::clamp(z, -3.0, 3.0);
                        project(x, y, z, pts[i][j][0], pts[i][j][1]);
                    }
                for (int i = 0; i <= N; ++i)
                    for (int j = 0; j < N; ++j) {
                        gline(pts[i][j][0], pts[i][j][1], pts[i][j + 1][0], pts[i][j + 1][1], blue());
                        gline(pts[j][i][0], pts[j][i][1], pts[j + 1][i][0], pts[j + 1][i][1], kCyan);
                    }
            }
            };
            if (graph3d_style_ == 1) drawShaded();
            else if (graph3d_style_ == 2) { drawShaded(); drawWire(); }
            else drawWire();
            auto drawPoly = [&](const std::vector<std::array<double, 3>> &v) {
                for (std::size_t i = 1; i < v.size(); ++i) {
                    int ax, ay, bx, by;
                    project(v[i - 1][0], v[i - 1][1], v[i - 1][2], ax, ay);
                    project(v[i][0], v[i][1], v[i][2], bx, by);
                    gline(ax, ay, bx, by, kYellow);
                }
            };
            auto drawSeg = [&](double ax, double ay, double az, double bx, double by, double bz) {
                int p1x, p1y, p2x, p2y;
                project(ax, ay, az, p1x, p1y);
                project(bx, by, bz, p2x, p2y);
                gline(p1x, p1y, p2x, p2y, kYellow);
            };
            const int sax = graph3d_section_axis_;
            if (sax >= 1 && sax <= 3) {
                const double k = graph3d_section_value_;
                if (sax == 1) {
                    if (tmpl == 1 || tmpl == 4) {
                        const double r = tmpl == 1 ? (std::abs(k) <= 1 ? std::sqrt(std::max(0.0, 1 - k * k)) : -1) : 1;
                        if (r > 1e-8) {
                            std::vector<std::array<double, 3>> v;
                            for (int i = 0; i <= 48; ++i) {
                                const double a = 2 * 3.14159265358979323846 * i / 48;
                                v.push_back({r * std::cos(a), r * std::sin(a), k});
                            }
                            drawPoly(v);
                        }
                    } else if (tmpl == 2 && k >= 0) {
                        std::vector<std::array<double, 3>> v;
                        for (int i = 0; i <= 48; ++i) {
                            const double a = 2 * 3.14159265358979323846 * i / 48;
                            v.push_back({k * std::cos(a), k * std::sin(a), k});
                        }
                        drawPoly(v);
                    } else if (tmpl == 3) {
                        for (int sign : {-1, 1}) {
                            std::vector<std::array<double, 3>> v;
                            for (int i = 0; i <= 44; ++i) {
                                const double x = -2.2 + 4.4 * i / 44;
                                const double yy = x * x - k;
                                if (yy < 0) { if (v.size() > 1) drawPoly(v); v.clear(); continue; }
                                const double y = sign * std::sqrt(yy);
                                if (std::abs(y) > 2.4) { if (v.size() > 1) drawPoly(v); v.clear(); continue; }
                                v.push_back({x, y, k});
                            }
                            if (v.size() > 1) drawPoly(v);
                        }
                    } else if (tmpl == 5) {
                        std::vector<std::array<double, 3>> v;
                        for (int i = 0; i <= 20; ++i) {
                            const double x = -2.0 + 4.0 * i / 20;
                            const double y = 4.0 * (k - 0.5 * x);
                            if (std::abs(y) <= 2.2) v.push_back({x, y, k});
                        }
                        drawPoly(v);
                    } else if (tmpl == 0) {
                        const int GN = 16;
                        double g[17][17];
                        for (int i = 0; i <= GN; ++i)
                            for (int j = 0; j <= GN; ++j) {
                                const double x = -2.0 + 4.0 * i / GN, y = -2.0 + 4.0 * j / GN;
                                double z = fraw(x, y) - k;
                                if (!std::isfinite(z)) z = 1e9;
                                g[i][j] = z;
                            }
                        for (int i = 0; i < GN; ++i)
                            for (int j = 0; j < GN; ++j) {
                                const double xa = -2.0 + 4.0 * i / GN, xb = -2.0 + 4.0 * (i + 1) / GN;
                                const double ya = -2.0 + 4.0 * j / GN, yb = -2.0 + 4.0 * (j + 1) / GN;
                                std::array<std::array<double, 3>, 4> ep{};
                                int ne = 0;
                                auto edge = [&](double x1, double y1, double v1, double x2, double y2, double v2) {
                                    if ((v1 <= 0) != (v2 <= 0)) {
                                        const double t = v1 / (v1 - v2);
                                        ep[static_cast<std::size_t>(ne++)] = {x1 + t * (x2 - x1), y1 + t * (y2 - y1), k};
                                    }
                                };
                                edge(xa, ya, g[i][j], xb, ya, g[i + 1][j]);
                                edge(xb, ya, g[i + 1][j], xb, yb, g[i + 1][j + 1]);
                                edge(xb, yb, g[i + 1][j + 1], xa, yb, g[i][j + 1]);
                                edge(xa, yb, g[i][j + 1], xa, ya, g[i][j]);
                                if (ne == 2) drawSeg(ep[0][0], ep[0][1], ep[0][2], ep[1][0], ep[1][1], ep[1][2]);
                                else if (ne == 4) {
                                    drawSeg(ep[0][0], ep[0][1], ep[0][2], ep[1][0], ep[1][1], ep[1][2]);
                                    drawSeg(ep[2][0], ep[2][1], ep[2][2], ep[3][0], ep[3][1], ep[3][2]);
                                }
                            }
                    }
                } else if (sax == 2) {
                    if (tmpl == 1) {
                        if (std::abs(k) <= 1) {
                            const double r = std::sqrt(std::max(0.0, 1 - k * k));
                            std::vector<std::array<double, 3>> v;
                            for (int i = 0; i <= 40; ++i) {
                                const double a = 2 * 3.14159265358979323846 * i / 40;
                                v.push_back({k, r * std::cos(a), r * std::sin(a)});
                            }
                            drawPoly(v);
                        }
                    } else if (tmpl == 4) {
                        if (std::abs(k) <= 1) {
                            const double y = std::sqrt(std::max(0.0, 1 - k * k));
                            drawSeg(k, y, -1.5, k, y, 1.5);
                            if (y > 1e-7) drawSeg(k, -y, -1.5, k, -y, 1.5);
                        }
                    } else if (tmpl == 2 || tmpl == 3 || tmpl == 5 || tmpl == 0) {
                        std::vector<std::array<double, 3>> v;
                        for (int i = 0; i <= 48; ++i) {
                            const double y = -2.0 + 4.0 * i / 48;
                            double z = tmpl == 2 ? std::sqrt(k * k + y * y)
                                      : tmpl == 3 ? k * k - y * y
                                      : tmpl == 5 ? 0.5 * k + 0.25 * y : fraw(k, y);
                            if (!std::isfinite(z)) { if (v.size() > 1) drawPoly(v); v.clear(); continue; }
                            if (tmpl != 3 && tmpl != 5) z = std::clamp(z, -3.0, 3.0);
                            if (tmpl == 5 && std::abs(z) > 3.0) { if (v.size() > 1) drawPoly(v); v.clear(); continue; }
                            v.push_back({k, y, z});
                        }
                        if (v.size() > 1) drawPoly(v);
                    }
                } else {
                    if (tmpl == 1) {
                        if (std::abs(k) <= 1) {
                            const double r = std::sqrt(std::max(0.0, 1 - k * k));
                            std::vector<std::array<double, 3>> v;
                            for (int i = 0; i <= 40; ++i) {
                                const double a = 2 * 3.14159265358979323846 * i / 40;
                                v.push_back({r * std::cos(a), k, r * std::sin(a)});
                            }
                            drawPoly(v);
                        }
                    } else if (tmpl == 4) {
                        if (std::abs(k) <= 1) {
                            const double x = std::sqrt(std::max(0.0, 1 - k * k));
                            drawSeg(x, k, -1.5, x, k, 1.5);
                            if (x > 1e-7) drawSeg(-x, k, -1.5, -x, k, 1.5);
                        }
                    } else if (tmpl == 2 || tmpl == 3 || tmpl == 5 || tmpl == 0) {
                        std::vector<std::array<double, 3>> v;
                        for (int i = 0; i <= 48; ++i) {
                            const double x = -2.0 + 4.0 * i / 48;
                            double z = tmpl == 2 ? std::sqrt(x * x + k * k)
                                      : tmpl == 3 ? x * x - k * k
                                      : tmpl == 5 ? 0.5 * x + 0.25 * k : fraw(x, k);
                            if (!std::isfinite(z)) { if (v.size() > 1) drawPoly(v); v.clear(); continue; }
                            if (tmpl != 3 && tmpl != 5) z = std::clamp(z, -3.0, 3.0);
                            if (tmpl == 5 && std::abs(z) > 3.0) { if (v.size() > 1) drawPoly(v); v.clear(); continue; }
                            v.push_back({x, k, z});
                        }
                        if (v.size() > 1) drawPoly(v);
                    }
                }
            }
            if (graph3d_curve_count_ > 0) {
                for (int i = 0; i < graph3d_curve_count_; ++i) {
                    const auto &seg = graph3d_curve_segments_[static_cast<std::size_t>(i)];
                    int ax, ay, bx, by;
                    project(seg[0], seg[1], seg[2], ax, ay);
                    project(seg[3], seg[4], seg[5], bx, by);
                    gline(ax, ay, bx, by, kMagenta);
                }
            }
            if (graph3d_trace_on_) {
                double z = 0;
                if (tmpl == 0) z = fraw(graph3d_trace_x_, graph3d_trace_y_);
                else if (tmpl == 1) z = std::sqrt(std::max(0.0, 1 - graph3d_trace_x_ * graph3d_trace_x_ - graph3d_trace_y_ * graph3d_trace_y_));
                else if (tmpl == 2) z = std::sqrt(graph3d_trace_x_ * graph3d_trace_x_ + graph3d_trace_y_ * graph3d_trace_y_);
                else if (tmpl == 3) z = graph3d_trace_x_ * graph3d_trace_x_ - graph3d_trace_y_ * graph3d_trace_y_;
                else if (tmpl == 5) z = 0.5 * graph3d_trace_x_ + 0.25 * graph3d_trace_y_;
                if (!std::isfinite(z)) z = 0;
                int tx, ty; project(graph3d_trace_x_, graph3d_trace_y_, std::clamp(z, -3.0, 3.0), tx, ty);
                circle(f, tx, ty, 6, warning_ink(), true);
                circle(f, tx, ty, 9, warning_ink(), false);
            }
            static const char *lightNames[] = {"STUDIO", "HEAD", "DIR", "AMB", "RIM"};
            static const char *texNames[] = {"", " CHK", " STR", " BND", " RNG"};
            text_clipped(f, 44, 106, ("YAW " + format_number(graph3d_rot_[0] * 57.2958, 2) + " PIT " +
                                      format_number(graph3d_rot_[1] * 57.2958, 2) +
                                      (graph3d_auto_ ? " AUTO" : "") +
                                      (graph3d_style_ == 1 ? " SHADE" : graph3d_style_ == 2 ? " S+W" : "") +
                                      " LT " + lightNames[std::clamp(graph3d_light_, 0, 4)] +
                                      (graph3d_shadow_ ? " SHD" : "") +
                                      (graph3d_self_shadow_ ? " SS" : "") +
                                      texNames[std::clamp(graph3d_texture_, 0, 4)] +
                                      (graph3d_alpha_ < 100 ? " A" + std::to_string(graph3d_alpha_) : std::string())).c_str(),
                         graph3d_result_.empty() ? 54 : 36, muted(), 2);
            if (!graph3d_result_.empty()) {
                rounded_rect(f, 498, 102, 314, 52, 3, paper(), true, divider());
                FastIn rl(graph3d_result_);
                std::string ln; int yy = 108;
                while (getline(rl, ln) && yy < 150) {
                    text_clipped(f, 506, yy, ln, 38, ink(), 1);
                    yy += 14;
                }
            }
            f.text(24, 412, (std::string(templates[tmpl]) + "  " +
                             (tmpl == 0 ? "z=" + graph3d_expr_ : "template surface") +
                             (sax ? "  SEC " + std::string(sax == 1 ? "z" : sax == 2 ? "x" : "y") + "=" +
                                    format_number(graph3d_section_value_, 4) : "")).substr(0, 76).c_str(),
                   ink(), 2, false);
            hint_line(f, 24, 432, "ARROWS rotate  EXACT reset  FORMAT style  TOOLS light/shadow/implicit/section/trace", muted());
        }
    } else if (page_ == Page::Recursion) {
        if (rec_tab_ == 0) {
            ui::label(f,24,98,"RECURSION SEQUENCE",blue(),ui::Body,806);
            option_row(f, 24, 130, 806, 36, 1, "TYPE", rec_label(rec_type_), rec_selected_ == 0, true, -1, 2);
            const char *pname[4] = {"a(0)", "d / r / p", "q / b(0)", "b(0) / unused"};
            if (rec_type_ == 2) { pname[0] = "a(0)"; pname[1] = "p"; pname[2] = "q"; }
            if (rec_type_ == 3) { pname[0] = "a(0)"; pname[1] = "b(0)"; }
            const int pcount = rec_type_ == 3 ? 2 : rec_type_ == 2 ? 3 : 2;
            for (int i = 0; i < pcount; ++i) {
                char buf[32]; std::snprintf(buf, sizeof buf, "%g", rec_params_[static_cast<size_t>(i)]);
                option_row(f, 24, 172 + i * 40, 806, 34, i + 2, pname[i], buf,
                           rec_selected_ == i + 1, false, -1, 2);
            }
            char tb[32]; std::snprintf(tb, sizeof tb, "%d", rec_terms_);
            option_row(f, 24, 172 + pcount * 40, 806, 34, pcount + 2, "TERMS", tb, rec_selected_ == pcount + 1, false, -1, 2);
            option_row(f, 24, 172 + (pcount + 1) * 40, 806, 34, pcount + 3, "SUM DISPLAY", rec_sum_ ? "On" : "Off",
                       rec_selected_ == pcount + 2, false, -1, 2);
            hint_line(f, 24, 390, "UP/DN row  LEFT/RIGHT change  type+OK edit  TABLE/GRAPH show table/graph", muted());
            hint_line(f, 24, 414, "SHIFT+LEFT/RIGHT: Sequence / Table / Graph", muted());
        } else if (rec_tab_ == 1) {
            ui::label(f,24,98,rec_label(rec_type_).c_str(),blue(),ui::Body,806);
            f.rect(24, 132, 806, 28, selection());
            f.text(40, 136, "n", kWhite, 2, false);
            f.text(130, 136, "a(n)", kWhite, 2, false);
            if (rec_sum_) f.text(360, 136, "SUM a(k)", kWhite, 2, false);
            f.rect(24, 160, 806, 260, paper());
            double cumulative = 0;
            const int shown = std::min(rec_terms_, 9);
            for (int n = 0; n <= shown; ++n) {
                const double v = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n);
                cumulative += v;
                if (n == shown) break;
                const int y = 168 + n * 26;
                if (n & 1) f.rect(24, y - 2, 806, 26, divider());
                f.text(40, y, std::to_string(n).c_str(), ink(), 2, false);
                f.text(130, y, format_number(v, 8).c_str(), ink(), 2, false);
                if (rec_sum_) f.text(360, y, format_number(cumulative, 8).c_str(), ink(), 2, false);
            }
            ui::label(f,24,414,"SEQUENCE TABLE / SHIFT+LEFT/RIGHT tabs  STORE: toggle sum column",muted(),ui::Caption,806);
        } else {
            const int x0 = 54, y0 = 98, w = 760, h = 296;
            const int mode = std::clamp(rec_graph_mode_, 0, 2);
            static const char *modeNames[] = {"POINTS", "JOINED", "WEB / PHASE"};
            ui::label(f,24,82,(std::string("GRAPH / ") + (mode == 2 ? (rec_type_ == 3 ? "PHASE" : "WEB") : modeNames[mode])).c_str(),blue(),ui::Body,806);
            if (mode == 2 && rec_type_ == 3) {
                // Phase graph: (a(n), a(n+1)) for Fibonacci.
                double xmn = 1e300, xmx = -1e300, ymn = 1e300, ymx = -1e300;
                const int nterms = std::min(rec_terms_, 40);
                for (int n = 0; n < nterms; ++n) {
                    const double x = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n);
                    const double y = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n + 1);
                    xmn = std::min(xmn, x); xmx = std::max(xmx, x); ymn = std::min(ymn, y); ymx = std::max(ymx, y);
                }
                if (!(xmx > xmn)) { xmn -= 1; xmx += 1; }
                if (!(ymx > ymn)) { ymn -= 1; ymx += 1; }
                const double padx = (xmx - xmn) * 0.1 + 1e-6, pady = (ymx - ymn) * 0.1 + 1e-6;
                xmn -= padx; xmx += padx; ymn -= pady; ymx += pady;
                draw_grid_axes(f, x0, y0, w, h, xmn, xmx, ymn, ymx, true);
                auto mx = [&](double x) { return x0 + int((x - xmn) / (xmx - xmn) * (w - 1)); };
                auto my = [&](double y) { return y0 + int((ymx - y) / (ymx - ymn) * (h - 1)); };
                int px = 0, py = 0;
                for (int n = 0; n < nterms; ++n) {
                    const double x = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n);
                    const double y = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n + 1);
                    const int sx = mx(x), sy = my(y);
                    if (n) f.line(px, py, sx, sy, blue());
                    circle(f, sx, sy, 3, kOrange, true);
                    px = sx; py = sy;
                }
            } else if (mode == 2) {
                // Web/cobweb graph for one-term recurrences on [lo,hi].
                double lo = rec_params_[0], hi = rec_params_[0];
                const int nterms = std::min(rec_terms_, 48);
                for (int n = 0; n <= nterms; ++n) {
                    const double v = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n);
                    lo = std::min(lo, v); hi = std::max(hi, v);
                }
                const double pad = (hi - lo) * 0.25 + 1.0;
                lo -= pad; hi += pad;
                draw_grid_axes(f, x0, y0, w, h, lo, hi, lo, hi, true);
                auto mx = [&](double x) { return x0 + int((x - lo) / (hi - lo) * (w - 1)); };
                auto my = [&](double y) { return y0 + int((hi - y) / (hi - lo) * (h - 1)); };
                f.line(mx(lo), my(lo), mx(hi), my(hi), gray()); // y = x
                auto fnext = [&](double x) {
                    if (rec_type_ == 0) return x + rec_params_[1];
                    if (rec_type_ == 1) return x * rec_params_[1];
                    return x * rec_params_[1] + rec_params_[2];
                };
                int px = 0, py = 0; bool have = false;
                for (int i = 0; i <= 160; ++i) {
                    const double x = lo + (hi - lo) * i / 160.0;
                    const double y = fnext(x);
                    if (y < lo || y > hi) { have = false; continue; }
                    const int sx = mx(x), sy = my(y);
                    if (have) f.line(px, py, sx, sy, blue());
                    px = sx; py = sy; have = true;
                }
                double u = rec_params_[0];
                for (int n = 0; n < nterms; ++n) {
                    const double un = u, un1 = fnext(u);
                    if (un < lo || un > hi || un1 < lo || un1 > hi) break;
                    f.line(mx(un), my(un), mx(un), my(un1), kOrange);
                    f.line(mx(un), my(un1), mx(un1), my(un1), kOrange);
                    circle(f, mx(un1), my(un1), 3, warning_ink(), true);
                    u = un1;
                }
            } else {
                // Sequence plot/joined on auto viewport.
                const int nterms = std::clamp(rec_terms_, 2, 64);
                double ymn = 1e300, ymx = -1e300;
                for (int n = 0; n < nterms; ++n) {
                    const double v = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n);
                    if (!std::isfinite(v)) continue;
                    ymn = std::min(ymn, v); ymx = std::max(ymx, v);
                }
                if (!(ymx > ymn)) { ymn -= 1; ymx += 1; }
                const double pad = (ymx - ymn) * 0.15 + 0.5;
                ymn -= pad; ymx += pad;
                const double xmax = std::max(1, nterms - 1);
                draw_grid_axes(f, x0, y0, w, h, 0, xmax, ymn, ymx, true);
                auto mx = [&](double x) { return x0 + int(x / xmax * (w - 1)); };
                auto my = [&](double y) { return y0 + int((ymx - y) / (ymx - ymn) * (h - 1)); };
                int px = 0, py = 0; bool have = false;
                for (int n = 0; n < nterms; ++n) {
                    const double v = rec_value(rec_params_[0], rec_params_[1], rec_params_[2], rec_params_[3], rec_type_, n);
                    if (!std::isfinite(v)) { have = false; continue; }
                    const int sx = mx(n), sy = my(v);
                    if (mode == 1 && have) f.line(px, py, sx, sy, blue());
                    circle(f, sx, sy, 3, kOrange, true);
                    px = sx; py = sy; have = true;
                }
            }
            hint_line(f, 24, 402, "OK: cycle Points / Joined / Web-Phase  ARROWS: change params  SHIFT+LR tabs", muted());
            hint_line(f, 24, 422, (std::string("TYPE: ") + rec_label(rec_type_)).substr(0, 90).c_str(), muted());
        }
    } else if (page_ == Page::NumIneq) {
        if (ineq_tab_ == 0) {
            ui::label(f,24,98,"NUMERIC INEQUALITY SETUP",blue(),ui::Body,806);
            option_row(f, 24, 132, 806, 36, 1, "DEGREE", std::to_string(ineq_degree_), ineq_selected_ == 0, true, -1, 2);
            static const char *rels[] = {"< 0", "<= 0", "> 0", ">= 0"};
            option_row(f, 24, 172, 806, 34, 2, "RELATION", rels[std::clamp(ineq_relation_, 0, 3)], ineq_selected_ == 1, true, -1, 2);
            for (int i = 0; i <= ineq_degree_; ++i) {
                char buf[32]; std::snprintf(buf, sizeof buf, "%g", ineq_coeff_[static_cast<size_t>(i)]);
                const char *names[] = {"const", "x", "x^2", "x^3", "x^4"};
                const int power = ineq_degree_ - i;
                option_row(f, 24, 214 + i * 38, 806, 32, i + 3, names[std::clamp(power, 0, 4)], buf, ineq_selected_ == i + 2, false, -1, 2);
            }
            hint_line(f, 24, 392, "UP/DN row  LEFT/RIGHT degree/relation  type+OK coefficient  EXACT solve", muted());
        } else {
            ui::label(f,24,100,"INEQUALITY RESULT",blue(),ui::Body,806);
            const std::string text = ineq_result_.empty() ? "PRESS EXACT TO SOLVE" : ineq_result_;
            std::string wrapped = wrap_lines(text, 42);
            int yy = 140;
            FastIn ls(wrapped);
            std::string ln;
            while (getline(ls, ln) && yy < 300) { text_clipped(f, 28, yy, ln, 60, ink(), 3); yy += 32; }
            f.text(28, 330, "Solution intervals computed from real roots and sign chart", muted(), 2, false);
            hint_line(f, 24, 390, "SHIFT+LEFT: Setup  EXACT: solve again  HOME: Calculate", muted());
        }
    } else if (page_ == Page::Python) {
        if (py_tab_ == 0) {
            ui::label(f,24,98,"PYTHON EDITOR - module.py",blue(),ui::Body,806);
            f.rect(24, 128, 806, 280, paper());
            f.rect(24, 128, 806, 280, paper());
            f.line(24, 128, 830, 128, divider());
            int lineNo = 1;
            int y = 134;
            FastIn lines(py_script_);
            std::string ln;
            while (getline(lines, ln) && y < 390) {
                char num[8]; std::snprintf(num, sizeof num, "%2d", lineNo++);
                f.text(28, y, num, muted(), 1, false);
                text_clipped(f, 54, y, ln, 80, ink(), 2);
                y += 19;
            }
            hint_line(f, 24, 420, "TYPE: append code  OK: newline  EXACT: run  DEL: backspace  AC: clear  SHIFT+RIGHT: Shell", muted());
        } else {
            ui::label(f,24,98,"PYTHON SHELL (bounded PyLite subset)",blue(),ui::Body,806);
            // Output console on the left, simulated graphics canvas on the right.
            f.rect(24, 128, 470, 288, paper());
            f.rect(24, 128, 470, 288, divider());
            int y = 136;
            if (!py_output_.empty()) {
                FastIn out(py_output_);
                std::string ln;
                while (getline(out, ln) && y < 360) {
                    text_clipped(f, 32, y, ln, 37, ink(), 2);
                    y += 22;
                }
            }
            if (!py_error_.empty()) {
                text_clipped(f, 32, 360, ("ERROR: " + py_error_), 37, warning_ink(), 2);
                text_clipped(f, 32, 386, py_error_.substr(py_error_.size() > 34 ? py_error_.size() - 34 : 0), 37, warning_ink(), 1);
            }
            if (py_output_.empty() && py_error_.empty()) f.text(32, 140, "RUN A SCRIPT FROM EDITOR (EXACT)", muted(), 2, false);
            text_clipped(f, 32, 398, ("STEPS " + std::to_string(py_steps_) + " / DRAW CMDS " + std::to_string(py_draw_.size())).c_str(),
                         46, muted(), 1);
            // canvas 192x384 mapped into 150x300 region on the right
            const int cx = 548, cy = 120, cw = 150, ch = 300;
            f.rect(cx, cy, cw, ch, ink());
            auto mapx = [&](double x) { return cx + int(x * cw / 192.0); };
            auto mapy = [&](double y) { return cy + int(y * ch / 384.0); };
            for (const auto &cmd : py_draw_) {
                const uint16_t col = py_color(cmd.color);
                switch (cmd.type) {
                case PyDrawCommand::Type::Clear:
                    f.rect(cx, cy, cw, ch, col);
                    break;
                case PyDrawCommand::Type::Pixel:
                    f.rect(mapx(cmd.a), mapy(cmd.b), 2, 2, col);
                    break;
                case PyDrawCommand::Type::Line:
                    f.line(mapx(cmd.a), mapy(cmd.b), mapx(cmd.c), mapy(cmd.d), col);
                    break;
                case PyDrawCommand::Type::Rect:
                    f.rect(mapx(cmd.a), mapy(cmd.b), std::max(1, int(cmd.c * cw / 192.0)), std::max(1, int(cmd.d * ch / 384.0)), col);
                    break;
                case PyDrawCommand::Type::Circle:
                    circle(f, mapx(cmd.a), mapy(cmd.b), std::max(2, int(cmd.c * cw / 192.0)), col, false);
                    break;
                case PyDrawCommand::Type::Text:
                    text_clipped(f, mapx(cmd.a), mapy(cmd.b), cmd.text, 16, col, 1);
                    break;
                }
            }
            hint_line(f, 24, 420, "SHIFT+LEFT: Editor  OK/EXACT: run again  AC: clear output  (PyLite bounded subset)", muted());
        }
    } else if (page_ == Page::BaseN) {
        ui::label(f,24,98,"BASE-N CALCULATOR (32-BIT WORD)",blue(),ui::Body,806);
        const char *bname = base_input_ == 16 ? "HEX" : base_input_ == 8 ? "OCT" : base_input_ == 2 ? "BIN" : "DEC";
        option_row(f, 24, 126, 806, 34, 1, "INPUT BASE", std::string(bname) + "  (FORMAT cycles)", true, true, -1, 2);
        rounded_rect(f, 24, 170, 806, 46, 4, paper(), true, muted());
        text_clipped(f, 36, 184, (base_entry_ + "_").substr(0, 64), 84, ink(), 2);
        const uint32_t v = base_value_;
        option_row(f, 24, 232, 806, 30, 2, "HEX", format_base_n(v, 16), false, false, -1, 2);
        option_row(f, 24, 266, 806, 30, 3, "DEC", format_base_n(v, 10) + "  (signed " + std::to_string(static_cast<int32_t>(v)) + ")", false, false, -1, 2);
        option_row(f, 24, 300, 806, 30, 4, "OCT", format_base_n(v, 8), false, false, -1, 2);
        option_row(f, 24, 334, 806, 30, 5, "BIN", format_base_n(v, 2), false, false, -1, 2);
        std::string bits = format_base_n(v, 2);
        while (bits.size() < 32) bits = "0" + bits;
        std::string grouped;
        for (int i = 0; i < 32; i += 4) { if (i) grouped += ' '; grouped += bits.substr(static_cast<std::size_t>(i), 4); }
        text_clipped(f, 24, 370, grouped, 80, muted(), 1);
        if (!base_error_.empty()) text_clipped(f, 24, 386, base_error_, 80, warning_ink(), 2);
        else text_clipped(f, 24, 386, "Logical ops: & | ^ ~ << >> AND OR XOR NOT; prefixes 0x 0o 0b", 80, muted(), 1);
        hint_line(f, 24, 432, "FORMAT cycles input base  OK/EXACT evaluate  DEL back  AC clear  HOME Calculate", muted());
    } else if (page_ == Page::Financial) {
        if (fin_tab_ == 0) {
            ui::label(f,24,96,"FINANCIAL CALCULATOR",blue(),ui::Body,806);
            static const char *modes[] = {"Simple Interest", "Compound Interest", "Cash Flow", "Amortization",
                                          "Interest Conversion", "Cost / Sell / Margin", "Days Calculation",
                                          "Depreciation", "Bond Calculation"};
            for (int i = 0; i < 9; ++i) {
                const int y = 118 + i * 24;
                option_row(f, 24, y, 806, 24, i + 1, modes[i], "", i == fin_mode_, false, -1, 2);
            }
            text_clipped(f, 24, 344, ("RESULT: " + (fin_result_.empty() ? "select mode, set values, solve in Setup" : fin_result_)).c_str(),
                         100, blue(), 2);
            hint_line(f, 24, 416, "UP/DN mode  OK Setup  SHIFT+LR tab  GRAPH balance preview", muted());
        } else if (fin_tab_ == 1) {
            static const char *modes[] = {"Simple Interest", "Compound Interest", "Cash Flow", "Amortization",
                                          "Interest Conversion", "Cost / Sell / Margin", "Days Calculation",
                                          "Depreciation", "Bond Calculation"};
            ui::label(f,24,98,(std::string("FINANCIAL SETUP / ") + modes[std::clamp(fin_mode_, 0, 8)]).substr(0, 66).c_str(),blue(),ui::Body,806);
            const int cnt = kFinFieldCount[std::clamp(fin_mode_, 0, 8)];
            for (int i = 0; i < cnt; ++i) {
                char buf[32]; std::snprintf(buf, sizeof buf, "%g", fin_params_[static_cast<size_t>(i)]);
                option_row(f, 24, 118 + i * 29, 806, 26, i + 1, finance_param_name(fin_mode_, i), buf,
                           i == fin_selected_, false, -1, 2);
            }
            const std::string solveVal = fin_solve_field_ < 0 ? std::string("Off") :
                                         finance_param_name(fin_mode_, fin_solve_field_);
            char tbuf[32]; std::snprintf(tbuf, sizeof tbuf, "%g", fin_target_);
            option_row(f, 24, 118 + cnt * 29, 806, 26, cnt + 1, "Solve For", solveVal, fin_selected_ == cnt, false, -1, 2);
            option_row(f, 24, 118 + (cnt + 1) * 29, 806, 26, cnt + 2, "Target Result", tbuf, fin_selected_ == cnt + 1, false, -1, 2);
            std::string res = fin_result_;
            for (char &ch : res) if (ch == '\n') ch = ' ';
            text_clipped(f, 24, 300, ("RESULT: " + res).c_str(), 96, blue(), 2);
            hint_line(f, 24, 380, "UP/DN row  OK edit/cycle  EXACT solve (or solve-for)  GRAPH preview  SHIFT+R table", muted());
            hint_line(f, 24, 406, "Values are finite bounded numeric formulas; no banking/rounding guarantees claimed.", muted());
        } else if (fin_tab_ == 3) {
            ui::label(f,24,98,"AMORTIZATION TABLE",blue(),ui::Body,806);
            auto r = amortization(fin_params_[0], fin_params_[1], fin_params_[2], fin_params_[3]);
            if (fin_mode_ != 3) {
                text_clipped(f, 24, 136, "Select Amortization mode to build a payment schedule.", 82, muted(), 2);
            } else if (!r.ok) {
                text_clipped(f, 24, 136, ("ERROR: " + r.error).c_str(), 82, warning_ink(), 2);
            } else {
                const int totalRows = r.numberOfPayments;
                const int perPage = 10;
                const int pages = std::max(1, (totalRows + perPage - 1) / perPage);
                fin_table_page_ = std::clamp(fin_table_page_, 0, pages - 1);
                const int startRow = fin_table_page_ * perPage + 1;
                const int endRow = std::min(totalRows, startRow + perPage - 1);
                f.rect(24, 122, 806, 22, selection());
                f.text(34, 125, "PERIOD   PAYMENT     INTEREST    PRINCIPAL   BALANCE", kWhite, 2, false);
                const double rate = fin_params_[1] / 100.0 / std::max(1.0, fin_params_[3]);
                double balance = fin_params_[0];
                int y = 150;
                for (int k = 1; k <= totalRows; ++k) {
                    const double interest = balance * rate;
                    double principalPart = r.payment - interest;
                    if (k == totalRows) principalPart = balance;
                    if (balance - principalPart < 1e-8 && k == totalRows) principalPart = balance;
                    balance = std::max(0.0, balance - principalPart);
                    if (k >= startRow && k <= endRow) {
                        char row[96];
                        std::snprintf(row, sizeof row, "%4d  %9.2f  %9.2f  %9.2f  %10.2f",
                                      k, r.payment, interest, principalPart, balance);
                        f.text(28, y, row, ink(), 2, false);
                        y += 21;
                    }
                }
                text_clipped(f, 24, 370, ("PAYMENT " + format_number(r.payment, 8) + "  ROWS " +
                                          std::to_string(startRow) + "-" + std::to_string(endRow) + " OF " +
                                          std::to_string(totalRows) + "  PAGE " + std::to_string(fin_table_page_ + 1) +
                                          "/" + std::to_string(pages)).c_str(), 94, muted(), 1);
            }
            hint_line(f, 24, 410, "UP/DN page  OK next page  BACK Setup  SHIFT+LR tabs", muted());
        } else {
            const int x0 = 54, y0 = 98, w = 760, h = 276;
            draw_grid_axes(f, x0, y0, w, h, 0, 30, 0, 3000, grid_);
            const double rate = fin_params_[1] / 100.0, principal = fin_params_[0];
            int px = 0, py = 0;
            for (int i = 0; i <= 60; ++i) {
                const double t = i / 2.0;
                double v = principal;
                if (fin_mode_ == 0) v = principal * (1 + rate * t);
                else if (fin_mode_ == 1) {
                    const double n = std::max(1.0, fin_params_[3]);
                    v = principal * pow_calc(1 + rate / n, n * t);
                } else v = principal * exp_calc(-0.08 * t) + 100;
                v = std::clamp(v, 0.0, 3000.0);
                const int x = x0 + int(50 * t / 30.0 * (w - 1));
                const int y = y0 + int((3000 - v) / 3000.0 * (h - 1));
                if (i) f.line(px, py, x, y, blue());
                px = x; py = y;
            }
            const std::string first = fin_result_.substr(0, fin_result_.find('\n'));
            text_clipped(f, 24, 384, ("BALANCE PREVIEW / " + first).c_str(), 66, ink(), 2);
        }
    } else if (page_ == Page::Distribution) {
        static const char *dnames[] = {"Normal", "Student t", "Chi-square", "F", "Binomial", "Poisson", "Geometric", "Hypergeometric"};
        const char *tails[] = {dist_kind_>=4 ? "P(X = x)" : "Density", "P(X <= x)", "P(X >= x)", "P(x <= X <= upper)", "Inverse CDF"};
        const auto dk = distribution_kind_from_index(dist_kind_);
        if (dist_tab_ == 0) {
            ui::label(f,24,98,"Choose a distribution",blue(),ui::Body,806);
            for (int i = 0; i < 8; ++i) {
                const int y = 128 + i * 34;
                option_row(f, 24, y, 806, 32, i + 1, dnames[i], i == dist_kind_ ? "CURRENT" : "", i == dist_selected_, false, -1, 2);
            }
            hint_line(f, 24, 414, "Up / Down   Select       OK   Set up", muted());
        } else if (dist_tab_ == 1) {
            ui::label(f,24,95,distribution_name(dk),muted());
            int row=0;
            auto field = [&](std::string_view key,std::string_view value) {
                option_row(f,24,120+row*35,806,32,0,key,value,row==dist_selected_);
                ++row;
            };
            for (int i=0;i<distribution_param_count(dk);++i)
                field(distribution_param_name(dk,i),format_number(dist_params_[i],10));
            field("Data",dist_source_ ? "List "+std::to_string(dist_source_) : "Variable");
            field("Calculation",tails[dist_tail_]);
            if (!dist_source_) field(dist_tail_==4 ? "Probability" : dist_tail_==3 ? "Lower" : "x",format_number(dist_x_,10));
            if (dist_tail_==3) field("Upper",format_number(dist_upper_,10));
            if (!expr_.empty()) {
                ui::label(f,24,370,"Entry   "+expr_,blue(),Body,400);
                if (!message_.empty()) ui::label(f,438,371,message_,warning_ink(),Caption,390);
            }
            hint_line(f,24,407,"Left / Right   Change data or calculation      OK   Save      Exact   Calculate",muted());
        } else if (dist_source_ || dist_tail_) {
            ui::label(f,24,98,std::string(distribution_name(dk))+"     /     "+tails[dist_tail_],blue());
            if (dist_source_) text_right(f,826,98,"List "+std::to_string(dist_source_),muted());
            FastIn lines(dist_result_);
            std::string line;
            for(int row=0;row<7 && getline(lines,line);++row) {
                if (!(row%2)) rounded_rect(f,24,132+row*36,806,34,7,panel());
                auto separator=line.find("    =    ");
                auto index=line.find("    ");
                const int y=139+row*36;
                if (separator==std::string::npos || index>=separator)
                    ui::label(f,38,y,line,muted(),Body,764);
                else {
                    std::string_view cells(line);
                    ui::label(f,38,y,cells.substr(0,index),muted(),Body,60);
                    ui::label(f,124,y,cells.substr(index+4,separator-index-4),ink(),Body,286);
                    auto result=cells.substr(separator+9);
                    ui::label(f,816-std::min(388,measure(result)),y,result,blue(),Body,388);
                }
            }
            hint_line(f,24,406,"Up / Down   Scroll results       OK   Edit setup",muted());
        } else {
            ui::label(f,24,100,dnames[std::clamp(dist_kind_,0,7)],blue());
            int y = 136;
            FastIn lines(dist_result_);
            std::string ln;
            while (getline(lines, ln) && y < 350) {
                ui::label(f,28,y,ln,ink(),Body,304);
                y+=26;
            }
            if (dist_result_.empty()) ui::label(f,28,148,"Calculate in Setup",muted());
            // Draw the distribution curve over a sensible window.
            const auto params = dist_params_native(dist_kind_, dist_params_);
            double xmin = -4, xmax = 4;
            if (dist_kind_ == 0) { const double m = dist_params_[0], sd = std::max(0.01, std::abs(dist_params_[1])); xmin = m - 4 * sd; xmax = m + 4 * sd; }
            else if (dist_kind_ == 4) { xmin = 0; xmax = std::max(5.0, dist_params_[0]); }
            else if (dist_kind_ == 5) { xmin = 0; xmax = std::max(5.0, ceil_calc(dist_params_[0] + 4 * std::sqrt(std::max(0.0, dist_params_[0])))); }
            else if (dist_kind_ == 6) { xmin = 1; xmax = std::max(8.0, ceil_calc(5.0 / std::max(0.05, dist_params_[0]))); }
            else if (dist_kind_ == 7) { xmin = 0; xmax = std::max(5.0, std::min(dist_params_[2], dist_params_[0])); }
            else { xmin = 0; xmax = std::max(8.0, 2.5 * std::max(1.0, dist_params_[0] + dist_params_[1])); }
            std::array<double, 120> ys{};
            double ymax = 1e-9;
            for (int i = 0; i < 120; ++i) {
                const double x = xmin + (xmax - xmin) * i / 119.0;
                double p = 0; std::string err;
                if (distribution_pdf(dk, params, x, p, err) && std::isfinite(p)) ys[static_cast<size_t>(i)] = std::max(0.0, p);
                ymax = std::max(ymax, ys[static_cast<size_t>(i)]);
            }
            ymax *= 1.15;
            const int x0 = 340, y0 = 138, w = 470, h = 230;
            draw_grid_axes(f, x0, y0, w, h, xmin, xmax, 0, ymax, true);
            int px = 0, py = 0;
            for (int i = 0; i < 120; ++i) {
                const int x = x0 + i * (w - 1) / 119;
                const int y2 = y0 + int((1 - ys[static_cast<size_t>(i)] / ymax) * (h - 1));
                if (i) f.line(px, py, x, y2, blue());
                px = x; py = y2;
            }
            // mark x value
            if (dist_x_ >= xmin && dist_x_ <= xmax) {
                const int xm = x0 + int((dist_x_ - xmin) / (xmax - xmin) * (w - 1));
                f.line(xm, y0, xm, y0 + h - 1, warning_ink());
            }
            hint_line(f, 24, 400, "EXACT: recompute  SHIFT+LEFT: Setup  HOME: Calculate", muted());
        }
    } else if (page_ == Page::Geometry) {
        ui::label(f,24,98,"GEOMETRY / DRAW & MEASURE",blue(),ui::Body,806);
        static const char *shapes[] = {"Triangle", "Circle + Tangent", "Right Triangle", "Quadrilateral"};
        const int objCount = std::max(1, geom_scene_.count);
        geom_selected_ = std::clamp(geom_selected_, 0, objCount - 1);
        text_clipped(f, 430, 98, (std::string(shapes[std::clamp(geom_shape_, 0, 3)]) + "  OBJ " +
                                  std::to_string(geom_scene_.count ? geom_selected_ + 1 : 0) + "/" +
                                  std::to_string(geom_scene_.count)).c_str(), 38, muted(), 2);
        const int x0 = 60, y0 = 126, w = 560, h = 250;
        auto draw_axes_over = [&]() {
            for (int i = 0; i <= 10; ++i) {
                f.line(x0 + i * (w - 1) / 10, y0, x0 + i * (w - 1) / 10, y0 + h - 1, kCyan);
                f.line(x0, y0 + i * (h - 1) / 10, x0 + w - 1, y0 + i * (h - 1) / 10, kCyan);
            }
            f.line(x0 + (w - 1) / 2, y0, x0 + (w - 1) / 2, y0 + h - 1, ink());
            f.line(x0, y0 + (h - 1) / 2, x0 + w - 1, y0 + (h - 1) / 2, ink());
        };
        if (geom_bg_mode_ == 0) {
            draw_grid_axes(f, x0, y0, w, h, -5, 5, -3, 3, true);
        } else if (geom_bg_mode_ == 1) {
            f.rect(x0, y0, w, h, paper());
            f.rect(x0, y0, w, 1, divider());
            f.rect(x0, y0 + h - 1, w, 1, divider());
            f.rect(x0, y0, 1, h, divider());
            f.rect(x0 + w - 1, y0, 1, h, divider());
        } else {
            f.rect(x0, y0, w, h, paper());
            if (geom_bg_w_ > 0 && geom_bg_h_ > 0) {
                const uint16_t strong = geom_bg_tone_ == 0 ? gray() : (geom_bg_tone_ == 1 ? muted() : 0x18e3);
                const uint16_t mid = geom_bg_tone_ == 0 ? divider() : (geom_bg_tone_ == 1 ? gray() : 0x52aa);
                const uint16_t faint = geom_bg_tone_ == 0 ? (dark_palette ? panel() : 0xf7be) : (geom_bg_tone_ == 1 ? divider() : 0x9492);
                const int ow = std::clamp(geom_bg_w_, 1, 32), oh = std::clamp(geom_bg_h_, 1, 32);
                const bool warp = geom_bg_angle_ != 0.0 || geom_bg_scale_x_ != 1.0 ||
                                  geom_bg_scale_y_ != 1.0 || geom_bg_shear_x_ != 0.0 ||
                                  geom_bg_shear_y_ != 0.0 || geom_bg_pan_x_ != 0.0 || geom_bg_pan_y_ != 0.0;
                const int gw = warp ? 32 : ow, gh = warp ? 32 : oh;
                const double rad = (geom_bg_rot_ * 90.0 + geom_bg_angle_) * 0.017453292519943295;
                const double cs = std::cos(rad), sn = std::sin(rad);
                const double det = 1.0 - geom_bg_shear_x_ * geom_bg_shear_y_;
                auto bg_sample = [&](int px, int py) -> double {
                    return geom_bg_pixels_[static_cast<std::size_t>(py * 32 + px)];
                };
                for (int gy = 0; gy < gh; ++gy) {
                    const int yA = y0 + gy * h / gh, yB = y0 + (gy + 1) * h / gh;
                    const double v = (gy + 0.5) / gh;
                    for (int gx = 0; gx < gw; ++gx) {
                        const int xA = x0 + gx * w / gw, xB = x0 + (gx + 1) * w / gw;
                        const double u = (gx + 0.5) / gw;
                        const double px = u - 0.5 - geom_bg_pan_x_;
                        const double py = v - 0.5 - geom_bg_pan_y_;
                        const double rx = px * cs + py * sn;
                        const double ry = -px * sn + py * cs;
                        const double xs = rx / geom_bg_scale_x_;
                        const double ys = ry / geom_bg_scale_y_;
                        double su = 0.5 + (xs - geom_bg_shear_x_ * ys) / det;
                        double sv = 0.5 + (ys - geom_bg_shear_y_ * xs) / det;
                        if (geom_bg_flip_h_) su = 1.0 - su;
                        if (geom_bg_flip_v_) sv = 1.0 - sv;
                        if (su < 0.0 || su > 1.0 || sv < 0.0 || sv > 1.0) continue;
                        const double cu = geom_bg_crop_[0] + su * (geom_bg_crop_[2] - geom_bg_crop_[0]);
                        const double cv = geom_bg_crop_[1] + sv * (geom_bg_crop_[3] - geom_bg_crop_[1]);
                        const double sx = std::clamp(cu * ow - 0.5, 0.0, double(ow - 1));
                        const double sy = std::clamp(cv * oh - 0.5, 0.0, double(oh - 1));
                        const int ix = static_cast<int>(sx), iy = static_cast<int>(sy);
                        const int ix1 = std::min(ix + 1, ow - 1), iy1 = std::min(iy + 1, oh - 1);
                        const double fx = sx - ix, fy = sy - iy;
                        const double gd = bg_sample(ix, iy) * (1 - fx) * (1 - fy) +
                                          bg_sample(ix1, iy) * fx * (1 - fy) +
                                          bg_sample(ix, iy1) * (1 - fx) * fy +
                                          bg_sample(ix1, iy1) * fx * fy;
                        uint16_t c = paper();
                        if (gd < 64.0) c = strong;
                        else if (gd < 140.0) c = mid;
                        else if (gd < 220.0) c = faint;
                        if (c != paper()) f.rect(xA, yA, std::max(1, xB - xA), std::max(1, yB - yA), c);
                    }
                }
            }
            if (geom_bg_mode_ == 3) draw_axes_over();
            else {
                f.rect(x0, y0, w, 1, gray());
                f.rect(x0, y0 + h - 1, w, 1, gray());
                f.rect(x0, y0, 1, h, gray());
                f.rect(x0 + w - 1, y0, 1, h, gray());
            }
        }
        auto mapx = [&](double x) { return x0 + int((x + 5) / 10 * (w - 1)); };
        auto mapy = [&](double y) { return y0 + int((3 - y) / 6 * (h - 1)); };
        auto draw_clipped = [&](double x1, double y1, double dx, double dy, int kind, uint16_t color) {
            double t0 = -1e9, t1 = 1e9;
            if (kind == 1 || kind == 4) { t0 = 0; t1 = 1; }
            else if (kind == 3) { t0 = 0; }
            auto clip = [&](double p, double q) -> bool {
                if (std::abs(p) < 1e-12) return q >= 0;
                const double r = q / p;
                if (p < 0) { if (r > t1) return false; if (r > t0) t0 = r; }
                else { if (r < t0) return false; if (r < t1) t1 = r; }
                return true;
            };
            if (!clip(-dx, x1 + 5) || !clip(dx, 5 - x1) || !clip(-dy, y1 + 3) || !clip(dy, 3 - y1) || t0 > t1)
                return;
            const double ax = x1 + dx * t0, ay = y1 + dy * t0;
            const double bx = x1 + dx * t1, by = y1 + dy * t1;
            f.line(mapx(ax), mapy(ay), mapx(bx), mapy(by), color);
        };
        const auto &geom_palette = kSheetPalette;
        for (int i = 0; i < geom_scene_.count; ++i) {
            const auto &s = geom_scene_.shapes[static_cast<std::size_t>(i)];
            if (s.hidden || s.count <= 0) continue;
            const bool sel = i == geom_selected_;
            const uint16_t color = sel ? kOrange : (s.color > 0 ? geom_palette[s.color] : blue());
            if (s.kind == 0) {
                circle(f, mapx(s.x[0]), mapy(s.y[0]), sel ? 6 : 4, color, true);
            } else if (s.kind >= 1 && s.kind <= 4) {
                const double dx = s.x[1] - s.x[0], dy = s.y[1] - s.y[0];
                draw_clipped(s.x[0], s.y[0], dx, dy, s.kind, color);
                circle(f, mapx(s.x[0]), mapy(s.y[0]), 4, kOrange, true);
                circle(f, mapx(s.x[1]), mapy(s.y[1]), 4, kOrange, true);
            } else if (s.kind == 5) {
                const double cx = s.x[0], cy = s.y[0];
                const double rx = std::abs(s.x[1] - cx), ry = std::abs(s.y[1] - cy);
                const double r = std::sqrt(rx * rx + ry * ry);
                bool first = true; int px = 0, py = 0;
                for (int k = 0; k <= 96; ++k) {
                    const double a = 2 * 3.14159265358979323846 * k / 96.0;
                    const int sx = mapx(cx + r * std::cos(a)), sy = mapy(cy + r * std::sin(a));
                    if (!first) f.line(px, py, sx, sy, color);
                    px = sx; py = sy; first = false;
                }
                circle(f, mapx(cx), mapy(cy), 4, kOrange, true);
            } else if (s.kind == 6) {
                for (int k = 0; k < s.count; ++k) {
                    const int j = (k + 1) % s.count;
                    f.line(mapx(s.x[static_cast<std::size_t>(k)]), mapy(s.y[static_cast<std::size_t>(k)]),
                           mapx(s.x[static_cast<std::size_t>(j)]), mapy(s.y[static_cast<std::size_t>(j)]), color);
                }
                for (int k = 0; k < s.count; ++k)
                    circle(f, mapx(s.x[static_cast<std::size_t>(k)]), mapy(s.y[static_cast<std::size_t>(k)]), 4, color, true);
            } else if (s.kind == 7) {
                for (int k = 0; k + 1 < s.count; ++k) {
                    f.line(mapx(s.x[static_cast<std::size_t>(k)]), mapy(s.y[static_cast<std::size_t>(k)]),
                           mapx(s.x[static_cast<std::size_t>(k + 1)]), mapy(s.y[static_cast<std::size_t>(k + 1)]), color);
                }
                const int stride = s.count > 8 ? 2 : 1;
                for (int k = 0; k < s.count; k += stride)
                    circle(f, mapx(s.x[static_cast<std::size_t>(k)]), mapy(s.y[static_cast<std::size_t>(k)]),
                           sel ? 4 : 2, color, true);
                circle(f, mapx(s.x[static_cast<std::size_t>(s.count - 1)]),
                       mapy(s.y[static_cast<std::size_t>(s.count - 1)]), sel ? 4 : 2, color, true);
            }
            const int lx = mapx(s.x[0]) + 7, ly = mapy(s.y[0]) - 14;
            const std::string labelText = geom_label_display(s);
            if (!labelText.empty()) {
                f.rect(lx - 2, ly - 1, int(std::min<std::size_t>(20, labelText.size())) * 8 + 4, 11, paper());
                text_clipped(f, lx, ly, labelText, 20, sel ? kOrange : (s.color > 0 ? geom_palette[s.color] : ink()), 1);
            }
            if (s.locked) {
                const int lockY = labelText.empty() ? ly : ly - 11;
                f.text(lx, lockY, "LOCK", positive_ink(), 1, false);
            }
        }
        {
            const double cxw = std::clamp(geom_cursor_x_, -5.0, 5.0);
            const double cyw = std::clamp(geom_cursor_y_, -3.0, 3.0);
            const int cx = mapx(cxw), cy = mapy(cyw);
            f.line(cx - 8, cy, cx + 8, cy, warning_ink());
            f.line(cx, cy - 8, cx, cy + 8, warning_ink());
            circle(f, cx, cy, 3, warning_ink(), false);
            text_clipped(f, x0 + 4, y0 + 4, ("PTR (" + format_number(cxw, 4) + ", " + format_number(cyw, 4) + ")").c_str(),
                         28, warning_ink(), 1);
        }
        if (geom_track_count_ > 0 && geom_anim_steps_ > 0) {
            static const char *easeNames[] = {"LINEAR", "EASE-IN", "EASE-OUT", "EASE-IN-OUT", "STEP"};
            const int lanes = std::clamp(geom_track_count_, 1, kGeomTrackMax);
            const int selTrack = std::clamp(geom_track_sel_, 0, lanes - 1);
            const int panelH = 20 + lanes * 10 + 12;
            const int tx = x0 + 8, tw = w - 16;
            const int ty = y0 + h - 58 - (panelH - 22);
            f.rect(tx - 4, ty - 3, tw + 8, panelH, paper());
            f.rect(tx - 4, ty - 3, tw + 8, 1, gray());
            f.rect(tx - 4, ty + panelH - 4, tw + 8, 1, gray());
            std::string tl = "TL " + std::to_string(geom_anim_frame_) + "/" + std::to_string(geom_anim_steps_);
            if (geom_anim_paused_) tl += " P";
            if (geom_anim_loop_) tl += " LOOP";
            tl += " x" + std::to_string(geom_anim_speed_);
            if (lanes > 1) tl += " T" + std::to_string(lanes);
            f.text(tx, ty + 2, tl.c_str(), blue(), 1, false);
            for (int i = 0; i < lanes; ++i) {
                const int ly = ty + 15 + i * 10;
                const bool selected = i == selTrack;
                const auto &tr = geom_tracks_[static_cast<std::size_t>(i)];
                static const char *easeCodes[] = {"LIN", "IN", "OUT", "I/O", "STEP"};
                const std::string lane = "T" + std::to_string(i + 1) + " " +
                                         easeCodes[std::clamp(tr.easing, 0, 4)];
                f.text(tx, ly - 4, lane.c_str(), selected ? blue() : muted(), 1, false);
                const int lx = tx + 56, lw = std::max(40, tw - 60);
                f.rect(lx, ly, lw, 1, gray());
                for (int k = 0; k < tr.keyCount; ++k) {
                    const auto &key = tr.keys[static_cast<std::size_t>(k)];
                    const int mx = lx + int(double(key.frame) / double(geom_anim_steps_) * (lw - 1));
                    f.rect(mx, ly - 2, 2, 4, selected ? kOrange : blue());
                }
                const int mx = lx + int(double(geom_anim_frame_) / double(geom_anim_steps_) * (lw - 1));
                f.rect(mx - 1, ly - 2, 3, 5, blue());
            }
            const auto &st = geom_tracks_[static_cast<std::size_t>(selTrack)];
            std::string table = "KEY T" + std::to_string(selTrack + 1) + " " +
                                easeNames[std::clamp(st.easing, 0, 4)] + " |";
            for (int k = 0; k < st.keyCount; ++k) {
                const auto &key = st.keys[static_cast<std::size_t>(k)];
                table += " f" + std::to_string(key.frame) + "(" + format_number(key.dx, 4) + "," +
                         format_number(key.dy, 4) + ")";
            }
            text_clipped(f, tx, ty + 16 + lanes * 10, table.c_str(), 112, blue(), 1);
        }
        if (geom_bg_mode_ >= 2 && !geom_bg_name_.empty()) {
            std::string bgl = "BG " + geom_bg_name_;
            if (geom_bg_rot_) bgl += " R" + std::to_string(geom_bg_rot_ * 90);
            if (geom_bg_angle_ != 0.0) bgl += " A" + format_number(geom_bg_angle_, 5);
            if (geom_bg_scale_x_ != 1.0 || geom_bg_scale_y_ != 1.0) {
                bgl += " S" + format_number(geom_bg_scale_x_, 4);
                if (geom_bg_scale_x_ != geom_bg_scale_y_)
                    bgl += "x" + format_number(geom_bg_scale_y_, 4);
            }
            if (geom_bg_shear_x_ != 0.0 || geom_bg_shear_y_ != 0.0) bgl += " SH";
            if (geom_bg_pan_x_ != 0.0 || geom_bg_pan_y_ != 0.0) bgl += " PAN";
            if (geom_bg_flip_h_) bgl += " H";
            if (geom_bg_flip_v_) bgl += " V";
            if (geom_bg_crop_[0] != 0 || geom_bg_crop_[1] != 0 || geom_bg_crop_[2] != 1 || geom_bg_crop_[3] != 1)
                bgl += " CROP";
            text_clipped(f, x0 + w - 150, y0 + 4, bgl.c_str(), 30, muted(), 1);
        }
        if (geom_slider_on_) {
            const int bx = x0 + 8, by = y0 + h - 28;
            f.rect(bx - 4, by - 4, 252, 23, paper());
            f.rect(bx - 4, by - 4, 252, 1, gray());
            f.rect(bx - 4, by + 18, 252, 1, gray());
            f.text(bx, by + 1, ("S=" + format_number(geom_slider_value_, 5)).c_str(), blue(), 1, false);
            const int trackX = bx + 78, trackY = by + 4, trackW = 150;
            f.rect(trackX, trackY, trackW, 4, gray());
            const double span = std::max(1e-12, geom_slider_max_ - geom_slider_min_);
            const double t = std::clamp((geom_slider_value_ - geom_slider_min_) / span, 0.0, 1.0);
            const int knob = trackX + int(t * (trackW - 1));
            f.rect(knob - 3, trackY - 4, 6, 12, blue());
        }
        if (geom_scene_.count == 0)
            f.text(150, 234, "EMPTY CANVAS / TOOLS ADD OBJECTS", muted(), 2, false);
        if (geom_measure_) {
            rounded_rect(f, 636, 126, 194, 266, 6, bar());
            const bool selLocked = geom_scene_.count > 0 && geom_selected_ >= 0 && geom_selected_ < geom_scene_.count &&
                                   geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].locked;
            f.text(650, 136, selLocked ? "MEASURE  LOCKED" : "MEASURE", kYellow, 2, false);
            int y = 168;
            if (geom_scene_.count > 0 && geom_selected_ < geom_scene_.count) {
                const std::string text = geo_measure(geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)], geom_selected_);
                FastIn lines(wrap_lines(text, 19));
                std::string ln;
                while (getline(lines, ln) && y < 278) {
                    const bool accent = ln.rfind("LENGTH", 0) == 0 || ln.rfind("RADIUS", 0) == 0 ||
                                        ln.rfind("AREA", 0) == 0 || ln.rfind("PERIMETER", 0) == 0;
                    int icon = -1;
                    if (ln.rfind("LENGTH", 0) == 0) icon = 1;
                    else if (ln.rfind("SLOPE", 0) == 0) icon = 2;
                    else if (ln.rfind("RADIUS", 0) == 0) icon = 5;
                    else if (ln.rfind("CIRCUMFERENCE", 0) == 0) icon = 6;
                    else if (ln.rfind("PERIMETER", 0) == 0) icon = 7;
                    else if (ln.rfind("AREA", 0) == 0) icon = 8;
                    else if (ln.find("OBJECT") == 0) {
                        if (ln.find("VECTOR") != std::string::npos) icon = 10;
                        else if (ln.find("CIRCLE") != std::string::npos) icon = 5;
                        else if (ln.find("TRIANGLE") != std::string::npos || ln.find("QUAD") != std::string::npos ||
                                 ln.find("POLYGON") != std::string::npos) icon = 7;
                        else if (ln.find("STROKE") != std::string::npos) icon = 17;
                        else if (ln.find("POINT") != std::string::npos) icon = 0;
                        else icon = 1;
                    } else if (ln.find("CENTER") != std::string::npos || ln.find("START") != std::string::npos ||
                               ln.find("END") != std::string::npos || ln.find("A(") != std::string::npos ||
                               ln.find("B(") != std::string::npos || (!ln.empty() && ln[0] == '(')) icon = 0;
                    const uint16_t color = ln.rfind("OBJECT", 0) == 0 ? kYellow : accent ? kGreen : kWhite;
                    if (icon >= 0) geom_measure_icon(f, 650, y - 1, icon, color);
                    f.text(666, y, ln.c_str(), color, 1, false);
                    y += 16;
                }
            }
            const unsigned mask = geom_measure_icon_mask();
            f.line(650, 282, 818, 282, muted());
            f.text(650, 286, "ICON PALETTE", gray(), 1, false);
            for (int i = 0; i < 18; ++i) {
                const int px = 650 + (i % 6) * 28, py = 300 + (i / 6) * 14;
                geom_measure_icon(f, px, py, i, (mask & (1u << i)) ? kYellow : gray());
            }
            if (!geom_message_.empty()) text_clipped(f, 650, 364, geom_message_, 24, kCyan, 1);
            else hint_line(f, 650, 364, "EXACT: hide box", gray());
        }
        hint_line(f, 24, 394, "ARROWS pointer  OK select/add  BACK undo  GRAPH redo  EXACT measure  FORMAT color  DEL delete", muted());
        hint_line(f, 24, 416, "TOOLS: stroke/bezier/timeline/expr/slider/bg image, construct/transform, label/lock", muted());
    } else if (page_ == Page::Database) {
        if (db_tab_ == 0) {
            if (db_zoom_) {
                const auto *cur = find_element(db_z_);
                ui::label(f,24,98,"PERIODIC TABLE / ELEMENT DETAIL",blue(),ui::Body,806);
                rounded_rect(f, 24, 126, 806, 292, 8, divider(), true, gray());
                if (cur) {
                    bool edited = false;
                    for (int i = 0; i < db_weight_override_count_; ++i)
                        if (db_weight_overrides_[static_cast<std::size_t>(i)].index == cur->z) edited = true;
                    db_draw_element_visual(f, *cur, 40, 144, 176, 120);
                    f.text(232, 146, cur->name ? cur->name : "", ink(), 3, false);
                    f.text(232, 182, ("Z=" + std::to_string(cur->z) + "  CATEGORY: " +
                                      std::string(cur->category ? cur->category : "")).c_str(), blue(), 2, false);
                    const std::string massText = db_mass_text(cur->z, db_element_mass(cur->z), db_bracket_, 10);
                    f.text(232, 204, ("ATOMIC MASS: " + massText +
                                      (edited ? " * (CODATA " + format_number(cur->atomicMass, 10) + ")" : "")).c_str(),
                           ink(), 2, false);
                    f.text(232, 226, ("CONFIG: " + element_electron_configuration(cur->z)).c_str(), ink(), 2, false);
                    f.text(232, 248, ("SHELLS: " + db_shells_text(cur->z)).c_str(), muted(), 1, false);
                    const std::string wrapped = wrap_lines(
                        db_element_prose(cur->z, db_element_mass(cur->z), db_bracket_), 64);
                    FastIn ls(wrapped);
                    std::string ln;
                    int yy = 274;
                    while (getline(ls, ln)) { text_clipped(f, 48, yy, ln, 64, ink(), 2); yy += 24; }
                }
                text_clipped(f, 24, 428, (db_message_.empty() ? "ARROWS SELECT  OK STORES MASS  TOOLS ZOOM OFF/PIN/BRACKET" : db_message_).c_str(),
                             100, blue(), 1);
            } else {
            const bool filtering = !db_search_.empty() || !db_category_.empty();
            const std::string heading = !db_search_.empty()
                ? ("PERIODIC TABLE / SEARCH: " + db_search_)
                : (!db_category_.empty() ? ("PERIODIC TABLE / CATEGORY: " + db_category_)
                                         : std::string("PERIODIC TABLE / ELEMENTS"));
            text_clipped(f, 24, 98, heading.c_str(), 64, blue(), 2);
            const int gx = 22, gy = 114, cw = 45, ch = 27;
            for (int z = 1; z <= element_count(); ++z) {
                int col = 0, row = 0;
                element_grid_pos(z, col, row);
                const int x = gx + col * cw, y = gy + row * ch;
                const auto &e = element_by_index(z - 1);
                const bool sel = z == db_z_;
                const bool match = !filtering ||
                    (db_element_matches(e, db_search_) &&
                     (db_category_.empty() || (e.category && db_category_ == e.category)));
                uint16_t bg = db_category_tint(e.category ? e.category : "");
                if (!match) bg = dark_palette ? panel() : 0xe71c;
                f.rect(x + 1, y + 1, cw - 2, ch - 2, sel ? bar() : bg);
                if (!db_series_.empty() && e.category && db_series_ == e.category) {
                    f.rect(x + 1, y + 1, cw - 2, 2, kOrange);
                    f.rect(x + 1, y + ch - 3, cw - 2, 2, kOrange);
                    f.rect(x + 1, y + 1, 2, ch - 2, kOrange);
                    f.rect(x + cw - 3, y + 1, 2, ch - 2, kOrange);
                }
                f.text(x + 3, y + 2, std::to_string(e.z).c_str(), sel ? kWhite : (match ? kMuted : gray()), 1, false);
                f.text(x + 12, y + 10, e.symbol ? e.symbol : "", sel ? kWhite : (match ? kBlack : gray()), 2, false);
            }
            const auto *cur = find_element(db_z_);
            if (cur) {
                bool edited = false;
                for (int i = 0; i < db_weight_override_count_; ++i)
                    if (db_weight_overrides_[static_cast<std::size_t>(i)].index == cur->z) edited = true;
                f.line(22, 368, 830, 368, gray());
                const std::string summary = std::string(cur->symbol ? cur->symbol : "") + "  " +
                    (cur->name ? cur->name : "") + "  Z=" + std::to_string(cur->z) +
                    "  MASS=" + db_mass_text(cur->z, db_element_mass(cur->z), db_bracket_, 7) +
                    (edited ? " *" : "");
                text_clipped(f, 24, 374, summary.c_str(), 72, ink(), 2);
                const std::string sub = "CATEGORY: " + std::string(cur->category ? cur->category : "") +
                    (edited ? "  /  EDITED (CODATA " + format_number(cur->atomicMass, 7) + ")" : "  /  OK opens element detail");
                text_clipped(f, 24, 396, sub.c_str(), 96, muted(), 1);
            }
            text_clipped(f, 24, 414, (db_message_.empty()
                                          ? (cur ? db_element_prose(cur->z, db_element_mass(cur->z), db_bracket_) : db_category_blurb(""))
                                          : db_message_).c_str(),
                         100, blue(), 1);
            text_clipped(f, 24, 432, "ARROWS browse  OK detail  SHIFT+LR tabs  TOOLS zoom/blurb/search/edit/pin/export",
                         100, muted(), 1);
            }
        } else if (db_tab_ == 1) {
            const bool filtering = !db_search_.empty();
            const std::string heading = filtering ? ("PHYSICAL CONSTANTS / SEARCH: " + db_search_)
                                                  : std::string("FUNDAMENTAL PHYSICAL CONSTANTS (CODATA)");
            text_clipped(f, 24, 98, heading.c_str(), 66, blue(), 2);
            const int count = physical_constant_count();
            db_const_sel_ = std::clamp(db_const_sel_, 0, std::max(0, count - 1));
            std::vector<int> ids;
            ids.reserve(static_cast<std::size_t>(count));
            for (int i = 0; i < count; ++i)
                if (db_constant_matches(physical_constant(i), db_search_)) ids.push_back(i);
            int rank = 0;
            for (std::size_t i = 0; i < ids.size(); ++i)
                if (ids[i] == db_const_sel_) rank = static_cast<int>(i);
            if (!ids.empty() && ids[static_cast<std::size_t>(rank)] != db_const_sel_) {
                db_const_sel_ = ids.front();
                rank = 0;
            }
            if (ids.empty()) {
                text_clipped(f, 24, 150, ("No constants match \"" + db_search_ + "\"").c_str(), 86, muted(), 2);
            } else {
                const int visible = 8;
                const int begin = std::clamp(rank - 3, 0, std::max(0, static_cast<int>(ids.size()) - visible));
                for (int k = begin; k < static_cast<int>(ids.size()) && k < begin + visible; ++k) {
                    const int i = ids[static_cast<std::size_t>(k)];
                    const auto &c = physical_constant(i);
                    bool edited = false;
                    for (int j = 0; j < db_const_override_count_; ++j)
                        if (db_const_overrides_[static_cast<std::size_t>(j)].index == i) edited = true;
                    const std::string value = edited ? format_number(db_constant_value(i), 10) + " *"
                                                     : std::string(c.valueText ? c.valueText : "");
                    option_row(f, 24, 124 + (k - begin) * 32, 806, 30, k - begin + 1,
                               std::string(c.symbol ? c.symbol : "") + "  " + (c.name ? c.name : ""),
                               value, i == db_const_sel_, false, -1, 2);
                }
                const int si = db_const_sel_;
                const auto &cur = physical_constant(si);
                bool edited = false;
                for (int j = 0; j < db_const_override_count_; ++j)
                    if (db_const_overrides_[static_cast<std::size_t>(j)].index == si) edited = true;
                f.line(24, 386, 830, 386, gray());
                const std::string detail = std::string(cur.symbol ? cur.symbol : "") + " = " +
                    (edited ? format_number(db_constant_value(si), 10) + " (CODATA " +
                                  (cur.valueText ? cur.valueText : "") + ")" : std::string(cur.valueText ? cur.valueText : "")) +
                    " " + (cur.unit ? cur.unit : "");
                text_clipped(f, 24, 392, detail.c_str(), 90, ink(), 2);
            }
            text_clipped(f, 24, 416, (db_message_.empty()
                                          ? "UP/DN scroll  OK stores in A  TOOLS search/edit/pin/export"
                                          : db_message_).c_str(),
                         100, blue(), 1);
        } else {
            ui::label(f,24,98,"MY DRAWER / PINNED ITEMS",blue(),ui::Body,806);
            if (db_drawer_count_ <= 0) {
                ui::label(f,24,150,"No pinned elements or constants",muted(),ui::Body,806);
                hint_line(f, 24, 196, "Choose an item in Elements/Constants and use TOOLS > PIN", muted());
            } else {
                db_drawer_sel_ = std::clamp(db_drawer_sel_, 0, db_drawer_count_ - 1);
                const int visible = 8;
                const int begin = std::clamp(db_drawer_sel_ - 3, 0, std::max(0, db_drawer_count_ - visible));
                for (int slot = begin; slot < db_drawer_count_ && slot < begin + visible; ++slot) {
                    const int item = db_drawer_[static_cast<std::size_t>(slot)];
                    std::string label, value;
                    if (item >= 1000) {
                        const int idx = item - 1000;
                        const auto &c = physical_constant(idx);
                        bool edited = false;
                        for (int j = 0; j < db_const_override_count_; ++j)
                            if (db_const_overrides_[static_cast<std::size_t>(j)].index == idx) edited = true;
                        label = std::string(c.symbol ? c.symbol : "") + "  " + (c.name ? c.name : "");
                        value = format_number(db_constant_value(idx), 10) + (edited ? " * " : " ") +
                                (c.unit ? c.unit : "");
                    } else {
                        const int z = item / 2;
                        const auto *e = find_element(z);
                        bool edited = false;
                        for (int j = 0; j < db_weight_override_count_; ++j)
                            if (db_weight_overrides_[static_cast<std::size_t>(j)].index == z) edited = true;
                        label = std::string(e && e->symbol ? e->symbol : "") + "  " +
                                (e && e->name ? e->name : "");
                        value = "Z=" + std::to_string(z) + "  MASS=" + format_number(db_element_mass(z), 8) +
                                (edited ? " *" : "");
                    }
                    option_row(f, 24, 124 + (slot - begin) * 32, 806, 30, slot - begin + 1,
                               label, value, slot == db_drawer_sel_, false, -1, 2);
                }
                text_clipped(f, 24, 392, "My Drawer keeps up to 12 pinned elements/constants",
                             90, ink(), 2);
            }
            text_clipped(f, 24, 416, (db_message_.empty()
                                          ? "UP/DN select  OK open  DELETE unpin  SHIFT+LR tabs"
                                          : db_message_).c_str(),
                         100, blue(), 1);
        }
    } else if (page_ == Page::ProbSim) {
        static const char *types[] = {"Coin Toss", "Dice Roll", "Spinner", "Marble Grab", "Card Draw", "Random Numbers"};
        if (prob_tab_ == 0) {
            ui::label(f,24,98,"PROBABILITY SIMULATOR",blue(),ui::Body,806);
            for (int i = 0; i < 6; ++i) {
                const int y = 130 + i * 42;
                option_row(f, 24, y, 806, 36, i + 1, types[i], "", i == prob_selected_, false, -1, 2);
            }
            hint_line(f, 24, 414, "UP/DN choose type  OK: setup  SHIFT+LR tabs  EXACT run simulation", muted());
        } else if (prob_tab_ == 1) {
            ui::label(f,24,98,(std::string("PROBABILITY SETUP / ") + types[std::clamp(prob_type_, 0, 5)]).substr(0, 68).c_str(),blue(),ui::Body,806);
            struct Row { std::string label, value; };
            Row rows[4];
            int rc = 0;
            rows[rc++] = {"Number of Trials (1..999)", std::to_string(prob_trials_)};
            if (prob_type_ == 0) rows[rc++] = {"Coin Bias P(Bin 0) 0..1", format_number(prob_params_[0], 5)};
            else if (prob_type_ == 1) rows[rc++] = {"Dice Faces (2..12)", std::to_string(int(std::clamp(prob_params_[1], 2.0, 12.0)))};
            else if (prob_type_ == 2) rows[rc++] = {"Spinner Segments (3..12)", std::to_string(int(std::clamp(prob_params_[1], 3.0, 12.0)))};
            else if (prob_type_ == 3) rows[rc++] = {"Marble Colors (2..8)", std::to_string(int(std::clamp(prob_params_[1], 2.0, 8.0)))};
            else if (prob_type_ == 5) rows[rc++] = {"Random Max (2..12)", std::to_string(int(std::clamp(prob_params_[2], 2.0, 12.0)))};
            rows[rc++] = {"PRNG Seed", std::to_string(prob_seed_)};
            rows[rc++] = {"Refresh x (1..10)", std::to_string(prob_refresh_)};
            prob_selected_ = std::clamp(prob_selected_, 0, rc - 1);
            for (int i = 0; i < rc; ++i)
                option_row(f, 24, 126 + i * 34, 806, 30, i + 1, rows[i].label, rows[i].value,
                           i == prob_selected_, false, -1, 2);
            hint_line(f, 24, 380, "UP/DN row  type+OK edit  EXACT run  SHIFT+LEFT Probability list", muted());
            text_clipped(f, 24, 412, prob_message_, 100, blue(), 2);
        } else {
            ui::label(f,24,98,(std::string("RESULT / ") + types[std::clamp(prob_type_, 0, 5)]).c_str(),blue(),ui::Body,806);
            int bins = prob_bin_count(prob_type_, prob_params_);
            bins = std::clamp(bins, 2, 12);
            int total = 0;
            for (int i = 0; i < bins; ++i) total += prob_counts_[static_cast<size_t>(i)];
            if (!total) {
                ui::label(f,24,140,"NO SIMULATION RUN YET",muted(),ui::Body,806);
            } else {
                const int x0 = 54, y0 = 136, w = 760, h = 240;
                f.rect(x0, y0, w, h, paper());
                for (int i = 0; i < bins; ++i) {
                    const int barW = (w - 20) / bins;
                    const int bh = prob_counts_[static_cast<size_t>(i)] * (h - 34) / std::max(1, total);
                    const int bx = x0 + 10 + i * barW;
                    f.rect(bx + 4, y0 + h - 20 - bh, barW - 8, bh, i % 2 ? blue() : kOrange);
                    f.text(bx + barW / 2 - 6, y0 + h - 18, std::to_string(prob_counts_[static_cast<size_t>(i)]).c_str(), muted(), 1, false);
                }
                f.line(x0, y0 + h - 20, x0 + w - 1, y0 + h - 20, ink());
            }
            text_clipped(f, 24, 394, prob_message_, 100, blue(), 2);
            hint_line(f, 24, 424, "OK/EXACT run again  TOOLS tick/seed/refresh  STO counts->LIST1  SHIFT+LEFT Setup", muted());
        }
    } else if (page_ == Page::ECon5) {
        if (econ_tab_ == 0) {
            ui::label(f,24,98,"E-CON5 PREPARATION (NO HARDWARE / SIMULATED DATA)",blue(),ui::Body,806);
            static const char *modes[] = {"Sine wave (simulated)", "Cooling curve (simulated)", "Pulse (simulated)"};
            option_row(f, 24, 136, 806, 36, 1, "MEASUREMENT METHOD", modes[std::clamp(econ_mode_, 0, 2)], econ_selected_ == 0, true, -1, 2);
            char cb[32]; std::snprintf(cb, sizeof cb, "%d", econ_count_);
            option_row(f, 24, 178, 806, 36, 2, "SAMPLES (8..48)", cb, econ_selected_ == 1, false, -1, 2);
            ui::label(f,24,236,"C6 TRANSPORT NOT CONNECTED / NO SENSOR HARDWARE QUALIFIED",muted(),ui::Body,806);
            ui::label(f,24,266,"This app previews the E-CON5 tab/UX using deterministic simulated samples.",muted(),ui::Body,806);
            hint_line(f, 24, 390, "UP/DN field  LEFT/RIGHT mode  type+OK samples  EXACT simulate  SHIFT+RIGHT Analysis", muted());
            text_clipped(f, 24, 418, econ_message_, 100, blue(), 2);
        } else {
            ui::label(f,24,98,econ_samples_ ? "E-CON5 ANALYSIS / SIMULATED DATA" : "E-CON5 ANALYSIS / NO DATA",blue(),ui::Body,806);
            const int x0 = 54, y0 = 132, w = 760, h = 220;
            draw_grid_axes(f, x0, y0, w, h, 0, std::max(1, econ_samples_ - 1), 0, 10, true);
            if (econ_samples_ > 0) {
                int px = 0, py = 0;
                for (int i = 0; i < econ_samples_; ++i) {
                    const double v = std::clamp(econ_data_[static_cast<size_t>(i)], 0.0, 10.0);
                    const int x = x0 + (econ_samples_ > 1 ? i * (w - 1) / (econ_samples_ - 1) : 0);
                    const int y = y0 + int((10 - v) / 10 * (h - 1));
                    if (i) f.line(px, py, x, y, blue());
                    circle(f, x, y, 2, kOrange, true);
                    px = x; py = y;
                }
            }
            if (econ_samples_ > 0) {
                double sum = 0, mn = 1e9, mx = -1e9;
                for (int i = 0; i < econ_samples_; ++i) {
                    const double v = econ_data_[static_cast<size_t>(i)];
                    sum += v; mn = std::min(mn, v); mx = std::max(mx, v);
                }
                f.text(24, 370, ("N " + std::to_string(econ_samples_) + "  MEAN " + format_number(sum / econ_samples_, 5) +
                                 "  MIN " + format_number(mn, 4) + "  MAX " + format_number(mx, 4)).c_str(), ink(), 2, false);
            }
            hint_line(f, 24, 424, "SHIFT+LEFT Preparation  EXACT resample  ARROWS pan/zoom graph?", muted());
        }
    } else if (page_ == Page::ExamMode) {
        ui::label(f,24,98,"EXAM MODE MANAGER",blue(),ui::Body,806);
        static const char *modes[] = {"IB", "Netherlands", "Portugal", "United Kingdom", "Texas"};
        for (int i = 0; i < 5; ++i) {
            const int y = 136 + i * 38;
            option_row(f, 24, y, 806, 34, i + 1, modes[i], exam_mode_ == modes[i] ? "SELECTED" : "",
                       i == exam_mode_selected_, false, -1, 2);
        }
        const char *border = exam_mode_selected_ == 1 ? "YELLOW" : exam_mode_selected_ == 2 ? "BLUE" :
                             exam_mode_selected_ == 3 ? "MAGENTA" : exam_mode_selected_ == 4 ? "CYAN" : "GREEN";
        ui::label(f,24,342,("BORDER " + std::string(border) + "  /  LED BLINKS  /  12 H MAX" ).c_str(),muted(),ui::Body,806);
        ui::label(f,24,370,"Restrictions: Python, Memory, Geometry, Database, Prob Sim, camera/photos",muted(),ui::Caption,806);
        if (exam_confirmed_ || exam_guard_) text_clipped(f, 24, 394, "EXAM LOCK ACTIVE / SESSION DATA CLEARED", 70, warning_ink(), 2);
        else text_clipped(f, 24, 394, exam_armed_ ? "PRESS OK AGAIN TO ENTER EXAM MODE OR BACK TO CANCEL" : message_, 90, blue(), 2);
        hint_line(f, 24, 436, "UP/DN choose mode  OK: arm / confirm (existing pop!calc exam policy)  HOME: exit", muted());
    }
}

namespace {
bool is_editable_char(const std::string &a, bool allow_alpha = true) {
    if (a.empty() || a[0] == ':') return false;
    for (unsigned char c : a) {
        if (!(std::isdigit(c) || std::isalpha(c) || std::strchr("+-*/().,%^!&|~<>_= ", c))) return false;
    }
    if (!allow_alpha) {
        for (unsigned char c : a) if (std::isalpha(c)) return false;
    }
    return true;
}
void append_limited(std::string &dst, const std::string &a, std::size_t maxLen = 256) {
    if (a.empty() || dst.size() + a.size() > maxLen) return;
    for (unsigned char c : a) if (c < 32 || c > 126) return;
    dst += a;
}
void backspace_limited(std::string &s) { if (!s.empty()) s.pop_back(); }
} // namespace

bool Application::extra_key(const std::string &a, bool repeat, bool selecting) {
    (void)repeat;
    // Combined-modifier chords available on pop!calc's 49-key matrix.
    if (a == ":SHIFT" || a == ":ALPHA") return false;
    auto close_modal = [&]() {
        modal_open_ = false;
        page_ = modal_background_;
    };
    // Modal overlays that don't have their own legacy context handler.
    if (page_ == Page::FormatMenu) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) return true;
        if (a == ":UP" || a == ":DOWN") {
            format_menu_selected_ = (format_menu_selected_ + (a == ":UP" ? 6 : 1)) % 7;
            return true;
        }
        if (a == ":BACK" || a == ":HOME" || a == ":CLEAR") { close_modal(); return true; }
        int pick = -1;
        if (a.size() == 1 && a[0] >= '1' && a[0] <= '7') pick = a[0] - '1';
        else if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") pick = format_menu_selected_;
        if (pick >= 0) {
            format_view_ = pick;
            modal_open_ = false;
            page_ = modal_background_;
            message_ = "Format view changed";
            return true;
        }
        return true;
    }
    if (page_ == Page::CellFormat) {
        if (a == ":BACK" || a == ":HOME" || a == ":CLEAR") { close_modal(); return true; }
        if (a == ":UP" || a == ":DOWN") {
            cell_format_row_ = (cell_format_row_ + (a == ":UP" ? 4 : 1)) % 5;
            return true;
        }
        if (show_option_numbers_ && a.size() == 1 && a[0] >= '1' && a[0] <= '5') {
            cell_format_row_ = a[0] - '1';
            return true;
        }
        auto cycle = [&](int dir) {
            if (cell_format_row_ == 0) cell_format_fill_ = (cell_format_fill_ + 10 + dir) % 10;
            else if (cell_format_row_ == 1) cell_format_fg_ = ((cell_format_fg_ - 1 + 9 + dir) % 9) + 1;
            else if (cell_format_row_ == 2) cell_format_align_ = (cell_format_align_ + 4 + dir) % 4;
            else if (cell_format_row_ == 3) cell_format_num_ = (cell_format_num_ + 4 + dir) % 4;
            else if (dir > 0) { cell_format_fill_ = 0; cell_format_fg_ = 1; cell_format_align_ = 0; cell_format_num_ = 0; }
        };
        if (a == ":LEFT") { cycle(-1); return true; }
        if (a == ":RIGHT") { cycle(1); return true; }
        if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") {
            if (cell_format_row_ == 4) { cell_format_fill_ = 0; cell_format_fg_ = 1; cell_format_align_ = 0; cell_format_num_ = 0; }
            int r1 = sheet_sel_r1_, c1 = sheet_sel_c1_, r2 = sheet_sel_r2_, c2 = sheet_sel_c2_;
            if (r1 > r2) std::swap(r1, r2);
            if (c1 > c2) std::swap(c1, c2);
            const uint16_t style = make_sheet_style(cell_format_fill_, cell_format_fg_, cell_format_align_, cell_format_num_);
            bool ok = true;
            for (int rr = r1; rr <= r2 && ok; ++rr)
                for (int cc = c1; cc <= c2 && ok; ++cc)
                    if (!sheet_set_style(rr, cc, style)) ok = false;
            message_ = ok ? (r1 == r2 && c1 == c2 ? "Cell format updated" : "Range format updated")
                          : "Sheet cell limit reached";
            close_modal();
            return true;
        }
        return true;
    }
    if (page_ == Page::GetStarted) {
        if (wizard_active_) {
            auto finish_or_advance = [&]() {
                if (wizard_step_ < 4) { ++wizard_step_; return; }
                wizard_done_ = true; wizard_active_ = false; wizard_step_ = 0;
                message_ = "Initial setup complete"; close_modal();
            };
            if (a == ":BACK") {
                if (wizard_step_ > 0) --wizard_step_;
                else { wizard_active_ = false; close_modal(); }
                return true;
            }
            if (a == ":HOME") { wizard_active_ = false; modal_open_ = false; page_ = Page::Home; return true; }
            int dir = a == ":LEFT" ? -1 : a == ":RIGHT" ? 1 : 0;
            if (a == ":OK" || a == ":EQUALS") { finish_or_advance(); return true; }
            if (dir) {
                if (wizard_step_ == 0) {
                    static const char *langs[] = {"EN", "ES", "FR", "IT", "PT", "NL"};
                    int cur = 0; for (int i = 0; i < 6; ++i) if (language_ == langs[i]) cur = i;
                    language_ = langs[(cur + 6 + dir) % 6];
                } else if (wizard_step_ == 1) {
                    static constexpr const char *countries[] = {"International", "Portugal", "United Kingdom", "United States"};
                    int cur = 0; for (int i = 0; i < 4; ++i) if (country_ == countries[i]) cur = i;
                    country_ = countries[(cur + 4 + dir) % 4];
                } else if (wizard_step_ == 2) {
                    brightness_ = std::clamp(brightness_ + dir * 10, 10, 100);
                } else if (wizard_step_ == 3) {
                    auto_power_off_ = auto_power_off_ == 10 ? 60 : 10;
                } else {
                    battery_type_ = battery_type_ ? 0 : 1;
                }
                return true;
            }
            return true;
        }
        if (a == ":LEFT" || a == ":RIGHT") {
            brightness_ = std::clamp(brightness_ + (a == ":RIGHT" ? 10 : -10), 10, 100);
            return true;
        }
        if (a == ":OK" || a == ":EQUALS" || a == ":BACK" || a == ":HOME" || a == ":CLEAR") {
            close_modal();
            return true;
        }
        return true;
    }
    if (page_ == Page::Help) {
        if (a == ":OK" || a == ":EQUALS" || a == ":BACK" || a == ":HOME" || a == ":CLEAR") { close_modal(); return true; }
        return true;
    }
    if (page_ == Page::Converter) {
        // Unit converter popup (math wired in the units integration pass).
        if (a == ":HOME" || a == ":BACK") { close_modal(); return true; }
        if (a == ":UP" || a == ":DOWN") {
            unit_field_ = (unit_field_ + (a == ":UP" ? 3 : 1)) % 4;
            return true;
        }
        auto do_convert = [&]() {
            const int cats = std::max(1, unit_category_count());
            unit_cat_ = std::clamp(unit_cat_, 0, cats - 1);
            const int ucount = std::max(1, unit_count(unit_cat_));
            unit_from_ = std::clamp(unit_from_, 0, ucount - 1);
            unit_to_ = std::clamp(unit_to_, 0, ucount - 1);
            auto r = evaluate(unit_entry_);
            if (!r) { unit_result_ = math_error_name(r.error); return; }
            double out = 0; std::string err;
            if (!convert_unit(r.value, unit_cat_, unit_from_, unit_to_, out, err)) {
                unit_result_ = err.empty() ? "Conversion failed" : err;
                return;
            }
            unit_result_ = format_unit_result(out, 10) + " " + unit_label(unit_cat_, unit_to_);
        };
        if (a == ":LEFT" || a == ":RIGHT") {
            const int d = a == ":RIGHT" ? 1 : -1;
            if (unit_field_ == 1) {
                const int cats = std::max(1, unit_category_count());
                unit_cat_ = (unit_cat_ + cats + d) % cats;
                unit_from_ = 0;
                unit_to_ = std::min(1, std::max(0, unit_count(unit_cat_) - 1));
            } else if (unit_field_ == 2) {
                const int n = std::max(1, unit_count(unit_cat_));
                unit_from_ = (unit_from_ + n + d) % n;
            } else if (unit_field_ == 3) {
                const int n = std::max(1, unit_count(unit_cat_));
                unit_to_ = (unit_to_ + n + d) % n;
            }
            unit_result_.clear();
            return true;
        }
        if (unit_field_ == 0) {
            if (a == ":DELETE") { backspace_limited(unit_entry_); unit_result_.clear(); return true; }
            if (a == ":CLEAR") { unit_entry_.clear(); unit_result_.clear(); return true; }
            if (is_editable_char(a, false)) { append_limited(unit_entry_, a, 32); unit_result_.clear(); return true; }
        }
        if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") {
            do_convert();
            return true;
        }
        return true;
    }
    if (page_ == Page::Vector) {
        if (a == ":HOME" || a == ":BACK" || a == ":APPS") { close_modal(); return true; }
        if (a == ":SETTINGS") { open_modal(Page::Settings); settings_selected_ = 0; return true; }
        if (a == ":UP" || a == ":DOWN") {
            vector_field_ = (vector_field_ + (a == ":UP" ? 5 : 1)) % 6;
            expr_.clear();
            return true;
        }
        if (a == ":OK" || a == ":EQUALS") {
            if (expr_.empty()) { vector_field_ = (vector_field_ + 1) % 6; return true; }
            auto r = evaluate(expr_);
            if (!r) { message_ = math_error_name(r.error); return true; }
            if (vector_field_ < 3) vct_a_[static_cast<size_t>(vector_field_)] = r.value;
            else vct_b_[static_cast<size_t>(vector_field_ - 3)] = r.value;
            expr_.clear();
            return true;
        }
        if (a == ":EXACT") { command("vector dot"); return true; }
        if (a == ":GRAPH") { command("vector cross"); return true; }
        if (a == ":STORE") { command("vector angle"); return true; }
        if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
        if (a == ":CLEAR") { expr_.clear(); vector_result_.clear(); return true; }
        if (is_editable_char(a)) { append_limited(expr_, a, 48); return true; }
        return true;
    }
    if (page_ == Page::Equations) {
        const int mode = std::clamp(eq_mode_, 0, 2);
        const int maxTab = mode == 2 ? 2 : 3;
        if (a == ":HOME") { modal_open_ = false; page_ = Page::Home; return true; }
        if (a == ":APPS") { modal_open_ = false; page_ = Page::Apps; return true; }
        if (a == ":SETTINGS") { open_modal(Page::Settings); settings_selected_ = 0; return true; }
        if (eq_tab_ < 0 || eq_tab_ > maxTab) eq_tab_ = 0;
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) {
            eq_tab_ = (eq_tab_ + (a == ":RIGHT" ? 1 : maxTab)) % (maxTab + 1);
            expr_.clear(); cursor_ = anchor_ = 0;
            return true;
        }
        if (eq_tab_ == 0) {
            if (a == ":UP" || a == ":DOWN")
                eq_mode_ = (eq_mode_ + 3 + (a == ":UP" ? -1 : 1)) % 3;
            else if (a.size() == 1 && a[0] >= '1' && a[0] <= '3')
                eq_mode_ = a[0] - '1';
            else if (a == ":OK" || a == ":EQUALS" || a == ":EXACT" || a == ":RIGHT") {
                eq_tab_ = 1; eq_selected_ = 0;
            }
            return true;
        }
        if (mode == 2) {
            if (eq_tab_ == 1) {
                if (a == ":BACK" && expr_.empty()) { eq_tab_ = 0; return true; }
                if (a == ":BACK" || a == ":DELETE") { edit("back"); return true; }
                if (a == ":CLEAR") { expr_.clear(); cursor_ = anchor_ = 0; return true; }
                if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") { extra_command("eq solve"); return true; }
                if (!a.empty() && a[0] != ':') { insert(a); return true; }
                return true;
            }
            if (eq_tab_ == 2) {
                if (a == ":BACK" || a == ":OK" || a == ":EQUALS") eq_tab_ = 1;
                return true;
            }
        }
        if (eq_tab_ == 1) {
            if (a == ":BACK") { eq_tab_ = 0; return true; }
            if (a == ":UP" || a == ":DOWN" || a == ":LEFT" || a == ":RIGHT") {
                const int d = (a == ":UP" || a == ":LEFT") ? -1 : 1;
                eq_dim_ = std::clamp(eq_dim_ + d, 2, 6);
                eq_selected_ = 0;
                return true;
            }
            if (a == ":OK" || a == ":EQUALS" || a == ":EXACT" || a == ":GRAPH") {
                eq_tab_ = 2; eq_selected_ = 0; expr_.clear(); cursor_ = anchor_ = 0;
                return true;
            }
            if (a.size() == 1 && a[0] >= '2' && a[0] <= '6') {
                eq_dim_ = a[0] - '0'; eq_selected_ = 0;
                return true;
            }
            return true;
        }
        if (eq_tab_ == 2) {
            const int d = std::clamp(eq_dim_, 2, 6);
            const int cols = d + 1;
            const int rows = mode == 0 ? d : 1;
            const int total = rows * cols;
            eq_selected_ = std::clamp(eq_selected_, 0, total - 1);
            auto move = [&](int dr, int dc) {
                int r = eq_selected_ / cols, c = eq_selected_ % cols;
                r = (r + rows + dr) % rows;
                c = (c + cols + dc) % cols;
                eq_selected_ = r * cols + c;
            };
            if (a == ":UP") { move(-1, 0); expr_.clear(); cursor_ = anchor_ = 0; return true; }
            if (a == ":DOWN") { move(1, 0); expr_.clear(); cursor_ = anchor_ = 0; return true; }
            if (a == ":LEFT") { move(0, -1); expr_.clear(); cursor_ = anchor_ = 0; return true; }
            if (a == ":RIGHT") { move(0, 1); expr_.clear(); cursor_ = anchor_ = 0; return true; }
            if (a == ":BACK" || a == ":DELETE") {
                if (expr_.empty() && a == ":BACK") eq_tab_ = 1;
                else if (!expr_.empty()) edit("back");
                return true;
            }
            if (a == ":CLEAR") { expr_.clear(); cursor_ = anchor_ = 0; return true; }
            if (a == ":OK" || a == ":EQUALS") {
                if (!expr_.empty()) {
                    auto r = evaluate(expr_);
                    if (!r) { message_ = math_error_name(r.error); return true; }
                    eq_coeff_[static_cast<std::size_t>(eq_selected_)] = r.value;
                    expr_.clear(); cursor_ = anchor_ = 0;
                }
                eq_selected_ = (eq_selected_ + 1) % total;
                return true;
            }
            if (a == ":EXACT" || a == ":GRAPH") { extra_command("eq solve"); return true; }
            if (!a.empty() && a[0] != ':') { insert(a); return true; }
            return true;
        }
        if (eq_tab_ == 3 && a == ":BACK") { eq_tab_ = 2; return true; }
        return true;
    }
    // Tab navigation on existing tabbed pages (SHIFT+LEFT/RIGHT).
    if (selecting && (a == ":LEFT" || a == ":RIGHT")) {
        const int d = a == ":RIGHT" ? 1 : -1;
        if (page_ == Page::Graph || page_ == Page::Table) {
            int cur = page_ == Page::Table ? 2 : (graph_tab_ == 0 ? 0 : 1);
            cur = (cur + 3 + d) % 3;
            if (cur == 2) {
                if (!table_spec_set_) sync_table_from_viewport();
                page_ = Page::Table;
            } else {
                page_ = Page::Graph;
                graph_tab_ = cur;
            }
            return true;
        }
        if (page_ == Page::Matrices) { matrix_tab_ = (matrix_tab_ + 2 + d) % 2; return true; }
        if (page_ == Page::Statistics) { stats_tab_ = (stats_tab_ + 4 + d) % 4; return true; }
        if (page_ == Page::Variables) { memory_tab_ = (memory_tab_ + 3 + d) % 3; return true; }
    }
    if (page_ == Page::Variables) {
        if (memory_tab_ == 0) return false;
        if (a == ":HOME") { store_pending_ = false; modal_open_ = false; page_ = Page::Home; return true; }
        if (a == ":BACK") { store_pending_ = false; modal_open_ = false; page_ = modal_background_; return true; }
        if (memory_tab_ == 1) {
            if (a == ":UP" || a == ":DOWN") memory_group_selected_ = (memory_group_selected_ + (a == ":UP" ? 7 : 1)) % 8;
            else if (a == ":STORE") extra_command("memory backup");
            else if (a == ":OK" || a == ":EQUALS") {
                storage_message_ = "Group selected: data persists in session; backup creates BACKUP.G4M";
                message_ = storage_message_;
            }
            return true;
        }
        if (a == ":UP") { if (storage_count_) storage_selected_ = (storage_selected_ + storage_count_ - 1) % storage_count_; return true; }
        if (a == ":DOWN") { if (storage_count_) storage_selected_ = (storage_selected_ + 1) % storage_count_; return true; }
        if (a == ":OK" || a == ":EQUALS") {
            if (storage_count_ > 0 && storage_selected_ < storage_count_) {
                const std::string name = storage_files_[static_cast<std::size_t>(storage_selected_)].name;
                extra_command("memory load " + name);
            }
            return true;
        }
        if (a == ":DELETE") {
            if (storage_count_ > 0 && storage_selected_ < storage_count_) {
                const std::string name = storage_files_[static_cast<std::size_t>(storage_selected_)].name;
                if (storage_delete(name)) { storage_message_ = "Deleted: " + name; message_ = storage_message_; }
                else { storage_message_ = "Delete failed (missing / folder not empty)"; message_ = storage_message_; }
            }
            return true;
        }
        if (a == ":STORE") { extra_command("memory backup"); return true; }
        if (a == ":CLEAR") { storage_message_ = "Storage refreshed"; message_ = storage_message_; return true; }
        return true;
    }
    if (page_ == Page::Graph && graph_tab_ == 0) {
        if (a == ":HOME") { modal_open_ = false; page_ = Page::Home; return true; }
        if (a == ":APPS") { modal_open_ = false; page_ = Page::Apps; return true; }
        if (a == ":SETTINGS") { open_modal(Page::Settings); settings_selected_ = 0; return true; }
        graph_selected_ = std::clamp(graph_selected_, 0, 19);
        if (a == ":UP" || a == ":DOWN") {
            if (!expr_.empty()) graph_expr_ref(graph_selected_) = expr_;
            graph_selected_ = (graph_selected_ + (a == ":UP" ? 19 : 1)) % 20;
            expr_ = graph_expr_ref(graph_selected_);
            cursor_ = expr_.size(); anchor_ = cursor_;
            return true;
        }
        if (a == ":STORE") {
            if (!expr_.empty()) graph_expr_ref(graph_selected_) = expr_;
            graph_selected_ = (graph_selected_ + 1) % 20;
            expr_ = graph_expr_ref(graph_selected_);
            cursor_ = expr_.size(); anchor_ = cursor_;
            return true;
        }
        if (a == ":LEFT" || a == ":RIGHT") {
            const int d = a == ":RIGHT" ? 1 : -1;
            graph_set_type(graph_selected_, static_cast<uint8_t>((graph_type_at(graph_selected_) + 12 + d) % 12));
            graph_dirty_ = true;
            message_ = std::string("Slot ") + std::to_string(graph_selected_ + 1) + " type " +
                       graph_type_label(graph_type_at(graph_selected_));
            return true;
        }
        if (a == ":EXACT") { graph_set_visible(graph_selected_, !graph_visible_at(graph_selected_)); graph_dirty_ = true; return true; }
        if (a == ":OK" || a == ":EQUALS") {
            const std::string &saved = graph_expr_ref(graph_selected_);
            function_ = expr_.empty() ? (saved.empty() ? std::string("sin(x)") : saved) : expr_;
            graph_expr_ref(graph_selected_) = function_;
            graph_dirty_ = true;
            graph_tab_ = 1;
            return true;
        }
        if (a == ":GRAPH") {
            const std::string &saved = graph_expr_ref(graph_selected_);
            function_ = expr_.empty() ? (saved.empty() ? std::string("sin(x)") : saved) : expr_;
            graph_expr_ref(graph_selected_) = function_;
            graph_dirty_ = true; graph_tab_ = 1; return true;
        }
        if (a == ":BACK" || a == ":DELETE") {
            if (a == ":BACK" && expr_.empty()) { page_ = Page::Home; return true; }
            edit("back"); return true;
        }
        if (a == ":CLEAR") { expr_.clear(); cursor_ = anchor_ = 0; return true; }
        if (is_editable_char(a)) { insert(a); return true; }
        return true;
    }
    if (page_ == Page::Statistics && stats_tab_ == 0) {
        if (a == ":LEFT" || a == ":RIGHT") {
            const int d = a == ":RIGHT" ? 1 : -1;
            stats_list_select((stats_list_ + kStatsListCount + d) % kStatsListCount);
            message_ = "List " + std::to_string(stats_list_ + 1) + " selected";
            return true;
        }
        if (a == ":UP" || a == ":DOWN") {
            const int page = stats_page_for_list(stats_list_);
            const int startList = stats_page_start(page);
            unsigned pageMaxCount = 0;
            for (int c = 0; c < 6 && startList + c < kStatsListCount; ++c)
                pageMaxCount = std::max(pageMaxCount, stats_list_size(startList + c));
            const int maxTop = std::max(0, int(pageMaxCount) - 8);
            const int current = std::clamp(stats_row_, 0, maxTop);
            stats_row_ = std::clamp(current + (a == ":UP" ? -1 : 1), 0, maxTop);
            return true;
        }
    }
    if (page_ == Page::Statistics && stats_tab_ == 1) {
        if (a == ":HOME") { modal_open_ = false; page_ = Page::Home; return true; }
        if (a == ":APPS") { modal_open_ = false; page_ = Page::Apps; return true; }
        if (a == ":SETTINGS") { open_modal(Page::Settings); settings_selected_ = 0; return true; }
        if (a == ":UP" || a == ":DOWN") { stats_field_ = (stats_field_ + (a == ":UP" ? 5 : 1)) % 6; return true; }
        if (a == ":LEFT" || a == ":RIGHT" || a == ":OK" || a == ":EQUALS") {
            const int d = (a == ":LEFT" ? -1 : 1);
            if (stats_field_ == 0) stats_setup_type_ = (stats_setup_type_ + 2 + d) % 2;
            else if (stats_field_ == 1) {
                stats_x_list_ = (stats_x_list_ + kStatsListCount + d) % kStatsListCount;
                stats_list_select(stats_x_list_);
            } else if (stats_field_ == 2) {
                stats_y_list_ = (stats_y_list_ + kStatsListCount + d) % kStatsListCount;
            } else if (stats_field_ == 4) stats_switch_file((stats_list_file_ + 6 + d) % 6);
            return true;
        }
        return true;
    }
    if (page_ == Page::Statistics && stats_tab_ == 2) {
        if (a == ":HOME") { modal_open_ = false; page_ = Page::Home; return true; }
        if (a == ":APPS") { modal_open_ = false; page_ = Page::Apps; return true; }
        if (a == ":SETTINGS") { open_modal(Page::Settings); settings_selected_ = 0; return true; }
        if (a == ":UP" || a == ":DOWN" || a == ":LEFT" || a == ":RIGHT" || a == ":OK" || a == ":EQUALS") {
            const int d = (a == ":LEFT" || a == ":UP") ? -1 : 1;
            stats_set_graph_type((stats_graph_type_ + 9 + d) % 9);
            return true;
        }
        return true;
    }
    if (page_ == Page::Statistics && stats_tab_ == 3) {
        if (a == ":HOME") { modal_open_ = false; page_ = Page::Home; return true; }
        if (a == ":APPS") { modal_open_ = false; page_ = Page::Apps; return true; }
        if (a == ":SETTINGS") { open_modal(Page::Settings); settings_selected_ = 0; return true; }
        if (a == ":OK" || a == ":EQUALS") { stats_tab_ = 0; return true; }
        return true;
    }

    // New app pages route all keys below.
    const bool isNewPage = page_ == Page::Distribution || page_ == Page::Spreadsheet ||
                           page_ == Page::Dyna || page_ == Page::Conic || page_ == Page::Graph3D ||
                           page_ == Page::Recursion || page_ == Page::NumIneq || page_ == Page::Python ||
                           page_ == Page::BaseN || page_ == Page::Financial || page_ == Page::Geometry ||
                           page_ == Page::Database || page_ == Page::ProbSim || page_ == Page::ECon5 ||
                           page_ == Page::ExamMode;
    if (!isNewPage) return false;

    auto common = [&]() -> bool {
        if (a == ":HOME") { modal_open_ = false; page_ = Page::Home; return true; }
        if (a == ":APPS") { modal_open_ = false; page_ = Page::Apps; return true; }
        if (a == ":SETTINGS") { open_modal(Page::Settings); settings_selected_ = 0; return true; }
        if (a == ":POWER") { page_ = Page::Diagnostics; return true; }
        return false;
    };
    if (common()) return true;

    // Per-app tab cycling helpers.
    auto switch_tabs = [&](int &tab, int count) {
        if (a == ":LEFT") tab = (tab + count - 1) % count;
        else tab = (tab + 1) % count;
    };

    if (page_ == Page::Distribution) {
        const int fields=distribution_param_count(distribution_kind_from_index(dist_kind_));
        const bool tab=selecting && (a==":LEFT" || a==":RIGHT");
        if (tab && !(dist_tab_==1 && a==":RIGHT")) {
            switch_tabs(dist_tab_,3);
            dist_selected_=dist_tab_==0 ? dist_kind_ : 0;
            if (dist_tab_==2) {
                dist_first_=0;
                if (dist_source_ || dist_tail_) distribution_page();
                else extra_command("dist compute");
            }
            return true;
        }
        if (dist_tab_ == 0) {
            if (a == ":UP" || a == ":DOWN") { dist_selected_ = (dist_selected_ + (a == ":UP" ? 7 : 1)) % 8; return true; }
            int pick = -1;
            if (a.size() == 1 && a[0] >= '1' && a[0] <= '8') pick = a[0] - '1';
            else if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") pick = dist_selected_;
            if (pick >= 0) {
                dist_source_=dist_tail_=dist_first_=0; dist_upper_=1;
                dist_kind_ = pick; dist_selected_ = 0; dist_tab_ = 1; expr_.clear(); dist_result_.clear();
                if (pick == 0) dist_params_ = {0, 1, 0, 0};
                else if (pick == 1 || pick == 2) dist_params_ = {5, 0, 0, 0};
                else if (pick == 3) dist_params_ = {5, 5, 0, 0};
                else if (pick == 4) dist_params_ = {10, 0.5, 0, 0};
                else if (pick == 5) dist_params_ = {3, 0, 0, 0};
                else if (pick == 6) dist_params_ = {0.5, 0, 0, 0};
                else dist_params_ = {20, 7, 5, 0};
                dist_x_ = pick == 0 ? 0 : 1;
            }
            return true;
        }
        if (dist_tab_ == 1) {
            const int rows=fields+2+(!dist_source_)+(dist_tail_==3);
            if (a==":UP" || a==":DOWN") {
                dist_selected_=(dist_selected_+rows+(a==":UP"?-1:1))%rows;
                expr_.clear();
                return true;
            }
            if (!tab && (a==":LEFT" || a==":RIGHT")) {
                int delta=a==":LEFT"?-1:1;
                if (dist_selected_==fields) dist_source_=(dist_source_+27+delta)%27;
                if (dist_selected_==fields+1) dist_tail_=(dist_tail_+5+delta)%5;
                dist_result_.clear();
                return true;
            }
            if (a==":BACK" && expr_.empty()) { dist_tab_=0; dist_selected_=dist_kind_; return true; }
            if (a==":BACK" || a==":DELETE") { backspace_limited(expr_); return true; }
            if (a==":CLEAR") { expr_.clear(); return true; }
            if (a==":OK" || a==":EQUALS" || a==":EXACT" || tab) {
                if (!expr_.empty()) {
                    auto r=evaluate(expr_);
                    if (!r || !std::isfinite(r.value)) { message_="Invalid input"; return true; }
                    if (dist_selected_<fields) dist_params_[dist_selected_]=r.value;
                    else if (dist_selected_==fields) {
                        if (r.value<0 || r.value>26 || r.value!=std::floor(r.value)) {
                            message_="Use 0 for Variable or 1 to 26 for List"; return true;
                        }
                        dist_source_=int(r.value);
                    } else if (dist_selected_==fields+2 && !dist_source_) dist_x_=r.value;
                    else dist_upper_=r.value;
                    expr_.clear();
                }
                int last=fields+1+(!dist_source_)+(dist_tail_==3);
                if (!tab && a==":OK" && dist_selected_<last) { ++dist_selected_; return true; }
                dist_tab_=2;
                dist_first_=0;
                if (dist_source_ || dist_tail_) distribution_page();
                else extra_command("dist compute");
                return true;
            }
            if (dist_selected_!=fields+1 && is_editable_char(a)) {
                message_.clear();
                append_limited(expr_,a,64);
            }
            return true;
        }
        if (dist_source_ && (a==":UP" || a==":DOWN")) {
            int count=int(stats_list_size(dist_source_-1));
            dist_first_=std::clamp(dist_first_+(a==":UP"?-7:7),0,std::max(0,(count-1)/7*7));
            distribution_page();
            return true;
        }
        if (a == ":OK" || a == ":EQUALS" || a == ":EXACT" || a == ":BACK") { dist_tab_ = 1; return true; }
        return true;
    }

    if (page_ == Page::Spreadsheet) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(sheet_tab_, 2); return true; }
        if (sheet_tab_ == 0) {
            if (sheet_edit_) {
                if (a == ":BACK") { sheet_edit_ = false; sheet_entry_.clear(); return true; }
                if (a == ":CLEAR") { sheet_entry_.clear(); return true; }
                if (a == ":DELETE") { backspace_limited(sheet_entry_); return true; }
                if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") {
                    if (!sheet_set_raw(sheet_row_, sheet_col_, sheet_entry_)) {
                        message_ = "Sheet cell limit reached";
                        return true;
                    }
                    sheet_edit_ = false; sheet_entry_.clear();
                    if (sheet_cursor_move_)
                        sheet_select_cell(std::min(sheet_row_ + 1, kSheetRows - 1), sheet_col_);
                    return true;
                }
                if (is_editable_char(a)) { append_limited(sheet_entry_, a, 128); return true; }
                return true;
            }
            if (a == ":UP") { sheet_select_cell(std::max(0, sheet_row_ - 1), sheet_col_); return true; }
            if (a == ":DOWN") { sheet_select_cell(std::min(kSheetRows - 1, sheet_row_ + 1), sheet_col_); return true; }
            if (a == ":LEFT") { sheet_select_cell(sheet_row_, std::max(0, sheet_col_ - 1)); return true; }
            if (a == ":RIGHT") { sheet_select_cell(sheet_row_, std::min(kSheetCols - 1, sheet_col_ + 1)); return true; }
            if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") {
                sheet_edit_ = true;
                sheet_entry_ = sheet_raw_at(sheet_row_, sheet_col_);
                return true;
            }
            if (a == ":CLEAR" || a == ":DELETE") { sheet_set_cell(sheet_row_, sheet_col_, "", 0); return true; }
            if (a == ":STORE") { extra_command("sheet copy"); return true; }
            if (a == ":GRAPH") { extra_command("sheet paste"); return true; }
            if (is_editable_char(a)) {
                sheet_edit_ = true; sheet_entry_.clear(); append_limited(sheet_entry_, a, 128); return true;
            }
            return true;
        }
        if (a == ":OK" || a == ":BACK") { sheet_tab_ = 0; return true; }
        return true;
    }

    if (page_ == Page::Dyna) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(dyna_tab_, 3); return true; }
        if (dyna_tab_ == 0) {
            if (a == ":OK" || a == ":EQUALS" || a == ":GRAPH") { dyna_tab_ = 1; expr_.clear(); return true; }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(dyna_expr_); return true; }
            if (a == ":CLEAR") { dyna_expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(dyna_expr_, a, 64); return true; }
            return true;
        }
        if (dyna_tab_ == 1) {
            if (a == ":UP" || a == ":DOWN") { dyna_selected_ = (dyna_selected_ + (a == ":UP" ? 7 : 1)) % 8; expr_.clear(); return true; }
            if (a == ":LEFT" || a == ":RIGHT") {
                const int d = a == ":RIGHT" ? 1 : -1;
                if (dyna_selected_ == 0) dyna_var_ = (dyna_var_ + 3 + d) % 3;
                else if (dyna_selected_ == 1) dyna_start_ += d * dyna_step_;
                else if (dyna_selected_ == 2) dyna_end_ += d * dyna_step_;
                else if (dyna_selected_ == 3) dyna_step_ = std::max(0.01, dyna_step_ * (d == 1 ? 2.0 : 0.5));
                else if (dyna_selected_ == 4) dyna_current_ = std::clamp(dyna_current_ + d * dyna_step_, dyna_start_, dyna_end_);
                else if (dyna_selected_ == 5) dyna_playing_ = !dyna_playing_;
                else if (dyna_selected_ == 6) dyna_loop_ = !dyna_loop_;
                else dyna_speed_ = std::clamp(dyna_speed_ + d, 1, 4);
                return true;
            }
            if (a == ":EXACT" || a == ":GRAPH") {
                if (dyna_current_ < dyna_start_ || dyna_current_ > dyna_end_) dyna_current_ = dyna_start_;
                dyna_tab_ = 2; expr_.clear(); return true;
            }
            if (a == ":OK" || a == ":EQUALS") {
                if (expr_.empty()) {
                    if (dyna_selected_ == 0) dyna_var_ = (dyna_var_ + 1) % 3;
                    else if (dyna_selected_ == 5) dyna_playing_ = !dyna_playing_;
                    else if (dyna_selected_ == 6) dyna_loop_ = !dyna_loop_;
                    else if (dyna_selected_ == 7) dyna_speed_ = dyna_speed_ % 4 + 1;
                    return true;
                }
                auto r = evaluate(expr_);
                if (!r) { message_ = math_error_name(r.error); return true; }
                if (dyna_selected_ == 1) dyna_start_ = r.value;
                else if (dyna_selected_ == 2) dyna_end_ = r.value;
                else if (dyna_selected_ == 3) dyna_step_ = std::abs(r.value) < 1e-9 ? 0.1 : std::abs(r.value);
                else if (dyna_selected_ == 4) dyna_current_ = r.value;
                if (dyna_end_ <= dyna_start_) dyna_end_ = dyna_start_ + dyna_step_ * 4;
                dyna_current_ = std::clamp(dyna_current_, dyna_start_, dyna_end_);
                expr_.clear(); return true;
            }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
            if (a == ":CLEAR") { expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(expr_, a, 64); return true; }
            return true;
        }
        // Graph tab
        if (a == ":OK" || a == ":EQUALS") { extra_command("dyna tick"); return true; }
        if (a == ":EXACT" || a == ":BACK") { dyna_current_ = dyna_start_; return true; }
        if (a == ":LEFT") { viewport_.pan(-(viewport_.xmax - viewport_.xmin) / 10, 0); return true; }
        if (a == ":RIGHT") { viewport_.pan((viewport_.xmax - viewport_.xmin) / 10, 0); return true; }
        if (a == ":UP") { viewport_.pan(0, (viewport_.ymax - viewport_.ymin) / 10); return true; }
        if (a == ":DOWN") { viewport_.pan(0, -(viewport_.ymax - viewport_.ymin) / 10); return true; }
        if (a == ":ZOOMIN") { viewport_.zoom(2); return true; }
        if (a == ":ZOOMOUT") { viewport_.zoom(0.5); return true; }
        return true;
    }

    if (page_ == Page::Conic) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) {
            switch_tabs(conic_tab_, 3);
            if (conic_tab_ == 2) {
                auto info = analyze_conic(conic_type_, conic_params_);
                conic_solve_ = info.ok ? info.text : "ERROR: " + info.error;
            }
            return true;
        }
        if (conic_tab_ == 0) {
            const int rows = conic_type_ == 0 ? 3 : conic_type_ == 2 ? 3 : 4;
            if (a == ":UP" || a == ":DOWN") { conic_selected_ = (conic_selected_ + (a == ":UP" ? rows : 1)) % (rows + 1); expr_.clear(); return true; }
            auto conicSlot = [&](int selectedRow) -> int {
                if (selectedRow <= 0) return -1;
                const int i = selectedRow - 1;
                return (conic_type_ == 0 && i > 0) ? i + 1 : i;
            };
            if (a == ":LEFT" || a == ":RIGHT") {
                const int d = a == ":RIGHT" ? 1 : -1;
                if (conic_selected_ == 0) conic_type_ = (conic_type_ + 4 + d) % 4;
                else conic_params_[static_cast<size_t>(conicSlot(conic_selected_))] += d * 0.25;
                conic_solve_.clear();
                return true;
            }
            if (a == ":EXACT" || a == ":GRAPH") { conic_tab_ = 1; expr_.clear(); return true; }
            if (a == ":OK" || a == ":EQUALS") {
                if (expr_.empty()) { conic_selected_ = (conic_selected_ + 1) % (rows + 1); return true; }
                auto r = evaluate(expr_);
                if (!r) { message_ = math_error_name(r.error); return true; }
                if (conic_selected_ > 0) conic_params_[static_cast<size_t>(conicSlot(conic_selected_))] = r.value;
                conic_solve_.clear();
                expr_.clear(); return true;
            }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
            if (a == ":CLEAR") { expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(expr_, a, 48); return true; }
            return true;
        }
        if (conic_tab_ == 2) {
            if (a == ":OK" || a == ":EQUALS" || a == ":BACK") { conic_tab_ = 1; return true; }
            if (a == ":EXACT") { conic_tab_ = 0; return true; }
            return true;
        }
        if (a == ":OK" || a == ":EQUALS") {
            auto info = analyze_conic(conic_type_, conic_params_);
            conic_solve_ = info.ok ? info.text : "ERROR: " + info.error;
            conic_tab_ = 2;
            return true;
        }
        if (a == ":LEFT") { viewport_.pan(-(viewport_.xmax - viewport_.xmin) / 10, 0); return true; }
        if (a == ":RIGHT") { viewport_.pan((viewport_.xmax - viewport_.xmin) / 10, 0); return true; }
        if (a == ":UP") { viewport_.pan(0, (viewport_.ymax - viewport_.ymin) / 10); return true; }
        if (a == ":DOWN") { viewport_.pan(0, -(viewport_.ymax - viewport_.ymin) / 10); return true; }
        if (a == ":ZOOMIN" || a == "+") { viewport_.zoom(2); return true; }
        if (a == ":ZOOMOUT" || a == "-") { viewport_.zoom(0.5); return true; }
        if (a == ":EXACT") { viewport_ = {}; message_ = "View reset"; return true; }
        if (a == ":BACK") { conic_tab_ = 0; return true; }
        return true;
    }

    if (page_ == Page::Graph3D) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(graph3d_tab_, 2); return true; }
        if (graph3d_tab_ == 0) {
            if (a == ":UP" || a == ":DOWN") {
                graph3d_template_ = (graph3d_template_ + (a == ":UP" ? 5 : 1)) % 6;
                graph3d_section_axis_ = 0; graph3d_trace_on_ = false; graph3d_result_.clear();
                graph3d_curve_count_ = 0;
                graph3d_template_ = std::clamp(graph3d_template_, 0, 5);
                return true;
            }
            if (a == ":OK" || a == ":EQUALS" || a == ":GRAPH" || a == ":EXACT") { graph3d_tab_ = 1; return true; }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(graph3d_expr_); return true; }
            if (a == ":CLEAR") { graph3d_expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(graph3d_expr_, a, 128); if (graph3d_template_ != 0) { graph3d_template_ = 0; return true; } return true; }
            return true;
        }
        if (a == ":LEFT") { graph3d_rot_[0] -= 0.15; return true; }
        if (a == ":RIGHT") { graph3d_rot_[0] += 0.15; return true; }
        if (a == ":UP") { graph3d_rot_[1] = std::clamp(graph3d_rot_[1] - 0.12, -1.4, 1.4); return true; }
        if (a == ":DOWN") { graph3d_rot_[1] = std::clamp(graph3d_rot_[1] + 0.12, -1.4, 1.4); return true; }
        if (a == ":EXACT" || a == ":BACK") { graph3d_rot_ = {0.6, 0.5, 0}; graph3d_auto_ = false; return true; }
        if (a == ":STORE") { graph3d_auto_ = !graph3d_auto_; return true; }
        if (a == ":FORMAT") { graph3d_style_ = (graph3d_style_ + 1) % 3; return true; }
        if (a == ":CLEAR") { graph3d_section_axis_ = 0; graph3d_trace_on_ = false; graph3d_result_.clear(); graph3d_curve_count_ = 0; return true; }
        return true;
    }

    if (page_ == Page::Recursion) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(rec_tab_, 3); return true; }
        if (rec_tab_ == 0) {
            const int pcount = rec_type_ == 3 ? 2 : rec_type_ == 2 ? 3 : 2;
            const int rows = 3 + pcount;
            if (a == ":UP" || a == ":DOWN") { rec_selected_ = (rec_selected_ + (a == ":UP" ? rows - 1 : 1)) % rows; expr_.clear(); return true; }
            if (a == ":LEFT" || a == ":RIGHT") {
                const int d = a == ":RIGHT" ? 1 : -1;
                if (rec_selected_ == 0) rec_type_ = (rec_type_ + 4 + d) % 4;
                else if (rec_selected_ <= pcount) rec_params_[static_cast<size_t>(rec_selected_ - 1)] += d;
                else if (rec_selected_ == pcount + 1) rec_terms_ = std::clamp(rec_terms_ + d, 1, 256);
                else rec_sum_ = !rec_sum_;
                return true;
            }
            if (a == ":EXACT") { rec_tab_ = 1; expr_.clear(); return true; }
            if (a == ":GRAPH") { rec_tab_ = 2; expr_.clear(); return true; }
            if (a == ":OK" || a == ":EQUALS") {
                if (expr_.empty()) {
                    if (rec_selected_ == pcount + 2) rec_sum_ = !rec_sum_;
                    else rec_selected_ = (rec_selected_ + 1) % rows;
                    return true;
                }
                auto r = evaluate(expr_);
                if (!r) { message_ = math_error_name(r.error); return true; }
                if (rec_selected_ > 0 && rec_selected_ <= pcount) rec_params_[static_cast<size_t>(rec_selected_ - 1)] = r.value;
                else if (rec_selected_ == pcount + 1) rec_terms_ = std::clamp(int(r.value), 1, 256);
                expr_.clear(); return true;
            }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
            if (a == ":CLEAR") { expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(expr_, a, 48); return true; }
            return true;
        }
        if (rec_tab_ == 1) {
            if (a == ":STORE") { rec_sum_ = !rec_sum_; return true; }
            if (a == ":BACK" || a == ":EXACT") { rec_tab_ = 0; return true; }
            if (a == ":OK" || a == ":EQUALS" || a == ":GRAPH") { rec_tab_ = 2; return true; }
            return true;
        }
        if (a == ":OK" || a == ":EQUALS") { rec_graph_mode_ = (rec_graph_mode_ + 1) % 3; return true; }
        if (a == ":STORE") { rec_sum_ = !rec_sum_; return true; }
        if (a == ":BACK") { rec_tab_ = 1; return true; }
        if (a == ":EXACT") { rec_graph_mode_ = 0; return true; }
        if (a == ":LEFT") { rec_terms_ = std::clamp(rec_terms_ - 1, 2, 256); return true; }
        if (a == ":RIGHT") { rec_terms_ = std::clamp(rec_terms_ + 1, 2, 256); return true; }
        return true;
    }

    if (page_ == Page::NumIneq) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(ineq_tab_, 2); return true; }
        if (ineq_tab_ == 0) {
            const int rows = 2 + ineq_degree_ + 1;
            if (a == ":UP" || a == ":DOWN") { ineq_selected_ = (ineq_selected_ + (a == ":UP" ? rows : 1)) % rows; expr_.clear(); return true; }
            if (a == ":LEFT" || a == ":RIGHT") {
                const int d = a == ":RIGHT" ? 1 : -1;
                if (ineq_selected_ == 0) ineq_degree_ = std::clamp(ineq_degree_ + d, 1, 4);
                else if (ineq_selected_ == 1) ineq_relation_ = (ineq_relation_ + 4 + d) % 4;
                else ineq_coeff_[static_cast<size_t>(ineq_selected_ - 2)] += d;
                ineq_result_.clear();
                return true;
            }
            if (a == ":EXACT") { ineq_tab_ = 1; extra_command("ineq solve"); return true; }
            if (a == ":OK" || a == ":EQUALS") {
                if (expr_.empty()) { ineq_selected_ = (ineq_selected_ + 1) % rows; return true; }
                auto r = evaluate(expr_);
                if (!r) { message_ = math_error_name(r.error); return true; }
                if (ineq_selected_ >= 2) ineq_coeff_[static_cast<std::size_t>(ineq_selected_ - 2)] = r.value;
                expr_.clear(); return true;
            }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
            if (a == ":CLEAR") { expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(expr_, a, 48); return true; }
            return true;
        }
        if (a == ":OK" || a == ":EXACT" || a == ":BACK") { ineq_tab_ = 0; return true; }
        return true;
    }

    if (page_ == Page::Python) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(py_tab_, 2); return true; }
        if (a == ":EXACT") {
            extra_command("python run");
            py_tab_ = 1;
            return true;
        }
        if (py_tab_ == 0) {
            if (a == ":OK" || a == ":EQUALS") { append_limited(py_script_, "\n", 2048); return true; }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(py_script_); return true; }
            if (a == ":CLEAR") { py_script_.clear(); py_output_.clear(); py_error_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(py_script_, a, 2048); return true; }
            return true;
        }
        if (a == ":OK" || a == ":EQUALS") { extra_command("python run"); return true; }
        if (a == ":CLEAR" || a == ":BACK") { py_output_.clear(); py_error_.clear(); return true; }
        return true;
    }

    if (page_ == Page::BaseN) {
        if (a == ":EXACT") {
            // FORMAT cycles input base: DEC -> HEX -> OCT -> BIN
            base_input_ = base_input_ == 10 ? 16 : base_input_ == 16 ? 8 : base_input_ == 8 ? 2 : 10;
            return true;
        }
        if (a == ":OK" || a == ":EQUALS") { extra_command("basen eval"); return true; }
        if (a == ":BACK" || a == ":DELETE") { backspace_limited(base_entry_); if (base_entry_.empty()) base_entry_ = "0"; return true; }
        if (a == ":CLEAR") { base_entry_.clear(); base_value_ = 0; base_error_.clear(); return true; }
        if (is_editable_char(a)) {
            if (base_entry_ == "0" && a.size() == 1 && a[0] != 'x' && a[0] != 'X') base_entry_.clear();
            append_limited(base_entry_, a, 64);
            return true;
        }
        return true;
    }

    if (page_ == Page::Financial) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(fin_tab_, 4); return true; }
        if (fin_tab_ == 0) {
            if (a == ":UP" || a == ":DOWN") { fin_mode_ = (fin_mode_ + (a == ":UP" ? 8 : 1)) % 9; fin_result_.clear(); return true; }
            int pick = -1;
            if (a.size() == 1 && a[0] >= '1' && a[0] <= '9') pick = a[0] - '1';
            else if (a == ":OK" || a == ":EQUALS") pick = fin_mode_;
            if (pick >= 0) { fin_mode_ = pick; fin_tab_ = 1; fin_selected_ = 0; fin_solve_field_ = -1; expr_.clear(); return true; }
            if (a == ":EXACT") { extra_command("finance solve"); return true; }
            return true;
        }
        if (fin_tab_ == 1) {
            const int cnt = kFinFieldCount[std::clamp(fin_mode_, 0, 8)];
            const int rows = cnt + 2;
            if (a == ":UP" || a == ":DOWN") { fin_selected_ = (fin_selected_ + (a == ":UP" ? rows - 1 : 1)) % rows; expr_.clear(); return true; }
            if (a == ":LEFT" || a == ":RIGHT") {
                if (fin_selected_ == cnt) {
                    const int d = a == ":RIGHT" ? 1 : -1;
                    fin_solve_field_ += d;
                    if (fin_solve_field_ >= cnt) fin_solve_field_ = -1;
                    if (fin_solve_field_ < -1) fin_solve_field_ = cnt - 1;
                }
                return true;
            }
            auto commitField = [&](double value) {
                if (fin_selected_ < cnt) fin_params_[static_cast<std::size_t>(fin_selected_)] = value;
                else if (fin_selected_ == cnt + 1) fin_target_ = value;
            };
            if (a == ":OK" || a == ":EQUALS") {
                if (expr_.empty()) {
                    if (fin_selected_ == cnt) {
                        fin_solve_field_ = fin_solve_field_ >= cnt - 1 ? -1 : fin_solve_field_ + 1;
                        return true;
                    }
                    fin_selected_ = (fin_selected_ + 1) % rows;
                    return true;
                }
                auto r = evaluate(expr_);
                if (!r) { message_ = math_error_name(r.error); return true; }
                commitField(r.value);
                expr_.clear();
                return true;
            }
            if (a == ":EXACT") {
                if (!expr_.empty()) {
                    auto r = evaluate(expr_);
                    if (r) commitField(r.value);
                    expr_.clear();
                }
                if (fin_solve_field_ >= 0)
                    extra_command("finance solvefor " + std::to_string(fin_solve_field_) + " " +
                                  format_number(fin_target_, 17));
                else
                    extra_command("finance solve");
                return true;
            }
            if (a == ":GRAPH") { fin_tab_ = 2; return true; }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
            if (a == ":CLEAR") { expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(expr_, a, 48); return true; }
            return true;
        }
        if (fin_tab_ == 3) {
            if (a == ":UP") { fin_table_page_ = std::max(0, fin_table_page_ - 1); return true; }
            if (a == ":DOWN" || a == ":OK" || a == ":EQUALS") { ++fin_table_page_; return true; }
            if (a == ":BACK" || a == ":EXACT") { fin_tab_ = 1; return true; }
            return true;
        }
        if (a == ":OK" || a == ":BACK") { fin_tab_ = 1; return true; }
        return true;
    }

    if (page_ == Page::Geometry) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) {
            GeometryScene before = geom_scene_; const int bs = geom_selected_;
            geom_shape_ = (geom_shape_ + (a == ":LEFT" ? 3 : 1)) % 4;
            geo_template(geom_scene_, geom_shape_);
            geom_record_undo(before, bs);
            geom_selected_ = 0;
            geom_message_ = "Template loaded";
            return true;
        }
        if (a == ":LEFT") { geom_cursor_x_ = std::clamp(geom_cursor_x_ - 0.25, -5.0, 5.0); return true; }
        if (a == ":RIGHT") { geom_cursor_x_ = std::clamp(geom_cursor_x_ + 0.25, -5.0, 5.0); return true; }
        if (a == ":UP") { geom_cursor_y_ = std::clamp(geom_cursor_y_ + 0.25, -3.0, 3.0); return true; }
        if (a == ":DOWN") { geom_cursor_y_ = std::clamp(geom_cursor_y_ - 0.25, -3.0, 3.0); return true; }
        if (a == ":OK" || a == ":EQUALS") { extra_command("geom click"); return true; }
        if (a == ":EXACT") { geom_measure_ = !geom_measure_; return true; }
        if (a == ":BACK") { extra_command("geom undo"); return true; }
        if (a == ":GRAPH") { extra_command("geom redo"); return true; }
        if (a == ":DELETE") { extra_command("geom delete"); return true; }
        if (a == ":CLEAR") { extra_command("geom clear"); return true; }
        if (a == ":STORE") { extra_command("geom midpoint"); return true; }
        if (a == ":FORMAT") { extra_command("geom style next"); return true; }
        return true;
    }

    if (page_ == Page::Database) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(db_tab_, 3); return true; }
        if (db_tab_ == 2) {
            if (db_drawer_count_ <= 0) {
                if (a == ":BACK") { db_tab_ = 0; db_message_.clear(); }
                return true;
            }
            db_drawer_sel_ = std::clamp(db_drawer_sel_, 0, db_drawer_count_ - 1);
            if (a == ":UP" || a == ":DOWN") {
                db_drawer_sel_ = std::clamp(db_drawer_sel_ + (a == ":UP" ? -1 : 1), 0, db_drawer_count_ - 1);
                return true;
            }
            if (a == ":OK" || a == ":EQUALS") {
                extra_command("db open " + std::to_string(db_drawer_sel_ + 1));
                return true;
            }
            if (a == ":DELETE") { extra_command("db unpin"); return true; }
            if (a == ":BACK") { db_tab_ = 0; db_message_.clear(); return true; }
            return true;
        }
        if (db_tab_ == 0) {
            auto move_sel = [&](int dc, int dr) {
                int col = 0, row = 0; element_grid_pos(db_z_, col, row);
                const int nz = element_at_grid(col + dc, row + dr);
                if (nz) { db_z_ = nz; db_message_.clear(); }
            };
            if (a == ":LEFT") { move_sel(-1, 0); return true; }
            if (a == ":RIGHT") { move_sel(1, 0); return true; }
            if (a == ":UP") { move_sel(0, -1); return true; }
            if (a == ":DOWN") { move_sel(0, 1); return true; }
            if (a == ":OK" || a == ":EQUALS") {
                if (!db_zoom_) extra_command("db zoom on");
                else extra_command("db store element A");
                return true;
            }
            if (a.size() == 1 && std::isalpha(static_cast<unsigned char>(a[0]))) {
                const char v = static_cast<char>(std::toupper(static_cast<unsigned char>(a[0])));
                extra_command(std::string("db store element ") + v); return true;
            }
            return true;
        }
        const int ccount = std::max(1, physical_constant_count());
        if (a == ":UP" || a == ":DOWN") {
            const int dir = a == ":UP" ? -1 : 1;
            for (int step = 1; step <= ccount; ++step) {
                const int idx = ((db_const_sel_ + dir * step) % ccount + ccount) % ccount;
                if (db_constant_matches(physical_constant(idx), db_search_)) {
                    db_const_sel_ = idx;
                    break;
                }
            }
            return true;
        }
        if (a == ":OK" || a == ":EQUALS") { extra_command("db store const A"); return true; }
        if (a.size() == 1 && std::isalpha(static_cast<unsigned char>(a[0]))) {
            const char v = static_cast<char>(std::toupper(static_cast<unsigned char>(a[0])));
            if (v >= 'A' && v <= 'Z') extra_command(std::string("db store const ") + v);
            return true;
        }
        return true;
    }

    if (page_ == Page::ProbSim) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(prob_tab_, 3); return true; }
        if (prob_tab_ == 0) {
            if (a == ":UP" || a == ":DOWN") { prob_selected_ = (prob_selected_ + (a == ":UP" ? 5 : 1)) % 6; return true; }
            int pick = -1;
            if (a.size() == 1 && a[0] >= '1' && a[0] <= '6') pick = a[0] - '1';
            else if (a == ":OK" || a == ":EQUALS") pick = prob_selected_;
            if (pick >= 0) { prob_type_ = pick; prob_tab_ = 1; prob_selected_ = 0; expr_.clear(); return true; }
            if (a == ":EXACT") { extra_command("probsim run"); return true; }
            return true;
        }
        if (prob_tab_ == 1) {
            const int rows = prob_type_ == 4 ? 3 : 4;
            const bool hasTypeParam = prob_type_ != 4;
            const int seedIndex = hasTypeParam ? 2 : 1;
            const int refreshIndex = hasTypeParam ? 3 : 2;
            if (a == ":UP" || a == ":DOWN") { prob_selected_ = (prob_selected_ + (a == ":UP" ? rows - 1 : 1)) % rows; expr_.clear(); return true; }
            auto commitProb = [&](double value) {
                if (prob_selected_ == 0) prob_trials_ = std::clamp(int(value), 1, 999);
                else if (hasTypeParam && prob_selected_ == 1) {
                    if (prob_type_ == 0) prob_params_[0] = std::clamp(value, 0.0, 1.0);
                    else if (prob_type_ == 1) prob_params_[1] = std::clamp(int(value), 2, 12);
                    else if (prob_type_ == 2) prob_params_[1] = std::clamp(int(value), 3, 12);
                    else if (prob_type_ == 3) prob_params_[1] = std::clamp(int(value), 2, 8);
                    else prob_params_[2] = std::clamp(int(value), 2, 12);
                } else if (prob_selected_ == seedIndex) {
                    const long long sv = static_cast<long long>(llround_calc(value));
                    if (sv < 0 || sv > 4294967295LL) return false;
                    prob_seed_ = static_cast<uint32_t>(sv ? sv : 0x12345678u);
                    rng_state_ = prob_seed_;
                } else if (prob_selected_ == refreshIndex) {
                    prob_refresh_ = std::clamp(int(value), 1, 10);
                }
                return true;
            };
            if (a == ":OK" || a == ":EQUALS") {
                if (expr_.empty()) { prob_selected_ = (prob_selected_ + 1) % rows; return true; }
                auto r = evaluate(expr_);
                if (!r) { message_ = math_error_name(r.error); return true; }
                if (!commitProb(r.value)) message_ = "Invalid probability setting";
                expr_.clear(); return true;
            }
            if (a == ":EXACT") {
                if (!expr_.empty()) {
                    auto r = evaluate(expr_);
                    if (r) commitProb(r.value);
                    expr_.clear();
                }
                extra_command("probsim run");
                prob_tab_ = 2;
                return true;
            }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
            if (a == ":CLEAR") { expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(expr_, a, 32); return true; }
            return true;
        }
        if (a == ":OK" || a == ":EQUALS" || a == ":EXACT") { extra_command("probsim run"); return true; }
        if (a == ":STORE") {
            const int bins = prob_bin_count(prob_type_, prob_params_);
            stats_list_clear_index(0);
            for (int i = 0; i < bins && i < 256; ++i) {
                if (!stats_list_append(0, prob_counts_[static_cast<size_t>(i)])) break;
            }
            prob_message_ = "Counts stored in LIST 1";
            return true;
        }
        if (a == ":BACK") { prob_tab_ = 1; return true; }
        return true;
    }

    if (page_ == Page::ECon5) {
        if (selecting && (a == ":LEFT" || a == ":RIGHT")) { switch_tabs(econ_tab_, 2); return true; }
        if (econ_tab_ == 0) {
            if (a == ":UP" || a == ":DOWN") { econ_selected_ = (econ_selected_ + (a == ":UP" ? 1 : 1)) % 2; expr_.clear(); return true; }
            if (a == ":LEFT" || a == ":RIGHT") {
                if (econ_selected_ == 0) econ_mode_ = (econ_mode_ + 3 + (a == ":RIGHT" ? 1 : -1)) % 3;
                else econ_count_ = std::clamp(econ_count_ + (a == ":RIGHT" ? 4 : -4), 8, 48);
                return true;
            }
            if (a == ":EXACT" || a == ":OK" || a == ":EQUALS") {
                if (a != ":EXACT" && !expr_.empty()) {
                    auto r = evaluate(expr_);
                    if (r) econ_count_ = std::clamp(int(r.value), 8, 48);
                    expr_.clear();
                }
                extra_command("econ simulate");
                econ_tab_ = 1;
                return true;
            }
            if (a == ":BACK" || a == ":DELETE") { backspace_limited(expr_); return true; }
            if (a == ":CLEAR") { expr_.clear(); return true; }
            if (is_editable_char(a)) { append_limited(expr_, a, 32); return true; }
            return true;
        }
        if (a == ":EXACT" || a == ":OK" || a == ":EQUALS") { extra_command("econ simulate"); return true; }
        if (a == ":BACK") { econ_tab_ = 0; return true; }
        return true;
    }

    if (page_ == Page::ExamMode) {
        if (a == ":UP" || a == ":DOWN") {
            exam_mode_selected_ = (exam_mode_selected_ + (a == ":UP" ? 4 : 1)) % 5;
            exam_armed_ = false;
            return true;
        }
        if (a == ":BACK" || a == ":CLEAR") { exam_armed_ = false; message_ = "Exam entry cancelled"; return true; }
        if (a == ":OK" || a == ":EQUALS") {
            static const char *modes[] = {"IB", "Netherlands", "Portugal", "United Kingdom", "Texas"};
            if (!exam_confirmed_ && !exam_guard_) {
                if (exam_armed_) {
                    exam_armed_ = false;
                    exam_mode_ = modes[std::clamp(exam_mode_selected_, 0, 4)];
                    command("exam");
                    message_ = "Exam mode " + exam_mode_ + " active";
                } else {
                    exam_armed_ = true;
                    message_ = "Exam mode will restrict apps/data. Press OK again to confirm.";
                }
            } else message_ = "Exam lock active";
            return true;
        }
        return true;
    }
    return true;
}

} // namespace pc
