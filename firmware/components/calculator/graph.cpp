#include "pc/graph.hpp"
#include "pc/work.hpp"
#include <algorithm>
#include <cmath>
namespace pc {
bool Viewport::zoom(double factor) {
    if (!std::isfinite(factor) || factor <= 0)
        return false;
    double w = (xmax - xmin) / factor, h = (ymax - ymin) / factor, cx = (xmin + xmax) / 2,
           cy = (ymin + ymax) / 2;
    if (w < 1e-6 || h < 1e-6 || w > 1e6 || h > 1e6)
        return false;
    xmin = cx - w / 2;
    xmax = cx + w / 2;
    ymin = cy - h / 2;
    ymax = cy + h / 2;
    return true;
}
bool Viewport::pan(double dx, double dy) {
    if (!std::isfinite(dx) || !std::isfinite(dy) || std::abs(xmin + dx) > 1e9 ||
        std::abs(xmax + dx) > 1e9 || std::abs(ymin + dy) > 1e9 || std::abs(ymax + dy) > 1e9)
        return false;
    xmin += dx;
    xmax += dx;
    ymin += dy;
    ymax += dy;
    return true;
}
void sample_graph_into(GraphData &data,const Calculator &calc,std::string_view expr,const Environment &env,const Viewport &v,int n) {
    data.count=0;data.errors=0;
    if(!(v.xmax>v.xmin && v.ymax>v.ymin))return;
    const int count=std::clamp(n,2,800);Environment e=env;
    for(int i=0;i<count;++i) {
        if(work_cancelled()) {data.count=0;return;}
        e.x=v.xmin+(v.xmax-v.xmin)*i/(count-1);
        auto r=calc.evaluate(expr,e);auto &point=data.points[i];
        point={e.x,r.value,bool(r),false};
        if(!r)++data.errors;
        if(i && point.valid && data.points[i-1].valid)point.join=std::abs(point.y-data.points[i-1].y)<=v.ymax-v.ymin;
        data.count=i+1;
    }
}
GraphData sample_graph(const Calculator &calc,std::string_view expr,const Environment &env,const Viewport &v,int n) {
    GraphData data;sample_graph_into(data,calc,expr,env,v,n);return data;
}
} // namespace pc
