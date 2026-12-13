#include "pc/ui.hpp"
#include "pc/math_layout.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cctype>
#include <sstream>
namespace pc {
namespace {
constexpr const char *function_catalog[] = {
    "sin(", "cos(", "tan(", "asin(",  "acos(", "atan(", "sqrt(",  "root(",  "ln(",
    "log(", "exp(", "abs(", "sinh(",  "cosh(", "tanh(", "asinh(", "acosh(", "atanh(",
    "ncr(", "npr(", "mod(", "round(", "floor(", "ceil(", "deg(",  "rad(",  "!",      "%",      ","};
constexpr int catalog_count = sizeof(function_catalog) / sizeof(function_catalog[0]);
const char *catalog_group(int i) {
    if (i < 6) return "TRIG";
    if (i < 12) return "FUNCTIONS";
    if (i < 18) return "HYPERBOLIC";
    if (i < 20) return "PROBABILITY";
    if (i < 24) return "ARITHMETIC";
    if (i < 26) return "CONVERSION";
    return "SYMBOLS";
}
const char *page_name(Page p) {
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
    default:
        return "diagnostics";
    }
}
// Casio fx-CG100-style display titles; page_name() above stays the stable JSON id.
const char *title_name(Page p) {
    switch (p) {
    case Page::Home: return "RUN-MAT";
    case Page::Graph: return "GRAPH";
    case Page::Table: return "TABLE";
    case Page::Settings: return "SETUP";
    case Page::Keyboard: return "KEY TEST";
    case Page::Apps: return "MAIN MENU";
    case Page::History: return "HISTORY";
    case Page::Functions: return "CATALOG";
    case Page::Equations: return "EQUATION SOLVER";
    case Page::Matrices: return "MATRIX";
    case Page::Statistics: return "STATISTICS";
    case Page::Tools: return "TOOLS";
    case Page::Variables: return "MEMORY";
    case Page::Camera: return "CAMERA";
    case Page::Photos: return "PHOTOS";
    default: return "SYSTEM";
    }
}
std::string quote(std::string_view s) {
    std::string r = "\"";
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') {
            r += '\\';
            r += char(c);
        } else if (c == '\n')
            r += "\\n";
        else if (c < 32)
            r += ' ';
        else
            r += char(c);
    }
    return r + '"';
}
} // namespace
bool Application::set_expression(std::string_view s) {
    if (s.size() > 256)
        return false;
    if (s != expr_) remember_edit();
    expr_ = s;
    cursor_ = expr_.size();
    anchor_ = cursor_;
    message_.clear();
    result_.clear();
    return true;
}
bool Application::insert(std::string_view s) {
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
        if (e.type == KeyType::Long && e.key == 2) page_ = Page::Home;
        return;
    }
    if (e.type == KeyType::Long && e.key == 2) {
        photo_delete_pending_ = false; photo_delete_id_ = 0;
        clear_photo_preview();
        page_ = Page::Apps;
        return;
    }
    if (e.type == KeyType::Release || e.type == KeyType::Long)
        return;
    if (e.key == 1 && (shift_ || e.shift)) {
        clear_photo_preview();
        if (page_ != Page::Tools) tools_origin_ = page_;
        page_ = Page::Tools; tool_field_ = -1; tool_selected_ = 0;
        shift_ = alpha_ = false; return;
    }
    if (power_.state() != PowerState::Active && power_.transition(PowerState::Active) != Status::Ok)
        return;
    const auto &k = keymap_[e.key];
    std::string a = (alpha_ || (e.alpha && e.key!=1)) ? k.alpha : (shift_ || e.shift) ? k.shifted : k.action;
    if (page_ != Page::Settings || (a != ":EQUALS" && a != ":OK")) exam_armed_ = false;
    if (e.type == KeyType::Repeat && a.size() && a[0] == ':' && a != ":BACK" && a != ":LEFT" &&
        a != ":RIGHT" && a != ":UP" && a != ":DOWN")
        return;
    if (a == ":SHIFT") {
        if (photo_delete_pending_) {photo_delete_pending_ = false;photo_delete_id_ = 0;message_ = "Photo deletion cancelled";}
        shift_ = !shift_;
        return;
    }
    if (a == ":ALPHA") {
        if (photo_delete_pending_) {photo_delete_pending_ = false;photo_delete_id_ = 0;message_ = "Photo deletion cancelled";}
        alpha_ = !alpha_;
        return;
    }
    bool selecting=shift_ || e.shift;
    shift_ = alpha_ = false;
    if (a == ":HOME" && page_ == Page::Home) { page_ = Page::Apps; return; }
    if(page_==Page::Home && selecting && (a==":LEFT" || a==":RIGHT")) {edit(a==":LEFT"?"select-left":"select-right");return;}
    if (context_key(a)) return;
    if (page_ == Page::Apps) {
        // Main Menu tiles fill column-major (4 rows x 3 cols): UP/DOWN step
        // within a column, LEFT/RIGHT jump a whole column.
        if (a == ":UP")
            app_selected_ = (app_selected_ + 11) % 12;
        else if (a == ":DOWN")
            app_selected_ = (app_selected_ + 1) % 12;
        else if (a == ":LEFT")
            app_selected_ = (app_selected_ + 8) % 12;
        else if (a == ":RIGHT")
            app_selected_ = (app_selected_ + 4) % 12;
        else if ((a == ":EQUALS" || a == ":OK")) {
            const Page pages[] = {Page::Home,       Page::Graph,     Page::History,
                                  Page::Functions,  Page::Equations, Page::Matrices,
                                  Page::Statistics, Page::Settings,  Page::Keyboard,
                                  Page::Diagnostics, Page::Camera, Page::Photos};
            app_selected_ = std::clamp(app_selected_, 0, 11);
            page_ = pages[app_selected_];
            photo_delete_pending_ = false;
            photo_delete_id_ = 0;
        } else if (a == ":HOME")
            page_ = Page::Home;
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
        if (a == ":UP")
            function_selected_ = (function_selected_ + catalog_count - 1) % catalog_count;
        else if (a == ":DOWN")
            function_selected_ = (function_selected_ + 1) % catalog_count;
        else if ((a == ":EQUALS" || a == ":OK")) {
            insert(function_catalog[function_selected_]);
            page_ = Page::Home;
        } else if (a == ":HOME") page_ = Page::Home;
        else if (a == ":BACK") function_query_.clear();
        else if (a.size() == 1 && std::isalpha(static_cast<unsigned char>(a[0]))) {
            function_query_ += char(std::tolower(static_cast<unsigned char>(a[0])));
            bool found = false;
            for (int i=0;i<catalog_count;++i) if (std::string(function_catalog[i]).find(function_query_) == 0) { function_selected_=i; found=true; break; }
            if (!found) function_query_.clear();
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
            } else if (page_ == Page::Statistics)
                command("data add " + expr_);
            else
                pending_job_="root -10 10 " + expr_;
            return;
        }
        if (a == ":EXACT") {
            if (page_ == Page::Matrices)
                pending_job_="matrix inverse";
            else if (page_ == Page::Statistics)
                pending_job_="stats";
            else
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
        graph_selected_ = (graph_selected_ + 1) % 4;
        function_ = functions_[graph_selected_];
        set_expression(function_);
        return;
    }
    if (page_ == Page::Graph && a == ":EXACT") {
        visible_[graph_selected_] = !visible_[graph_selected_];
        return;
    }
    if (page_ == Page::Graph && trace_mode_ && (a == ":LEFT" || a == ":RIGHT")) {
        trace_x_ += (viewport_.xmax-viewport_.xmin)/100 * (a == ":LEFT" ? -1 : 1);
        command("trace " + format_number(trace_x_,17)); return;
    }
    if (page_ == Page::Table) {
        if (a == ":UP") { if (table_offset_ > 0) --table_offset_; }
        else if (a == ":DOWN") ++table_offset_;
        else if (a == ":GRAPH" || a == ":BACK" || a == ":EQUALS" || a == ":OK") page_ = Page::Graph;
        else if (a == ":HOME") page_ = Page::Home;
        else if (a == ":APPS") page_ = Page::Apps;
        return;
    }
    graph_dirty_ = true;
    if ((a == ":EQUALS" || a == ":OK")) {
        if (page_ == Page::Graph) {
            function_ = expr_.empty() ? "sin(x)" : expr_;
            functions_[graph_selected_] = function_;
        } else
            calculate();
    } else if (a == ":HOME")
        page_ = Page::Home;
    else if (a == ":APPS")
        page_ = Page::Apps;
    else if (a == ":HISTORY")
        page_ = Page::History;
    else if (a == ":GRAPH") {
        if (page_ == Page::Graph) {
            if (!table_spec_set_) sync_table_from_viewport();
            page_ = Page::Table;
        } else {
            function_ = expr_.empty() ? "sin(x)" : expr_;
            functions_[graph_selected_] = function_;
            page_ = Page::Graph;
        }
    } else if (a == ":SETTINGS")
        page_ = Page::Settings;
    else if (a == ":POWER")
        page_ = Page::Diagnostics;
    else if (a == ":BACK" || a == ":DELETE") {
        edit("back");
    } else if (a == ":CLEAR") {
        expr_.clear();
        cursor_ = 0;
        anchor_ = 0;
        result_.clear();
        message_.clear();
    } else if (a == ":EXACT")
        command("toggle exact");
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
    if (cmd == "camera" || cmd == "photos") {
        clear_photo_preview();
        page_ = cmd == "camera" ? Page::Camera : Page::Photos;
        photo_delete_pending_ = false;
        photo_delete_id_ = 0;
        return Status::Ok;
    }
    if (cmd == "variables") { page_ = Page::Variables; return Status::Ok; }
    if (cmd == "tools") { if(page_!=Page::Tools)tools_origin_=page_; page_=Page::Tools; tool_field_=-1; tool_selected_=0; return Status::Ok; }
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
        std::istringstream in{std::string(cmd.substr(10))};
        double a, b, c;
        if (!(in >> a >> b >> c))
            return Status::Invalid;
        auto r = solve_quadratic(a, b, c);
        equation_result_=r;solution_selected_=0;
        tool_output_ = r.ok ? "" : "";
        for (int i = 0; r.ok && i < r.count; ++i)
            tool_output_ +=
                "X" + std::to_string(i + 1) + " = " + format_number(r.roots[i].real()) +
                (r.roots[i].imag() == 0 ? "" : " + (" + format_number(r.roots[i].imag()) + ")*i") +
                "\n";
        tool_conditions_ = r.message;
        if (!r.ok)
            tool_output_ = r.message;
        page_ = Page::Equations;
        return r.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 8) == "minimum " || cmd.substr(0, 8) == "maximum ") {
        std::istringstream in{std::string(cmd.substr(8))};
        double a, b;
        std::string expression;
        if (!(in >> a >> b))
            return Status::Invalid;
        std::getline(in, expression);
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
    if (cmd.substr(0, 6) == "table ") {
        std::istringstream in{std::string(cmd.substr(6))};
        double x, step;
        int n;
        if (!(in >> x >> step >> n) || !std::isfinite(x) || !std::isfinite(step) || n < 1 || n > 12)
            return Status::Invalid;
        table_start_ = x; table_step_ = step; table_rows_ = n;
        table_offset_ = 0; table_spec_set_ = true;
        tool_output_.clear();
        auto env = env_;
        for (int i = 0; i < n; ++i) {
            env.x = x + i * step;
            auto r = calc_.evaluate(functions_[graph_selected_], env);
            tool_output_ += format_number(env.x, 6) + " : " +
                            (r ? format_number(r.value, 8) : math_error_name(r.error)) + "\n";
        }
        tool_conditions_ = "Graph & Table values; GRAPH key returns to graph";
        page_ = Page::Table;
        return Status::Ok;
    }
    if (cmd == "equations" || cmd == "matrices" || cmd == "statistics") {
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
            tool_output_ = s.ok ? s.expression : s.error;
            tool_conditions_ = s.conditions;
            return s.ok ? Status::Ok : Status::Invalid;
        }
    }
    if (cmd.substr(0, 5) == "root " || cmd.substr(0, 9) == "integral " ||
        cmd.substr(0, 11) == "derivative ") {
        std::istringstream in{std::string(cmd)};
        std::string op, expression;
        double a, b = 0;
        in >> op;
        if (!(in >> a))
            return Status::Invalid;
        if (op != "derivative" && !(in >> b))
            return Status::Invalid;
        std::getline(in, expression);
        AnalysisResult result = op == "root"       ? find_root(expression, a, b, env_)
                                : op == "integral" ? numerical_integral(expression, a, b, env_)
                                                   : numerical_derivative(expression, a, env_);
        tool_output_ =
            result.ok ? format_number(result.value, precision_, number_format_) : result.message;
        if(result.ok && op=="root") {equation_result_={};equation_result_.ok=true;equation_result_.count=1;equation_result_.roots[0]=result.value;solution_selected_=0;}
        tool_conditions_ = result.message + " / evaluations " + std::to_string(result.evaluations) +
                           " / estimate " + format_number(result.error, 5);
        page_ = Page::Equations;
        return result.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 9) == "function ") {
        std::istringstream in{std::string(cmd.substr(9))};
        int n;
        if (!(in >> n) || n < 1 || n > 4)
            return Status::Invalid;
        std::string expression;
        std::getline(in, expression);
        if (!expression.empty() && expression[0] == ' ')
            expression.erase(0, 1);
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
        std::istringstream in{std::string(cmd.substr(5))};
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
        std::istringstream in{std::string(cmd.substr(9))};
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
        std::istringstream in{std::string(cmd.substr(6))};
        if (!(in >> trace_x_) || !std::isfinite(trace_x_) || std::abs(trace_x_) > 1e9)
            return Status::Invalid;
        auto e = env_;
        e.x = trace_x_;
        auto r = calc_.evaluate(functions_[graph_selected_], e);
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
        std::istringstream in{std::string(op)};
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
        std::istringstream in{std::string(cmd.substr(remove?12:9))};
        unsigned index; double value=0;
        if(!(in>>index) || index<1 || index>stats_count_ || (!remove && (!(in>>value)||!std::isfinite(value)))) return Status::Invalid;
        if(remove) {for(unsigned i=index;i<stats_count_;++i)stats_data_[i-1]=stats_data_[i];stats_data_[--stats_count_]=0;}
        else stats_data_[index-1]=value;
        tool_output_="Dataset updated";return Status::Ok;
    }
    if (cmd.substr(0, 9) == "data add ") {
        if (stats_count_ == 256)
            return Status::Blocked;
        auto r = calc_.evaluate(cmd.substr(9), env_);
        if (!r)
            return Status::Invalid;
        stats_data_[stats_count_++] = r.value;
        tool_output_ = "Added " + format_number(r.value);
        page_ = Page::Statistics;
        return Status::Ok;
    }
    if (cmd == "data clear confirm") {
        stats_count_ = 0;
        tool_output_.clear();
        return Status::Ok;
    }
    if (cmd == "stats") {
        double sum = 0, sumsq = 0;
        for (unsigned i = 0; i < stats_count_; ++i) {
            sum += stats_data_[i];
            sumsq += stats_data_[i] * stats_data_[i];
        }
        auto s = statistics(stats_data_.data(), stats_count_);
        page_ = Page::Statistics;
        tool_output_ = s.ok ? "MEAN " + format_number(s.mean) + "\nMEDIAN " +
                                  format_number(s.median) + "\nSAMPLE VAR " +
                                  format_number(s.sample_variance) + "\nPOP VAR " +
                                  format_number(s.population_variance) + "\nQ1 " +
                                  format_number(s.q1) + "  Q3 " + format_number(s.q3) + "\nMIN " + format_number(s.min) + "  MAX " + format_number(s.max) + "\nSAMPLE SD " + format_number(std::sqrt(s.sample_variance)) + "\nPOP SD " + format_number(std::sqrt(s.population_variance)) + "\nN " + std::to_string(stats_count_) + "  SUM " + format_number(sum) + "  SUMSQ " + format_number(sumsq)
                            : s.error;
        tool_conditions_ = "Welford variance; quartiles exclude odd median";
        return s.ok ? Status::Ok : Status::Invalid;
    }
    if (cmd == "apps") {
        page_ = Page::Apps;
        return Status::Ok;
    }
    if (cmd == "history") {
        page_ = Page::History;
        return Status::Ok;
    }
    if (cmd == "functions") {
        page_ = Page::Functions;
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
        std::istringstream in(std::string(cmd.substr(10)));
        int n;
        std::string tail;
        if (!(in >> n) || n < 1 || n > 17 || (in >> tail))
            return Status::Invalid;
        precision_ = n;
        return Status::Ok;
    }
    if (cmd.substr(0, 7) == "format ") {
        auto v = cmd.substr(7);
        if (v != "general" && v != "scientific" && v != "engineering")
            return Status::Invalid;
        number_format_ = v == "general"      ? NumberFormat::General
                         : v == "scientific" ? NumberFormat::Scientific
                                             : NumberFormat::Engineering;
        return Status::Ok;
    }
    if (cmd.substr(0,10)=="store ans " && cmd.size()==11 && cmd[10]>='A' && cmd[10]<='Z') {store_answer(cmd[10]-'A');return Status::Ok;}
    if (cmd.substr(0, 6) == "store ") {
        std::istringstream in(std::string(cmd.substr(6)));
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
    if (cmd.substr(0, 6) == "graph ") {
        if (!set_expression(cmd.substr(6)))
            return Status::Invalid;
        function_ = expr_;
        functions_[graph_selected_] = function_;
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
        page_ = Page::Settings;
        return Status::Ok;
    }
    if (cmd == "keyboard") {
        page_ = Page::Keyboard;
        return Status::Ok;
    }
    if (cmd == "diagnostics") {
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
    if (cmd == "status")
        return Status::Ok;
    if (cmd == "exam") {
        restricted_ = true;
        exam_guard_ = true;
        exam_requested_ = true;
        exam_armed_ = false;
        exact_mode_ = false;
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
        store_pending_=clear_pending_=trace_mode_=false;tool_field_=-1;page_=Page::Home;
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
        stats_data_ = {};
        stats_count_ = 0;
        matrix_ = Matrix(2, 2);
        matrix_operand_=Matrix(2,2);equation_result_={};
        tool_output_.clear();
        tool_conditions_.clear();
        expr_.clear();
        cursor_ = 0;
        anchor_ = 0;
        result_.clear();
        shift_ = alpha_ = false;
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
        std::istringstream in(std::string(cmd.substr(5)));
        double n;
        return in >> n && viewport_.zoom(n) ? Status::Ok : Status::Invalid;
    }
    if (cmd.substr(0, 4) == "pan ") {
        graph_dirty_ = true;
        std::istringstream in(std::string(cmd.substr(4)));
        double x, y;
        return in >> x >> y && viewport_.pan(x, y) ? Status::Ok : Status::Invalid;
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
    table_offset_ = 0;
    table_spec_set_ = false;
}
void Application::render(Framebuffer &f) {
    auto start = std::chrono::steady_clock::now();
    if (!f.ready())
        return;
    f.logical_size(854, 480);
    constexpr uint16_t bg = 0xef7d, ink = 0x10e5, accent = 0x25b8, muted = 0x5b4e, white = 0xffff;
    if (power_.state() != PowerState::Active) {
        f.clear(0);
        f.text(30, 200, "HOST POWER STATE / NO HARDWARE TRANSITION", white, 2);
        return;
    }
    f.clear(bg);
    f.rect(0, 0, 854, 34, ink);
    f.text(16, 9, "pop!calc", white, 2);
    f.text(340, 9, env_.gradian ? "GRA" : env_.degrees ? "DEG" : "RAD", white, 2);
    if (exam_confirmed_)
        f.text(430, 9, "EXAM LOCK", white, 2);
    else if (restricted_)
        f.text(430, 9, "RESTRICTED", white, 2);
    if (shift_ || alpha_)
        f.text(267, 9, shift_ ? "SHIFT" : "ALPHA", white, 2);
    f.text(600, 9, "BAT --  OFFLINE", white, 2);
    f.text(20, 50, title_name(page_), accent, 3);
    if (page_ == Page::Tools || page_ == Page::Variables) {
        render_context(f);
    } else if (page_ == Page::Home) {
        auto view = expr_.empty() ? std::string("ENTER AN EXPRESSION")
                                  : expr_.substr(cursor_ > 40 ? cursor_ - 40 : 0, 80);
        if (ast_source_ != expr_) {
            ast_.parse(expr_);
            ast_source_ = expr_;
        }
        MathLayout layout(ast_);
        auto box = layout.measure(2);
        if (ast_.root >= 0 && box.width <= 750 && box.ascent + box.descent <= 100)
            layout.draw(f, 24, 100 + box.ascent / 2, 2, ink, cursor_,anchor_);
        else {
            auto offset=cursor_>40?cursor_-40:0;
            auto left=std::max(offset,std::min(cursor_,anchor_)),right=std::min(offset+41,std::max(cursor_,anchor_));
            if(right>left)f.rect(24+int(left-offset)*18,94,int(right-left)*18,25,0xcebb);
            f.text(24, 96, view.substr(0, 41), ink, 3, false);
            int cx = 24 + int(cursor_ > 40 ? 40 : cursor_) * 18;
            f.line(cx, 119, cx, 124, accent);
        }
        f.line(24, 181, 776, 181, muted);
        f.text(24, 196, "= " + result_.substr(0, 39), accent, 3, false);
        f.text(24, 239, message_.substr(0, 62), muted, 2, false);
        f.text(20, 275, "HISTORY", muted, 2);
        auto begin = history_count_ > 4 ? history_count_ - 4 : 0;
        int y = 305;
        for (auto i = begin; i < history_count_; ++i) {
            f.text(20, y, history_[i].expression.substr(0, 36) + " = " + history_[i].result, ink,
                   2);
            y += 28;
        }
    } else if (page_ == Page::Apps) {
        const char *names[] = {
            "RUN-MAT", "GRAPH/TABLE", "HISTORY", "CATALOG",
            "EQUATION", "MATRIX", "STATISTICS", "SETUP",
            "KEY TEST", "SYSTEM", "CAMERA", "PHOTOS"};
        app_selected_ = std::clamp(app_selected_, 0, 11);
        // Tiles fill column-major (4 rows x 3 cols), matching key navigation.
        for (int i = 0; i < 12; ++i) {
            const int x = 24 + (i / 4) * 256, y = 84 + (i % 4) * 80;
            if (i == app_selected_)
                f.rect(x - 4, y - 6, 244, 62, 0xdedb);
            f.text(x + 10, y + 12, names[i], i == app_selected_ ? accent : ink, 2, false);
            f.text(x + 10, y + 40, std::to_string(i + 1), muted, 1, false);
        }
        f.text(24, 414, "ARROWS SELECT / OK OPEN / HOME = RUN-MAT", muted, 1, false);
    } else if (page_ == Page::Camera || page_ == Page::Photos) {
        if (restricted_) {
            f.text(24, 112, "BLOCKED IN RESTRICTED MODE", ink, 2, false);
            f.text(24, 158, "CAMERA AND STORED PHOTOS ARE INACCESSIBLE", muted, 2, false);
            f.text(24, 410, "HOME RETURN / SHIFT+HOME APPS", muted, 1, false);
        } else if (page_ == Page::Camera) {
            f.text(24, 96, "LIVE PREVIEW AND SENSOR CAPTURE: UNAVAILABLE", muted, 2, false);
            f.text(24, 132, ("MOTION: " + camera_status_).substr(0, 61), accent, 2, false);
            const char *items[] = {"EXTEND CAMERA", "RETRACT CAMERA", "STOP MOTION",
                                   "CAPTURE / SENSOR HARDWARE UNAVAILABLE"};
            camera_selected_ = std::clamp(camera_selected_, 0, 3);
            for (int i = 0; i < 4; ++i) {
                const int y = 190 + i * 40;
                if (i == camera_selected_) f.rect(18, y - 6, 760, 32, 0xdedb);
                f.text(28, y, items[i], i == camera_selected_ ? accent : ink, 2, false);
            }
            f.text(24, 365, "NO SYNTHETIC CAMERA IMAGE IS DISPLAYED", muted, 1, false);
            f.text(24, 394, message_.substr(0, 95), muted, 1, false);
            f.text(24, 422, "UP/DOWN CHOOSE / = REQUEST / AC STOP / HOME RETURN", muted, 1, false);
        } else if (photo_viewing_ && photo_preview_ && photo_preview_->pixels) {
            const auto &image = *photo_preview_;
            // Fit inside the same logical canvas at every display resolution.
            // Integer destination boundaries partition the image without holes.
            constexpr int left = 24, top = 92, box_width = 752, box_height = 288;
            // The supported screens have slightly different aspect ratios.
            // Compensate for logical-to-physical scaling so photos are not
            // stretched when the surrounding UI uses its 800 x 480 canvas.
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
            f.blit_rgb565(image.pixels.get(), image.pixel_count, image.width,
                          image.height, x, y, width, height);
            std::string name = "PHOTO ID " + std::to_string(photo_preview_id_);
            const auto count = std::min(photo_catalog_.count, photo_catalog_.entries.size());
            for (std::size_t i = 0; i < count; ++i)
                if (photo_catalog_.entries[i].id == photo_preview_id_) name = photo_catalog_.entries[i].name;
            for (char &c : name) if (static_cast<unsigned char>(c) < 32 || static_cast<unsigned char>(c) >= 127) c = '?';
            f.text(24, 389, name.substr(0, 100), ink, 1, false);
            f.text(24, 405, "SOURCE " + std::to_string(image.source_width) + " X " + std::to_string(image.source_height) +
                " / PREVIEW " + std::to_string(image.width) + " X " + std::to_string(image.height), muted, 1, false);
            f.text(24, 422, photo_status_.substr(0, 100), accent, 1, false);
            f.text(24, 439, "BACK / EXACT CATALOG / UP DOWN SELECT / HOME RETURN", muted, 1, false);
        } else {
            const auto count = std::min(photo_catalog_.count, photo_catalog_.entries.size());
            if (count) photo_selected_ = std::min(photo_selected_, count - 1);
            else photo_selected_ = 0;
            f.text(24, 93, "FILE CATALOG / EXACT VIEW / = VERIFY", muted, 2, false);
            f.text(24, 122, "FILES " + std::to_string(count) + "/" + std::to_string(photo_capacity_.max_files) +
                "   BYTES " + std::to_string(photo_capacity_.used_bytes) + "/" + std::to_string(photo_capacity_.capacity_bytes), muted, 1, false);
            if (!count) f.text(24, 182, "NO CATALOG ENTRIES / AC REFRESH", ink, 2, false);
            const auto begin = photo_selected_ > 2 ? photo_selected_ - 2 : 0;
            for (auto i = begin; i < count && i < begin + 5; ++i) {
                const auto &photo = photo_catalog_.entries[i];
                const int y = 160 + int(i - begin) * 44;
                if (i == photo_selected_) f.rect(18, y - 5, 760, 38, 0xdedb);
                auto name = photo.name.substr(0, 44);
                for (char &c : name) if (static_cast<unsigned char>(c) < 32 || static_cast<unsigned char>(c) >= 127) c = '?';
                f.text(28, y, std::to_string(i + 1) + ". " + name, i == photo_selected_ ? accent : ink, 2, false);
                f.text(44, y + 19, std::to_string(photo.width) + " X " + std::to_string(photo.height) +
                    " / " + std::to_string(photo.bytes) + " BYTES / ID " + std::to_string(photo.id), muted, 1, false);
            }
            f.text(24, 392, ((photo_busy_ ? "BUSY / " : "") + photo_status_).substr(0, 61), accent, 2, false);
            f.text(24, 420, photo_delete_pending_ ? "DELETE SELECTED FILE? = CONFIRM / OTHER KEY CANCELS" :
                "UP/DOWN SELECT / EXACT VIEW / = VERIFY / DEL DELETE / AC REFRESH", muted, 1, false);
            f.text(24, 439, message_.substr(0, 100), muted, 1, false);
        }
    } else if (page_ == Page::History) {
        if (!history_count_)
            f.text(24, 105, "NO HISTORY YET", muted, 2);
        auto begin = history_selected_ > 4 ? history_selected_ - 4 : 0;
        for (auto i = begin; i < history_count_ && i < begin + 6; ++i) {
            int y = 100 + int(i - begin) * 48;
            if (i == history_selected_)
                f.rect(18, y - 6, 760, 38, 0xdedb);
            f.text(28, y, (history_[i].expression + " = " + history_[i].result).substr(0, 60), ink,
                   2, false);
        }
        f.text(24,420,message_.substr(0,90),accent,1,false);
    } else if (page_ == Page::Functions) {
        f.text(24, 90, std::string(catalog_group(function_selected_)) + "  ALPHA SEARCH " + function_query_ + " / OK INSERT", muted, 2);
        int begin = std::max(0, function_selected_ - 3);
        for (int i = begin; i < catalog_count && i < begin + 7; ++i) {
            int y = 130 + (i - begin) * 38;
            if (i == function_selected_)
                f.rect(20, y - 6, 756, 30, 0xdedb);
            f.text(30, y, function_catalog[i], ink, 2, false);
        }
    } else if (page_ == Page::Equations) {
        f.text(24, 95, "SOLVE f(x)=0 BELOW / SHIFT+ALPHA ALL TOOLS", muted, 2);
        if (ast_source_ != "tool:" + tool_output_) {
            ast_.parse(tool_output_);
            ast_source_ = "tool:" + tool_output_;
        }
        {
            MathLayout math(ast_);
            auto box = math.measure();
            if (ast_.root >= 0 && box.width < 740 && box.ascent + box.descent < 100)
                math.draw(f, 28, 140 + box.ascent, 2, ink);
            else
                f.text(24, 135, tool_output_.substr(0, 240), ink, 2);
        }
        f.text(24, 285, tool_conditions_.substr(0, 180), muted, 1);
        f.text(24,325,"SELECTED ROOT X"+std::to_string(solution_selected_+1)+" / TOOLS NEXT OR STORE",accent,1,false);
        f.text(24, 355,
               "STO: DERIVATIVE   GRAPH: INTEGRAL   EXACT: SIMPLIFY\n=: NUMERIC ROOT IN [-10,10] / "
               "NOT ALL ROOTS",
               muted, 1);
        f.text(24, 400, "ENTRY: " + expr_.substr(0, 58), accent, 2, false);
    } else if (page_ == Page::Matrices) {
        f.text(24, 72, "MAT A   (MAT B VIA SHIFT+ALPHA TOOLS)", muted, 2, false);
        for (int r = 0; r < matrix_.rows; ++r)
            for (int c = 0; c < matrix_.cols; ++c) {
                int scale = matrix_.cols <= 4 ? 2 : 1;
                int x = 24 + c * (matrix_.cols <= 4 ? 180 : 94),
                    y = 110 + r * (matrix_.rows <= 4 ? 48 : 30);
                if (r * matrix_.cols + c == matrix_cell_)
                    f.rect(x - 4, y - 4, 90, 25, 0xdedb);
                f.text(x, y, format_number(matrix_.at(r, c), 6).substr(0, 13), ink, scale, false);
            }
        f.text(24, 365, tool_output_.substr(0, 60), accent, 2, false);
        f.text(24, 400, "ENTRY " + expr_.substr(0, 28) + "   OK SAVE CELL / EXACT INVERSE", ink, 1,
               false);
    } else if (page_ == Page::Statistics) {
        f.text(24, 95, "LIST 1  DATA COUNT " + std::to_string(stats_count_) + " / 256", muted, 2);
        {
            std::string preview = "LIST1:";
            for (unsigned i = 0; i < stats_count_ && i < 6; ++i)
                preview += " " + format_number(stats_data_[i], 6);
            if (stats_count_ > 6) preview += " ...";
            f.text(24, 114, preview.substr(0, 72), ink, 1, false);
        }
        f.text(24, 130, tool_output_.substr(0,420), ink, 2);
        f.text(24, 335, tool_conditions_.substr(0, 100), muted, 1);
        f.text(24, 400, "ENTRY " + expr_.substr(0, 30) + "   OK ADD / EXACT 1VAR CALC", ink, 1,
               false);
    } else if (page_ == Page::Table) {
        f.text(540, 52, "GRAPH", muted, 2, false);
        f.text(636, 52, "| TABLE", accent, 2, false);
        std::array<int, 4> cols{};
        int ncols = 0;
        for (int i = 0; i < 4; ++i)
            if (!functions_[i].empty() && visible_[i]) cols[ncols++] = i;
        if (!ncols) {
            f.text(24, 130, "NO VISIBLE FUNCTIONS / GRAPH KEY TO EDIT", ink, 2, false);
        } else {
            f.text(30, 92, "x", ink, 2, false);
            for (int c = 0; c < ncols; ++c)
                f.text(190 + c * 160, 92, "Y" + std::to_string(cols[c] + 1), ink, 2, false);
            f.line(24, 116, 776, 116, muted);
            auto env = env_;
            for (int r = 0; r < table_rows_; ++r) {
                const int y = 126 + r * 27;
                const double x = table_start_ + (r + table_offset_) * table_step_;
                env.x = x;
                f.text(30, y, format_number(x, 6).substr(0, 12), ink, 2, false);
                for (int c = 0; c < ncols; ++c) {
                    auto v = calc_.evaluate(functions_[cols[c]], env);
                    f.text(190 + c * 160, y,
                           (v ? format_number(v.value, 8) : std::string("ERR")).substr(0, 13),
                           ink, 2, false);
                }
            }
            f.text(24, 428,
                   "START " + format_number(table_start_, 6) + " STEP " + format_number(table_step_, 6) +
                       " / UP DOWN SCROLL / GRAPH KEY = GRAPH",
                   muted, 1, false);
        }
    } else if (page_ == Page::Graph) {
        f.text(540, 52, "GRAPH", accent, 2, false);
        f.text(636, 52, "| TABLE", muted, 2, false);
        constexpr uint16_t colors[] = {0x25b8, 0xd263, 0x7292, 0x6485};
        for (int i = 0; i < 4; ++i)
            if (!functions_[i].empty())
                f.text(160 + i * 154, 54,
                       "Y" + std::to_string(i + 1) + (visible_[i] ? " " : " OFF ") +
                           functions_[i].substr(0, 9),
                       colors[i], 1, false);
        constexpr int x0 = 50, y0 = 85, w = 720, h = 335;
        f.rect(x0, y0, w, h, white);
        for (int i = 0; grid_ && i <= 10; ++i) {
            f.line(x0 + i * (w - 1) / 10, y0, x0 + i * (w - 1) / 10, y0 + h - 1, 0xdedb);
            f.line(x0, y0 + i * (h - 1) / 10, x0 + w - 1, y0 + i * (h - 1) / 10, 0xdedb);
        }
        auto mapx = [&](double x) {
            return x0 + int((x - viewport_.xmin) / (viewport_.xmax - viewport_.xmin) * (w - 1));
        };
        auto mapy = [&](double y) {
            return y0 + int((viewport_.ymax - y) / (viewport_.ymax - viewport_.ymin) * (h - 1));
        };
        if (viewport_.xmin <= 0 && viewport_.xmax >= 0)
            f.line(mapx(0), y0, mapx(0), y0 + h - 1, muted);
        if (viewport_.ymin <= 0 && viewport_.ymax >= 0)
            f.line(x0, mapy(0), x0 + w - 1, mapy(0), muted);
        int errors = 0;
        for (int curve = 0; curve < 4; ++curve) {
            if (functions_[curve].empty())
                continue;
            if (graph_dirty_ && !async_graph_)
                sample_graph_into(graph_cache_[curve],calc_,functions_[curve],env_,viewport_);
            if (!visible_[curve] || (async_graph_ && !graph_samples_ready_))
                continue;
            const auto &data = graph_cache_[curve];
            errors += data.errors;
            bool previous = false;
            int px = 0, py = 0;
            for (int i = 0; i < data.count; ++i) {
                auto &p = data.points[i];
                bool visible = p.valid && p.y >= viewport_.ymin && p.y <= viewport_.ymax;
                if (visible) {
                    int x = mapx(p.x), y = mapy(p.y);
                    if (previous && p.join)
                        f.line(px, py, x, y, colors[curve]);
                    else
                        f.pixel(x, y, colors[curve]);
                    px = x;
                    py = y;
                }
                previous = visible;
            }
        }
        if(!async_graph_)graph_dirty_ = false;
        if(async_graph_ && !graph_samples_ready_)f.text(70,100,graph_note_.substr(0,85),muted,1,false);
        f.text(50, 430,
               "X " + format_number(viewport_.xmin, 5) + " TO " + format_number(viewport_.xmax, 5) +
                   "  Y " + format_number(viewport_.ymin, 5) + " TO " +
                   format_number(viewport_.ymax, 5),
               muted, 2);
        if (errors)
            f.text(50, 405, "UNDEFINED SAMPLES: " + std::to_string(errors), ink, 1);
        f.text(100, 70,
               "SELECTED Y" + std::to_string(graph_selected_ + 1) +
                   "   STO NEXT / EXACT SHOW-HIDE   " + tool_output_.substr(0, 40),
               muted, 1, false);
    } else if (page_ == Page::Settings) {
        const std::string rows[] = {"ANGLE MODE " + std::string(env_.gradian ? "GRA" : env_.degrees ? "DEG" : "RAD"),
            "DISPLAY FORMAT " + std::string(number_format_==NumberFormat::General?"GENERAL":number_format_==NumberFormat::Scientific?"SCIENTIFIC":"ENGINEERING"), "SIG. FIGURES " + std::to_string(precision_),
            exam_guard_ ? "EXACT LOCKED" : "EXACT MODE " + std::string(exact_mode_ ? "ON" : "OFF"),
            "SAVE SESSION", "RESET ALL",
            exam_confirmed_ ? (exam_led_healthy_ ? "EXAM LOCK ACTIVE" : "EXAM LOCK / INDICATOR OFFLINE")
                            : exam_armed_ ? "CONFIRM EXAM LOCK" : "START EXAM LOCK"};
        for (int i=0;i<settings_count_;++i) {
            if (i==settings_selected_) f.rect(18,95+i*41,760,33,0xdedb);
            f.text(28,104+i*41,rows[i],ink,2,false);
        }
        f.text(24,400,"UP/DOWN SELECT / LEFT RIGHT CHANGE / = APPLY",muted,1);
        f.text(24,420,message_.substr(0,100),muted,1,false);
    } else if (page_ == Page::Keyboard) {
        f.text(20, 115,
               last_key_ < 0 ? "PRESS A PHYSICAL KEY"
                             : "LAST PHYSICAL KEY: SW" + std::to_string(last_key_ + 1),
               ink, 3);
        f.text(20, 175,
               "ROW " + std::to_string(last_key_ < 0 ? 0 : last_key_ / 7 + 1) + "  COLUMN " +
                   std::to_string(last_key_ < 0 ? 0 : last_key_ % 7 + 1),
               ink, 3);
        f.text(20, 245, "HOST EVENTS ARE SIMULATED\nTARGET SCANNER REQUIRES QUALIFIED MATRIX",
               muted, 2);
    } else {
        f.text(20, 110,
               "BATTERY MV: UNAVAILABLE\nCHARGER STATUS: UNAVAILABLE\nCHARGING: BLOCKED / JP1 "
               "OPEN\nCAMERA AND DISPLAY RAILS: BLOCKED\nC6 TRANSPORT: NOT CONNECTED\nPHYSICAL "
               "POWER TRANSITIONS: UNVERIFIED",
               ink, 2);
    }
    f.rect(0, 454, 854, 26, ink);
    f.text(12, 461, "MENU: HOME   APPS: SHIFT+HOME   TOOLS: SHIFT+ALPHA   HISTORY: SHIFT+ANS",
           white, 1);
    frame_ms_ =
        std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
}
std::string Application::json() const {
    std::string s =
        "{\"page\":" + quote(page_name(page_)) + ",\"expression\":" + quote(expr_) +
        ",\"result\":" + quote(result_) + ",\"message\":" + quote(message_) +
        ",\"degrees\":" + (env_.degrees ? "true" : "false") +
        ",\"gradian\":" + (env_.gradian ? "true" : "false") +
        ",\"restricted\":" + (restricted_ ? "true" : "false") +
        ",\"exam_confirmed\":" + (exam_confirmed_ ? "true" : "false") +
        ",\"exam_indicator_healthy\":" + (exam_led_healthy_ ? "true" : "false") +
        ",\"exact_mode\":" + (exact_mode_ ? "true" : "false") +
        ",\"precision\":" + std::to_string(precision_) + ",\"number_format\":" +
        quote(number_format_ == NumberFormat::General      ? "general"
              : number_format_ == NumberFormat::Scientific ? "scientific"
                                                           : "engineering") +
        ",\"shift\":" + (shift_ ? "true" : "false") + ",\"alpha\":" + (alpha_ ? "true" : "false") +
        ",\"app_selected\":" + std::to_string(app_selected_) + ",\"history_selected\":" + std::to_string(history_selected_) +
        ",\"function_selected\":" + std::to_string(function_selected_) + ",\"function_query\":" + quote(function_query_) +
        ",\"tool_selected\":" + std::to_string(tool_selected_) + ",\"tool_field\":" + std::to_string(tool_field_) + ",\"tool_entry\":" + quote(tool_entry_) +
        ",\"settings_selected\":" + std::to_string(settings_selected_) + ",\"variable_selected\":" + std::to_string(variable_selected_) +
        ",\"store_pending\":" + (store_pending_?"true":"false") + ",\"clear_pending\":" + (clear_pending_?"true":"false") +
        ",\"matrix_cell\":" + std::to_string(matrix_cell_) + ",\"matrix_rows\":" + std::to_string(matrix_.rows) + ",\"matrix_cols\":" + std::to_string(matrix_.cols) +
        ",\"stats_count\":" + std::to_string(stats_count_) +
        ",\"cursor\":" + std::to_string(cursor_) + ",\"anchor\":" + std::to_string(anchor_) +
        ",\"ast_nodes\":" + std::to_string(ast_.count) +
        ",\"ast_valid\":" + (ast_.root >= 0 ? "true" : "false") +
        ",\"evaluation_ms\":" + format_number(evaluation_ms_, 8) +
        ",\"tool_output\":" + quote(tool_output_) +
        ",\"tool_conditions\":" + quote(tool_conditions_) +
        ",\"table_start\":" + format_number(table_start_, 17) + ",\"table_step\":" +
        format_number(table_step_, 17) + ",\"table_rows\":" + std::to_string(table_rows_) +
        ",\"graph_selected\":" + std::to_string(graph_selected_ + 1) +
        ",\"graph_note\":" + quote(graph_note_) +
        ",\"graph_samples_ready\":" + (graph_samples_ready_ ? "true" : "false") +
        ",\"graph_cache_bytes\":" + std::to_string(sizeof(graph_cache_)) +
        ",\"application_object_bytes\":" + std::to_string(sizeof(*this)) +
        ",\"last_key\":" + std::to_string(last_key_ + 1) +
        ",\"key_event\":" + std::to_string(int(last_type_)) +
        ",\"battery_mv\":null,\"charging\":false,\"physical_testing\":false,\"frame_ms\":" +
        format_number(frame_ms_, 8) + ",\"history\":[";
    for (std::size_t i = 0; i < history_count_; ++i) {
        if (i)
            s += ',';
        s += "{\"expression\":" + quote(history_[i].expression) +
             ",\"result\":" + quote(history_[i].result) + "}";
    }
    const auto photo_count = restricted_ ? 0 : std::min(photo_catalog_.count, photo_catalog_.entries.size());
    const bool preview_visible = !restricted_ && page_ == Page::Photos && photo_viewing_ && photo_preview_;
    s += "],\"photo_selected\":" + std::to_string(restricted_ ? 0 : photo_selected_) +
        ",\"camera_selected\":" + std::to_string(restricted_ ? 0 : camera_selected_) +
        ",\"photo_count\":" + std::to_string(photo_count) +
        ",\"photo_busy\":" + (!restricted_ && photo_busy_ ? "true" : "false") +
        ",\"photo_delete_pending\":" + (!restricted_ && photo_delete_pending_ ? "true" : "false") +
        ",\"photo_status\":" + quote(restricted_ ? "BLOCKED" : photo_status_) +
        ",\"camera_status\":" + quote(restricted_ ? "BLOCKED" : camera_status_) +
        ",\"photo_used_bytes\":" + std::to_string(restricted_ ? 0 : photo_capacity_.used_bytes) +
        ",\"photo_capacity_bytes\":" + std::to_string(restricted_ ? 0 : photo_capacity_.capacity_bytes) +
        ",\"photo_preview_visible\":" + (preview_visible ? "true" : "false") +
        ",\"photo_preview_id\":" + std::to_string(preview_visible ? photo_preview_id_ : 0) +
        ",\"photo_preview_width\":" + std::to_string(preview_visible ? photo_preview_->width : 0) +
        ",\"photo_preview_height\":" + std::to_string(preview_visible ? photo_preview_->height : 0) +
        ",\"photos\":[";
    for (std::size_t i = 0; i < photo_count; ++i) {
        const auto &photo = photo_catalog_.entries[i];
        if (i) s += ',';
        s += "{\"id\":" + std::to_string(photo.id) + ",\"name\":" + quote(photo.name) +
            ",\"bytes\":" + std::to_string(photo.bytes) + ",\"width\":" + std::to_string(photo.width) +
            ",\"height\":" + std::to_string(photo.height) + ",\"crc32\":" + std::to_string(photo.crc32) + "}";
    }
    s += "],\"matrix_values\":[";
    for(int i=0;i<matrix_.rows*matrix_.cols;++i) {if(i)s+=',';s+=format_number(matrix_.at(i/matrix_.cols,i%matrix_.cols),17);}
    s += "],\"variables\":[";
    for(int i=0;i<26;++i) {if(i)s+=',';s+="{\"value\":"+format_number(env_.variables[i],17)+",\"exact\":"+quote(exact_variables_[i])+"}";}
    s += "],\"functions\":[";
    for (int i = 0; i < 4; ++i) {
        if (i)
            s += ",";
        s += "{\"expression\":" + quote(functions_[i]) +
             ",\"visible\":" + (visible_[i] ? "true" : "false") + "}";
    }
    return s + "],\"viewport\":[" + format_number(viewport_.xmin, 17) + "," +
           format_number(viewport_.xmax, 17) + "," + format_number(viewport_.ymin, 17) + "," +
           format_number(viewport_.ymax, 17) + "],\"grid\":" + (grid_ ? "true" : "false") + "}";
}
} // namespace pc
