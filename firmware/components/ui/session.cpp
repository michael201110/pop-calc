#include "pc/ui.hpp"
#include <cmath>
#include <iomanip>
#include <memory>
#include <new>
#include <sstream>
namespace pc {
std::string Application::session() const {
    if(restricted_)return {};
    std::ostringstream out;
    out<<"SESSION 1 "<<(env_.gradian?2:env_.degrees?1:0)<<' '<<int(number_format_)<<' '<<precision_<<' '<<exact_mode_<<' '<<std::setprecision(17)<<env_.ans<<'\n';
    for(int i=0;i<26;++i)out<<env_.variables[i]<<' '<<std::quoted(exact_variables_[i])<<'\n';
    out<<history_count_<<'\n';
    for(std::size_t i=0;i<history_count_;++i)out<<std::quoted(history_[i].expression)<<' '<<std::quoted(history_[i].result)<<'\n';
    for(int i=0;i<4;++i)out<<std::quoted(functions_[i])<<' '<<visible_[i]<<'\n';
    out<<viewport_.xmin<<' '<<viewport_.xmax<<' '<<viewport_.ymin<<' '<<viewport_.ymax<<' '<<grid_<<'\n';
    for(auto &key:keymap_)out<<std::quoted(key.action)<<' '<<std::quoted(key.shifted)<<' '<<std::quoted(key.alpha)<<'\n';
    return out.str();
}
bool Application::restore_session(std::string_view bytes) {
    if(restricted_ || bytes.size()>32000)return false;
    // Validate a complete candidate before changing live state. Never restore policy flags.
    std::unique_ptr<Application> next(new(std::nothrow) Application(*this));
    if(!next)return false;
    auto &n=*next;std::istringstream in{std::string(bytes)};std::string magic,tail;
    int version,degrees,format,exact;
    if(!(in>>magic>>version>>degrees>>format>>n.precision_>>exact>>n.env_.ans) || magic!="SESSION" || version!=1 || degrees<0 || degrees>2 || exact<0 || exact>1 || format<0 || format>2 || n.precision_<1 || n.precision_>17 || !std::isfinite(n.env_.ans))return false;
    n.env_.degrees=degrees==1;n.env_.gradian=degrees==2;n.number_format_=NumberFormat(format);n.exact_mode_=exact;
    for(int i=0;i<26;++i) {
        if(!(in>>n.env_.variables[i]>>std::quoted(n.exact_variables_[i])) || !std::isfinite(n.env_.variables[i]) || n.exact_variables_[i].size()>256)return false;
        if(!n.exact_variables_[i].empty()) {
            Expression e;if(!e.parse(n.exact_variables_[i]))return false;
            auto r=evaluate_exact(e);
            auto value=calc_.evaluate(n.exact_variables_[i]);
            if(!r.supported || r.text!=n.exact_variables_[i] || !value || value.value!=n.env_.variables[i])return false;
        }
    }
    if(!(in>>n.history_count_) || n.history_count_>32)return false;
    n.history_={};
    for(std::size_t i=0;i<n.history_count_;++i) {
        if(!(in>>std::quoted(n.history_[i].expression)>>std::quoted(n.history_[i].result)) || n.history_[i].expression.size()>256 || n.history_[i].result.size()>512)return false;
    }
    for(int i=0;i<4;++i) {
        int visible;
        if(!(in>>std::quoted(n.functions_[i])>>visible) || n.functions_[i].size()>256 || visible<0 || visible>1)return false;
        n.visible_[i]=visible;
    }
    int grid;
    if(!(in>>n.viewport_.xmin>>n.viewport_.xmax>>n.viewport_.ymin>>n.viewport_.ymax>>grid) || grid<0 || grid>1)return false;
    auto v=n.viewport_;
    if(!std::isfinite(v.xmin)||!std::isfinite(v.xmax)||!std::isfinite(v.ymin)||!std::isfinite(v.ymax)||v.xmin>=v.xmax||v.ymin>=v.ymax||v.xmax-v.xmin>1e6||v.ymax-v.ymin>1e6||std::abs(v.xmin)>1e9||std::abs(v.xmax)>1e9||std::abs(v.ymin)>1e9||std::abs(v.ymax)>1e9)return false;
    n.grid_=grid;
    for(int i=0;i<49;++i) {
        KeyDefinition key;
        if(!(in>>std::quoted(key.action)>>std::quoted(key.shifted)>>std::quoted(key.alpha)) || !n.set_keymap(i,key))return false;
    }
    if(in>>tail)return false;
    n.history_selected_=n.history_count_?n.history_count_-1:0;n.graph_dirty_=true;
    n.function_=n.functions_[n.graph_selected_];n.message_="Session restored";
    *this=std::move(n);return true;
}
}
