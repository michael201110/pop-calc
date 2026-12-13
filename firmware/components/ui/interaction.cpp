#include "pc/ui.hpp"
#include <algorithm>
#include <cctype>
#include <cmath>
namespace pc {
namespace {
struct Tool { const char *label, *command; int fields; const char *prompts[4]; bool background; };
const Tool common[] = {
    {"FUNCTIONS / SYMBOLS", "functions",0,{},false},
    {"VARIABLES / STORE / RECALL", "variables",0,{},false},
    {"UNDO", "edit undo",0,{},false}, {"REDO", "edit redo",0,{},false},
    {"LEAVE NESTED GROUP", "edit out",0,{},false},
    {"SAVE SESSION", "save session",0,{},false},
};
const Tool graph[] = {
    {"TRACE (LEFT/RIGHT MOVES)", "trace",1,{"X COORDINATE"},false},
    {"TABLE", "table",3,{"START X","STEP","ROWS (1..12)"},false},
    {"SET AXIS RANGES", "viewport",4,{"X MIN","X MAX","Y MIN","Y MAX"},false},
    {"RESET VIEW", "viewport reset",0,{},false},
    {"GRID ON", "grid on",0,{},false}, {"GRID OFF", "grid off",0,{},false},
    {"PAN MODE", "pan mode",0,{},false},
    {"SAVE SESSION", "save session",0,{},false},
};
const Tool equations[] = {
    {"SIMPLIFY ENTRY", "simplify",1,{"EXPRESSION"},true},
    {"DIFFERENTIATE ENTRY", "diff",1,{"EXPRESSION"},true},
    {"SYMBOLIC INTEGRAL", "integrate",1,{"EXPRESSION"},true},
    {"BRACKETED ROOT", "root",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"DEFINITE INTEGRAL", "integral",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"NUMERICAL DERIVATIVE", "derivative",2,{"X","EXPRESSION"},true},
    {"UNIMODAL MINIMUM", "minimum",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"UNIMODAL MAXIMUM", "maximum",3,{"LOWER X","UPPER X","EXPRESSION"},true},
    {"LINEAR / QUADRATIC", "quadratic",3,{"A (0 FOR LINEAR)","B","C"},true},
    {"NEXT EQUATION ROOT", "solution next",0,{},false},
    {"STORE SELECTED REAL ROOT", "solution store",1,{"ALPHA VARIABLE (A..Z)"},false},
};
const Tool matrices[] = {
    {"NEW MATRIX", "matrix new",2,{"ROWS (1..8)","COLUMNS (1..8)"},false},
    {"INVERSE", "matrix inverse",0,{},true},
    {"TRANSPOSE", "matrix transpose",0,{},true},
    {"DETERMINANT", "matrix determinant",0,{},true},
    {"SAVE CURRENT AS OPERAND B", "matrix save operand",0,{},false},
    {"LOAD OPERAND B", "matrix load operand",0,{},false},
    {"CURRENT + B", "matrix add",0,{},true},
    {"CURRENT - B", "matrix subtract",0,{},true},
    {"CURRENT * B", "matrix multiply",0,{},true},
    {"SOLVE CURRENT * X = B", "matrix solve",0,{},true},
};
const Tool stats[] = {
    {"SUMMARISE", "stats",0,{},true},
    {"EDIT SAMPLE", "data set",2,{"SAMPLE INDEX (1 BASED)","NEW VALUE"},false},
    {"DELETE SAMPLE", "data delete",1,{"SAMPLE INDEX (1 BASED)"},false},
    {"CLEAR DATA (CONFIRM =)", "data clear confirm",1,{"TYPE 1 TO CONFIRM"},false},
};
const Tool *tools(Page p, int &count) {
    const Tool *base=nullptr;int n=0;
    if(p==Page::Graph) {base=graph;n=sizeof(graph)/sizeof(*graph);}
    if(p==Page::Equations) {base=equations;n=sizeof(equations)/sizeof(*equations);}
    if(p==Page::Matrices) {base=matrices;n=sizeof(matrices)/sizeof(*matrices);}
    if(p==Page::Statistics) {base=stats;n=sizeof(stats)/sizeof(*stats);}
    static thread_local std::array<Tool,20> menu;
    for(int i=0;i<n;++i)menu[i]=base[i];
    count=n;
    for(auto &tool:common)menu[count++]=tool;
    return menu.data();
}
}
void Application::remember_edit() {
    if (undo_count_==undo_.size()) {std::move(undo_.begin()+1,undo_.end(),undo_.begin());--undo_count_;}
    undo_[undo_count_++]={expr_,cursor_,anchor_};
    redo_={};redo_count_=0;
}
Result Application::evaluate(std::string_view source) const {return calc_.evaluate(source,env_);}
std::string Application::exact_source(std::string_view source) const {
    std::string expanded;
    for(std::size_t i=0;i<source.size();) {
        if(std::isalpha(static_cast<unsigned char>(source[i]))) {
            auto end=i+1;while(end<source.size() && std::isalnum(static_cast<unsigned char>(source[end])))++end;
            char c=source[i];
            if(end==i+1 && c>='A' && c<='Z' && !exact_variables_[c-'A'].empty())expanded+="("+exact_variables_[c-'A']+")";
            else expanded+=source.substr(i,end-i);
            i=end;
        } else expanded+=source[i++];
        if(expanded.size()>256)return std::string(257,' ');
    }
    return expanded;
}
void Application::store_answer(int index) {
    if (index<0 || index>=26) return;
    env_.variables[index]=env_.ans;
    exact_variables_[index].clear();
    // Store the expression's exact rational only when it denotes the current ANS.
    auto value=evaluate(expr_);
    Expression e;
    if (value && value.value==env_.ans && e.parse(exact_source(expr_))) {
        auto exact=evaluate_exact(e);
        if (exact.supported) {auto numeric=calc_.evaluate(exact.text,env_);if(numeric){exact_variables_[index]=exact.text;env_.variables[index]=numeric.value;}}
    }
    graph_dirty_=true;
    message_=std::string(1,char('A'+index))+" stored";
}
bool Application::context_key(const std::string &a) {
    if (page_ == Page::Camera || page_ == Page::Photos) {
        if (a == ":HOME" || a == ":APPS") {
            photo_delete_pending_ = false;
            photo_delete_id_ = 0;
            clear_photo_preview();
            page_ = a == ":HOME" ? Page::Home : Page::Apps;
            return true;
        }
        if (restricted_) {
            photo_delete_pending_ = false;
            photo_delete_id_ = 0;
            clear_photo_preview();
            message_ = "Camera and photos blocked in restricted mode";
            return true;
        }
        if (page_ == Page::Camera) {
            if (a == ":UP" || a == ":DOWN")
                camera_selected_ = (camera_selected_ + (a == ":UP" ? 3 : 1)) % 4;
            else if ((a == ":EQUALS" || a == ":OK")) {
                static constexpr const char *commands[] = {
                    "camera extend", "camera retract", "camera stop", "camera capture"};
                camera_selected_ = std::clamp(camera_selected_, 0, 3);
                pending_job_ = commands[camera_selected_];
                message_ = "Camera request queued / hardware qualification required";
            } else if (a == ":CLEAR") {
                pending_job_ = "camera stop";
                message_ = "Camera stop requested";
            }
            return true;
        }
        const auto count = std::min(photo_catalog_.count, photo_catalog_.entries.size());
        if (count) photo_selected_ = std::min(photo_selected_, count - 1);
        else photo_selected_ = 0;
        if (photo_viewing_) {
            // Closing a preview must never become a delete confirmation.
            if (a == ":BACK" || a == ":DELETE" || a == ":EXACT") {
                clear_photo_preview();
                photo_delete_pending_ = false;
                photo_delete_id_ = 0;
                message_ = "Photo catalog";
                return true;
            }
            if (a == ":UP" || a == ":DOWN" || a == ":CLEAR") clear_photo_preview();
            else return true;
        }
        if (photo_delete_pending_) {
            photo_delete_pending_ = false;
            const auto confirmed_id = photo_delete_id_;
            photo_delete_id_ = 0;
            if ((a == ":EQUALS" || a == ":OK") && count && !photo_busy_ &&
                confirmed_id == photo_catalog_.entries[photo_selected_].id) {
                pending_job_ = "photo delete confirm " + std::to_string(confirmed_id);
                message_ = "Photo deletion requested";
                return true;
            }
            message_ = "Photo deletion cancelled";
            // Navigation continues, but any different key cancels confirmation.
            if (a != ":UP" && a != ":DOWN" && a != ":CLEAR") return true;
        }
        if (a == ":UP" || a == ":DOWN") {
            if (count) photo_selected_ = (photo_selected_ + (a == ":UP" ? count - 1 : 1)) % count;
        } else if (a == ":CLEAR") {
            pending_job_ = "photo list";
            message_ = "Photo catalog refresh requested";
        } else if ((a == ":BACK" || a == ":DELETE") && count) {
            if (photo_busy_) message_ = "Photo storage busy / wait before deleting";
            else {
                photo_delete_pending_ = true;
                photo_delete_id_ = photo_catalog_.entries[photo_selected_].id;
                message_ = "DELETE SELECTED? = confirms / another key cancels";
            }
        } else if ((a == ":EQUALS" || a == ":OK") && count) {
            if (photo_busy_) message_ = "Photo storage busy";
            else {
                pending_job_ = "photo verify " + std::to_string(photo_catalog_.entries[photo_selected_].id);
                message_ = "Photo integrity check requested";
            }
        } else if (a == ":EXACT" && count) {
            if (photo_busy_) message_ = "Photo storage busy";
            else {
                clear_photo_preview();
                pending_job_ = "photo view " + std::to_string(photo_catalog_.entries[photo_selected_].id);
                message_ = "Photo preview requested / AC cancels";
            }
        }
        return true;
    }
    if (page_==Page::Settings) {
        if (a == ":HOME" || a == ":BACK") {
            exam_armed_ = false;
            page_ = Page::Home;
            return true;
        }
        if (a == ":UP" || a == ":DOWN")
            settings_selected_ = (settings_selected_ + (a == ":UP" ? settings_count_ - 1 : 1)) % settings_count_;
        int delta=a==":LEFT"?-1:1;
        if (a==":LEFT" || a==":RIGHT" || (a==":EQUALS"||a==":OK")) {
            switch(settings_selected_) {
            case 0: cycle_angle(delta);break;
            case 1: number_format_=NumberFormat((int(number_format_)+3+delta)%3);break;
            case 2: precision_=(precision_-1+17+delta)%17+1;break;
            case 3: if (!exam_guard_) exact_mode_=!exact_mode_;break;
            case 4: pending_job_="save session";message_="Session save requested";break;
            case 5: if((a==":EQUALS"||a==":OK")) {precision_=12;number_format_=NumberFormat::General;env_.degrees=false;env_.gradian=false;exact_mode_=false;graph_dirty_=true;}break;
            case exam_setting_:
                if (a != ":EQUALS" && a != ":OK") break;
                if (exam_confirmed_) {
                    message_ = "Exam lock survives restart";
                } else if (last_type_ != KeyType::Repeat) {
                    if (exam_armed_) {
                        exam_armed_ = false;
                        pending_job_ = "exam";
                    } else {
                        exam_armed_ = true;
                        message_ = "Existing work will be hidden. Press OK or = again to lock.";
                    }
                }
                break;
            }
        }
        return true;
    }
    if (page_==Page::Variables) {
        if(a==":UP" || a==":DOWN") variable_selected_=(variable_selected_+(a==":UP"?25:1))%26;
        else if(a==":HOME") {store_pending_=false;page_=Page::Home;}
        else if(a==":STORE") {store_pending_=true;message_="= STORE ANS / HOME CANCEL";}
        else if((a==":EQUALS"||a==":OK")) {
            if(store_pending_) {store_answer(variable_selected_);store_pending_=false;}
            else {insert(std::string(1,char('A'+variable_selected_)));page_=Page::Home;}
        } else if(a.size()==1 && a[0]>='A' && a[0]<='Z') variable_selected_=a[0]-'A';
        return true;
    }
    if(page_!=Page::Tools) return false;
    int count;const auto *list=tools(tools_origin_,count);
    tool_selected_=std::clamp(tool_selected_,0,count-1);
    auto &tool=list[tool_selected_];
    if(a==":HOME") {page_=tools_origin_;tool_field_=-1;return true;}
    if(tool_field_<0) {
        if(a==":UP" || a==":DOWN") tool_selected_=(tool_selected_+(a==":UP"?count-1:1))%count;
        if(a!=":EQUALS" && a!=":OK") return true;
        if(tool.fields) {
            tool_field_=0;tool_fields_={};tool_entry_=tool.prompts[0]==std::string("EXPRESSION")?expr_:"";
            return true;
        }
    } else {
        if(a==":CLEAR") tool_entry_.clear();
        else if(a==":BACK") {if(!tool_entry_.empty())tool_entry_.pop_back();}
        else if((a==":EQUALS"||a==":OK")) {
            if(tool_entry_.empty()) {message_="A value is required";return true;}
            auto prompt=std::string(tool.prompts[tool_field_]);
            if(prompt!="EXPRESSION" && prompt.find("ALPHA VARIABLE")==std::string::npos) {
                auto value=evaluate(tool_entry_);
                if(!value) {message_=math_error_name(value.error);return true;}
                tool_fields_[tool_field_]=format_number(value.value,17);
            } else tool_fields_[tool_field_]=tool_entry_;
            if(++tool_field_<tool.fields) {tool_entry_=tool.prompts[tool_field_]==std::string("EXPRESSION")?expr_:"";return true;}
        } else if(!a.empty() && a[0]!=':' && tool_entry_.size()+a.size()<=256) tool_entry_+=a;
        if(a!=":EQUALS" && a!=":OK")return true;
    }
    std::string cmd=tool.command;
    if(cmd=="data clear confirm") {
        if(tool_fields_[0]!="1") {message_="Clear cancelled";page_=tools_origin_;tool_field_=-1;return true;}
    } else for(int i=0;i<tool.fields;++i) cmd+=" "+tool_fields_[i];
    page_=tools_origin_;tool_field_=-1;
    if(cmd=="variables") {page_=Page::Variables;return true;}
    if(cmd=="pan mode") {trace_mode_=false;return true;}
    if(cmd.rfind("trace ",0)==0) trace_mode_=true;
    if(tool.background || cmd=="save session") {pending_job_=cmd;message_="Queued / AC cancels";}
    else command(cmd);
    return true;
}
void Application::render_context(Framebuffer &f) {
    constexpr uint16_t ink=0x10e5,accent=0x25b8,muted=0x5b4e;
    if(page_==Page::Variables) {
        int begin=std::max(0,variable_selected_-3);
        for(int i=begin;i<26 && i<begin+7;++i) {
            int y=100+(i-begin)*40;
            if(i==variable_selected_)f.rect(18,y-6,760,32,0xdedb);
            f.text(28,y,std::string(1,char('A'+i))+" = "+(exact_variables_[i].empty()?format_number(env_.variables[i]):exact_variables_[i]),ink,2,false);
        }
        f.text(24,405,store_pending_?"= STORE ANS / HOME CANCEL":"= INSERT / STO THEN = STORE ANS",accent,2,false);
        return;
    }
    int count;auto list=tools(tools_origin_,count);auto &tool=list[tool_selected_];
    if(tool_field_>=0) {
        f.text(24,100,tool.label,accent,2,false);
        f.text(24,155,tool.prompts[std::min(tool_field_,tool.fields-1)],ink,2,false);
        f.text(24,205,tool_entry_.substr(tool_entry_.size()>54?tool_entry_.size()-54:0)+"_",ink,2,false);
        f.text(24,350,"= NEXT / RUN    AC CLEAR FIELD    HOME CANCEL",muted,1);
        f.text(24,390,message_.substr(0,100),muted,1,false);
    } else {
        int begin=std::max(0,tool_selected_-3);
        for(int i=begin;i<count && i<begin+8;++i) {
            int y=100+(i-begin)*36;
            if(i==tool_selected_) f.rect(18,y-6,760,30,0xdedb);
            f.text(28,y,list[i].label,ink,2,false);
        }
        f.text(24,410,"UP/DOWN CHOOSE / = OPEN / HOME RETURN",muted,1);
    }
}
void Application::complete_job(const Application &other) {
    tool_output_=other.tool_output_;tool_conditions_=other.tool_conditions_;
    matrix_=other.matrix_;matrix_cell_=0;equation_result_=other.equation_result_;solution_selected_=other.solution_selected_;
}
} // namespace pc
