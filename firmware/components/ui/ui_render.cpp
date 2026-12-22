#include "pc/ui.hpp"
#include "pc/apps.hpp"
#include "pc/catalog_data.hpp"
#include "pc/distributions.hpp"
#include "pc/math_layout.hpp"
#include "pc/ui_draw.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <limits>
#include <string>
#include "pc/fast_stream.hpp"

namespace pc {
namespace {
using namespace ui;


const char *angle_label(const Environment &env) {
    return env.gradian ? "GRA" : env.degrees ? "DEG" : "RAD";
}
std::string format_mode_label(NumberFormat nf) {
    return nf == NumberFormat::General ? "General" : nf == NumberFormat::Scientific ? "SCI" : "ENG";
}
std::string hint_for_page(Page p, int graph_tab) {
    switch (p) {
    case Page::Home: return "EXE CALC  FORMAT  TOOLS";
    case Page::Apps: return "ARROWS OK OPEN  SHIFT+UP/DN PAGE";
    case Page::Graph:
        if (graph_tab == 0) return "Up / Down   Select function";
        return "Arrows   Pan";
    case Page::Table: return "UP/DN SCROLL  GRAPH KEY RETURNS";
    case Page::History: return "Up / Down   Select";
    case Page::Functions: return "UP/DN SELECT  OK INSERT  EXACT HISTORY  STO PIN";
    case Page::Equations: return "Tab keys   Change view";
    case Page::Matrices: return "ARROWS CELL  OK SAVE  TOOLS OPS";
    case Page::Statistics: return "OK ADD  EXACT 1VAR  SHIFT+LR TABS  TOOLS";
    case Page::Settings: return "1-9 OPTION  UP/DN  LEFT/RIGHT CHANGE";
    case Page::Keyboard: return "PRESS ANY KEY  HOLD HOME TO EXIT";
    case Page::Diagnostics: return "SYSTEM STATUS / NO HARDWARE CLAIMS";
    case Page::Camera: return "AC   Stop motion";
    case Page::Photos: return "UP/DN SELECT  EXACT VIEW  DEL DELETE";
    case Page::Distribution: return "Tab keys   Change view";
    case Page::Spreadsheet: return "ARROWS CELL  OK EDIT  TOOLS CSV/FORMAT";
    case Page::Dyna: return "SHIFT+LEFT/RIGHT TAB  OK RUN/STEP";
    case Page::Conic: return "SHIFT+LEFT/RIGHT TAB  OK GRAPH SOLVE";
    case Page::Graph3D: return "SHIFT+LEFT/RIGHT TAB  ARROWS ROTATE";
    case Page::Recursion: return "SHIFT+LEFT/RIGHT TAB  OK GRAPH MODE";
    case Page::NumIneq: return "SHIFT+LEFT/RIGHT TAB  OK SOLVE";
    case Page::Python: return "SHIFT+LEFT/RIGHT RUN/SHELL  TOOLS FILE";
    case Page::BaseN: return "TYPE HEX/DEC  FORMAT BASE  OK EVAL";
    case Page::Financial: return "SHIFT+LEFT/RIGHT TAB  OK SOLVE";
    case Page::Geometry: return "ARROWS SELECT  TOOLS";
    case Page::Database: return "ARROWS BROWSE  OK DETAILS  TOOLS STORE";
    case Page::ProbSim: return "UP/DN TYPE  SHIFT+LEFT/RIGHT TAB";
    case Page::ECon5: return "UP/DN SETUP  SHIFT+LEFT/RIGHT ANALYSIS";
    case Page::Variables: return "SHIFT+LR VARS/MAIN/STORAGE  OK LOAD  STORE BACKUP";
    case Page::ExamMode: return "UP/DN MODE  OK SELECT";
    default: return "OK SELECT  HOME RETURN";
    }
}
} // namespace

void Application::render_graph_panel(Framebuffer &f, int x0, int y0, int w, int h, bool compact) {
    f.rect(x0, y0, w, h, paper());
    if (grid_) {
        for (int i = 0; i <= 10; ++i) {
            f.line(x0 + i * (w - 1) / 10, y0, x0 + i * (w - 1) / 10, y0 + h - 1, divider());
            f.line(x0, y0 + i * (h - 1) / 10, x0 + w - 1, y0 + i * (h - 1) / 10, divider());
        }
    }
    auto mapx = [&](double x) { return x0 + int((x - viewport_.xmin) / (viewport_.xmax - viewport_.xmin) * (w - 1)); };
    auto mapy = [&](double y) { return y0 + int((viewport_.ymax - y) / (viewport_.ymax - viewport_.ymin) * (h - 1)); };
    auto unmapx = [&](int px) { return viewport_.xmin + (double(px - x0) / std::max(1, w - 1)) * (viewport_.xmax - viewport_.xmin); };
    auto unmapy = [&](int py) { return viewport_.ymax - (double(py - y0) / std::max(1, h - 1)) * (viewport_.ymax - viewport_.ymin); };
    if (viewport_.xmin <= 0 && viewport_.xmax >= 0) f.line(mapx(0), y0, mapx(0), y0 + h - 1, ink());
    if (viewport_.ymin <= 0 && viewport_.ymax >= 0) f.line(x0, mapy(0), x0 + w - 1, mapy(0), ink());
    auto evalExpr = [&](const std::string &expr, const Environment &e) -> double {
        auto r = calc_.evaluate(expr, e);
        return r ? r.value : std::numeric_limits<double>::quiet_NaN();
    };
    auto drawStyled = [&](int px, int py, int sx, int sy, uint16_t color, int style, int seg) {
        if (style == 1 && (seg & 3) >= 2) return;
        if (style == 2 && (seg % 3) != 0) return;
        f.line(px, py, sx, sy, color);
        if (style == 0 && !compact) {
            if (std::abs(sx-px) >= std::abs(sy-py))
                f.line(px,std::min(py+1,y0+h-1),sx,std::min(sy+1,y0+h-1),color);
            else f.line(std::min(px+1,x0+w-1),py,std::min(sx+1,x0+w-1),sy,color);
        }
        if (style == 3) f.line(px, py + 1, sx, sy + 1, color);
    };
    int errors = 0;
    // Ordinary Y= slots 1..4 keep the async/cache sampling path; all extra
    // slots and mixed types are rendered directly in this bounded panel.
    for (int slot = 0; slot < 20; ++slot) {
        if (!graph_visible_at(slot)) continue;
        const std::string &expr = graph_expr_ref(slot);
        if (expr.empty()) continue;
        const int type = graph_type_at(slot);
        const bool domOn = graph_dom_on_[static_cast<std::size_t>(slot)] != 0;
        const int pvRaw = graph_param_var_[static_cast<std::size_t>(slot)];
        const int pvar = (pvRaw >= 1 && pvRaw <= 26) ? pvRaw - 1 : -1;
        const int pcnt = pvar >= 0 ? std::max(1, int(graph_param_count_[static_cast<std::size_t>(slot)])) : 1;
        const int style = graph_styles_[static_cast<std::size_t>(slot)];
        if (type >= 4 && type <= 11) continue; // inequality fill pass below
        if (type == 0 && slot < 4 && !domOn && pvar < 0) {
            if (graph_dirty_ && !async_graph_) {
                sample_graph_into(graph_cache_[static_cast<std::size_t>(slot)], calc_, expr, env_, viewport_);
            }
            if (async_graph_ && !graph_samples_ready_) continue;
            const auto &data = graph_cache_[static_cast<std::size_t>(slot)];
            errors += data.errors;
            bool previous = false;
            int px = 0, py = 0, seg = 0;
            const uint16_t color = graph_color_at(slot);
            for (int i = 0; i < data.count; ++i) {
                const auto &p = data.points[static_cast<std::size_t>(i)];
                const bool vis = p.valid && p.y >= viewport_.ymin && p.y <= viewport_.ymax;
                if (vis) {
                    const int x = mapx(p.x), y = mapy(p.y);
                    if (previous && p.join) drawStyled(px, py, x, y, color, style, seg++);
                    else f.pixel(x, y, color);
                    px = x; py = y;
                }
                previous = vis;
            }
            continue;
        }
        auto applyParam = [&](Environment &e, int variant) {
            if (pvar >= 0 && variant < pcnt)
                e.variables[static_cast<std::size_t>(pvar)] =
                    graph_param_vals_[static_cast<std::size_t>(slot)][static_cast<std::size_t>(variant)];
        };
        auto domainFor = [&](double vmin, double vmax, double &a, double &b) {
            a = vmin; b = vmax;
            if (domOn) {
                a = std::max(a, graph_dom_lo_[static_cast<std::size_t>(slot)]);
                b = std::min(b, graph_dom_hi_[static_cast<std::size_t>(slot)]);
            }
            return a <= b;
        };
        for (int variant = 0; variant < pcnt; ++variant) {
            const uint16_t color = variant == 0
                ? graph_color_at(slot)
                : graph_color_at((slot + variant) % 20);
            if (type == 0) {
                double xa = 0, xb = 0;
                if (!domainFor(viewport_.xmin, viewport_.xmax, xa, xb)) continue;
                int px = 0, py = 0, seg = 0; bool prev = false;
                const int N = compact ? 180 : 320;
                for (int i = 0; i <= N; ++i) {
                    const double x = xa + (xb - xa) * i / N;
                    Environment e = env_; applyParam(e, variant); e.x = x;
                    const double y = evalExpr(expr, e);
                    const bool vis = std::isfinite(y) && y >= viewport_.ymin && y <= viewport_.ymax;
                    if (vis) {
                        const int sx = mapx(x), sy = mapy(y);
                        if (prev) drawStyled(px, py, sx, sy, color, style, seg++);
                        else f.pixel(sx, sy, color);
                        px = sx; py = sy;
                    }
                    prev = vis;
                }
            } else if (type == 1) {
                double ta = 0, tb = 0;
                if (!domainFor(viewport_.xmin, viewport_.xmax, ta, tb)) continue;
                int px = 0, py = 0, seg = 0; bool prev = false;
                const int N = compact ? 180 : 320;
                for (int i = 0; i <= N; ++i) {
                    const double theta = ta + (tb - ta) * i / N;
                    Environment e = env_; applyParam(e, variant); e.x = theta;
                    const double r = evalExpr(expr, e);
                    const double x = r * std::cos(theta), y = r * std::sin(theta);
                    const bool vis = std::isfinite(r) && x >= viewport_.xmin && x <= viewport_.xmax &&
                                     y >= viewport_.ymin && y <= viewport_.ymax;
                    if (vis) {
                        const int sx = mapx(x), sy = mapy(y);
                        if (prev) drawStyled(px, py, sx, sy, color, style, seg++);
                        px = sx; py = sy;
                    }
                    prev = vis;
                }
            } else if (type == 2) {
                double ya = 0, yb = 0;
                if (!domainFor(viewport_.ymin, viewport_.ymax, ya, yb)) continue;
                int px = 0, py = 0, seg = 0; bool prev = false;
                const int N = compact ? 180 : 320;
                for (int i = 0; i <= N; ++i) {
                    const double y = ya + (yb - ya) * i / N;
                    Environment e = env_; applyParam(e, variant); e.x = y; e.variables[24] = y;
                    const double x = evalExpr(expr, e);
                    const bool vis = std::isfinite(x) && x >= viewport_.xmin && x <= viewport_.xmax;
                    if (vis) {
                        const int sx = mapx(x), sy = mapy(y);
                        if (prev) drawStyled(px, py, sx, sy, color, style, seg++);
                        px = sx; py = sy;
                    }
                    prev = vis;
                }
            } else if (type == 3) {
                const auto sep = expr.find_first_of(",;");
                if (sep != std::string::npos) {
                    const std::string xt = expr.substr(0, sep), yt = expr.substr(sep + 1);
                    double ta = 0, tb = 0;
                    if (!domainFor(viewport_.xmin, viewport_.xmax, ta, tb)) continue;
                    int px = 0, py = 0, seg = 0; bool prev = false;
                    const int N = compact ? 180 : 320;
                    for (int i = 0; i <= N; ++i) {
                        const double t = ta + (tb - ta) * i / N;
                        Environment e = env_; applyParam(e, variant); e.x = t;
                        const double x = evalExpr(xt, e), y = evalExpr(yt, e);
                        const bool vis = std::isfinite(x) && std::isfinite(y) && x >= viewport_.xmin &&
                                         x <= viewport_.xmax && y >= viewport_.ymin && y <= viewport_.ymax;
                        if (vis) {
                            const int sx = mapx(x), sy = mapy(y);
                            if (prev) drawStyled(px, py, sx, sy, color, style, seg++);
                            px = sx; py = sy;
                        }
                        prev = vis;
                    }
                }
            }
        }
    }
    // Inequality regions: dotted/hatched fill (union or intersection of Y/X inequalities).
    std::array<int, 20> ineqSlots{};
    int ineqCount = 0;
    for (int slot = 0; slot < 20; ++slot)
        if (graph_visible_at(slot) && !graph_expr_ref(slot).empty() && graph_type_at(slot) >= 4 &&
            graph_type_at(slot) <= 11)
            ineqSlots[static_cast<std::size_t>(ineqCount++)] = slot;
    if (ineqCount > 0) {
        const bool intersection = graph_ineq_mode_ == 1;
        for (int px = x0; px < x0 + w; px += (compact ? 4 : 3)) {
            const double xv = unmapx(px);
            int lo = y0, hi = y0 + h - 1;
            bool have = false, any = false;
            for (int k = 0; k < ineqCount; ++k) {
                const int slot = ineqSlots[static_cast<std::size_t>(k)];
                const int type = graph_type_at(slot);
                if (type < 4 || type > 7) continue;
                if (graph_dom_on_[static_cast<std::size_t>(slot)] &&
                    (xv < graph_dom_lo_[static_cast<std::size_t>(slot)] ||
                     xv > graph_dom_hi_[static_cast<std::size_t>(slot)])) continue;
                Environment e = env_; e.x = xv;
                const double yv = evalExpr(graph_expr_ref(slot), e);
                if (!std::isfinite(yv)) continue;
                int yp = std::clamp(mapy(yv), y0, y0 + h - 1);
                int s0, s1;
                if (type == 4 || type == 6) { s0 = yp; s1 = y0 + h - 1; } // y < f / y <= f
                else { s0 = y0; s1 = yp; }
                const uint16_t color = graph_color_at(slot);
                if (intersection) {
                    lo = std::max(lo, s0); hi = std::min(hi, s1); have = true;
                } else {
                    const int stepY = compact ? 6 : 5;
                    for (int py = s0; py <= s1; py += stepY) f.pixel(px, py, color);
                    any = true;
                }
            }
            if (intersection && have && lo <= hi) {
                for (int py = lo; py <= hi; py += (compact ? 6 : 5)) f.pixel(px, py, graph_color_at(ineqSlots[0]));
            }
            (void)any;
        }
        for (int py = y0; py < y0 + h; py += (compact ? 4 : 3)) {
            const double yv = unmapy(py);
            int lo = x0, hi = x0 + w - 1;
            bool have = false;
            for (int k = 0; k < ineqCount; ++k) {
                const int slot = ineqSlots[static_cast<std::size_t>(k)];
                const int type = graph_type_at(slot);
                if (type < 8 || type > 11) continue;
                if (graph_dom_on_[static_cast<std::size_t>(slot)] &&
                    (yv < graph_dom_lo_[static_cast<std::size_t>(slot)] ||
                     yv > graph_dom_hi_[static_cast<std::size_t>(slot)])) continue;
                Environment e = env_; e.x = yv; e.variables[24] = yv;
                const double xv = evalExpr(graph_expr_ref(slot), e);
                if (!std::isfinite(xv)) continue;
                int xp = std::clamp(mapx(xv), x0, x0 + w - 1);
                int s0, s1;
                if (type == 8 || type == 10) { s0 = x0; s1 = xp; }
                else { s0 = xp; s1 = x0 + w - 1; }
                const uint16_t color = graph_color_at(slot);
                if (intersection) { lo = std::max(lo, s0); hi = std::min(hi, s1); have = true; }
                else for (int px = s0; px <= s1; px += (compact ? 6 : 5)) f.pixel(px, py, color);
            }
            if (intersection && have && lo <= hi)
                for (int px = lo; px <= hi; px += (compact ? 6 : 5)) f.pixel(px, py, graph_color_at(ineqSlots[0]));
        }
    }
    // Graph-Link crosshair between the table cursor row and active graph.
    if (graph_link_ && (page_ == Page::Table || graph_split_)) {
        const int row = std::clamp(table_offset_, 0, std::max(0, table_row_limit() - 1));
        const double xv = table_x_value(row);
        const int gslot = std::clamp(graph_selected_, 0, 19);
        if (std::isfinite(xv) && graph_visible_at(gslot) && !graph_expr_ref(gslot).empty()) {
            const int cx = mapx(xv);
            if (cx >= x0 && cx < x0 + w) {
                f.line(cx, y0, cx, y0 + h - 1, kOrange);
                Environment e = env_; e.x = xv;
                const uint8_t pv = graph_param_var_[static_cast<std::size_t>(gslot)];
                if (pv >= 1 && pv <= 26)
                    e.variables[static_cast<std::size_t>(pv - 1)] =
                        graph_param_vals_[static_cast<std::size_t>(gslot)][0];
                const double yv = evalExpr(graph_expr_ref(gslot), e);
                if (std::isfinite(yv) && yv >= viewport_.ymin && yv <= viewport_.ymax) {
                    const int cy = mapy(yv);
                    f.line(x0, cy, x0 + w - 1, cy, kOrange);
                    circle(f, cx, cy, 4, warning_ink(), true);
                }
            }
        }
    }
    // Sketch overlay.
    for (int i = 0; i < graph_sketch_count_; ++i) {
        const auto &sk = graph_sketches_[static_cast<std::size_t>(i)];
        if (sk.kind == 0) circle(f, mapx(sk.v[0]), mapy(sk.v[1]), 4, warning_ink(), true);
        else if (sk.kind == 1) f.line(mapx(sk.v[0]), mapy(sk.v[1]), mapx(sk.v[2]), mapy(sk.v[3]), kOrange);
        else if (sk.kind == 2) {
            const double cx = sk.v[0], cy = sk.v[1], r = sk.v[2];
            bool first = true; int px = 0, py = 0;
            for (int k = 0; k <= 64; ++k) {
                const double a = 2 * 3.14159265358979323846 * k / 64.0;
                const int sx = mapx(cx + r * std::cos(a)), sy = mapy(cy + r * std::sin(a));
                if (!first) f.line(px, py, sx, sy, kOrange);
                px = sx; py = sy; first = false;
            }
        } else if (sk.kind == 3) f.line(mapx(sk.v[0]), y0, mapx(sk.v[0]), y0 + h - 1, kOrange);
        else if (sk.kind == 4) f.line(x0, mapy(sk.v[0]), x0 + w - 1, mapy(sk.v[0]), kOrange);
        else if (sk.kind == 5) f.text(mapx(sk.v[0]) + 4, mapy(sk.v[1]) - 18, sk.text.substr(0, 24), ink(), 1, false);
        else if (sk.kind == 6) {
            double xa = viewport_.xmin, xb = viewport_.xmax;
            const double x0 = sk.v[0], y0s = sk.v[1], slope = sk.v[2];
            if (std::abs(slope) > 1e-12) {
                const double x1 = (viewport_.ymin - y0s) / slope + x0;
                const double x2 = (viewport_.ymax - y0s) / slope + x0;
                xa = std::max(xa, std::min(x1, x2));
                xb = std::min(xb, std::max(x1, x2));
            } else if (y0s < viewport_.ymin || y0s > viewport_.ymax) {
                xa = 1; xb = 0;
            }
            if (xa <= xb) {
                const double y1 = y0s + slope * (xa - x0), y2 = y0s + slope * (xb - x0);
                if (std::isfinite(y1) && std::isfinite(y2))
                    f.line(mapx(xa), mapy(y1), mapx(xb), mapy(y2), kOrange);
            }
        }
    }
    if (async_graph_ && !graph_samples_ready_ && !compact) text_clipped(f, x0 + 12, y0 + 10, graph_note_, 50, muted(), 2);
    if (errors && !compact) f.text(x0 + 8, y0 + h - 16, ("UNDEFINED SAMPLES: " + std::to_string(errors)).c_str(), ink(), 1, false);
    if (!graph_solve_result_.empty()) {
        const int bx = x0 + 8, bw = std::min(w - 16, compact ? 300 : 360);
        int lines = 0;
        for (char c : graph_solve_result_) if (c == '\n') ++lines;
        lines = std::min(lines + 1, 4);
        f.rect(bx, y0 + 8, bw, lines * 14 + 6, paper());
        f.line(bx, y0 + 8, bx + bw - 1, y0 + 8, blue());
        FastIn in(graph_solve_result_);
        std::string ln; int yy = y0 + 11, shown = 0;
        while (getline(in, ln) && shown < lines) {
            text_clipped(f, bx + 4, yy, ln, compact ? 36 : 48, ink(), 1);
            yy += 14; ++shown;
        }
    }
}

void Application::render_table_panel(Framebuffer &f, int x0, int y0, int w, int h, bool compact) {
    std::array<int, 20> cols{};
    int ncols = 0;
    const int maxCols = compact ? 3 : 4;
    for (int i = 0; i < 20 && ncols < maxCols; ++i)
        if (!graph_expr_ref(i).empty() && graph_visible_at(i)) cols[static_cast<std::size_t>(ncols++)] = i;
    if (!ncols) {
        f.text(x0 + 8, y0 + 30, "NO VISIBLE FUNCTIONS", ink(), 2, false);
        return;
    }
    const int rowH = compact ? 22 : 24;
    const int headerH = compact ? 28 : 32;
    const int labelW = 82;
    const int colW = std::max(44, (w - labelW) / ncols);
    f.rect(x0, y0, w, headerH, selection());
    f.text(x0 + 8, y0 + (compact ? 5 : 7), "x", kWhite, 2, false);
    auto shortType = [](int type) -> const char * {
        switch (type) {
        case 0: return "Y"; case 1: return "r"; case 2: return "X"; case 3: return "P";
        case 4: return "Y<"; case 5: return "Y>"; case 6: return "Y<="; case 7: return "Y>=";
        case 8: return "X<"; case 9: return "X>"; case 10: return "X<="; default: return "X>=";
        }
    };
    for (int c = 0; c < ncols; ++c) {
        const int slot = cols[static_cast<std::size_t>(c)];
        text_clipped(f, x0 + labelW + c * colW, y0 + (compact ? 5 : 7),
                     std::string(shortType(graph_type_at(slot))) + std::to_string(slot + 1),
                     std::max(3, colW / 12), kWhite, 2);
    }
    const int maxVisible = std::max(1, (h - headerH - 4) / rowH);
    const int avail = std::max(0, table_row_limit() - table_offset_);
    const int rows = std::min(avail, maxVisible);
    for (int r = 0; r < rows; ++r) {
        const int y = y0 + headerH + r * rowH;
        if (r & 1) f.rect(x0, y, w, rowH, divider());
        if (graph_link_ && r == 0) {
            f.rect(x0, y, w, 1, kOrange);
            f.rect(x0, y + rowH - 1, w, 1, kOrange);
        }
        const double x = table_x_value(r + table_offset_);
        Environment env = env_;
        env.x = x;
        text_clipped(f, x0 + 8, y + (compact ? 2 : 4), format_number(x, 5), 6, ink(), 2);
        for (int c = 0; c < ncols; ++c) {
            const int slot = cols[static_cast<std::size_t>(c)];
            std::string val = "N/A";
            if (graph_type_at(slot) == 0) {
                Environment e = env;
                const uint8_t pv = graph_param_var_[static_cast<std::size_t>(slot)];
                if (pv >= 1 && pv <= 26)
                    e.variables[static_cast<std::size_t>(pv - 1)] =
                        graph_param_vals_[static_cast<std::size_t>(slot)][0];
                auto v = calc_.evaluate(graph_expr_ref(slot), e);
                val = v ? format_number(v.value, 6) : "ERR";
            }
            text_clipped(f, x0 + labelW + c * colW, y + (compact ? 2 : 4), val, std::max(4, colW / 12 - 1), ink(), 2);
        }
    }
}

void Application::render_overhauled(Framebuffer &f,bool standby_frame) {
    auto start = std::chrono::steady_clock::now();
    if (!f.ready()) return;
    const ThemeScope theme(dark_theme_);
    f.logical_size(kWidth, kHeight);
    if (power_.state() != PowerState::Active && !standby_frame) {
        f.clear(0);
        f.text(30, 200, "HOST POWER STATE / NO HARDWARE TRANSITION", kWhite, 2);
        frame_ms_ = 0;
        return;
    }
    if (modal_open_ && (page_ == Page::Settings || page_ == Page::Tools || page_ == Page::Variables ||
                        page_ == Page::FormatMenu || page_ == Page::GetStarted ||
                        page_ == Page::Help || page_ == Page::Converter || page_ == Page::Vector ||
                        page_ == Page::CellFormat)) {
        render_scene(f,true);
    } else {
        render_scene(f);
    }
    frame_ms_ = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
}

void Application::render_scene(Framebuffer &f, bool modal) {
    if (!modal) f.clear(paper());
    // ----- status bar -----
    std::string center = std::string(angle_label(env_)) + "    " + format_mode_label(number_format_);
    if (shift_) center += " SHIFT";
    else if (alpha_locked_) center += " A-LOCK";
    else if (alpha_) center += " ALPHA";
    if (exact_mode_) center += " EXACT";
    if (complex_mode_ == 1) center += " a+bi";
    else if (complex_mode_ == 2) center += " r@t";
    const bool batteryOnline = sim_battery_mv_ >= 0;
    int pct = batteryOnline ? std::clamp((sim_battery_mv_ - 3000) * 100 / 1200, 0, 100) : 0;
    const std::string right = page_ == Page::Home || page_ == Page::Apps
                                  ? "" : hint_for_page(page_, graph_tab_);
    uint16_t examColor = 0;
    if (exam_confirmed_ || exam_guard_) {
        if (exam_mode_ == "UK" || exam_mode_ == "United Kingdom") examColor = kMagenta;
        else if (exam_mode_ == "Portugal") examColor = kCyan;
        else if (exam_mode_ == "Texas") examColor = kRed;
        else if (exam_mode_ == "Netherlands") examColor = kYellow;
        else examColor = kGreen;
    }
    status_bar(f, center, right, pct, sim_charging_, batteryOnline,
               exam_confirmed_ || exam_guard_, restricted_ || exam_guard_, examColor);

    // Modal surfaces cover the whole workspace. Skip graph sampling and app layout.
    if (modal) {
        render_modal(f);
        if (examColor) {
            f.rect(0,kHeight-4,kWidth,4,examColor);
            f.rect(0,0,4,kHeight,examColor);
            f.rect(kWidth-4,0,4,kHeight,examColor);
        }
        return;
    }
    // ----- title -----
    const char *ttl = title_name(page_);
    title(f, page_ == Page::Apps ? "Home" : ttl);

#ifdef __EMSCRIPTEN__
    if (page_ == Page::Tutor) {
        if (!exam_page_blocked(page_)) render_tutor(f);
        return;
    }
#endif
    // ----- tab chrome metadata (also drawn after the page body) -----
    Chrome chrome;
    if (page_ == Page::Graph || page_ == Page::Table) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Function";
        chrome.labels[1] = "Graph";
        chrome.labels[2] = "Table";
        chrome.active = page_ == Page::Table ? 2 : (graph_tab_ == 0 ? 0 : 1);
    } else if (page_ == Page::Equations) {
        chrome.tabs = true;
        if (eq_mode_ == 2) {
            chrome.tab_count = 3;
            chrome.labels[0] = "Type";
            chrome.labels[1] = "Setup";
            chrome.labels[2] = "Result";
            chrome.active = std::clamp(eq_tab_, 0, 2);
        } else {
            chrome.tab_count = 4;
            chrome.labels[0] = "Type";
            chrome.labels[1] = eq_mode_ == 0 ? "Unknowns" : "Degree";
            chrome.labels[2] = "Editor";
            chrome.labels[3] = "Result";
            chrome.active = std::clamp(eq_tab_, 0, 3);
        }
    } else if (page_ == Page::Matrices) {
        chrome.tabs = true;
        chrome.tab_count = 2;
        chrome.labels[0] = "Editor";
        chrome.labels[1] = "Result";
        chrome.active = matrix_tab_ ? 1 : 0;
    } else if (page_ == Page::Statistics) {
        chrome.tabs = true;
        chrome.tab_count = 4;
        chrome.labels[0] = "List";
        chrome.labels[1] = "Setup";
        chrome.labels[2] = "Graph";
        chrome.labels[3] = "Results";
        chrome.active = std::clamp(stats_tab_, 0, 3);
    } else if (page_ == Page::Distribution) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Select";
        chrome.labels[1] = "Setup";
        chrome.labels[2] = "Results";
        chrome.active = std::clamp(dist_tab_, 0, 2);
    } else if (page_ == Page::Spreadsheet) {
        chrome.tabs = true;
        chrome.tab_count = 2;
        chrome.labels[0] = "Sheet";
        chrome.labels[1] = "Statistics";
        chrome.active = 0;
    } else if (page_ == Page::Dyna) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Function";
        chrome.labels[1] = "Setup";
        chrome.labels[2] = "Graph";
        chrome.active = std::clamp(dyna_tab_, 0, 2);
    } else if (page_ == Page::Conic) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Setup";
        chrome.labels[1] = "Graph";
        chrome.labels[2] = "Solve";
        chrome.active = std::clamp(conic_tab_, 0, 2);
    } else if (page_ == Page::Graph3D) {
        chrome.tabs = true;
        chrome.tab_count = 2;
        chrome.labels[0] = "Function";
        chrome.labels[1] = "Graph";
        chrome.active = graph3d_tab_ ? 1 : 0;
    } else if (page_ == Page::Recursion) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Sequence";
        chrome.labels[1] = "Table";
        chrome.labels[2] = "Graph";
        chrome.active = std::clamp(rec_tab_, 0, 2);
    } else if (page_ == Page::NumIneq) {
        chrome.tabs = true;
        chrome.tab_count = 2;
        chrome.labels[0] = "Setup";
        chrome.labels[1] = "Result";
        chrome.active = ineq_tab_ ? 1 : 0;
    } else if (page_ == Page::Python) {
        chrome.tabs = true;
        chrome.tab_count = 2;
        chrome.labels[0] = "Editor";
        chrome.labels[1] = "Shell";
        chrome.active = py_tab_ ? 1 : 0;
    } else if (page_ == Page::Financial) {
        chrome.tabs = true;
        chrome.tab_count = 4;
        chrome.labels[0] = "Financial";
        chrome.labels[1] = "Setup";
        chrome.labels[2] = "Graph";
        chrome.labels[3] = "Table";
        chrome.active = std::clamp(fin_tab_, 0, 3);
    } else if (page_ == Page::Database) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Periodic Table";
        chrome.labels[1] = "Constants";
        chrome.labels[2] = "My Drawer";
        chrome.active = std::clamp(db_tab_, 0, 2);
    } else if (page_ == Page::ProbSim) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Probability";
        chrome.labels[1] = "Setup";
        chrome.labels[2] = "Result";
        chrome.active = std::clamp(prob_tab_, 0, 2);
    } else if (page_ == Page::ECon5) {
        chrome.tabs = true;
        chrome.tab_count = 2;
        chrome.labels[0] = "Preparation";
        chrome.labels[1] = "Analysis";
        chrome.active = econ_tab_ ? 1 : 0;
    } else if (page_ == Page::Variables) {
        chrome.tabs = true;
        chrome.tab_count = 3;
        chrome.labels[0] = "Variables";
        chrome.labels[1] = "Main Memory";
        chrome.labels[2] = "Storage Memory";
        chrome.active = std::clamp(memory_tab_, 0, 2);
    }
    auto splitBorder = [&](int x, int y, int w, int h, bool active) {
        if (!active) return;
        f.rect(x - 2, y - 2, w + 4, 2, blue());
        f.rect(x - 2, y + h, w + 4, 2, blue());
        f.rect(x - 2, y - 2, 2, h + 4, blue());
        f.rect(x + w, y - 2, 2, h + 4, blue());
    };
    // ----- page body -----
    if (page_ == Page::Home) {
        if (ast_source_ != expr_) {
            ast_.parse(expr_);
            ast_source_ = expr_;
        }
        gradient_card(f,22,96,810,151,20,panel(),dark_palette ? rgb565(23,28,41) : rgb565(234,241,249));
        MathLayout layout(ast_);
        int scale = 3;
        auto box = layout.measure(scale);
        if (box.width > 750 || box.ascent+box.descent > 84) box = layout.measure(--scale);
        if (expr_.empty()) {
            rounded_rect(f,46,126,3,31,1,blue());
            label(f,61,127,"Enter an expression",muted(),Heading);
        } else if (ast_.root >= 0 && box.width <= 750 && box.ascent+box.descent <= 84) {
            layout.draw(f,48,144+(box.ascent-box.descent)/2,scale,ink(),cursor_,anchor_);
        } else {
            const size_t first = cursor_ > 38 ? cursor_-38 : 0;
            f.text(48,130,expr_.substr(first,41),ink(),3,false);
            f.rect(48+int(cursor_-first)*18,129,2,29,blue());
        }
        const auto result = formatted_result();
        Face face = measure(result,DisplayFace) <= 454 ? DisplayFace : Heading;
        int width = std::min(560,measure(result,face));
        if (!result.empty()) {
            label(f,766-width,face==DisplayFace ? 188 : 196,"=",blue(),face);
            label(f,806-width,face==DisplayFace ? 188 : 196,result,blue(),face,width);
        }
        if (!message_.empty() && message_!="Ready" && message_!="READY")
            label(f,48,204,message_ == "Approximate binary64" ? "Approximate" : message_,muted(),Caption,result.empty() ? 750 : 704-width);
        label(f,26,259,"Recent",ink(),Body);
        if (!history_count_) {
            label(f,26,302,"Your calculations will appear here.",muted());
        }
        int begin = std::max(0,int(history_count_)-4);
        if (home_history_browse_ && home_history_selected_>=0)
            begin = std::min(begin,home_history_selected_);
        for (int i=begin; i<std::min(begin+4,int(history_count_)); ++i) {
            const auto &entry=history_[static_cast<size_t>(i)];
            int y=290+34*(i-begin);
            bool sel=home_history_browse_ && i==home_history_selected_;
            if (sel) rounded_rect(f,22,y-5,810,31,9,selection());
            int rw=std::min(374,measure(entry.result));
            label(f,36,y,entry.expression,sel?kWhite:muted(),Body,750-rw);
            label(f,816-rw,y,entry.result,sel?kWhite:ink(),Body,rw);
        }
        f.rect(22,429,810,1,divider());
        shortcut(f,24,441,"Up / Down",home_history_browse_ ? "Select" : "History");
        if (home_history_browse_) {
            shortcut(f,254,441,"OK","Recall");
            shortcut(f,460,441,"Exact","Copy result");
            shortcut(f,691,441,"AC","Clear");
        } else {
            shortcut(f,234,441,"Shift + Alpha","A-LOCK");
            shortcut(f,470,441,"Exact","Format");
            shortcut(f,671,441,"EXE","Calculate");
        }
    } else if (page_ == Page::Apps) {
        constexpr uint16_t colors[] = {
            0x223e,0x03f1,0xc24b,0x685a,0x489b,0x0339,0x0471,0x428c,
            0x4aaf,0x3359,0x1064,0xb1d2,0x22da,0x042e,0x099d,0x71da,
            0x02f5,0x5a19,0xb929,0x19d4,0x220b,0x03ae,0xd2c5,0x4a39,
            0x813a,0x0472,0x2197,0xb1c8,0x0473
        };
        const int count = std::max(1,app_page_size(app_page_));
        app_selected_ = std::clamp(app_selected_,0,count-1);
        const int pages = std::max(1,app_page_count());
        for (int i=0; i<pages; ++i)
            rounded_rect(f,830-(pages-i)*28,68,22,6,3,i==app_page_ ? blue() : divider());
        const int focusX=launcher_focus_x_ < 0 ? 22+204*(app_selected_%4) : launcher_focus_x_;
        const int focusY=launcher_focus_y_ < 0 ? 92+112*(app_selected_/4) : launcher_focus_y_;
        rounded_rect(f,focusX,focusY,198,108,18,selected_surface(),true,blue());
        for (int slot=0; slot<count; ++slot) {
            const int x=22+204*(slot%4), y=92+112*(slot/4);
            const auto &entry=app_entry(app_page_*12+slot);
            bool sel=slot==app_selected_, locked=exam_page_blocked(entry.page);
            int cx=x+99;
            const auto tint = colors[entry.icon];
            if (locked) rounded_rect(f,cx-29,y+12,58,58,16,muted());
            else {
                // Preserve the app's accent; add a restrained highlight and deeper base.
                auto tone = [tint](int lift) {
                    const int r=std::clamp(int(tint>>11)+lift,0,31);
                    const int g=std::clamp(int(tint>>5&63)+lift*2,0,63);
                    const int b=std::clamp(int(tint&31)+lift,0,31);
                    return uint16_t(r<<11|g<<5|b);
                };
                gradient_card(f,cx-29,y+12,58,58,16,tone(3),tone(-3));
            }
            app_icon(f,entry.icon,cx,y+41,40,kWhite);
            if (show_option_numbers_) badge(f,x+155,y+13,app_page_*12+slot+1,sel,locked);
            std::string_view name=entry.label;
            label(f,cx-measure(name)/2,y+78,name,locked ? muted() : sel ? blue() : ink());
            if (locked) label(f,x+8,y+14,"Locked",muted(),Caption);
        }
        f.rect(22,431,810,1,divider());
        if (message_.rfind("App blocked",0)==0) label(f,24,444,message_,warning_ink(),Body,435);
        else {
            shortcut(f,24,442,"OK","Open");
            shortcut(f,190,442,"1 - 9 / Alpha + letter","Quick launch");
        }
        shortcut(f,601,442,"Page keys","Change page");
    } else if (page_ == Page::Graph && graph_tab_ == 0) {
        // 20-slot mixed function editor.
        label(f, 26, 96, "Functions", muted(), Caption);
        const int slot = std::clamp(graph_selected_, 0, 19);
        const int rowsVisible = 7;
        const int begin = std::clamp(slot - 3, 0, 20 - rowsVisible);
        for (int r = 0; r < rowsVisible; ++r) {
            const int i = begin + r;
            const int y = 122 + r * 30;
            const bool sel = i == slot;
            if (sel) rounded_rect(f,22,y-4,810,28,8,selection());
            const char *tl = graph_type_label(graph_type_at(i));
            std::string base = tl;
            std::string tag;
            if (!base.empty() && base.back() == '=') tag = base.substr(0, base.size() - 1) + std::to_string(i + 1) + "=";
            else tag = base + std::to_string(i + 1) + " ";
            f.text(30, y, tag.c_str(), sel ? kWhite : ink(), 2, false);
            circle(f,131,y+9,7,graph_color_at(i));
            f.text(126, y + 2, graph_visible_at(i) ? " " : "x", kWhite, 1, false);
            const std::string text = i == slot && !expr_.empty() ? expr_ : graph_expr_ref(i);
            if (text.empty()) label(f,154,y,"Add function",sel ? kWhite : muted());
            else text_clipped(f, 154, y, text, 48, sel ? kWhite : ink(), 2);
            if (!graph_visible_at(i)) label(f,760,y,"Off",sel ? kWhite : muted());
        }
        text_clipped(f, 24, 334, ("ENTRY: " + expr_).substr(0, 90), 72, blue(), 2);
        hint_line(f, 24, 362, "UP/DN SLOT  LEFT/RIGHT TYPE  STO NEXT  OK SAVE/DRAW  EXACT SHOW/HIDE  GRAPH DRAW", muted());
        hint_line(f, 24, 382, "TOOLS: solve/modify/sketch/split/ineq/grid/view window", muted());
        text_clipped(f, 24, 404, ("SLOT " + std::to_string(slot + 1) + "/20  TYPE " + graph_type_label(graph_type_at(slot)) +
                                  "  SPLIT " + (graph_split_ ? "ON" : "OFF") + "  INEQ " +
                                  (graph_ineq_mode_ ? "INTERSECTION" : "UNION")).c_str(), 90, muted(), 1);
    } else if (page_ == Page::Graph) {
        if (graph_split_) {
            render_graph_panel(f, 18, 112, 412, 274, true);
            render_table_panel(f, 444, 112, 390, 274, true);
            splitBorder(18, 112, 412, 274, graph_active_window_ == 0);
            splitBorder(444, 112, 390, 274, graph_active_window_ == 1);
            text_clipped(f, 24, 394, graph_active_window_ ? "SPLIT / ACTIVE: TABLE (RIGHT)" : "SPLIT / ACTIVE: GRAPH (LEFT)",
                         62, blue(), 1);
            hint_line(f, 24, 414, "ARROWS ACTIVE WINDOW  SHIFT+UP/DN ZOOM  TOOLS SWITCH/SOLVE/MODIFY", muted());
        } else {
            const int slot = std::clamp(graph_selected_, 0, 19);
            const char *tl = graph_type_label(graph_type_at(slot));
            std::string base = tl;
            std::string tag = (!base.empty() && base.back() == '=') ? base.substr(0, base.size() - 1) + std::to_string(slot + 1) + "="
                                                                     : base + std::to_string(slot + 1) + " ";
            text_clipped(f, 24, 94, (tag + graph_expr_ref(slot)).substr(0, 76).c_str(), 70, graph_color_at(slot), 2);
            render_graph_panel(f, 54, 114, 760, 280, false);
            label(f,54,402,"x   " + format_number(viewport_.xmin,5) + " to " + format_number(viewport_.xmax,5)
                  + "       y   " + format_number(viewport_.ymin,5) + " to " + format_number(viewport_.ymax,5),
                  muted(),Caption,418);
            label(f,490,402,"STO   Next function      Exact   Show or hide",muted(),Caption);
        }
    } else if (page_ == Page::Table) {
        if (graph_split_) {
            render_graph_panel(f, 18, 112, 412, 274, true);
            render_table_panel(f, 444, 112, 390, 274, true);
            splitBorder(18, 112, 412, 274, graph_active_window_ == 0);
            splitBorder(444, 112, 390, 274, graph_active_window_ == 1);
            hint_line(f, 24, 398, (std::string("ACTIVE ") + (graph_active_window_ ? "TABLE" : "GRAPH") +
                                   "  START " + format_number(table_start_, 6) + "  STEP " +
                                   format_number(table_step_, 6) + "  ROWS " + std::to_string(table_rows_) +
                                   "  UP/DN SCROLL").c_str(), muted());
            hint_line(f, 24, 418, "TOOLS: SWITCH ACTIVE WINDOW  SPLIT ON/OFF  GRAPH VIEW  STORE LIST", muted());
        } else {
            render_table_panel(f, 24, 100, 806, 300, false);
            hint_line(f, 24, 414, ("START " + format_number(table_start_, 6) + "  STEP " + format_number(table_step_, 6) +
                                   "  ROWS " + std::to_string(table_rows_) + "  UP/DN SCROLL").c_str(), muted());
        }
    } else if (page_ == Page::Camera || page_ == Page::Photos) {
        if (restricted_) {
            rounded_rect(f, 120, 150, 614, 150, 8, paper(), true, muted());
            f.text(150, 180, "BLOCKED IN RESTRICTED MODE", warning_ink(), 3, false);
            f.text(150, 230, "CAMERA AND STORED PHOTOS ARE INACCESSIBLE", muted(), 2, false);
            hint_line(f, 150, 262, "HOME RETURN / SHIFT+HOME APPS", muted());
        } else if (page_ == Page::Camera) {
            ui::label(f,24,98,"Live preview and capture are unavailable on this device.",muted(),ui::Body,806);
            ui::label(f,24,128,("Motion   " + camera_status_).substr(0, 62).c_str(),blue(),ui::Body,806);
            const char *items[] = {"Extend camera", "Retract camera", "Stop motion",
                                   "Capture unavailable"};
            for (int i = 0; i < 4; ++i) {
                const int y = 164 + i * 44;
                option_row(f, 24, y, 806, 38, i + 1, items[i], "", i == camera_selected_, false, -1, 2);
            }
            text_clipped(f, 24, 382, message_, 74, muted(), 2);
            hint_line(f, 24, 414, "Up / Down   Select      OK   Request      AC   Stop      Home   Return", muted());
        } else if (photo_viewing_ && photo_preview_ && photo_preview_->pixels) {
            // Pixel-compatible preview geometry (covered by phase27 tests).
            const auto &image = *photo_preview_;
            constexpr int left = 24, top = 92, box_width = 752, box_height = 288;
            const uint64_t ratio_width = uint64_t(image.width) * f.height() * uint64_t(f.logical_width());
            const uint64_t ratio_height = uint64_t(image.height) * f.width() * uint64_t(f.logical_height());
            int width = box_width, height = int((uint64_t(box_width) * ratio_height + ratio_width / 2) / ratio_width);
            if (height > box_height) {
                height = box_height;
                width = int((uint64_t(box_height) * ratio_width + ratio_height / 2) / ratio_height);
            }
            width = std::max(width, 1); height = std::max(height, 1);
            const int x = left + (box_width - width) / 2, y = top + (box_height - height) / 2;
            f.rect(left, top, box_width, box_height, 0);
            f.blit_rgb565(image.pixels.get(), image.pixel_count, image.width, image.height, x, y, width, height);
            std::string name = "PHOTO ID " + std::to_string(photo_preview_id_);
            const auto count = std::min(photo_catalog_.count, photo_catalog_.entries.size());
            for (std::size_t i = 0; i < count; ++i)
                if (photo_catalog_.entries[i].id == photo_preview_id_) name = photo_catalog_.entries[i].name;
            for (char &c : name) if (static_cast<unsigned char>(c) < 32 || static_cast<unsigned char>(c) >= 127) c = '?';
            ui::label(f,24,389,name.substr(0, 100),ink(),ui::Caption,806);
            f.text(24, 405, "SOURCE " + std::to_string(image.source_width) + " X " + std::to_string(image.source_height) +
                " / PREVIEW " + std::to_string(image.width) + " X " + std::to_string(image.height), muted(), 1, false);
            ui::label(f,24,422,photo_status_.substr(0, 100),accent(),ui::Caption,806);
            ui::label(f,24,439,"BACK / EXACT CATALOG / UP DOWN SELECT / HOME RETURN",muted(),ui::Caption,806);
        } else {
            const auto count = std::min(photo_catalog_.count, photo_catalog_.entries.size());
            if (count) photo_selected_ = std::min(photo_selected_, count - 1);
            else photo_selected_ = 0;
            ui::label(f,24,98,"FILE CATALOG / EXACT VIEW / = VERIFY",muted(),ui::Body,806);
            f.text(24, 126, ("FILES " + std::to_string(count) + "/" + std::to_string(photo_capacity_.max_files) +
                             "   BYTES " + std::to_string(photo_capacity_.used_bytes) + "/" +
                             std::to_string(photo_capacity_.capacity_bytes)).c_str(), muted(), 1, false);
            if (!count) ui::label(f,24,182,"NO CATALOG ENTRIES / AC REFRESH",ink(),ui::Body,806);
            const auto begin = photo_selected_ > 2 ? photo_selected_ - 2 : 0;
            for (auto i = begin; i < count && i < begin + 5; ++i) {
                const auto &photo = photo_catalog_.entries[i];
                const int y = 158 + int(i - begin) * 44;
                option_row(f, 24, y - 4, 806, 38, int(i) + 1, " ", "", i == photo_selected_, false, -1, 2);
                auto name = photo.name.substr(0, 44);
                for (char &c : name) if (static_cast<unsigned char>(c) < 32 || static_cast<unsigned char>(c) >= 127) c = '?';
                f.text(66, y, name.c_str(), i == photo_selected_ ? kWhite : ink(), 2, false);
                f.text(66, y + 19, (std::to_string(photo.width) + " X " + std::to_string(photo.height) +
                    " / " + std::to_string(photo.bytes) + " BYTES / ID " + std::to_string(photo.id)).c_str(),
                    i == photo_selected_ ? kWhite : muted(), 1, false);
            }
            text_clipped(f, 24, 392, ((photo_busy_ ? "BUSY / " : "") + photo_status_).c_str(), 66, accent(), 2);
            hint_line(f, 24, 420, photo_delete_pending_ ? "DELETE SELECTED FILE? = CONFIRM / OTHER KEY CANCELS" :
                      "UP/DN SELECT / EXACT VIEW / = VERIFY / DEL DELETE / AC REFRESH", muted());
            if (!message_.empty() && message_ != photo_status_)
                text_clipped(f, 24, 440, message_, 80, muted(), 1);
        }
    } else if (page_ == Page::History) {
        if (!history_count_) label(f,24,115,"Your calculations will appear here.",muted());
        const int begin = history_selected_ > 4 ? history_selected_ - 4 : 0;
        for (int i = begin; i < static_cast<int>(history_count_) && i < begin + 6; ++i) {
            const int y = 100 + (i-begin)*48;
            const auto &item=history_[i];
            const bool sel = i == static_cast<int>(history_selected_);
            if (sel) rounded_rect(f,22,y,810,44,12,selection());
            int rw=std::min(374,measure(item.result));
            label(f,38,y+12,item.expression,sel?kWhite:ink(),Body,748-rw);
            label(f,816-rw,y+12,item.result,sel?kWhite:blue(),Body,rw);
        }
        label(f,24,398,message_,muted(),Caption,800);
        f.rect(22,429,810,1,divider());
        shortcut(f,24,441,"OK","Recall");
        shortcut(f,203,441,"Exact","Copy result");
        shortcut(f,460,441,"Del","Delete");
        shortcut(f,660,441,"AC","Clear all");
    } else if (page_ == Page::Functions) {
        static const char *const help[catalog_count] = {
            "sin(x) sine", "cos(x) cosine", "tan(x) tangent",
            "asin(x) inv sin", "acos(x) inv cos", "atan(x) inv tan",
            "sqrt(x) x>=0", "root(x,n) nth root", "ln(x) x>0",
            "log(x) base 10", "exp(x) e^x", "abs(x) magnitude",
            "sinh(x)", "cosh(x)", "tanh(x)",
            "asinh(x) inv sinh", "acosh(x) x>=1", "atanh(x) |x|<1",
            "ncr(n,r) combos", "npr(n,r) perms", "mod(a,b)",
            "round(x) nearest", "floor(x) down", "ceil(x) up",
            "deg(x) rad->deg", "rad(x) deg->rad", "x! factorial",
            "a%b percent", "a,b separator"
        };
        const bool hist = catalog_view_ == 1;
        const int total = hist ? catalog_history_count() : catalog_count;
        int sel = hist ? catalog_history_sel_ : function_selected_;
        if (total > 0) sel = std::clamp(sel, 0, total - 1);
        else sel = 0;
        if (hist) catalog_history_sel_ = sel;
        const std::string head = hist
            ? ("HISTORY / PIN  ITEMS " + std::to_string(total) + " / 10 RECENT  " + message_)
            : (std::string(catalog_group(function_selected_)) + "  SEARCH " + function_query_ + "  / ALL");
        text_clipped(f, 24, 98, head, 68, blue(), 2);
        const int visible = 7;
        const int begin = std::clamp(sel - 3, 0, std::max(0, total - visible));
        int shown_idx = -1;
        for (int r = 0; r < visible; ++r) {
            const int pos = begin + r;
            const int idx = hist ? catalog_history_at(pos) : (pos < catalog_count ? pos : -1);
            if (idx < 0) break;
            if (pos == sel) shown_idx = idx;
            const int y = 130 + r * 40;
            std::string label = function_catalog[idx];
            if ((catalog_pins_ >> idx) & 1u) label += "  [PIN]";
            option_row(f, 22, y, 810, 34, r + 1, label, "", pos == sel, false, -1, 2);
        }
        if (total == 0) {
            f.text(38, 170, "NO CATALOG HISTORY / STO PINS ITEMS", muted(), 2, false);
            f.text(38, 204, "BAR ITEMS APPEAR HERE AFTER INSERT", muted(), 1, false);
        }
        if (shown_idx >= 0) {
            f.line(24, 408, 830, 408, divider());
            text_clipped(f, 24, 416, help[shown_idx], 96, ink(), 1);
        }
        hint_line(f, 24, 438, hist ? "UP/DN SELECT  OK INSERT  STO PIN/UNPIN  EXACT ALL  BACK"
                                  : "UP/DN SELECT  ALPHA SEARCH  OK INSERT  EXACT HISTORY  STO PIN", muted());
    } else if (page_ == Page::Equations) {
        const int mode = std::clamp(eq_mode_, 0, 2);
        const int tab = mode == 2 ? std::clamp(eq_tab_, 0, 2) : std::clamp(eq_tab_, 0, 3);
        if (mode == 2 ? tab == 2 : tab == 3) {
            FastIn lines(tool_output_);
            std::string ln;
            for (int i = 0; i < 6 && getline(lines, ln); ++i)
                text_clipped(f, 28, 126 + i * 26, ln, 100, i == 0 ? ink() : blue(), 2);
            text_clipped(f, 28, 304, tool_conditions_, 100, muted(), 1);
        } else if (tab == 0) {
            static const char *names[3] = {"Simultaneous equations", "Polynomial", "Numerical solver"};
            static const char *detail[3] = {"Solve a linear system", "Find roots", "Find a solution in an interval"};
            label(f,24,101,"Choose an equation type",muted());
            for (int i = 0; i < 3; ++i) {
                option_row(f,24,140+i*64,806,56,0,names[i],detail[i],i==mode,true);
            }
        } else if (mode == 2) {
            text_clipped(f, 24, 120, ("EQ: " + (expr_.empty() ? std::string("(empty)") : expr_)).c_str(),
                         100, ink(), 2);
            f.text(24, 172, ("SOLVE " + std::string(1, eq_var_) + "  LO " + format_number(eq_lo_, 6) +
                             "  HI " + format_number(eq_hi_, 6)).c_str(), blue(), 2, false);
            ui::label(f,24,210,("INITIAL GUESS = " + format_number(eq_guess_, 6)).c_str(),muted(),ui::Body,806);
        } else if (tab == 1) {
            ui::label(f,24,98,mode == 0 ? "UNKNOWNS" : "DEGREE",blue(),ui::Body,806);
            for (int n = 2; n <= 6; ++n) {
                const int y = 140 + (n - 2) * 38;
                if (n == eq_dim_) f.rect(24, y - 4, 806, 30, bar());
                f.text(50, y, std::to_string(n).c_str(), n == eq_dim_ ? kWhite : ink(), 2, false);
            }
        } else {
            const int d = std::clamp(eq_dim_, 2, 6);
            if (mode == 0) {
                const int cols = d + 1, x0 = 30, y0 = 140, cw = 112, ch = 38;
                for (int r = 0; r < d; ++r)
                    for (int c = 0; c < cols; ++c) {
                        const int idx = r * cols + c;
                        const bool sel = idx == eq_selected_;
                        if (sel) f.rect(x0 + c * cw, y0 + r * ch, cw - 6, ch - 5, bar());
                        const std::string val = format_number(eq_coeff_[static_cast<std::size_t>(idx)], 6);
                        f.text(x0 + c * cw + 4, y0 + r * ch + 6, val.substr(0, 9).c_str(),
                               sel ? kWhite : ink(), 2, false);
                    }
            } else {
                for (int i = 0; i <= d; ++i) {
                    const int y = 138 + i * 34;
                    if (i == eq_selected_) f.rect(24, y - 4, 806, 28, bar());
                    const std::string name = "a" + std::to_string(d - i) + " = ";
                    const std::string val = name + format_number(eq_coeff_[static_cast<std::size_t>(i)], 8);
                    f.text(40, y, val.substr(0, 60).c_str(), i == eq_selected_ ? kWhite : ink(), 2, false);
                }
            }
            text_clipped(f, 24, 390, ("ENTRY: " + expr_).substr(0, 90).c_str(), 90, blue(), 2);
        }
    } else if (page_ == Page::Matrices) {
        if (!matrix_tab_) {
            ui::label(f,24,98,"Matrix A     /     Open Tools for matrix B",muted());
            const int x0 = 40, y0 = 146;
            const int cellW = matrix_.cols <= 4 ? 150 : 84;
            const int cellH = matrix_.rows <= 4 ? 46 : 30;
            for (int r = 0; r < matrix_.rows; ++r)
                for (int c = 0; c < matrix_.cols; ++c) {
                    const int x = x0 + c * cellW, y = y0 + r * cellH;
                    const bool sel = r * matrix_.cols + c == matrix_cell_;
                    rounded_rect(f,x-4,y-4,cellW-8,cellH-6,8,sel?blue():panel());
                    const int scale = matrix_.cols <= 4 && matrix_.rows <= 4 ? 2 : 1;
                    ui::label(f,x+6,y+(scale==2?6:0),format_number(matrix_.at(r,c),6),
                              sel?kWhite:ink(),scale==2?Body:Caption,cellW-24);
                }
            text_clipped(f, 24, 342, tool_output_, 60, accent(), 2);
            hint_line(f, 24, 382, ("Entry   " + expr_ + "         OK   Save cell      Exact   Inverse      Tools   Operations").c_str(), muted());
        } else {
            ui::label(f,24,100,"MATRIX RESULT / OPERATIONS",blue(),ui::Body,806);
            text_clipped(f, 28, 140, tool_output_.substr(0, 160), 70, ink(), 2);
            f.text(24, 250, ("DIMENSIONS " + std::to_string(matrix_.rows) + " X " + std::to_string(matrix_.cols)).c_str(),
                   muted(), 2, false);
            for (int r = 0; r < matrix_.rows; ++r) {
                std::string line;
                for (int c = 0; c < matrix_.cols; ++c) line += format_number(matrix_.at(r, c), 6) + "  ";
                text_clipped(f, 28, 290 + r * 24, line, 80, ink(), 2);
            }
        }
    } else if (page_ == Page::Statistics) {
        if (stats_tab_ == 0) {
            const int page = stats_page_for_list(stats_list_);
            const int startList = stats_page_start(page);
            const int endList = std::min(kStatsListCount, startList + 6);
            const unsigned selectedCount = stats_list_size(stats_list_);
            const unsigned selectedCap = static_cast<unsigned>(kStatsListMax);
            unsigned pageMaxCount = 0;
            for (int c = 0; c < 6; ++c) {
                const int listIdx = startList + c;
                if (listIdx < kStatsListCount) pageMaxCount = std::max(pageMaxCount, stats_list_size(listIdx));
            }
            const int top = std::clamp(stats_row_, 0, std::max(0, int(pageMaxCount) - 8));
            ui::label(f,24,96,"File " + std::to_string(stats_list_file_+1) + "     /     List " +
                      std::to_string(stats_list_+1) + "     /     " + std::to_string(selectedCount) + " of " +
                      std::to_string(selectedCap) + " values",muted());
            text_right(f,826,96,"Lists " + std::to_string(startList+1) + " - " + std::to_string(endList) + " of 26",muted());
            const int y0 = 126, rowH = 25;
            rounded_rect(f,24,y0,806,25,6,bar());
            ui::label(f,32,y0+3,"Row",kWhite);
            static const uint16_t stats_palette[10] = {0xffff,0,0x001f,0xf800,0x03e0,0xf81f,0x07ff,0xffe0,0xfd20,0xbd96};
            for (int c = 0; c < 6; ++c) {
                const int listIdx = startList + c;
                if (listIdx >= kStatsListCount) continue;
                const std::string &sub = stats_subnames_[static_cast<size_t>(stats_list_file_)][static_cast<size_t>(listIdx)];
                const std::string label = sub.empty() ? ("List " + std::to_string(listIdx + 1)) : sub;
                text_clipped(f, 96 + c * 121, y0 + 3, label, 9, kWhite, 2);
                const int color = stats_list_colors_[static_cast<size_t>(stats_list_file_)][static_cast<size_t>(listIdx)];
                if (color > 0 || listIdx == stats_list_) f.rect(96+c*121,y0+22,108,3,color>0 ? stats_palette[color] : kCyan);
            }
            for (unsigned r = 0; r < 8; ++r) {
                const int y = y0 + 27 + int(r) * rowH;
                const unsigned actualRow = static_cast<unsigned>(top) + r;
                if (r & 1) f.rect(24, y, 806, rowH, panel());
                f.text(32, y + 3, std::to_string(actualRow + 1).c_str(), muted(), 2, false);
                for (int c = 0; c < 6; ++c) {
                    const int listIdx = startList + c;
                    if (listIdx >= kStatsListCount || actualRow >= stats_list_size(listIdx)) continue;
                    const double v = stats_list_value(listIdx, actualRow);
                    text_clipped(f, 96 + c * 121, y + 3, format_number(v, 6), 8, ink(), 2);
                }
            }
            hint_line(f, 24, 362, ("Entry   " + expr_ + "       OK   Add      Up / Down   Scroll      Left / Right   List      Exact   Summary").c_str(), muted());
            text_clipped(f, 24, 386, tool_conditions_.substr(0, 100), 100, muted(), 1);
        } else if (stats_tab_ == 1) {
            ui::label(f,24,100,"STATISTICS SETUP",blue(),ui::Body,806);
            const char *items[] = {"STATISTICS TYPE", "X LIST", "Y LIST", "FREQUENCY", "LIST FILE", "SAVE TO LIST"};
            const std::string &xname = stats_subnames_[static_cast<size_t>(stats_list_file_)][static_cast<size_t>(stats_x_list_)];
            const std::string &yname = stats_subnames_[static_cast<size_t>(stats_list_file_)][static_cast<size_t>(stats_y_list_)];
            const std::string xval = xname.empty() ? ("LIST " + std::to_string(stats_x_list_ + 1)) : ("LIST " + std::to_string(stats_x_list_ + 1) + " " + xname);
            const std::string yval = yname.empty() ? ("LIST " + std::to_string(stats_y_list_ + 1)) : ("LIST " + std::to_string(stats_y_list_ + 1) + " " + yname);
            const std::string vals[6] = {stats_setup_type_ ? "2-VARIABLE" : "1-VARIABLE", xval, yval, "1",
                                         "FILE " + std::to_string(stats_list_file_ + 1), "Off"};
            for (int i = 0; i < 6; ++i)
                option_row(f, 24, 134 + i * 38, 806, 34, i + 1, items[i], vals[i],
                           i == stats_field_, i == 0, i == 5 ? (0) : -1, 2);
            hint_line(f, 24, 386, "UP/DN ROW  LEFT/RIGHT CHANGE TYPE/X/Y/FILE  SHIFT+LEFT/RIGHT TAB", muted());
        } else if (stats_tab_ == 2) {
            static const char *gnames[] = {"BOX PLOT", "HISTOGRAM", "BROKEN LINE", "PIE CHART", "BAR GRAPH",
                                           "NORMAL PROBABILITY", "NORMAL DENSITY", "SCATTER PLOT", "XY LINE"};
            const int gt = std::clamp(stats_graph_type_, 0, 8);
            ui::label(f,24,98,(std::string("STATISTICS GRAPH / ") + gnames[gt]).c_str(),blue(),ui::Body,806);
            const int gx = 54, gy = 118, gw = 760, gh = 270;
            f.rect(gx, gy, gw, gh, paper());
            auto grid_axes = [&](double xmn, double xmx, double ymn, double ymx) {
                for (int i = 0; i <= 10; ++i) {
                    f.line(gx + i * (gw - 1) / 10, gy, gx + i * (gw - 1) / 10, gy + gh - 1, kCyan);
                    f.line(gx, gy + i * (gh - 1) / 10, gx + gw - 1, gy + i * (gh - 1) / 10, divider());
                }
                if (xmn <= 0 && xmx >= 0) {
                    const int xx = gx + int((0 - xmn) / (xmx - xmn) * (gw - 1));
                    f.line(xx, gy, xx, gy + gh - 1, ink());
                }
                if (ymn <= 0 && ymx >= 0) {
                    const int yy = gy + int((ymx - 0) / (ymx - ymn) * (gh - 1));
                    f.line(gx, yy, gx + gw - 1, yy, ink());
                }
            };
            const int selList = std::clamp(stats_list_, 0, kStatsListCount - 1);
            const unsigned n = stats_list_size(selList);
            const double *vals = stats_list_data(selList);
            const int xList = std::clamp(stats_x_list_, 0, kStatsListCount - 1);
            const int yList = std::clamp(stats_y_list_, 0, kStatsListCount - 1);
            const unsigned nx = stats_list_size(xList), ny = stats_list_size(yList);
            const double *xv = stats_list_data(xList);
            const double *yv = stats_list_data(yList);
            if ((gt <= 6 && n < 2) || (gt >= 7 && (nx < 2 || ny < 2))) {
                text_clipped(f, gx + 40, gy + 120, "NOT ENOUGH DATA / ADD LIST VALUES", 48, muted(), 2);
            } else if (gt == 0) {
                auto st = statistics(vals, n);
                if (st.ok) {
                    const double pad = std::max(0.1, (st.max - st.min) * 0.1);
                    const double lo = st.min - pad, hi = st.max + pad;
                    grid_axes(-1, 1, lo, hi);
                    auto py = [&](double v) { return gy + int((hi - v) / (hi - lo) * (gh - 1)); };
                    const int cx = gx + gw / 3;
                    f.line(cx, py(st.min), cx, py(st.max), ink());
                    f.line(cx - 40, py(st.min), cx + 40, py(st.min), ink());
                    f.line(cx - 40, py(st.max), cx + 40, py(st.max), ink());
                    rounded_rect(f, cx - 55, py(st.q3), 110, std::max(2, py(st.q1) - py(st.q3)), 3, blue(), true, blue());
                    f.line(cx - 55, py(st.median), cx + 55, py(st.median), kYellow);
                    const double iqr = st.q3 - st.q1;
                    for (unsigned i = 0; i < n; ++i)
                        if (iqr > 0 && (vals[i] < st.q1 - 1.5 * iqr || vals[i] > st.q3 + 1.5 * iqr))
                            circle(f, cx + 70, py(vals[i]), 4, warning_ink(), true);
                    text_clipped(f, gx + gw - 240, gy + 20, ("MIN " + format_number(st.min, 5)).c_str(), 22, ink(), 2);
                    text_clipped(f, gx + gw - 240, gy + 46, ("Q1 " + format_number(st.q1, 5)).c_str(), 22, ink(), 2);
                    text_clipped(f, gx + gw - 240, gy + 72, ("MED " + format_number(st.median, 5)).c_str(), 22, ink(), 2);
                    text_clipped(f, gx + gw - 240, gy + 98, ("Q3 " + format_number(st.q3, 5)).c_str(), 22, ink(), 2);
                    text_clipped(f, gx + gw - 240, gy + 124, ("MAX " + format_number(st.max, 5)).c_str(), 22, ink(), 2);
                }
            } else if (gt == 1) {
                double lo = vals[0], hi = vals[0];
                for (unsigned i = 1; i < n; ++i) { lo = std::min(lo, vals[i]); hi = std::max(hi, vals[i]); }
                if (!(hi > lo)) hi = lo + 1;
                const int bins = std::clamp<int>(int(std::sqrt(double(n))) + 1, 3, 16);
                int counts[16] = {};
                for (unsigned i = 0; i < n; ++i) {
                    int b = int((vals[i] - lo) / (hi - lo) * bins);
                    counts[std::clamp(b, 0, bins - 1)]++;
                }
                int maxC = 1; for (int b = 0; b < bins; ++b) maxC = std::max(maxC, counts[b]);
                grid_axes(lo, hi, 0, maxC * 1.1);
                const int bw = (gw - 20) / bins;
                for (int b = 0; b < bins; ++b) {
                    const int bh = int(double(counts[b]) / (maxC * 1.1) * (gh - 1));
                    f.rect(gx + 10 + b * bw + 1, gy + gh - 1 - bh, bw - 2, bh, (b & 1) ? blue() : kCyan);
                }
                text_clipped(f, gx + 10, gy + gh - 22, ("BINS " + std::to_string(bins) + "  RANGE " +
                             format_number(lo, 5) + ".." + format_number(hi, 5)).c_str(), 56, ink(), 1);
            } else if (gt == 2) {
                double lo = vals[0], hi = vals[0];
                for (unsigned i = 1; i < n; ++i) { lo = std::min(lo, vals[i]); hi = std::max(hi, vals[i]); }
                const double pad = std::max(0.5, (hi - lo) * 0.1);
                lo -= pad; hi += pad;
                grid_axes(1, double(n), lo, hi);
                auto px = [&](double idx) { return gx + int((idx - 1) / std::max(1.0, double(n - 1)) * (gw - 1)); };
                auto py = [&](double v) { return gy + int((hi - v) / (hi - lo) * (gh - 1)); };
                int ppx = 0, ppy = 0;
                for (unsigned i = 0; i < n && i < 64; ++i) {
                    const int sx = px(double(i + 1)), sy = py(vals[i]);
                    if (i) f.line(ppx, ppy, sx, sy, blue());
                    circle(f, sx, sy, 3, kOrange, true);
                    ppx = sx; ppy = sy;
                }
            } else if (gt == 3) {
                const unsigned slices = std::min(n, 20u);
                double total = 0;
                for (unsigned i = 0; i < slices; ++i) if (vals[i] > 0) total += vals[i];
                if (!(total > 0)) {
                    text_clipped(f, gx + 40, gy + 120, "PIE CHART NEEDS POSITIVE VALUES", 44, muted(), 2);
                } else {
                    const uint16_t pcols[6] = {blue(), warning_ink(), positive_ink(), kMagenta, kCyan, kOrange};
                    const int cx = gx + 170, cy = gy + gh / 2, radius = 105;
                    double angle = -1.57079632679;
                    for (unsigned i = 0; i < slices; ++i) {
                        if (!(vals[i] > 0)) continue;
                        const double sweep = vals[i] / total * 2 * 3.14159265358979;
                        const int steps = std::max(1, int(sweep * 200));
                        for (int s = 0; s < steps; ++s) {
                            const double a = angle + sweep * s / steps;
                            f.line(cx, cy, cx + int(radius * std::cos(a)), cy + int(radius * std::sin(a)), pcols[i % 6]);
                        }
                        angle += sweep;
                        char lbl[48];
                        std::snprintf(lbl, sizeof lbl, "L%u  %.1f%%", i + 1, vals[i] / total * 100.0);
                        f.rect(gx + 380, gy + 40 + int(i) * 24 + 4, 12, 12, pcols[i % 6]);
                        text_clipped(f, gx + 400, gy + 38 + int(i) * 24, lbl, 24, ink(), 2);
                    }
                    circle(f, cx, cy, radius, ink(), false);
                    if (slices <= 8) text_clipped(f, gx + 380, gy + 40 + int(slices) * 24, "MAX 20 ROWS", 26, muted(), 1);
                }
            } else if (gt == 4) {
                const unsigned bars = std::min(n, 20u);
                double hi = 0;
                for (unsigned i = 0; i < bars; ++i) hi = std::max(hi, vals[i]);
                if (!(hi > 0)) hi = 1;
                grid_axes(0, double(bars), 0, hi * 1.1);
                const int bw = std::max(8, (gw - 20) / std::max(1, int(bars)));
                const uint16_t pcols[6] = {blue(), warning_ink(), positive_ink(), kMagenta, kCyan, kOrange};
                for (unsigned i = 0; i < bars; ++i) {
                    const int h = int(std::max(0.0, vals[i]) / (hi * 1.1) * (gh - 1));
                    f.rect(gx + 10 + int(i) * bw + 1, gy + gh - 1 - h, std::max(2, bw - 2), h, pcols[i % 6]);
                }
            } else if (gt == 5) {
                std::vector<double> sorted(vals, vals + n);
                std::sort(sorted.begin(), sorted.end());
                double vmin = sorted.front(), vmax = sorted.back();
                if (!(vmax > vmin)) vmax = vmin + 1;
                const double pad = (vmax - vmin) * 0.15 + 0.1;
                vmin -= pad; vmax += pad;
                DistributionParams dp; dp.a = 0; dp.b = 1;
                std::vector<double> zs;
                for (unsigned i = 0; i < n; ++i) {
                    double z = 0; std::string err;
                    if (!distribution_inv(DistributionKind::Normal, dp, (i + 0.5) / n, z, err)) z = 0;
                    zs.push_back(z);
                }
                double zmin = *std::min_element(zs.begin(), zs.end()) - 0.3;
                double zmax = *std::max_element(zs.begin(), zs.end()) + 0.3;
                grid_axes(vmin, vmax, zmin, zmax);
                for (unsigned i = 0; i < n; ++i) {
                    const int sx = gx + int((sorted[i] - vmin) / (vmax - vmin) * (gw - 1));
                    const int sy = gy + int((zmax - zs[i]) / (zmax - zmin) * (gh - 1));
                    circle(f, sx, sy, 4, blue(), true);
                }
                text_clipped(f, gx + 12, gy + 12, "NORMAL PROBABILITY PLOT", 32, muted(), 1);
            } else if (gt == 6) {
                auto st = statistics(vals, n);
                if (st.ok) {
                    const double sd = std::sqrt(std::max(1e-12, st.sample_variance));
                    const double lo = st.mean - 4 * sd, hi = st.mean + 4 * sd;
                    DistributionParams dp; dp.a = st.mean; dp.b = sd;
                    std::array<double, 160> ys{};
                    double ymax = 1e-9;
                    for (int i = 0; i < 160; ++i) {
                        const double x = lo + (hi - lo) * i / 159.0;
                        double pdf = 0; std::string err;
                        if (distribution_pdf(DistributionKind::Normal, dp, x, pdf, err)) ys[static_cast<size_t>(i)] = pdf;
                        ymax = std::max(ymax, ys[static_cast<size_t>(i)]);
                    }
                    grid_axes(lo, hi, 0, ymax * 1.1);
                    int px = 0, py = 0;
                    for (int i = 0; i < 160; ++i) {
                        const int sx = gx + i * (gw - 1) / 159;
                        const int sy = gy + int((1 - ys[static_cast<size_t>(i)] / (ymax * 1.1)) * (gh - 1));
                        if (i) f.line(px, py, sx, sy, blue());
                        px = sx; py = sy;
                    }
                    text_clipped(f, gx + 12, gy + 12, ("MEAN " + format_number(st.mean, 5) + "  SD " + format_number(sd, 5)).c_str(), 52, ink(), 1);
                }
            } else {
                const unsigned nn = std::min(nx, ny);
                double xlo = xv[0], xhi = xv[0], ylo = yv[0], yhi = yv[0];
                for (unsigned i = 1; i < nn; ++i) {
                    xlo = std::min(xlo, xv[i]); xhi = std::max(xhi, xv[i]);
                    ylo = std::min(ylo, yv[i]); yhi = std::max(yhi, yv[i]);
                }
                const double xp = (xhi - xlo) * 0.1 + 0.1, yp = (yhi - ylo) * 0.1 + 0.1;
                xlo -= xp; xhi += xp; ylo -= yp; yhi += yp;
                grid_axes(xlo, xhi, ylo, yhi);
                int ppx = 0, ppy = 0;
                for (unsigned i = 0; i < nn; ++i) {
                    const int sx = gx + int((xv[i] - xlo) / (xhi - xlo) * (gw - 1));
                    const int sy = gy + int((yhi - yv[i]) / (yhi - ylo) * (gh - 1));
                    if (gt == 8 && i) f.line(ppx, ppy, sx, sy, blue());
                    circle(f, sx, sy, 4, kOrange, true);
                    ppx = sx; ppy = sy;
                }
            }
            hint_line(f, 24, 396, "UP/DN or LEFT/RIGHT: graph type   SHIFT+LEFT/RIGHT: tabs   TOOLS graph/list", muted());
            text_clipped(f, 24, 416, ((gt >= 7 ? "X LIST " + std::to_string(xList + 1) + "  Y LIST " + std::to_string(yList + 1)
                                                : "LIST " + std::to_string(selList + 1)) +
                                      "  N=" + std::to_string(gt >= 7 ? std::min(nx, ny) : n) +
                                      "   TYPE " + std::to_string(gt + 1) + "/9").c_str(), 90, muted(), 1);
        } else {
            ui::label(f,24,98,"1-VARIABLE / 2-VARIABLE RESULTS",blue(),ui::Body,806);
            int y = 132;
            FastIn lines(tool_output_);
            std::string line;
            while (getline(lines, line) && y < 380) {
                text_clipped(f, 28, y, line, 80, ink(), 2);
                y += 24;
            }
            if (tool_output_.empty()) f.text(28, 140, "RUN EXACT FROM LIST OR TOOLS", muted(), 2, false);
            text_clipped(f, 24, 394, tool_conditions_.substr(0, 100), 100, muted(), 1);
            text_clipped(f, 24, 420, ("ENTRY " + expr_ + "   OK ADD  EXACT SUMMARY").c_str(), 100, muted(), 1);
        }
    } else if (page_ == Page::Keyboard) {
        f.text(24, 104, last_key_ < 0 ? "PRESS A PHYSICAL KEY"
                                      : ("LAST PHYSICAL KEY: SW" + std::to_string(last_key_ + 1)).c_str(), ink(), 3);
        f.text(24, 164, ("ROW " + std::to_string(last_key_ < 0 ? 0 : last_key_ / 7 + 1) + "  COLUMN " +
                         std::to_string(last_key_ < 0 ? 0 : last_key_ % 7 + 1)).c_str(), ink(), 2);
        f.text(24, 220, "RAW SCAN, DEBOUNCE, LONG-PRESS AND REPEAT EVENTS", muted(), 2);
        f.text(24, 252, "HOST EVENTS ARE SIMULATED / TARGET REQUIRES QUALIFIED MATRIX", muted(), 2);
        f.text(24, 300, "HOLD HOME TO EXIT", accent(), 2);
    } else if (page_ == Page::Diagnostics) {
        ui::label(f,24,98,"pop!calc OS 2.20",blue(),ui::Body,806);
        ui::label(f,24,124,"SOFTWARE REF: PC-876 / HOST SIMULATION ONLY",muted(),ui::Body,806);
        int y = 164;
        if (sim_battery_mv_ >= 0) {
            int pct = std::clamp((sim_battery_mv_ - 3000) * 100 / 1200, 0, 100);
            f.text(24, y, ("BATTERY: " + std::to_string(sim_battery_mv_) + " mV (" + std::to_string(pct) +
                           "%) / " + (sim_charging_ ? "CHARGING (SIMULATED)" : "ON BATTERY (SIMULATED)")).c_str(), ink(), 2, false);
            y += 28;
        } else {
            ui::label(f,24,y,"BATTERY: UNAVAILABLE / OFFLINE",muted(),ui::Body,806);
            y += 28;
        }
        ui::label(f,24,y,("CAMERA: " + camera_status_).c_str(),ink(),ui::Body,806); y += 28;
        ui::label(f,24,y,("PHOTOS: " + photo_status_).c_str(),ink(),ui::Body,806); y += 28;
        ui::label(f,24,y,"CHARGER CONTROL: BLOCKED / HARDWARE NOT QUALIFIED",muted(),ui::Body,806); y += 28;
        ui::label(f,24,y,"C6 TRANSPORT: NOT CONNECTED / PHYSICAL TRANSITIONS UNVERIFIED",muted(),ui::Body,806); y += 28;
        ui::label(f,24,y,"DISPLAY: FOCUS PANEL / NATIVE HOST FRAMEBUFFER",muted(),ui::Body,806);
        hint_line(f, 24, 432, "SYSTEM APP: VERSION, RESET, CAPTURE, POWER / NO HARDWARE CLAIMS", muted());
    } else {
        render_extra_page(f);
    }

    if (chrome.tabs) tab_bar(f, chrome);
}
} // namespace pc
