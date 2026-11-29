#pragma once
#include "pc/calculator.hpp"
#include <array>
namespace pc {
struct Viewport {
    double xmin = -10, xmax = 10, ymin = -5, ymax = 5;
    bool zoom(double);
    bool pan(double dx, double dy);
};
struct Sample {
    double x = 0, y = 0;
    bool valid = false, join = false;
};
struct GraphData {
    std::array<Sample, 800> points{};
    int count = 0, errors = 0;
};
void sample_graph_into(GraphData &,const Calculator &,std::string_view,const Environment &,const Viewport &,int count=800);
GraphData sample_graph(const Calculator &, std::string_view, const Environment &, const Viewport &,
                       int count = 800);
} // namespace pc
