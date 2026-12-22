#include "pc/ui.hpp"
#include "pc/apps.hpp"
#include "pc/catalog_data.hpp"
#include "pc/complex_calc.hpp"
#include "pc/database_data.hpp"
#include "pc/math_layout.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cctype>
#include "pc/fast_stream.hpp"
namespace pc {
namespace {
const char *page_name_impl(Page p) {
    switch (p) {
    case Page::Home:
        return "home";
    case Page::Graph:
        return "graph";
    case Page::Settings:
        return "settings";
    case Page::Keyboard:
        return "keyboard";
    case Page::Apps:
        return "apps";
    case Page::History:
        return "history";
    case Page::Functions:
        return "functions";
    case Page::Equations:
        return "equations";
    case Page::Matrices:
        return "matrices";
    case Page::Statistics:
        return "statistics";
    case Page::Tools: return "tools";
    case Page::Variables: return "variables";
    case Page::Camera: return "camera";
    case Page::Photos: return "photos";
    case Page::Table: return "table";
    case Page::Distribution: return "distribution";
    case Page::Spreadsheet: return "spreadsheet";
    case Page::Dyna: return "dyna";
    case Page::Conic: return "conic";
    case Page::Graph3D: return "graph3d";
    case Page::Recursion: return "recursion";
    case Page::NumIneq: return "numineq";
    case Page::Python: return "python";
    case Page::BaseN: return "basen";
    case Page::Financial: return "financial";
    case Page::Geometry: return "geometry";
    case Page::Database: return "database";
    case Page::ProbSim: return "probsim";
    case Page::ECon5: return "econ5";
    case Page::ExamMode: return "exammode";
    case Page::GetStarted: return "getstarted";
    case Page::FormatMenu: return "formatmenu";
    case Page::Converter: return "converter";
    case Page::Help: return "help";
    case Page::Vector: return "vector";
    case Page::Tutor: return "tutor";
    case Page::CellFormat: return "cellformat";
    default:
        return "diagnostics";
    }
}
// Casio fx-CG100-style mixed-case blue display titles; page_name() above stays the stable JSON id.
const char *title_name_impl(Page p) {
    switch (p) {
    case Page::Home: return "Calculate";
    case Page::Graph: return "Graph & Table";
    case Page::Table: return "Table";
    case Page::Settings: return "Settings";
    case Page::Keyboard: return "Key Test";
    case Page::Apps: return "Main Menu";
    case Page::History: return "History";
    case Page::Functions: return "Catalog";
    case Page::Equations: return "Equation";
    case Page::Matrices: return "Matrix";
    case Page::Statistics: return "Statistics";
    case Page::Tools: return "Tools";
    case Page::Variables: return "Memory";
    case Page::Camera: return "Camera";
    case Page::Photos: return "Photos";
    case Page::Distribution: return "Distribution";
    case Page::Spreadsheet: return "Spreadsheet";
    case Page::Dyna: return "Dyna Graph";
    case Page::Conic: return "Conic Graphs";
    case Page::Graph3D: return "3D Graph";
    case Page::Recursion: return "Recursion";
    case Page::NumIneq: return "Number Ineq";
    case Page::Python: return "Python";
    case Page::BaseN: return "Base-N";
    case Page::Financial: return "Financial";
    case Page::Geometry: return "Geometry";
    case Page::Database: return "Database";
    case Page::ProbSim: return "Probability Sim";
    case Page::ECon5: return "E-CON5";
    case Page::ExamMode: return "Exam Mode";
    case Page::GetStarted: return "Get Started";
    case Page::FormatMenu: return "Format";
    case Page::Converter: return "Unit Converter";
    case Page::Help: return "Key Help";
    case Page::Vector: return "Vector";
    case Page::Tutor: return "AI Tutor";
    case Page::CellFormat: return "Format Cells";
    default: return "System";
    }
}
inline void jesc(std::string &s, std::string_view v) {
    s.push_back('"');
    for (unsigned char c : v) {
        if (c == '"' || c == '\\') {
            s.push_back('\\');
            s.push_back(char(c));
        } else if (c == '\n')
            s += "\\n";
        else if (c < 32)
            s.push_back(' ');
        else
            s.push_back(char(c));
    }
    s.push_back('"');
}
inline void jkey(std::string &s, const char *k) {
    s.push_back(',');
    s.push_back('"');
    s += k;
    s += "\":";
}
template <typename T>
inline void jnum(std::string &s, T v) {
    char b[24];
    int n = 0;
    const bool neg = std::is_signed_v<T> && v < 0;
    unsigned long long u = neg ? 0ULL - static_cast<unsigned long long>(v)
                               : static_cast<unsigned long long>(v);
    do {
        b[n++] = char('0' + (u % 10));
        u /= 10;
    } while (u);
    if (neg) s.push_back('-');
    while (n) s.push_back(b[--n]);
}
inline void jbool(std::string &s, bool v) { s += v ? "true" : "false"; }
inline void jdbl(std::string &s, double v, int digits = 17) { s += format_number(v, digits); }
} // namespace
const char *page_name(Page p) { return page_name_impl(p); }
const char *title_name(Page p) { return title_name_impl(p); }
bool Application::set_expression(std::string_view s) {
    if (s.size() > 256)
        return false;
    home_history_browse_ = false;
    home_history_selected_ = -1;
    if (s != expr_) remember_edit();
    expr_ = s;
    cursor_ = expr_.size();
    anchor_ = cursor_;
    message_.clear();
    result_.clear();
    return true;
}
bool Application::insert(std::string_view s) {
    home_history_browse_ = false;
    home_history_selected_ = -1;
    if (overwrite_ && cursor_ == anchor_ && cursor_ < expr_.size() && !s.empty()) {
        const std::size_t n = std::min(s.size(), expr_.size() - cursor_);
        if (expr_.size() - n + s.size() > 256) {
            message_ = "Expression limit";
            return false;
        }
        remember_edit();
        expr_.replace(cursor_, n, s);
        cursor_ = anchor_ = cursor_ + s.size();
        result_.clear();
        message_ = "Edited / press =";
        return true;
    }
    ExpressionEditor editor;
    editor.source = expr_;
    editor.cursor = cursor_;
    editor.anchor = anchor_;
    if (!editor.insert(s)) {
        message_ = "Expression limit";
        return false;
    }
    remember_edit();
    expr_ = editor.source;
    cursor_ = editor.cursor;
    anchor_ = editor.anchor;
    result_.clear();
    message_ = "Edited / press =";
    return true;
}
bool Application::edit(std::string_view action) {
    if (action == "undo" || action == "redo") {
        auto &from = action == "undo" ? undo_ : redo_;
        auto &to = action == "undo" ? redo_ : undo_;
        auto &n = action == "undo" ? undo_count_ : redo_count_;
        auto &m = action == "undo" ? redo_count_ : undo_count_;
        if (!n) return false;
        if (m == to.size()) { std::move(to.begin()+1,to.end(),to.begin()); --m; }
        to[m++] = {expr_,cursor_,anchor_};
        auto state = from[--n]; from[n] = {};
        expr_ = state.source; cursor_ = state.cursor; anchor_ = state.anchor;
        result_.clear(); return true;
    }
    ExpressionEditor e;
    e.source = expr_;
    e.cursor = cursor_;
    e.anchor = anchor_;
    bool ok = true;
    if (action == "left")
        e.left();
    else if (action == "right")
        e.right();
    else if (action == "select-left")
        e.left(true);
    else if (action == "select-right")
        e.right(true);
    else if (action == "back")
        e.erase();
    else if (action == "up")
        ok = e.slot(false);
    else if (action == "down")
        ok = e.slot(true);
    else if (action == "fraction")
        ok = e.fraction();
    else if (action == "power")
        ok = e.power();
    else if (action == "out") {
        auto end = expr_.find(')', cursor_);
        e.cursor = e.anchor = end == std::string::npos ? expr_.size() : end + 1;
    } else return false;
    if (ok) {
        if (e.source != expr_) { remember_edit(); result_.clear(); }
        expr_ = e.source;
        cursor_ = e.cursor;
        anchor_ = e.anchor;
    }
    return ok;
}
bool Application::set_keymap(int i, const KeyDefinition &k) {
    if (i < 0 || i >= 49 || k.action.empty() || k.shifted.empty() || k.alpha.empty() ||
        k.action.size() > 32 || k.shifted.size() > 32 || k.alpha.size() > 32)
        return false;
    keymap_[i] = k;
    return true;
}
bool Application::set_variable(int i, double v) {
    if (i < 0 || i >= 26 || !std::isfinite(v))
        return false;
    env_.variables[i] = v;
    exact_variables_[i].clear();
    graph_dirty_ = true;
    return true;
}
Result Application::calculate() {
    auto start = std::chrono::steady_clock::now();
    auto r = evaluate(expr_);
    if (!r) {
        // CG100 Calculate supports complex arithmetic; fall back to the bounded
        // complex evaluator when the real evaluator cannot represent the result.
        auto cr = evaluate_complex(expr_, env_, env_.degrees);
        if (cr.ok) {
            result_ = format_complex(cr.value, precision_, number_format_, complex_mode_ == 2, env_.degrees);
            message_ = complex_mode_ == 2 ? "Complex polar result" : "Complex result";
            evaluation_ms_ = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
            if (std::abs(cr.value.imag()) < 1e-12) env_.ans = cr.value.real();
            if (history_count_ == history_.size()) {
                std::move(history_.begin() + 1, history_.end(), history_.begin());
                --history_count_;
            }
            history_[history_count_++] = {expr_, result_};
            history_selected_ = history_count_ - 1;
            return Result{cr.value.real(), MathError::None, 0};
        }
        message_ = math_error_name(r.error);
        result_.clear();
        return r;
    }
    result_ = format_number(r.value, precision_, number_format_);
    message_ = "Approximate binary64";
    if (exact_mode_ && !exam_guard_) {
        auto expanded=exact_source(expr_);
        ast_.parse(expanded);
        ast_source_.clear();
        auto ex = evaluate_exact(ast_);
        if (ex.supported) {
            result_ = ex.text;
            message_ = ex.symbolic ? "Exact symbolic form / bounded subset"
                                   : "Exact rational / checked int64";
        } else
            message_ = "Approximate fallback: " + ex.error;
    }
    evaluation_ms_ =
        std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
    env_.ans = r.value;
    home_history_browse_ = false;
    home_history_selected_ = -1;
    if (history_count_ == history_.size()) {
        std::move(history_.begin() + 1, history_.end(), history_.begin());
        --history_count_;
    }
    history_[history_count_++] = {expr_, result_};
    history_selected_ = history_count_ - 1;
    return r;
}
void Application::key(const KeyEvent &e) {
    if (e.key < 0 || e.key >= 49)
        return;
    last_key_ = e.key;
    last_type_ = e.type;
    if (page_ == Page::Keyboard) {
        if (e.type == KeyType::Long && e.key == 0) page_ = Page::Home;
        return;
    }
    if (e.type == KeyType::Long && e.key == 0) {
        photo_delete_pending_ = false; photo_delete_id_ = 0;
        clear_photo_preview();
        modal_open_ = false;
        app_page_ = 0;
        page_ = Page::Apps;
        return;
    }
    if (e.type == KeyType::Release || e.type == KeyType::Long)
        return;
    const auto &k = keymap_[e.key];
    const bool shifted = shift_ || e.shift;
    const bool modifier = k.action == ":SHIFT" || k.action == ":ALPHA";
    // A lock affects letter mappings, not navigation, delete, clear or equals.
    // An explicit Shift takes priority over the latched layer.
    const bool alpha = !modifier && (alpha_ || e.alpha ||
                       (alpha_locked_ && !shifted && k.alpha != ":NOOP"));
    std::string a = modifier ? k.action : alpha ? k.alpha : shifted ? k.shifted : k.action;
    if (power_.state() != PowerState::Active && power_.transition(PowerState::Active) != Status::Ok)
        return;
    if ((page_ != Page::Settings && page_ != Page::ExamMode) || (a != ":EQUALS" && a != ":OK")) exam_armed_ = false;
    if (e.type == KeyType::Repeat && a.size() && a[0] == ':' && a != ":BACK" && a != ":LEFT" &&
        a != ":RIGHT" && a != ":UP" && a != ":DOWN" && a != ":DELETE" &&
        a != ":PAGEUP" && a != ":PAGEDOWN" && a != ":TABPREV" && a != ":TABNEXT")
        return;
    if (a == ":SHIFT") {
        if (photo_delete_pending_) {photo_delete_pending_ = false;photo_delete_id_ = 0;message_ = "Photo deletion cancelled";}
        shift_ = !shift_;
        return;
    }
    if (a == ":ALPHA") {
        if (photo_delete_pending_) {photo_delete_pending_ = false;photo_delete_id_ = 0;message_ = "Photo deletion cancelled";}
        if (shifted) {
            alpha_locked_ = !alpha_locked_;
            shift_ = alpha_ = false;
        } else if (alpha_locked_) {
            alpha_locked_ = false;
        } else {
            alpha_ = !alpha_;
        }
        return;
    }
    bool selecting=shifted;
    shift_ = alpha_ = false;
#ifdef __EMSCRIPTEN__
    if (page_ == Page::Tutor && a != ":HOME" && a != ":APPS") {
        if (!exam_page_blocked(page_)) tutor_key(a);
        return;
    }
#endif
    if (a == ":NOOP") return;
    if ((a == ":HOME" || a == ":APPS") && page_ != Page::Apps) {
        photo_delete_pending_ = false;
        photo_delete_id_ = 0;
        clear_photo_preview();
        modal_open_ = false;
        store_pending_ = clear_pending_ = false;
        page_ = Page::Apps;
        app_page_ = app_selected_ = 0;
        return;
    }
    if (selecting && a == ":EXACT") { open_modal(Page::FormatMenu); return; }
    if (a == ":SETTINGS" && page_ == Page::Apps) {
        open_modal(Page::Settings);
        settings_selected_ = 0;
        return;
    }
    if (a == ":TOOLS") {
        clear_photo_preview();
        if (page_ != Page::Tools) tools_origin_ = page_;
        open_modal(Page::Tools);
        tool_field_ = -1; tool_selected_ = 0;
        return;
    }
    if (a == ":VARIABLE") {
        clear_photo_preview();
        if (page_ != Page::Tools) tools_origin_ = page_;
        open_modal(Page::Variables);
        return;
    }
    if (a == ":CATALOG") {
        clear_photo_preview();
        modal_open_ = false;
        page_ = Page::Functions;
        function_query_.clear();
        return;
    }
    if (a == ":CONVERT") { open_modal(Page::Converter); return; }
    if (a == ":APPROX") { command("approx"); return; }
    if (a == ":INSERT") {
        overwrite_ = !overwrite_;
        message_ = overwrite_ ? "Insert: overwrite" : "Insert: insert";
        return;
    }
    if (a == ":ANGLE") { cycle_angle(1); message_ = "Angle mode changed"; return; }
    if (a == ":DMS") { format_view_ = 4; message_ = "DMS format"; return; }
    if (a == ":SELECT") {
        if (expr_.empty()) message_ = "Nothing to select";
        else { anchor_ = 0; cursor_ = expr_.size(); message_ = "Selected all"; }
        return;
    }
    if (a == ":COPY") {
        auto lo = std::min(cursor_, anchor_), hi = std::max(cursor_, anchor_);
        if (lo == hi) { lo = 0; hi = expr_.size(); }
        clipboard_ = expr_.substr(lo, hi - lo);
        message_ = clipboard_.empty() ? "Nothing to copy" : "Copied";
        return;
    }
    if (a == ":CAPTURE") {
        capture_format_ = capture_format_ == "G4P" ? "BMP" : "G4P";
        message_ = "Capture format " + capture_format_;
        return;
    }
    if (a == ":MIXED") {
        insert("(0)+(0)/(1)");
        message_ = "Mixed fraction template";
        return;
    }
    if (a == ":TABPREV" || a == ":TABNEXT") {
        if (page_ == Page::Apps) {
            const int pages = std::max(1, app_page_count());
            app_page_ = (app_page_ + (a == ":TABPREV" ? pages - 1 : 1)) % pages;
            app_selected_ = std::min(app_selected_, app_page_size(app_page_) - 1);
            return;
        }
        if (page_ == Page::Home) return;
        if (extra_key(a == ":TABPREV" ? ":LEFT" : ":RIGHT", e.type == KeyType::Repeat, true)) return;
        return;
    }
    if (a == ":PAGEUP" || a == ":PAGEDOWN") {
        const bool up = a == ":PAGEUP";
        if (page_ == Page::Apps) {
            const int pages = std::max(1, app_page_count());
            app_page_ = (app_page_ + (up ? pages - 1 : 1)) % pages;
            app_selected_ = std::min(app_selected_, app_page_size(app_page_) - 1);
            return;
        }
        if (page_ == Page::Table) {
            table_offset_ = std::max(0, table_offset_ + (up ? -10 : 10));
            return;
        }
        a = up ? ":UP" : ":DOWN";
    }
    if (extra_key(a, e.type==KeyType::Repeat, selecting)) return;
    if(page_==Page::Home && selecting && (a==":LEFT" || a==":RIGHT")) {edit(a==":LEFT"?"select-left":"select-right");return;}
    if (context_key(a)) return;
    if (page_ == Page::Home) {
        if ((home_history_browse_ || expr_.empty()) && history_count_ &&
            (a == ":UP" || a == ":DOWN")) {
            home_history_browse_ = true;
            if (home_history_selected_ < 0) home_history_selected_ = int(history_count_) - 1;
            else if (a == ":UP") home_history_selected_ = (home_history_selected_ + int(history_count_) - 1) % int(history_count_);
            else home_history_selected_ = (home_history_selected_ + 1) % int(history_count_);
            return;
        }
        if (home_history_browse_ && home_history_selected_ >= 0 &&
            home_history_selected_ < int(history_count_)) {
            if (a == ":OK" || a == ":EQUALS") {
                const auto idx = static_cast<std::size_t>(home_history_selected_);
                expr_ = history_[idx].expression;
                cursor_ = expr_.size(); anchor_ = cursor_;
                result_ = history_[idx].result;
                home_history_browse_ = false; home_history_selected_ = -1;
                message_ = "History recalled";
                return;
            }
            if (a == ":EXACT") {
                expr_ = history_[static_cast<std::size_t>(home_history_selected_)].result;
                cursor_ = expr_.size(); anchor_ = cursor_;
                result_.clear();
                home_history_browse_ = false; home_history_selected_ = -1;
                message_ = "Result copied";
                return;
            }
        }
        if (a == ":CLEAR") { home_history_browse_ = false; home_history_selected_ = -1; }
    }
    if (page_ == Page::Apps) {
        int count = std::max(1, app_page_size(app_page_));
        app_selected_ = std::clamp(app_selected_, 0, count - 1);
        auto launch = [&](int slot) {
            if (slot < 0 || slot >= app_count()) return;
            const auto &entry = app_entry(slot);
            if (exam_page_blocked(entry.page)) {
                message_ = "App blocked in Exam Mode: " + std::string(entry.label);
                return;
            }
#ifdef __EMSCRIPTEN__
            if (entry.page == Page::Tutor) { tutor_command("tutor"); return; }
#endif
            if (entry.page != Page::Photos) clear_photo_preview();
            if (entry.page != Page::Home) {
                expr_.clear(); cursor_ = anchor_ = 0; result_.clear(); message_.clear();
            }
            if (entry.page == Page::Photos) {
                photo_delete_pending_ = false;
                photo_delete_id_ = 0;
            }
            if (entry.page == Page::Settings) {
                open_modal(Page::Settings);
                settings_selected_ = 0;
            } else if (entry.page == Page::Variables) {
                if (page_ != Page::Tools) tools_origin_ = page_;
                open_modal(Page::Variables);
            } else {
                modal_open_ = false;
                page_ = entry.page;
            }
        };
        if (selecting && (a == ":UP" || a == ":DOWN" || a == ":ZOOMIN" || a == ":ZOOMOUT")) {
            const int pages = std::max(1, app_page_count());
            const bool forward = a == ":DOWN" || a == ":ZOOMOUT";
            app_page_ = (app_page_ + (forward ? 1 : pages - 1)) % pages;
            app_selected_ = std::min(app_selected_, app_page_size(app_page_) - 1);
        } else if (a == ":UP" || a == ":DOWN") {
            app_selected_ = (app_selected_ + count + (a == ":UP" ? -4 : 4)) % count;
        } else if (a == ":LEFT" || a == ":RIGHT") {
            app_selected_ = (app_selected_ + count + (a == ":LEFT" ? -1 : 1)) % count;
        } else if (a == ":EQUALS" || a == ":OK")
            launch(app_page_*12 + app_selected_);
        else if (a == ":HOME" || a == ":APPS" || a == ":BACK")
            page_ = Page::Home;
        else if (a.size() == 1 && a[0] >= '1' && a[0] <= '9')
            launch(a[0] - '1');
        else if (a.size() == 1 && a[0] >= 'A' && a[0] <= 'Z')
            launch(9 + a[0] - 'A');
        return;
    }
    if (page_ == Page::History) {
        if (a == ":CLEAR") { clear_pending_ = true; message_ = "CLEAR ALL? = confirms / HOME cancels"; return; }
        if (clear_pending_) {
            if ((a == ":EQUALS" || a == ":OK")) command("history clear confirm");
            clear_pending_ = false; return;
        }
        if (a == ":EXACT") { command("history copy"); return; }
        if (a == ":UP" && history_selected_)
            --history_selected_;
        else if (a == ":DOWN" && history_selected_ + 1 < history_count_)
            ++history_selected_;
        else if ((a == ":EQUALS" || a == ":OK") && history_count_) {
            set_expression(history_[history_selected_].expression);
            page_ = Page::Home;
        } else if (a == ":BACK" && history_count_)
            command("history delete");
        else if (a == ":HOME")
            page_ = Page::Home;
        return;
    }
    if (page_ == Page::Functions) {
        if (a == ":UP" || a == ":DOWN") {
            if (catalog_view_ == 1) {
                const int total = std::max(1, catalog_history_count());
                catalog_history_sel_ = (catalog_history_sel_ + (a == ":UP" ? total - 1 : 1)) % total;
                if (catalog_history_sel_ >= catalog_history_count()) catalog_history_sel_ = 0;
            } else {
                function_selected_ = (function_selected_ + (a == ":UP" ? catalog_count - 1 : 1)) % catalog_count;
            }
        } else if (a == ":EXACT") {
            catalog_view_ = catalog_view_ ? 0 : 1;
            catalog_history_sel_ = 0;
            message_ = catalog_view_ ? "Catalog history / pinned" : "Catalog all functions";
        } else if (a == ":STORE") {
            const int idx = catalog_view_ ? catalog_history_at(catalog_history_sel_) : function_selected_;
            if (idx >= 0 && idx < catalog_count) {
                catalog_pins_ ^= (1u << idx);
                message_ = ((catalog_pins_ >> idx) & 1u) ? "Pinned in History" : "Unpinned";
                const int total = catalog_history_count();
                if (catalog_history_sel_ >= total) catalog_history_sel_ = std::max(0, total - 1);
            }
        } else if ((a == ":EQUALS" || a == ":OK")) {
            const int idx = catalog_view_ ? catalog_history_at(catalog_history_sel_) : function_selected_;
            if (idx >= 0 && idx < catalog_count) {
                catalog_record_use(idx);
                insert(function_catalog[idx]);
            }
            page_ = Page::Home;
        } else if (a == ":HOME") page_ = Page::Home;
        else if (a == ":BACK") {
            if (catalog_view_) catalog_view_ = 0;
            else function_query_.clear();
        } else if (catalog_view_ == 0 && a.size() == 1 && std::isalpha(static_cast<unsigned char>(a[0]))) {
            function_query_ += char(std::tolower(static_cast<unsigned char>(a[0])));
            bool found = false;
            for (int i=0;i<catalog_count;++i) if (std::string(function_catalog[i]).find(function_query_) == 0) { function_selected_=i; found=true; break; }
            if (!found) function_query_.clear();
        } else if (catalog_view_ == 0 && show_option_numbers_ && a.size() == 1 && a[0] >= '1' && a[0] <= '9') {
            const int begin = std::max(0, function_selected_ - 3);
            const int target = begin + (a[0] - '1');
            if (target < catalog_count) function_selected_ = target;
        } else if (catalog_view_ == 1 && show_option_numbers_ && a.size() == 1 && a[0] >= '1' && a[0] <= '7') {
            const int total = catalog_history_count();
            const int begin = std::max(0, std::min(catalog_history_sel_ - 3, std::max(0, total - 7)));
            const int target = begin + (a[0] - '1');
            if (target < total) catalog_history_sel_ = target;
        }
        return;
    }
    if (page_ == Page::Matrices || page_ == Page::Statistics || page_ == Page::Equations) {
        if (a == ":HOME") {
            page_ = Page::Home;
            return;
        }
        if (a == ":APPS") {
            page_ = Page::Apps;
            return;
        }
        if (a == ":BACK") {
            edit("back");
            return;
        }
        if (a == ":CLEAR") {
            set_expression("");
            return;
        }
        if (page_ == Page::Matrices &&
            (a == ":LEFT" || a == ":RIGHT" || a == ":UP" || a == ":DOWN")) {
            int delta = a == ":LEFT"    ? -1
                        : a == ":RIGHT" ? 1
                        : a == ":UP"    ? -matrix_.cols
                                        : matrix_.cols;
            matrix_cell_ = (matrix_cell_ + delta + matrix_.rows * matrix_.cols) %
                           (matrix_.rows * matrix_.cols);
            return;
        }
        if ((a == ":EQUALS" || a == ":OK")) {
            if (page_ == Page::Matrices) {
                auto r = calc_.evaluate(expr_, env_);
                if (r) {
                    matrix_.at(matrix_cell_ / matrix_.cols, matrix_cell_ % matrix_.cols) = r.value;
                    tool_output_ = "Cell saved";
                } else
                    tool_output_ = math_error_name(r.error);
            } else if (page_ == Page::Statistics) {
                if (stats_list_ == 0) command("data add " + expr_);
                else command("list add " + std::to_string(stats_list_ + 1) + " " + expr_);
            } else
                pending_job_="root -10 10 " + expr_;
            return;
        }
        if (a == ":EXACT") {
            if (page_ == Page::Matrices)
                pending_job_="matrix inverse";
            else if (page_ == Page::Statistics) {
                if (stats_setup_type_ == 1) command("stats 2var " + std::to_string(stats_field_ >= 0 ? 0 : 0));
                else pending_job_="stats";
            } else
                pending_job_="simplify " + expr_;
            return;
        }
        if (page_ == Page::Equations && a == ":STORE") {
            pending_job_="diff " + expr_;
            return;
        }
        if (page_ == Page::Equations && a == ":GRAPH") {
            pending_job_="integrate " + expr_;
            return;
        }
        if (!a.empty() && a[0] != ':') {
            insert(a);
            return;
        }
        return;
    }
    if (page_ == Page::Graph && a == ":STORE") {
        graph_selected_ = (graph_selected_ + 1) % 20;
        function_ = graph_expr_ref(graph_selected_);
        set_expression(function_);
        return;
    }
    if (page_ == Page::Graph && a == ":EXACT") {
        graph_set_visible(graph_selected_, !graph_visible_at(graph_selected_));
        graph_dirty_ = true;
        return;
    }
    if (page_ == Page::Graph && trace_mode_ && (a == ":LEFT" || a == ":RIGHT")) {
        trace_x_ += (viewport_.xmax-viewport_.xmin)/100 * (a == ":LEFT" ? -1 : 1);
        command("trace " + format_number(trace_x_,17)); return;
    }
    if (page_ == Page::Table && graph_split_ && graph_active_window_ == 0 &&
        (a == ":LEFT" || a == ":RIGHT" || a == ":UP" || a == ":DOWN")) {
        graph_dirty_ = true;
        if (a == ":LEFT") viewport_.pan(-(viewport_.xmax - viewport_.xmin) / 10, 0);
        else if (a == ":RIGHT") viewport_.pan((viewport_.xmax - viewport_.xmin) / 10, 0);
        else viewport_.pan(0, (viewport_.ymax - viewport_.ymin) / 10 * (a == ":UP" ? 1 : -1));
        return;
    }
    if (page_ == Page::Graph && graph_tab_ == 1 && graph_split_ && graph_active_window_ == 1) {
        if (a == ":UP" || a == ":DOWN") {
            const int maxOffset = std::max(0, table_row_limit() - 1);
            if (a == ":UP") { if (table_offset_ > 0) --table_offset_; }
            else table_offset_ = std::min(maxOffset, table_offset_ + 1);
            return;
        }
        if (a == ":LEFT" || a == ":RIGHT") return;
    }
    if (page_ == Page::Table) {
        const int maxOffset = std::max(0, table_row_limit() - 1);
        if (a == ":UP") { if (table_offset_ > 0) --table_offset_; }
        else if (a == ":DOWN") table_offset_ = std::min(maxOffset, table_offset_ + 1);
        else if (a == ":GRAPH" || a == ":BACK" || a == ":EQUALS" || a == ":OK") page_ = Page::Graph;
        else if (a == ":HOME") page_ = Page::Home;
        else if (a == ":APPS") page_ = Page::Apps;
        return;
    }
    graph_dirty_ = true;
    if ((a == ":EQUALS" || a == ":OK")) {
        if (page_ == Page::Graph) {
            const std::string &saved = graph_expr_ref(graph_selected_);
            function_ = expr_.empty() ? (saved.empty() ? std::string("sin(x)") : saved) : expr_;
            graph_expr_ref(graph_selected_) = function_;
        } else
            calculate();
    } else if (a == ":HOME") {
        modal_open_ = false;
        page_ = Page::Home;
    } else if (a == ":APPS") {
        modal_open_ = false;
        page_ = Page::Apps;
    } else if (a == ":HISTORY")
        page_ = Page::History;
    else if (a == ":GRAPH") {
        if (page_ == Page::Graph) {
            if (!table_spec_set_) sync_table_from_viewport();
            page_ = Page::Table;
        } else {
            const std::string &saved = graph_expr_ref(graph_selected_);
            function_ = expr_.empty() ? (saved.empty() ? std::string("sin(x)") : saved) : expr_;
            graph_expr_ref(graph_selected_) = function_;
            page_ = Page::Graph;
        }
    } else if (a == ":SETTINGS") {
        open_modal(Page::Settings);
        settings_selected_ = 0;
    } else if (a == ":POWER") {
        if (page_ == Page::Home) open_modal(Page::GetStarted);
        else page_ = Page::Diagnostics;
    }
    else if (a == ":BACK" || a == ":DELETE") {
        edit("back");
    } else if (a == ":CLEAR") {
        expr_.clear();
        cursor_ = 0;
        anchor_ = 0;
        result_.clear();
        message_.clear();
    } else if (a == ":EXACT") {
        command("format key");
    }
    else if (a == ":FRACTION")
        edit("fraction");
    else if (a == ":POWER")
        edit("power");
    else if (a == ":ZOOMIN")
        viewport_.zoom(2);
    else if (a == ":ZOOMOUT")
        viewport_.zoom(.5);
    else if (a == ":STORE") {
        store_answer(0);
        message_ = "A = ANS";
    } else if (a == ":LEFT") {
        if (page_ == Page::Graph)
            viewport_.pan(-(viewport_.xmax - viewport_.xmin) / 10, 0);
        else
            edit("left");
    } else if (a == ":RIGHT") {
        if (page_ == Page::Graph)
            viewport_.pan((viewport_.xmax - viewport_.xmin) / 10, 0);
        else
            edit("right");
    } else if (a == ":UP" || a == ":DOWN") {
        if (page_ == Page::Graph)
            viewport_.pan(0, (viewport_.ymax - viewport_.ymin) / 10 * (a == ":UP" ? 1 : -1));
        else if (page_ == Page::Home && edit(a == ":UP" ? "up" : "down")) {
        } else if (page_ == Page::Settings)
            cycle_angle(1);
        else if (history_count_)
            set_expression(history_[history_count_ - 1].expression);
    } else {
        if(page_ != Page::Graph) page_ = Page::Home;
        insert(a);
    }
}
bool Application::exam_command_blocked(std::string_view cmd) const {
    if (!exam_guard_) return false;
    // Both direct tools and async/replacement requests use this operation guard.
    while (cmd.substr(0, 6) == "async " || cmd.substr(0, 8) == "replace ")
        cmd.remove_prefix(cmd.substr(0, 6) == "async " ? 6 : 8);
    auto end = cmd.find(' ');
    auto operation = cmd.substr(0, end);
    return operation == "simplify" || operation == "diff" ||
           operation == "integrate" || operation == "integral" ||
           operation == "derivative";
}
Status Application::command(std::string_view cmd) {
    if (cmd.size() > 512)
        return Status::Invalid;
    if (cmd != "status") exam_armed_ = false;
    if (exam_command_blocked(cmd)) {
        message_ = "Unavailable in exam lock";
        return Status::Blocked;
    }
#ifdef __EMSCRIPTEN__
    if (cmd == "tutor" || cmd.substr(0,6) == "tutor ") return tutor_command(cmd);
#endif
    if (cmd == "theme dark" || cmd == "theme light") {
        dark_theme_ = cmd == "theme dark";
        return Status::Ok;
    }
    if (cmd == "camera" || cmd == "photos") {
        clear_photo_preview();
        modal_open_ = false;
        message_.clear();
        page_ = cmd == "camera" ? Page::Camera : Page::Photos;
        photo_delete_pending_ = false;
        photo_delete_id_ = 0;
        return Status::Ok;
    }
    if (cmd == "variables") {
        if (page_ != Page::Tools) tools_origin_ = page_;
        open_modal(Page::Variables);
        return Status::Ok;
    }
    if (cmd == "tools") {
        if(page_!=Page::Tools)tools_origin_=page_;
        open_modal(Page::Tools);
        tool_field_=-1; tool_selected_=0; return Status::Ok;
    }
    if (cmd == "save graph")
        return restricted_ ? Status::Blocked : Status::Ok;
    if(cmd=="solution next") {
        if(!equation_result_.ok || !equation_result_.count)return Status::Invalid;
        solution_selected_=(solution_selected_+1)%equation_result_.count;
        message_="Selected X"+std::to_string(solution_selected_+1);return Status::Ok;
    }
    if(cmd.substr(0,15)=="solution store " && cmd.size()==16) {
        char variable=cmd[15];
        if(variable<'A' || variable>'Z' || !equation_result_.ok || !equation_result_.count)return Status::Invalid;
        auto root=equation_result_.roots[solution_selected_];
        if(root.imag()!=0) {message_="Complex variables unavailable";return Status::Unavailable;}
        return set_variable(variable-'A',root.real())?Status::Ok:Status::Invalid;
    }
    if (cmd.substr(0, 10) == "quadratic ") {
        FastIn in{std::string(cmd.substr(10))};
        double a, b, c;
        if (!(in >> a >> b >> c))
            return Status::Invalid;
        auto r = solve_quadratic(a, b, c);
        equation_result_=r;solution_selected_=0;
        tool_output_ = r.ok ? ("DISC = " + format_number(b * b - 4 * a * c, precision_, number_format_) + "\n") : "";
        const bool repeated = r.ok && r.count == 2 && r.roots[0] == r.roots[1];
        for (int i = 0; r.ok && i < r.count; ++i) {
            if (repeated && i == 1) continue;
            tool_output_ +=
                "X" + std::to_string(i + 1) + " = " + format_number(r.roots[i].real()) +
                (r.roots[i].imag() == 0 ? "" : " + (" + format_number(r.roots[i].imag()) + ")*i") +
                (repeated ? " (MULT 2)" : "") + "\n";
        }
        tool_conditions_ = r.message;
        if (!r.ok)
            tool_output_ = r.message;
        eq_mode_ = 1; eq_tab_ = 3;
        page_ = Page::Equations;
        return r.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 8) == "minimum " || cmd.substr(0, 8) == "maximum ") {
        FastIn in{std::string(cmd.substr(8))};
        double a, b;
        std::string expression;
        if (!(in >> a >> b))
            return Status::Invalid;
        getline(in, expression);
        auto r = find_extremum(expression, a, b, cmd.substr(0, 7) == "maximum", env_);
        tool_output_ = r.ok ? "x = " + format_number(r.value) : r.message;
        tool_conditions_ = r.message;
        page_ = Page::Equations;
        return r.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd == "table") {
        if (!table_spec_set_) sync_table_from_viewport();
        page_ = Page::Table;
        return Status::Ok;
    }
    if (cmd == "table range") {
        table_list_ = 0; table_custom_on_ = false; table_custom_x_.clear(); table_offset_ = 0;
        page_ = Page::Table;
        return Status::Ok;
    }
    if (cmd == "table list" || cmd.substr(0, 11) == "table list ") {
        FastIn in{std::string(cmd.size() > 10 ? cmd.substr(11) : "")};
        int listNo = 0;
        if (!(in >> listNo) || listNo < 1 || listNo > kStatsListCount)
            return Status::Invalid;
        if (stats_list_size(listNo - 1) == 0) {
            message_ = "List " + std::to_string(listNo) + " is empty";
            return Status::Invalid;
        }
        table_list_ = listNo; table_offset_ = 0; table_spec_set_ = true;
        tool_output_.clear();
        page_ = Page::Table;
        return Status::Ok;
    }
    if (cmd == "table delete") {
        table_list_ = 0; table_custom_on_ = true; table_custom_x_.clear();
        table_offset_ = 0; table_spec_set_ = true;
        message_ = "Table deleted"; page_ = Page::Table; return Status::Ok;
    }
    if (cmd.rfind("table row ", 0) == 0) {
        FastIn in{std::string(cmd.substr(10))};
        std::string op;
        int row = 0;
        double x = 0;
        if (!(in >> op)) return Status::Invalid;
        const bool isAdd = op == "add", isIns = op == "insert", isDel = op == "delete", isEdit = op == "edit";
        if ((!isAdd && !isIns && !isDel && !isEdit) || (isAdd && !(in >> x)) ||
            ((isIns || isEdit) && !(in >> row >> x)) || (isDel && !(in >> row)) ||
            ((isAdd || isIns || isEdit) && !std::isfinite(x)))
            return Status::Invalid;
        const bool inList = table_list_ >= 1 && table_list_ <= kStatsListCount;
        if (inList) {
            if (isAdd) {
                if (!stats_list_append(table_list_ - 1, x)) return Status::Blocked;
            } else {
                auto &lst = stats_list_mut(table_list_ - 1);
                if (row < 1 || row > static_cast<int>(lst.size()) + (isIns ? 1 : 0)) return Status::Invalid;
                if (isIns) {
                    if (static_cast<int>(lst.size()) >= kStatsListMax ||
                        stats_total_values() >= kStatsTotalValueBudget) return Status::Blocked;
                    lst.insert(lst.begin() + (row - 1), x);
                } else if (isDel) lst.erase(lst.begin() + (row - 1));
                else lst[static_cast<std::size_t>(row - 1)] = x;
            }
        } else {
            if (!table_custom_on_) table_materialize_rows();
            const int n = static_cast<int>(table_custom_x_.size());
            if (isAdd) {
                if (n >= kTableCustomMax) return Status::Blocked;
                table_custom_x_.push_back(x);
            } else {
                if (row < 1 || row > n + (isIns ? 1 : 0)) return Status::Invalid;
                if (isIns) {
                    if (n >= kTableCustomMax) return Status::Blocked;
                    table_custom_x_.insert(table_custom_x_.begin() + (row - 1), x);
                } else if (isDel) table_custom_x_.erase(table_custom_x_.begin() + (row - 1));
                else table_custom_x_[static_cast<std::size_t>(row - 1)] = x;
            }
        }
        if (isDel && table_offset_ > 0 && table_offset_ >= table_row_limit())
            table_offset_ = std::max(0, table_row_limit() - 1);
        message_ = isAdd ? "Table row added" : isIns ? "Table row inserted" :
                   isDel ? "Table row deleted" : "Table row x updated";
        table_spec_set_ = true;
        page_ = Page::Table;
        return Status::Ok;
    }
    if (cmd.substr(0, 6) == "table " && cmd.rfind("table store", 0) != 0 &&
        cmd.rfind("table list", 0) != 0 && cmd.rfind("table row", 0) != 0) {
        FastIn in{std::string(cmd.substr(6))};
        double x, step;
        int n;
        if (!(in >> x >> step >> n) || !std::isfinite(x) || !std::isfinite(step) || n < 1 || n > 12)
            return Status::Invalid;
        table_start_ = x; table_step_ = step; table_rows_ = n;
        table_list_ = 0; table_custom_on_ = false; table_custom_x_.clear();
        table_offset_ = 0; table_spec_set_ = true;
        tool_output_.clear();
        auto env = env_;
        for (int i = 0; i < n; ++i) {
            env.x = x + i * step;
            auto r = calc_.evaluate(graph_expr_ref(graph_selected_), env);
            tool_output_ += format_number(env.x, 6) + " : " +
                            (r ? format_number(r.value, 8) : math_error_name(r.error)) + "\n";
        }
        tool_conditions_ = "Graph & Table values; GRAPH key returns to graph";
        page_ = Page::Table;
        return Status::Ok;
    }
    if (cmd == "equations" || cmd == "matrices" || cmd == "statistics") {
        if (cmd == "equations") eq_tab_ = 0;
        page_ = cmd == "equations"  ? Page::Equations
                : cmd == "matrices" ? Page::Matrices
                                    : Page::Statistics;
        return Status::Ok;
    }
    for (auto op : {"simplify", "diff", "integrate"}) {
        std::string prefix = std::string(op) + " ";
        if (cmd.substr(0, prefix.size()) == prefix) {
            auto s = symbolic(op, cmd.substr(prefix.size()));
            page_ = Page::Equations;
            eq_mode_ = 2; eq_tab_ = 2;
            tool_output_ = s.ok ? s.expression : s.error;
            tool_conditions_ = s.conditions;
            return s.ok ? Status::Ok : Status::Invalid;
        }
    }
    if (cmd.substr(0, 5) == "root " || cmd.substr(0, 9) == "integral " ||
        cmd.substr(0, 11) == "derivative ") {
        FastIn in{std::string(cmd)};
        std::string op, expression;
        double a, b = 0;
        in >> op;
        if (!(in >> a))
            return Status::Invalid;
        if (op != "derivative" && !(in >> b))
            return Status::Invalid;
        getline(in, expression);
        AnalysisResult result = op == "root"       ? find_root(expression, a, b, env_)
                                : op == "integral" ? numerical_integral(expression, a, b, env_)
                                                   : numerical_derivative(expression, a, env_);
        tool_output_ =
            result.ok ? format_number(result.value, precision_, number_format_) : result.message;
        if(result.ok && op=="root") {equation_result_={};equation_result_.ok=true;equation_result_.count=1;equation_result_.roots[0]=result.value;solution_selected_=0;}
        tool_conditions_ = result.message + " / evaluations " + std::to_string(result.evaluations) +
                           " / estimate " + format_number(result.error, 5);
        page_ = Page::Equations;
        eq_mode_ = 2; eq_tab_ = 2;
        return result.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 9) == "function ") {
        FastIn in{std::string(cmd.substr(9))};
        int n;
        if (!(in >> n) || n < 1 || n > 4)
            return Status::Invalid;
        std::string expression;
        getline(in, expression);
        if (!expression.empty() && expression[0] == ' ')
            expression.erase(0, 1);
        graph_apply_suffix(n - 1, expression);
        if (expression.size() > 256)
            return Status::Invalid;
        functions_[n - 1] = expression;
        graph_selected_ = n - 1;
        function_ = expression;
        graph_dirty_ = true;
        page_ = Page::Graph;
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "show ") {
        FastIn in{std::string(cmd.substr(5))};
        int n, value;
        if (!(in >> n >> value) || n < 1 || n > 4 || (value != 0 && value != 1))
            return Status::Invalid;
        visible_[n - 1] = value;
        return Status::Ok;
    }
    if (cmd == "grid on" || cmd == "grid off") {
        grid_ = cmd == "grid on";
        return Status::Ok;
    }
    if (cmd == "viewport reset") {
        viewport_ = {};
        graph_dirty_ = true;
        return Status::Ok;
    }
    if (cmd.substr(0, 9) == "viewport ") {
        FastIn in{std::string(cmd.substr(9))};
        Viewport v;
        if (!(in >> v.xmin >> v.xmax >> v.ymin >> v.ymax) || !std::isfinite(v.xmin) ||
            !std::isfinite(v.xmax) || !std::isfinite(v.ymin) || !std::isfinite(v.ymax) ||
            v.xmin >= v.xmax || v.ymin >= v.ymax || v.xmax - v.xmin > 1e6 ||
            v.ymax - v.ymin > 1e6 || std::abs(v.xmin) > 1e9 || std::abs(v.ymin) > 1e9)
            return Status::Invalid;
        viewport_ = v;
        graph_dirty_ = true;
        return Status::Ok;
    }
    if (cmd.substr(0, 6) == "trace ") {
        FastIn in{std::string(cmd.substr(6))};
        if (!(in >> trace_x_) || !std::isfinite(trace_x_) || std::abs(trace_x_) > 1e9)
            return Status::Invalid;
        auto e = env_;
        e.x = trace_x_;
        auto r = calc_.evaluate(graph_expr_ref(graph_selected_), e);
        tool_output_ = r ? "x=" + format_number(trace_x_) + " y=" + format_number(r.value)
                         : math_error_name(r.error);
        page_ = Page::Graph;
        return r ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 7) == "matrix ") {
        auto op = cmd.substr(7);
        page_ = Page::Matrices;
        if(op=="save operand") {matrix_operand_=matrix_;tool_output_="Operand B saved (RAM)";return Status::Ok;}
        if(op=="load operand") {matrix_=matrix_operand_;matrix_cell_=0;return Status::Ok;}
        if(op=="add" || op=="subtract" || op=="multiply" || op=="solve") {
            auto r=op=="multiply"?matrix_multiply(matrix_,matrix_operand_):op=="solve"?solve_linear(matrix_,matrix_operand_):matrix_add(matrix_,matrix_operand_,op=="subtract");
            tool_output_=r.ok?"Result replaces current matrix":r.error;
            if(r.ok) {matrix_=r.matrix;matrix_cell_=0;}
            return r.ok?Status::Ok:Status::Invalid;
        }
        if (op == "determinant") {
            auto r = matrix_inverse(matrix_);
            tool_output_ = r.ok ? "det = " + format_number(r.determinant) : r.error;
            return r.ok ? Status::Ok : Status::Invalid;
        }
        if (op == "inverse") {
            auto r = matrix_inverse(matrix_);
            tool_output_ = r.ok ? "det = " + format_number(r.determinant) : r.error;
            if (r.ok)
                matrix_ = r.matrix;
            return r.ok ? Status::Ok : Status::Invalid;
        }
        if (op == "transpose") {
            matrix_ = matrix_.transpose();
            matrix_cell_ = 0;
            return Status::Ok;
        }
        FastIn in{std::string(op)};
        std::string verb;
        in >> verb;
        int r, c;
        if (verb == "new") {
            if (!(in >> r >> c) || r < 1 || c < 1 || r > 8 || c > 8)
                return Status::Invalid;
            matrix_ = Matrix(r, c);
            matrix_cell_ = 0;
            return Status::Ok;
        }
        if (verb == "set") {
            double value;
            if (!(in >> r >> c >> value) || r < 1 || c < 1 || r > matrix_.rows ||
                c > matrix_.cols || !std::isfinite(value))
                return Status::Invalid;
            matrix_.at(r - 1, c - 1) = value;
            return Status::Ok;
        }
        return Status::Invalid;
    }
    if (cmd.substr(0,9)=="data set " || cmd.substr(0,12)=="data delete ") {
        bool remove=cmd.substr(0,12)=="data delete ";
        FastIn in{std::string(cmd.substr(remove?12:9))};
        unsigned index; double value=0;
        const unsigned n0=stats_list_size(0);
        if(!(in>>index) || index<1 || index>n0 || (!remove && (!(in>>value)||!std::isfinite(value)))) return Status::Invalid;
        auto &list=stats_list_mut(0);
        if(remove) list.erase(list.begin()+static_cast<std::ptrdiff_t>(index-1));
        else list[index-1]=value;
        tool_output_="Dataset updated";return Status::Ok;
    }
    if (cmd.substr(0, 9) == "data add ") {
        auto r = calc_.evaluate(cmd.substr(9), env_);
        if (!r)
            return Status::Invalid;
        if (!stats_list_append(0, r.value)) {
            message_ = stats_list_size(0) >= static_cast<unsigned>(kStatsListMax)
                           ? "List 1 full (999 values)"
                           : "Statistics storage budget full (2048 values)";
            return Status::Blocked;
        }
        tool_output_ = "Added " + format_number(r.value);
        page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "data clear confirm") {
        stats_list_clear_index(0);
        tool_output_.clear();
        return Status::Ok;
    }
    if (cmd == "stats") {
        double sum = 0, sumsq = 0;
        const double *values = stats_list_data(0);
        const unsigned count = stats_list_size(0);
        for (unsigned i = 0; i < count; ++i) {
            sum += values[i];
            sumsq += values[i] * values[i];
        }
        auto s = statistics(values, count);
        page_ = Page::Statistics;
        stats_tab_ = 3;
        tool_output_ = s.ok ? "MEAN " + format_number(s.mean) + "\nMEDIAN " +
                                  format_number(s.median) + "\nSAMPLE VAR " +
                                  format_number(s.sample_variance) + "\nPOP VAR " +
                                  format_number(s.population_variance) + "\nQ1 " +
                                  format_number(s.q1) + "  Q3 " + format_number(s.q3) + "\nMIN " + format_number(s.min) + "  MAX " + format_number(s.max) + "\nSAMPLE SD " + format_number(std::sqrt(s.sample_variance)) + "\nPOP SD " + format_number(std::sqrt(s.population_variance)) + "\nN " + std::to_string(count) + "  SUM " + format_number(sum) + "  SUMSQ " + format_number(sumsq)
                            : s.error;
        tool_conditions_ = "Welford variance; quartiles exclude odd median";
        return s.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd == "apps") {
        app_page_ = app_selected_ = 0;
        modal_open_ = false;
        page_ = Page::Apps;
        return Status::Ok;
    }
    if (cmd == "history") {
        modal_open_ = false;
        page_ = Page::History;
        return Status::Ok;
    }
    if (cmd == "functions" || cmd == "catalog") {
        modal_open_ = false;
        page_ = Page::Functions;
        catalog_view_ = 0;
        return Status::Ok;
    }
    if (cmd == "catalog history") {
        modal_open_ = false; page_ = Page::Functions; catalog_view_ = 1; catalog_history_sel_ = 0;
        return Status::Ok;
    }
    if (cmd == "catalog all") {
        modal_open_ = false; page_ = Page::Functions; catalog_view_ = 0;
        return Status::Ok;
    }
    if (cmd == "catalog pin") {
        const int idx = catalog_view_ ? catalog_history_at(catalog_history_sel_) : function_selected_;
        if (idx < 0 || idx >= catalog_count) return Status::Invalid;
        catalog_pins_ ^= (1u << idx);
        message_ = ((catalog_pins_ >> idx) & 1u) ? "Pinned in History" : "Unpinned";
        return Status::Ok;
    }
    if (cmd == "catalog clear") {
        catalog_history_ = {};
        catalog_history_count_ = 0;
        catalog_pins_ = 0;
        catalog_view_ = 0;
        catalog_history_sel_ = 0;
        return Status::Ok;
    }
    if (cmd == "catalog use") {
        const int idx = function_selected_;
        if (idx < 0 || idx >= catalog_count) return Status::Invalid;
        catalog_record_use(idx);
        insert(function_catalog[idx]);
        return Status::Ok;
    }
    if (cmd == "save session") { pending_job_="save session";return restricted_?Status::Blocked:Status::Ok; }
    if (cmd == "save settings") {
        message_ = "Settings save requested / host adapter";
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "edit ")
        return edit(cmd.substr(5)) ? Status::Ok : Status::Invalid;
    if (cmd.substr(0, 7) == "insert ")
        return insert(cmd.substr(7)) ? Status::Ok : Status::Invalid;
    if (cmd == "format key" && format_key_menu_) {
        open_modal(Page::FormatMenu);
        format_menu_selected_ = format_view_;
        return Status::Ok;
    }
    if (cmd == "format key") cmd = exact_mode_ ? "approx" : "exact";
    if (cmd == "toggle exact" || cmd == "exact" || cmd == "approx") {
        if (exam_guard_ && cmd != "approx") {
            message_ = "Exact tools unavailable in exam lock";
            return Status::Blocked;
        }
        exact_mode_ = cmd == "toggle exact" ? !exact_mode_ : cmd == "exact";
        if (!expr_.empty()) {
            auto n = history_count_;
            auto saved = history_;
            calculate();
            history_ = std::move(saved);
            history_count_ = n;
            if (n)
                history_selected_ = std::min(history_selected_, n - 1);
        }
        return Status::Ok;
    }
    if (cmd.substr(0, 10) == "precision ") {
        FastIn in(std::string(cmd.substr(10)));
        int n;
        std::string tail;
        if (!(in >> n) || n < 1 || n > 17 || (in >> tail))
            return Status::Invalid;
        precision_ = n;
        return Status::Ok;
    }
    if (cmd.substr(0, 7) == "format ") {
        auto v = cmd.substr(7);
        if (v == "menu") { open_modal(Page::FormatMenu); format_menu_selected_ = format_view_; return Status::Ok; }
        if (v != "general" && v != "scientific" && v != "engineering")
            return Status::Invalid;
        number_format_ = v == "general"      ? NumberFormat::General
                         : v == "scientific" ? NumberFormat::Scientific
                                             : NumberFormat::Engineering;
        return Status::Ok;
    }
    if (cmd.substr(0, 7) == "result ") {
        auto v = cmd.substr(7);
        if (v == "auto") format_view_ = 0;
        else if (v == "decimal") format_view_ = 1;
        else if (v == "mixed") format_view_ = 2;
        else if (v == "improper") format_view_ = 3;
        else if (v == "dms" || v == "sexagesimal") format_view_ = 4;
        else if (v == "eng" || v == "engineering") format_view_ = 5;
        else if (v == "reng" || v == "reverse") format_view_ = 6;
        else return Status::Invalid;
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "complexmode " || cmd.substr(0, 12) == "complex mode") {
        auto v = cmd.size() > 12 ? cmd.substr(12) : std::string_view{};
        if (v == "real") complex_mode_ = 0;
        else if (v == "rect" || v == "a+bi") complex_mode_ = 1;
        else if (v == "polar") complex_mode_ = 2;
        else return Status::Invalid;
        return Status::Ok;
    }
    if (cmd.substr(0,10)=="store ans " && cmd.size()==11 && cmd[10]>='A' && cmd[10]<='Z') {store_answer(cmd[10]-'A');return Status::Ok;}
    if (cmd.substr(0, 6) == "store ") {
        FastIn in(std::string(cmd.substr(6)));
        char name;
        double value;
        std::string tail;
        if (!(in >> name >> value) || name < 'A' || name > 'Z' || (in >> tail) ||
            !set_variable(name - 'A', value))
            return Status::Invalid;
        message_ = std::string(1, name) + " stored";
        return Status::Ok;
    }
    if (cmd == "history delete") {
        if (!history_count_)
            return Status::Invalid;
        for (auto i = history_selected_; i + 1 < history_count_; ++i)
            history_[i] = history_[i + 1];
        history_[--history_count_] = {};
        history_selected_ = history_count_ ? std::min(history_selected_, history_count_ - 1) : 0;
        return Status::Ok;
    }
    if (cmd == "history clear") {
        message_ = "Use history clear confirm";
        return Status::Blocked;
    }
    if (cmd == "history clear confirm") {
        history_ = {};
        history_count_ = history_selected_ = 0;
        return Status::Ok;
    }
    if (cmd == "history recall" || cmd == "history copy") {
        if (!history_count_)
            return Status::Invalid;
        set_expression(cmd == "history recall" ? history_[history_selected_].expression
                                               : history_[history_selected_].result);
        page_ = Page::Home;
        return Status::Ok;
    }
    if (cmd.substr(0, 5) == "expr ")
        return set_expression(cmd.substr(5)) ? Status::Ok : Status::Invalid;
    if (cmd.substr(0, 5) == "calc ") {
        if (!set_expression(cmd.substr(5)))
            return Status::Invalid;
        page_ = Page::Home;
        return calculate() ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 6) == "graph " && cmd.rfind("graph solve", 0) != 0 &&
        cmd.rfind("graph type", 0) != 0 && cmd.rfind("graph split", 0) != 0 &&
        cmd.rfind("graph ineq", 0) != 0 && cmd.rfind("graph modify", 0) != 0 &&
        cmd.rfind("graph sketch", 0) != 0 && cmd.rfind("graph select", 0) != 0 &&
        cmd.rfind("graph view", 0) != 0 && cmd.rfind("graph draw", 0) != 0 &&
        cmd.rfind("graph template", 0) != 0 && cmd.rfind("graph domain", 0) != 0 &&
        cmd.rfind("graph sweep", 0) != 0 && cmd.rfind("graph plist", 0) != 0 &&
        cmd.rfind("graph style", 0) != 0 && cmd.rfind("graph color", 0) != 0 &&
        cmd.rfind("graph link", 0) != 0 && cmd.rfind("graph preset", 0) != 0 &&
        cmd.rfind("graph active", 0) != 0 && cmd.rfind("graph window", 0) != 0) {
        std::string pending = std::string(cmd.substr(6));
        graph_apply_suffix(graph_selected_, pending);
        if (!set_expression(pending))
            return Status::Invalid;
        function_ = expr_;
        graph_expr_ref(graph_selected_) = function_;
        graph_dirty_ = true;
        page_ = Page::Graph;
        return Status::Ok;
    }
    if (cmd == "equals")
        return calculate() ? Status::Ok : Status::Invalid;
    if (cmd == "home") {
        page_ = Page::Home;
        return Status::Ok;
    }
    if (cmd == "settings") {
        open_modal(Page::Settings);
        settings_selected_ = 0;
        return Status::Ok;
    }
    if (cmd == "keyboard") {
        page_ = Page::Keyboard;
        return Status::Ok;
    }
    if (cmd == "diagnostics") {
        modal_open_ = false;
        page_ = Page::Diagnostics;
        return Status::Ok;
    }
    if (cmd == "degrees") {
        env_.degrees = true; env_.gradian = false;
        graph_dirty_ = true;
        return Status::Ok;
    }
    if (cmd == "radians") {
        env_.degrees = false; env_.gradian = false;
        graph_dirty_ = true;
        return Status::Ok;
    }
    if (cmd == "gradian") {
        env_.degrees = false; env_.gradian = true;
        graph_dirty_ = true;
        return Status::Ok;
    }
    if (cmd.substr(0, 12) == "sim battery ") {
        auto arg = cmd.substr(12);
        if (arg == "off" || arg == "none") {
            sim_battery_mv_ = -1;
            sim_charging_ = false;
            return Status::Ok;
        }
        FastIn in{std::string(arg)};
        int mv = -1;
        if (!(in >> mv) || mv < 2500 || mv > 4500)
            return Status::Invalid;
        sim_battery_mv_ = mv;
        return Status::Ok;
    }
    if (cmd.substr(0, 13) == "sim charging ") {
        FastIn in{std::string(cmd.substr(13))};
        int on = 0;
        if (!(in >> on) || (on != 0 && on != 1))
            return Status::Invalid;
        sim_charging_ = on != 0;
        return Status::Ok;
    }
    if (cmd == "status")
        return Status::Ok;
    if (cmd == "exam") {
        modal_open_ = false;
#ifdef __EMSCRIPTEN__
        tutor_ = {};
#endif
        restricted_ = true;
        exam_guard_ = true;
        exam_requested_ = true;
        exam_armed_ = false;
        exact_mode_ = false;
        sim_battery_mv_ = -1;
        sim_charging_ = false;
        clear_photo_preview();
        photo_catalog_ = {}; photo_capacity_ = {}; photo_selected_ = 0;
        photo_delete_id_ = 0;
        photo_delete_pending_ = photo_busy_ = false;
        photo_status_ = camera_status_ = "BLOCKED";
        history_ = {};
        history_count_ = 0;
        env_ = Environment{};
        keymap_ = default_keymap();
        exact_variables_ = {}; undo_ = {}; redo_ = {}; undo_count_ = redo_count_ = 0;
        tool_entry_.clear();tool_fields_={};pending_job_.clear();function_query_.clear();graph_note_="Sampling / input remains active";
        catalog_history_={};catalog_history_count_=0;catalog_pins_=0;catalog_view_=0;catalog_history_sel_=0;
        clipboard_.clear(); overwrite_=false;
        store_pending_=clear_pending_=trace_mode_=false;tool_field_=-1;page_=Page::Home;
        app_page_=0;app_selected_=0;modal_open_=false;format_view_=0;complex_mode_=0;
        home_history_browse_=false;home_history_selected_=-1;
        functions_ = {{"sin(x)", "", "", ""}};
        visible_.fill(true);
        viewport_ = {};
        grid_ = true;
        graph_selected_ = 0;
        graph_dirty_ = true;
        for (auto &data : graph_cache_) {
            data.count = data.errors = 0;
            for (auto &point : data.points)
                point = {};
        }
        ast_.count=0;ast_.root=-1;ast_.source.clear();ast_.error.clear();
        for(auto &node:ast_.nodes)node={};
        ast_source_.clear();
        for (auto &file : stats_files_)
            for (auto &list : file) StatsList().swap(list);
        stats_row_ = 0;
        matrix_ = Matrix(2, 2);
        matrix_operand_=Matrix(2,2);equation_result_={};
        tool_output_.clear();
        tool_conditions_.clear();
        expr_.clear();
        cursor_ = 0;
        anchor_ = 0;
        result_.clear();
        shift_ = alpha_ = alpha_locked_ = false;
        message_ = "Restricted software policy active";
        return Status::Ok;
    }
    if (cmd == "sleep")
        return power_.transition(PowerState::DisplaySleep);
    if (cmd == "wake")
        return power_.transition(PowerState::Active);
    if (cmd == "idle")
        return power_.transition(PowerState::Idle);
    if (cmd == "shutdown")
        return power_.transition(PowerState::Shutdown);
    if (cmd == "charge")
        return power_.request_charge(true);
    if (cmd.substr(0, 5) == "zoom ") {
        graph_dirty_ = true;
        FastIn in(std::string(cmd.substr(5)));
        double n;
        return in >> n && viewport_.zoom(n) ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 4) == "pan ") {
        graph_dirty_ = true;
        FastIn in(std::string(cmd.substr(4)));
        double x, y;
        return in >> x >> y && viewport_.pan(x, y) ? Status::Ok : Status::Invalid;
    }
    {
        Status extra = extra_command(cmd);
        if (extra != Status::Invalid) return extra;
    }
    return Status::Invalid;
}
bool Application::set_photo_preview(std::shared_ptr<const JpegPreview> preview, uint32_t id) {
    if (restricted_ || page_ != Page::Photos || !id || !preview || !preview->pixels ||
        !preview->width || !preview->height || preview->width > 320 || preview->height > 240 ||
        preview->pixel_count != std::size_t(preview->width) * preview->height ||
        !preview->source_width || !preview->source_height ||
        preview->source_width > 8192 || preview->source_height > 8192 ||
        uint64_t(preview->source_width) * preview->source_height > 16u * 1024u * 1024u ||
        preview->width > preview->source_width || preview->height > preview->source_height)
        return false;
    photo_preview_ = std::move(preview);
    photo_preview_id_ = id;
    photo_viewing_ = true;
    photo_delete_pending_ = false;
    photo_delete_id_ = 0;
    return true;
}
void Application::advance_time(uint64_t now_ms) {
    if (!realtime_clock_init_) {
        realtime_clock_init_ = true;
        realtime_last_ms_ = now_ms;
        return;
    }
    if (now_ms <= realtime_last_ms_) {
        realtime_last_ms_ = now_ms;
        return;
    }
    uint64_t elapsed = now_ms - realtime_last_ms_;
    realtime_last_ms_ = now_ms;
    if (elapsed > 500) elapsed = 500; // cap catch-up after stalls / wake
    if (power_.state() != PowerState::Active || modal_open_) {
        realtime_accum_ms_ = 0;
        return;
    }
    int interval_ms = 0, mode = 0;
    if (page_ == Page::Dyna && dyna_playing_ && dyna_tab_ == 2) {
        interval_ms = 220 / std::clamp(dyna_speed_, 1, 4);
        mode = 1;
    } else if (page_ == Page::Graph3D && graph3d_auto_ && graph3d_tab_ == 1) {
        interval_ms = 80;
        mode = 2;
    } else if (page_ == Page::Geometry && geom_anim_active_ && !geom_anim_paused_) {
        interval_ms = 140 / std::clamp(geom_anim_speed_, 1, 8);
        mode = 3;
    }
    if (!mode) {
        realtime_accum_ms_ = 0;
        return;
    }
    realtime_accum_ms_ += static_cast<uint32_t>(elapsed);
    int steps = 0;
    while (realtime_accum_ms_ >= static_cast<uint32_t>(interval_ms) && steps < 6) {
        realtime_accum_ms_ -= static_cast<uint32_t>(interval_ms);
        ++steps;
        Status status = Status::Ok;
        if (mode == 1) status = extra_command("dyna tick");
        else if (mode == 2) status = extra_command("graph3d tick");
        else status = extra_command("geom anim tick");
        if (status != Status::Ok) {
            realtime_accum_ms_ = 0;
            break;
        }
        ++realtime_ticks_;
    }
    if (realtime_accum_ms_ > 1000) realtime_accum_ms_ = 0;
}
void Application::cycle_angle(int delta) {
    int mode = env_.gradian ? 2 : env_.degrees ? 1 : 0;
    mode = (mode + delta) % 3;
    if (mode < 0) mode += 3;
    env_.degrees = mode == 1;
    env_.gradian = mode == 2;
    graph_dirty_ = true;
}
void Application::sync_table_from_viewport() {
    table_start_ = viewport_.xmin;
    table_step_ = (viewport_.xmax - viewport_.xmin) / 10;
    table_rows_ = 11;
    table_list_ = 0;
    table_custom_on_ = false;
    table_custom_x_.clear();
    table_offset_ = 0;
    table_spec_set_ = false;
}
void Application::render(Framebuffer &f) {
    render_overhauled(f);
}
std::string Application::json() const {
    std::string s;
    s.reserve(4096);
    s += "{\"page\":";
    jesc(s, page_name(page_));
#ifdef __EMSCRIPTEN__
    if (page_ == Page::Tutor && !exam_page_blocked(page_)) {
        const auto &t = tutor_;
        jkey(s, "tutor_view"); jnum(s, int(t.view));
        jkey(s, "tutor_item"); jnum(s, t.item);
        jkey(s, "tutor_mode"); jnum(s, t.mode);
        jkey(s, "tutor_scroll"); jnum(s, t.scroll);
        jkey(s, "tutor_selected"); jnum(s, t.selected);
        jkey(s, "tutor_count"); jnum(s, t.turns.size());
        jkey(s, "tutor_note"); jesc(s, t.note);
        jkey(s, "tutor_draft"); jesc(s, t.draft);
        jkey(s, "tutor_answer"); jesc(s, t.answer);
        jkey(s, "tutor_request"); jnum(s, t.pending ? t.request : 0);
        if (t.pending) { jkey(s, "tutor_context"); jesc(s, t.context); }
    }
#endif
    jkey(s, "expression"); jesc(s, expr_);
    jkey(s, "result"); jesc(s, result_);
    jkey(s, "message"); jesc(s, message_);
    jkey(s, "degrees"); jbool(s, env_.degrees);
    jkey(s, "gradian"); jbool(s, env_.gradian);
    jkey(s, "restricted"); jbool(s, restricted_);
    jkey(s, "exam_confirmed"); jbool(s, exam_confirmed_);
    jkey(s, "exam_indicator_healthy"); jbool(s, exam_led_healthy_);
    jkey(s, "exact_mode"); jbool(s, exact_mode_);
    jkey(s, "precision"); jnum(s, precision_);
    jkey(s, "number_format");
    jesc(s, number_format_ == NumberFormat::General ? "general"
            : number_format_ == NumberFormat::Scientific ? "scientific" : "engineering");
    jkey(s, "shift"); jbool(s, shift_);
    jkey(s, "alpha"); jbool(s, alpha_ || alpha_locked_);
    jkey(s, "alpha_lock"); jbool(s, alpha_locked_);
    jkey(s, "app_selected"); jnum(s, app_selected_);
    jkey(s, "history_selected"); jnum(s, history_selected_);
    jkey(s, "function_selected"); jnum(s, function_selected_);
    jkey(s, "function_query"); jesc(s, function_query_);
    jkey(s, "catalog_view"); jnum(s, catalog_view_);
    jkey(s, "catalog_history"); s.push_back('[');
    for (int i = 0; i < catalog_history_count_; ++i) {
        if (i) s.push_back(',');
        jnum(s, catalog_history_[static_cast<std::size_t>(i)]);
    }
    s.push_back(']');
    jkey(s, "catalog_pins"); jnum(s, catalog_pins_);
    jkey(s, "tool_selected"); jnum(s, tool_selected_);
    jkey(s, "tool_field"); jnum(s, tool_field_);
    jkey(s, "tool_entry"); jesc(s, tool_entry_);
    jkey(s, "settings_selected"); jnum(s, settings_selected_);
    jkey(s, "variable_selected"); jnum(s, variable_selected_);
    jkey(s, "store_pending"); jbool(s, store_pending_);
    jkey(s, "clear_pending"); jbool(s, clear_pending_);
    jkey(s, "matrix_cell"); jnum(s, matrix_cell_);
    jkey(s, "matrix_rows"); jnum(s, matrix_.rows);
    jkey(s, "matrix_cols"); jnum(s, matrix_.cols);
    jkey(s, "stats_count"); jnum(s, stats_list_size(0));
    jkey(s, "stats_total_values"); jnum(s, stats_total_values());
    jkey(s, "cursor"); jnum(s, cursor_);
    jkey(s, "anchor"); jnum(s, anchor_);
    jkey(s, "ast_nodes"); jnum(s, ast_.count);
    jkey(s, "ast_valid"); jbool(s, ast_.root >= 0);
    jkey(s, "evaluation_ms"); jdbl(s, evaluation_ms_, 8);
    jkey(s, "tool_output"); jesc(s, tool_output_);
    jkey(s, "tool_conditions"); jesc(s, tool_conditions_);
    jkey(s, "table_start"); jdbl(s, table_start_, 17);
    jkey(s, "table_step"); jdbl(s, table_step_, 17);
    jkey(s, "table_rows"); jnum(s, table_rows_);
    jkey(s, "table_row_count"); jnum(s, table_row_limit());
    jkey(s, "table_custom"); jbool(s, table_custom_on_);
    jkey(s, "graph_selected"); jnum(s, graph_selected_ + 1);
    jkey(s, "graph_note"); jesc(s, graph_note_);
    jkey(s, "graph_samples_ready"); jbool(s, graph_samples_ready_);
    jkey(s, "graph_cache_bytes"); jnum(s, sizeof(graph_cache_));
    jkey(s, "application_object_bytes"); jnum(s, sizeof(*this));
    jkey(s, "last_key"); jnum(s, last_key_ + 1);
    jkey(s, "key_event"); jnum(s, int(last_type_));
    jkey(s, "battery_mv");
    if (sim_battery_mv_ >= 0) jnum(s, sim_battery_mv_); else s += "null";
    jkey(s, "charging"); jbool(s, sim_battery_mv_ >= 0 && sim_charging_);
    jkey(s, "physical_testing"); jbool(s, false);
    jkey(s, "frame_ms"); jdbl(s, frame_ms_, 8);
    jkey(s, "realtime_ticks"); jnum(s, realtime_ticks_);
    jkey(s, "history"); s.push_back('[');
    for (std::size_t i = 0; i < history_count_; ++i) {
        if (i) s.push_back(',');
        s += "{\"expression\":"; jesc(s, history_[i].expression);
        jkey(s, "result"); jesc(s, history_[i].result);
        s.push_back('}');
    }
    const auto photo_count = restricted_ ? 0 : std::min(photo_catalog_.count, photo_catalog_.entries.size());
    const bool preview_visible = !restricted_ && page_ == Page::Photos && photo_viewing_ && photo_preview_;
    s.push_back(']');
    jkey(s, "photo_selected"); jnum(s, restricted_ ? 0 : photo_selected_);
    jkey(s, "camera_selected"); jnum(s, restricted_ ? 0 : camera_selected_);
    jkey(s, "photo_count"); jnum(s, photo_count);
    jkey(s, "photo_busy"); jbool(s, !restricted_ && photo_busy_);
    jkey(s, "photo_delete_pending"); jbool(s, !restricted_ && photo_delete_pending_);
    jkey(s, "photo_status"); jesc(s, restricted_ ? "BLOCKED" : photo_status_);
    jkey(s, "camera_status"); jesc(s, restricted_ ? "BLOCKED" : camera_status_);
    jkey(s, "photo_used_bytes"); jnum(s, restricted_ ? 0 : photo_capacity_.used_bytes);
    jkey(s, "photo_capacity_bytes"); jnum(s, restricted_ ? 0 : photo_capacity_.capacity_bytes);
    jkey(s, "photo_preview_visible"); jbool(s, preview_visible);
    jkey(s, "photo_preview_id"); jnum(s, preview_visible ? photo_preview_id_ : 0);
    jkey(s, "photo_preview_width"); jnum(s, preview_visible ? photo_preview_->width : 0);
    jkey(s, "photo_preview_height"); jnum(s, preview_visible ? photo_preview_->height : 0);
    jkey(s, "photos"); s.push_back('[');
    for (std::size_t i = 0; i < photo_count; ++i) {
        const auto &photo = photo_catalog_.entries[i];
        if (i) s.push_back(',');
        s += "{\"id\":"; jnum(s, photo.id);
        jkey(s, "name"); jesc(s, photo.name);
        jkey(s, "bytes"); jnum(s, photo.bytes);
        jkey(s, "width"); jnum(s, photo.width);
        jkey(s, "height"); jnum(s, photo.height);
        jkey(s, "crc32"); jnum(s, photo.crc32);
        s.push_back('}');
    }
    s.push_back(']');
    jkey(s, "matrix_values"); s.push_back('[');
    for (int i = 0; i < matrix_.rows * matrix_.cols; ++i) {
        if (i) s.push_back(',');
        jdbl(s, matrix_.at(i / matrix_.cols, i % matrix_.cols), 17);
    }
    s.push_back(']');
    jkey(s, "variables"); s.push_back('[');
    for (int i = 0; i < 26; ++i) {
        if (i) s.push_back(',');
        s += "{\"value\":"; jdbl(s, env_.variables[i], 17);
        jkey(s, "exact"); jesc(s, exact_variables_[i]);
        s.push_back('}');
    }
    s.push_back(']');
    jkey(s, "functions"); s.push_back('[');
    for (int i = 0; i < 4; ++i) {
        if (i) s.push_back(',');
        s += "{\"expression\":"; jesc(s, functions_[i]);
        jkey(s, "visible"); jbool(s, visible_[i]);
        s.push_back('}');
    }
    s.push_back(']');
    jkey(s, "graph_slots"); s.push_back('[');
    for (int i = 0; i < 20; ++i) {
        if (i) s.push_back(',');
        s += "{\"expression\":"; jesc(s, graph_expr_ref(i));
        jkey(s, "visible"); jbool(s, graph_visible_at(i));
        jkey(s, "type"); jnum(s, graph_type_at(i));
        s.push_back('}');
    }
    s.push_back(']');
    jkey(s, "graph_split"); jbool(s, graph_split_);
    jkey(s, "graph_ineq_mode"); jnum(s, graph_ineq_mode_);
    jkey(s, "graph_sketch_count"); jnum(s, graph_sketch_count_);
    jkey(s, "graph_solve_result"); jesc(s, graph_solve_result_);
    jkey(s, "graph_style"); jnum(s, graph_styles_[static_cast<std::size_t>(std::clamp(graph_selected_, 0, 19))]);
    jkey(s, "graph_color"); jnum(s, graph_color_at(std::clamp(graph_selected_, 0, 19)));
    jkey(s, "graph_link"); jbool(s, graph_link_);
    jkey(s, "graph_active_window"); jnum(s, graph_active_window_);
    jkey(s, "viewport"); s.push_back('[');
    jdbl(s, viewport_.xmin, 17); s.push_back(',');
    jdbl(s, viewport_.xmax, 17); s.push_back(',');
    jdbl(s, viewport_.ymin, 17); s.push_back(',');
    jdbl(s, viewport_.ymax, 17); s.push_back(']');
    jkey(s, "grid"); jbool(s, grid_);
    jkey(s, "app_page"); jnum(s, app_page_);
    jkey(s, "modal_open"); jbool(s, modal_open_);
    jkey(s, "graph_tab"); jnum(s, graph_tab_);
    jkey(s, "format_view"); jnum(s, format_view_);
    jkey(s, "format_key_menu"); jbool(s, format_key_menu_);
    jkey(s, "show_option_numbers"); jbool(s, show_option_numbers_);
    jkey(s, "complex_mode"); jnum(s, complex_mode_);
    jkey(s, "language"); jesc(s, language_);
    jkey(s, "country"); jesc(s, country_);
    jkey(s, "brightness"); jnum(s, brightness_);
    jkey(s, "auto_power_off"); jnum(s, auto_power_off_);
    jkey(s, "backlight"); jnum(s, backlight_);
    jkey(s, "theme"); jesc(s, dark_theme_ ? "dark" : "light");
    jkey(s, "battery_type"); jnum(s, battery_type_);
    jkey(s, "wizard_done"); jbool(s, wizard_done_);
    jkey(s, "wizard_active"); jbool(s, wizard_active_);
    jkey(s, "wizard_step"); jnum(s, wizard_step_);
    jkey(s, "eq_mode"); jnum(s, eq_mode_);
    jkey(s, "eq_tab"); jnum(s, eq_tab_);
    jkey(s, "eq_selected"); jnum(s, eq_selected_);
    jkey(s, "eq_dim"); jnum(s, eq_dim_);
    jkey(s, "eq_lo"); jdbl(s, eq_lo_, 17);
    jkey(s, "eq_hi"); jdbl(s, eq_hi_, 17);
    jkey(s, "eq_guess"); jdbl(s, eq_guess_, 17);
    jkey(s, "stats_tab"); jnum(s, stats_tab_);
    jkey(s, "stats_list"); jnum(s, stats_list_);
    jkey(s, "stats_setup_type"); jnum(s, stats_setup_type_);
    jkey(s, "stats_field"); jnum(s, stats_field_);
    jkey(s, "stats_list_file"); jnum(s, stats_list_file_);
    jkey(s, "stats_graph_type"); jnum(s, stats_graph_type_);
    jkey(s, "stats_graph_setup"); jnum(s, stats_graph_setup_);
    jkey(s, "stats_graph_setups"); s.push_back('[');
    jnum(s, stats_graph_setups_[0]); s.push_back(',');
    jnum(s, stats_graph_setups_[1]); s.push_back(',');
    jnum(s, stats_graph_setups_[2]); s.push_back(']');
    jkey(s, "stats_reg_model"); jnum(s, stats_reg_model_);
    jkey(s, "stats_subnames"); s.push_back('[');
    for (int i = 0; i < 6; ++i) {
        if (i) s.push_back(',');
        jesc(s, stats_subnames_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(i)]);
    }
    s.push_back(']');
    jkey(s, "stats_colors"); s.push_back('[');
    for (int i = 0; i < 6; ++i) {
        if (i) s.push_back(',');
        jnum(s, stats_list_colors_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(i)]);
    }
    s.push_back(']');
    jkey(s, "dist_kind"); jnum(s, dist_kind_);
    jkey(s, "dist_tab"); jnum(s, dist_tab_);
    jkey(s, "dist_selected"); jnum(s, dist_selected_);
    jkey(s, "dist_source"); jnum(s, dist_source_);
    jkey(s, "dist_tail"); jnum(s, dist_tail_);
    jkey(s, "dist_x"); jdbl(s, dist_x_, 17);
    jkey(s, "dist_result"); jesc(s, dist_result_);
    jkey(s, "sheet_row"); jnum(s, sheet_row_);
    jkey(s, "sheet_col"); jnum(s, sheet_col_);
    jkey(s, "sheet_tab"); jnum(s, sheet_tab_);
    jkey(s, "sheet_edit"); jbool(s, sheet_edit_);
    jkey(s, "sheet_entry"); jesc(s, sheet_entry_);
    jkey(s, "sheet_name"); jesc(s, sheet_name_);
    jkey(s, "sheet_csv"); jesc(s, sheet_csv_);
    jkey(s, "sheet_style"); jnum(s, sheet_style_at(sheet_row_, sheet_col_));
    jkey(s, "sheet_cell_count"); jnum(s, sheet_cell_count_);
    jkey(s, "sheet_rows"); jnum(s, kSheetRows);
    jkey(s, "sheet_cols"); jnum(s, kSheetCols);
    jkey(s, "sheet_max_cells"); jnum(s, kSheetMaxCells);
    jkey(s, "sheet_clip_max_cells"); jnum(s, kSheetClipMaxCells);
    jkey(s, "sheet_text_budget"); jnum(s, kSheetTextBudget);
    jkey(s, "sheet_text_used"); jnum(s, sheet_text_used());
    jkey(s, "sheet_session_bytes"); jnum(s, sheet_session_bytes());
    jkey(s, "sheet_selection"); s.push_back('[');
    jnum(s, sheet_sel_r1_); s.push_back(',');
    jnum(s, sheet_sel_c1_); s.push_back(',');
    jnum(s, sheet_sel_r2_); s.push_back(',');
    jnum(s, sheet_sel_c2_); s.push_back(']');
    jkey(s, "sheet_show_formula"); jbool(s, sheet_show_formula_);
    jkey(s, "sheet_auto_recalc"); jbool(s, sheet_auto_recalc_);
    jkey(s, "sheet_cursor_move"); jbool(s, sheet_cursor_move_);
    jkey(s, "sheet_cache_count"); jnum(s, sheet_calc_cache_.size());
    jkey(s, "sheet_clip_empty"); jbool(s, sheet_clip_row_ < 0);
    jkey(s, "sheet_clip_count"); jnum(s, sheet_clip_count_);
    jkey(s, "sheet_clip_size"); s.push_back('[');
    jnum(s, sheet_clip_rows_); s.push_back(',');
    jnum(s, sheet_clip_cols_); s.push_back(']');
    jkey(s, "memory_tab"); jnum(s, memory_tab_);
    jkey(s, "storage_selected"); jnum(s, storage_selected_);
    jkey(s, "storage_count"); jnum(s, storage_count_);
    jkey(s, "storage_used_bytes"); jnum(s, storage_used_bytes());
    jkey(s, "storage_message"); jesc(s, storage_message_);
    jkey(s, "storage_files"); s.push_back('[');
    for (int i = 0; i < storage_count_; ++i) {
        if (i) s.push_back(',');
        const auto &file = storage_files_[static_cast<std::size_t>(i)];
        s += "{\"name\":"; jesc(s, file.name);
        jkey(s, "kind"); jesc(s, file.kind);
        jkey(s, "bytes"); jnum(s, file.content.size());
        s.push_back('}');
    }
    s.push_back(']');
    jkey(s, "dyna_tab"); jnum(s, dyna_tab_);
    jkey(s, "dyna_expr"); jesc(s, dyna_expr_);
    jkey(s, "dyna_current"); jdbl(s, dyna_current_, 17);
    jkey(s, "dyna_playing"); jbool(s, dyna_playing_);
    jkey(s, "dyna_loop"); jbool(s, dyna_loop_);
    jkey(s, "dyna_speed"); jnum(s, dyna_speed_);
    jkey(s, "dyna_var"); jnum(s, dyna_var_);
    jkey(s, "conic_type"); jnum(s, conic_type_);
    jkey(s, "conic_tab"); jnum(s, conic_tab_);
    jkey(s, "conic_selected"); jnum(s, conic_selected_);
    jkey(s, "conic_solve"); jesc(s, conic_solve_);
    jkey(s, "graph3d_tab"); jnum(s, graph3d_tab_);
    jkey(s, "graph3d_template"); jnum(s, graph3d_template_);
    jkey(s, "graph3d_expr"); jesc(s, graph3d_expr_);
    jkey(s, "graph3d_rot"); s.push_back('[');
    jdbl(s, graph3d_rot_[0], 17); s.push_back(',');
    jdbl(s, graph3d_rot_[1], 17); s.push_back(']');
    jkey(s, "graph3d_auto"); jbool(s, graph3d_auto_);
    jkey(s, "graph3d_section_axis"); jnum(s, graph3d_section_axis_);
    jkey(s, "graph3d_section_value"); jdbl(s, graph3d_section_value_, 17);
    jkey(s, "graph3d_trace_on"); jbool(s, graph3d_trace_on_);
    jkey(s, "graph3d_style"); jnum(s, graph3d_style_);
    jkey(s, "graph3d_light"); jnum(s, graph3d_light_);
    jkey(s, "graph3d_shadow"); jbool(s, graph3d_shadow_);
    jkey(s, "graph3d_self_shadow"); jbool(s, graph3d_self_shadow_);
    jkey(s, "graph3d_texture"); jnum(s, graph3d_texture_);
    jkey(s, "graph3d_alpha"); jnum(s, graph3d_alpha_);
    jkey(s, "graph3d_curve_count"); jnum(s, graph3d_curve_count_);
    jkey(s, "graph3d_result"); jesc(s, graph3d_result_);
    jkey(s, "rec_type"); jnum(s, rec_type_);
    jkey(s, "rec_tab"); jnum(s, rec_tab_);
    jkey(s, "rec_selected"); jnum(s, rec_selected_);
    jkey(s, "rec_terms"); jnum(s, rec_terms_);
    jkey(s, "rec_graph_mode"); jnum(s, rec_graph_mode_);
    jkey(s, "rec_sum"); jbool(s, rec_sum_);
    jkey(s, "ineq_degree"); jnum(s, ineq_degree_);
    jkey(s, "ineq_relation"); jnum(s, ineq_relation_);
    jkey(s, "ineq_tab"); jnum(s, ineq_tab_);
    jkey(s, "ineq_result"); jesc(s, ineq_result_);
    jkey(s, "py_tab"); jnum(s, py_tab_);
    jkey(s, "py_output"); jesc(s, py_output_);
    jkey(s, "py_error"); jesc(s, py_error_);
    jkey(s, "py_steps"); jnum(s, py_steps_);
    jkey(s, "py_draw_count"); jnum(s, py_draw_.size());
    jkey(s, "base_entry"); jesc(s, base_entry_);
    jkey(s, "base_value"); jnum(s, base_value_);
    jkey(s, "base_input"); jnum(s, base_input_);
    jkey(s, "base_error"); jesc(s, base_error_);
    jkey(s, "fin_mode"); jnum(s, fin_mode_);
    jkey(s, "fin_tab"); jnum(s, fin_tab_);
    jkey(s, "fin_selected"); jnum(s, fin_selected_);
    jkey(s, "fin_result"); jesc(s, fin_result_);
    jkey(s, "fin_params"); s.push_back('[');
    jdbl(s, fin_params_[0], 17); s.push_back(',');
    jdbl(s, fin_params_[1], 17); s.push_back(',');
    jdbl(s, fin_params_[2], 17); s.push_back(',');
    jdbl(s, fin_params_[3], 17); s.push_back(']');
    jkey(s, "fin_solve_field"); jnum(s, fin_solve_field_);
    jkey(s, "fin_target"); jdbl(s, fin_target_, 17);
    jkey(s, "fin_table_page"); jnum(s, fin_table_page_);
    jkey(s, "geom_shape"); jnum(s, geom_shape_);
    jkey(s, "geom_measure"); jbool(s, geom_measure_);
    s += ",\"geom_measure_icons\":18";
    jkey(s, "geom_measure_icon_mask"); jnum(s, geom_measure_icon_mask());
    jkey(s, "geom_scene_count"); jnum(s, geom_scene_.count);
    jkey(s, "geom_selected"); jnum(s, geom_selected_);
    jkey(s, "geom_cursor"); s.push_back('[');
    jdbl(s, geom_cursor_x_, 17); s.push_back(',');
    jdbl(s, geom_cursor_y_, 17); s.push_back(']');
    jkey(s, "geom_undo_count"); jnum(s, geom_undo_count_);
    jkey(s, "geom_redo_count"); jnum(s, geom_redo_count_);
    const bool gsel = geom_scene_.count > 0 && geom_selected_ >= 0 && geom_selected_ < geom_scene_.count;
    jkey(s, "geom_selected_label");
    jesc(s, gsel ? geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].label : std::string());
    jkey(s, "geom_selected_locked");
    jbool(s, gsel && geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].locked);
    jkey(s, "geom_selected_hidden");
    jbool(s, gsel && geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].hidden);
    jkey(s, "geom_selected_color");
    jnum(s, gsel ? int(geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].color) : 0);
    jkey(s, "geom_selected_expr");
    jesc(s, gsel ? geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)].expr : std::string());
    jkey(s, "geom_selected_display");
    jesc(s, gsel ? geom_label_display(geom_scene_.shapes[static_cast<std::size_t>(geom_selected_)]) : std::string());
    jkey(s, "geom_bg_mode"); jnum(s, geom_bg_mode_);
    jkey(s, "geom_bg_tone"); jnum(s, geom_bg_tone_);
    jkey(s, "geom_bg_size"); s.push_back('[');
    jnum(s, geom_bg_w_); s.push_back(',');
    jnum(s, geom_bg_h_); s.push_back(']');
    jkey(s, "geom_bg_name"); jesc(s, geom_bg_name_);
    jkey(s, "geom_bg_crop"); s.push_back('[');
    jdbl(s, geom_bg_crop_[0], 6); s.push_back(',');
    jdbl(s, geom_bg_crop_[1], 6); s.push_back(',');
    jdbl(s, geom_bg_crop_[2], 6); s.push_back(',');
    jdbl(s, geom_bg_crop_[3], 6); s.push_back(']');
    jkey(s, "geom_bg_rot"); jnum(s, geom_bg_rot_ * 90);
    jkey(s, "geom_bg_angle"); jdbl(s, geom_bg_angle_, 6);
    jkey(s, "geom_bg_scale"); jdbl(s, geom_bg_scale_x_, 6);
    jkey(s, "geom_bg_scale_x"); jdbl(s, geom_bg_scale_x_, 6);
    jkey(s, "geom_bg_scale_y"); jdbl(s, geom_bg_scale_y_, 6);
    jkey(s, "geom_bg_shear_x"); jdbl(s, geom_bg_shear_x_, 6);
    jkey(s, "geom_bg_shear_y"); jdbl(s, geom_bg_shear_y_, 6);
    jkey(s, "geom_bg_pan_x"); jdbl(s, geom_bg_pan_x_, 6);
    jkey(s, "geom_bg_pan_y"); jdbl(s, geom_bg_pan_y_, 6);
    jkey(s, "geom_bg_flip_h"); jbool(s, geom_bg_flip_h_);
    jkey(s, "geom_bg_flip_v"); jbool(s, geom_bg_flip_v_);
    jkey(s, "geom_track_count"); jnum(s, geom_track_count_);
    jkey(s, "geom_track_sel"); jnum(s, geom_track_sel_);
    jkey(s, "geom_slider_on"); jbool(s, geom_slider_on_);
    jkey(s, "geom_slider"); s.push_back('[');
    jdbl(s, geom_slider_min_, 17); s.push_back(',');
    jdbl(s, geom_slider_max_, 17); s.push_back(',');
    jdbl(s, geom_slider_value_, 17); s.push_back(',');
    jdbl(s, geom_slider_step_, 17); s.push_back(']');
    jkey(s, "geom_anim_active"); jbool(s, geom_anim_active_);
    jkey(s, "geom_anim_paused"); jbool(s, geom_anim_paused_);
    jkey(s, "geom_anim_loop"); jbool(s, geom_anim_loop_);
    jkey(s, "geom_anim_speed"); jnum(s, geom_anim_speed_);
    jkey(s, "geom_anim"); s.push_back('[');
    jnum(s, geom_anim_shape_); s.push_back(',');
    jnum(s, geom_anim_steps_); s.push_back(',');
    jnum(s, geom_anim_frame_); s.push_back(',');
    jdbl(s, geom_anim_dx_, 17); s.push_back(',');
    jdbl(s, geom_anim_dy_, 17); s.push_back(']');
    jkey(s, "geom_message"); jesc(s, geom_message_);
    jkey(s, "db_tab"); jnum(s, db_tab_);
    jkey(s, "db_z"); jnum(s, db_z_);
    jkey(s, "db_const_sel"); jnum(s, db_const_sel_);
    jkey(s, "db_message"); jesc(s, db_message_);
    jkey(s, "prob_type"); jnum(s, prob_type_);
    jkey(s, "prob_tab"); jnum(s, prob_tab_);
    jkey(s, "prob_trials"); jnum(s, prob_trials_);
    jkey(s, "prob_message"); jesc(s, prob_message_);
    jkey(s, "prob_params"); s.push_back('[');
    jdbl(s, prob_params_[0], 17); s.push_back(',');
    jdbl(s, prob_params_[1], 17); s.push_back(',');
    jdbl(s, prob_params_[2], 17); s.push_back(']');
    jkey(s, "prob_seed"); jnum(s, prob_seed_);
    jkey(s, "prob_refresh"); jnum(s, prob_refresh_);
    jkey(s, "prob_bins"); jnum(s, prob_type_ == 0 ? 2 :
        prob_type_ == 1 ? std::clamp(int(prob_params_[1]), 2, 12) :
        prob_type_ == 2 ? std::clamp(int(prob_params_[1]), 3, 12) :
        prob_type_ == 3 ? std::clamp(int(prob_params_[1]), 2, 8) :
        prob_type_ == 4 ? 4 : std::clamp(int(prob_params_[2]), 2, 12));
    jkey(s, "prob_counts"); s.push_back('[');
    for (int i = 0; i < 12; ++i) {
        if (i) s.push_back(',');
        jnum(s, prob_counts_[static_cast<std::size_t>(i)]);
    }
    s.push_back(']');
    jkey(s, "econ_tab"); jnum(s, econ_tab_);
    jkey(s, "econ_mode"); jnum(s, econ_mode_);
    jkey(s, "econ_samples"); jnum(s, econ_samples_);
    jkey(s, "econ_message"); jesc(s, econ_message_);
    jkey(s, "exam_mode"); jesc(s, exam_mode_);
    jkey(s, "exam_mode_selected"); jnum(s, exam_mode_selected_);
    jkey(s, "unit_cat"); jnum(s, unit_cat_);
    jkey(s, "unit_from"); jnum(s, unit_from_);
    jkey(s, "unit_to"); jnum(s, unit_to_);
    jkey(s, "unit_entry"); jesc(s, unit_entry_);
    jkey(s, "unit_result"); jesc(s, unit_result_);
    jkey(s, "vector_result"); jesc(s, vector_result_);
    jkey(s, "stats_list_count"); jnum(s, kStatsListCount);
    jkey(s, "stats_list_max"); jnum(s, kStatsListMax);
    jkey(s, "stats_total_value_budget"); jnum(s, kStatsTotalValueBudget);
    jkey(s, "stats_row"); jnum(s, stats_row_);
    jkey(s, "stats_list_page"); jnum(s, stats_page_for_list(stats_list_));
    jkey(s, "stats_view_start"); jnum(s, stats_page_start(stats_page_for_list(stats_list_)));
    jkey(s, "stats_x_list"); jnum(s, stats_x_list_);
    jkey(s, "stats_y_list"); jnum(s, stats_y_list_);
    jkey(s, "stats_selected_subname");
    jesc(s, stats_subnames_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(stats_list_)]);
    jkey(s, "stats_selected_color");
    jnum(s, stats_list_colors_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(stats_list_)]);
    jkey(s, "stats_list_sizes"); s.push_back('[');
    for (int i = 0; i < kStatsListCount; ++i) {
        if (i) s.push_back(',');
        jnum(s, stats_list_size(i));
    }
    s.push_back(']');
    jkey(s, "stats_subnames_all"); s.push_back('[');
    for (int i = 0; i < kStatsListCount; ++i) {
        if (i) s.push_back(',');
        jesc(s, stats_subnames_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(i)]);
    }
    s.push_back(']');
    jkey(s, "stats_colors_all"); s.push_back('[');
    for (int i = 0; i < kStatsListCount; ++i) {
        if (i) s.push_back(',');
        jnum(s, stats_list_colors_[static_cast<std::size_t>(stats_list_file_)][static_cast<std::size_t>(i)]);
    }
    s.push_back(']');
    jkey(s, "db_search"); jesc(s, db_search_);
    jkey(s, "db_category"); jesc(s, db_category_);
    jkey(s, "db_series"); jesc(s, db_series_);
    jkey(s, "db_zoom"); jnum(s, db_zoom_);
    jkey(s, "db_bracket"); jbool(s, db_bracket_);
    {
        const auto *dbJsonCur = find_element(db_z_);
        int dbShells[7] = {};
        const int dbShellCount = dbJsonCur ? element_shell_counts(dbJsonCur->z, dbShells) : 0;
        const std::string dbCfg = dbJsonCur ? element_electron_configuration(dbJsonCur->z) : std::string();
        jkey(s, "db_electron_config"); jesc(s, dbCfg);
        jkey(s, "db_shells"); s.push_back('[');
        for (int i = 0; i < dbShellCount; ++i) {
            if (i) s.push_back(',');
            jnum(s, dbShells[i]);
        }
        s.push_back(']');
    }
    jkey(s, "db_weight_count"); jnum(s, db_weight_override_count_);
    jkey(s, "db_const_count"); jnum(s, db_const_override_count_);
    jkey(s, "db_drawer_sel"); jnum(s, db_drawer_sel_);
    jkey(s, "db_drawer_count"); jnum(s, db_drawer_count_);
    jkey(s, "db_drawer"); s.push_back('[');
    for (int i = 0; i < db_drawer_count_; ++i) {
        if (i) s.push_back(',');
        jnum(s, db_drawer_[static_cast<std::size_t>(i)]);
    }
    s.push_back(']');
    jkey(s, "db_weight_overrides"); s.push_back('[');
    for (int i = 0; i < db_weight_override_count_; ++i) {
        if (i) s.push_back(',');
        const auto &o = db_weight_overrides_[static_cast<std::size_t>(i)];
        s.push_back('['); jnum(s, o.index); s.push_back(','); jdbl(s, o.value, 17); s.push_back(']');
    }
    s.push_back(']');
    jkey(s, "db_const_overrides"); s.push_back('[');
    for (int i = 0; i < db_const_override_count_; ++i) {
        if (i) s.push_back(',');
        const auto &o = db_const_overrides_[static_cast<std::size_t>(i)];
        s.push_back('['); jnum(s, o.index); s.push_back(','); jdbl(s, o.value, 17); s.push_back(']');
    }
    s.push_back(']');
    jkey(s, "geom_tracks"); s.push_back('[');
    for (int i = 0; i < geom_track_count_; ++i) {
        if (i) s.push_back(',');
        const auto &t = geom_tracks_[static_cast<std::size_t>(i)];
        s.push_back('['); jnum(s, t.shape); s.push_back(','); jnum(s, t.keyCount); s.push_back(',');
        jdbl(s, t.curDx, 8); s.push_back(','); jdbl(s, t.curDy, 8); s.push_back(']');
    }
    s.push_back(']');
    jkey(s, "geom_track_easing"); s.push_back('[');
    for (int i = 0; i < geom_track_count_; ++i) {
        if (i) s.push_back(',');
        jnum(s, geom_tracks_[static_cast<std::size_t>(i)].easing);
    }
    s.push_back(']');
    jkey(s, "geom_keyframes"); s.push_back('[');
    for (int i = 0; i < geom_track_count_; ++i) {
        if (i) s.push_back(',');
        const auto &t = geom_tracks_[static_cast<std::size_t>(i)];
        s.push_back('[');
        for (int k = 0; k < t.keyCount; ++k) {
            if (k) s.push_back(',');
            const auto &key = t.keys[static_cast<std::size_t>(k)];
            s.push_back('['); jnum(s, key.frame); s.push_back(',');
            jdbl(s, key.dx, 8); s.push_back(','); jdbl(s, key.dy, 8); s.push_back(']');
        }
        s.push_back(']');
    }
    s.push_back(']');
    s.push_back('}');
    return s;
}
} // namespace pc
