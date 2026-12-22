#pragma once
#include <array>
#include <string>

namespace pc {

// Analytic solver for the four conic templates used by the Conic Graphs app.
// Type 0 Circle:    params = {radius, h, k}
// Type 1 Ellipse:   params = {a, b, h, k}   (x semi-axis a, y semi-axis b)
// Type 2 Parabola:  params = {a, h, k}       (y = a*(x-h)^2 + k)
// Type 3 Hyperbola: params = {a, b, h, k}   ((x-h)^2/a^2 - (y-k)^2/b^2 = 1)
struct ConicMarker {
    double x = 0;
    double y = 0;
    char label = '?';
};

struct ConicAnalysis {
    bool ok = false;
    std::string error;
    std::string text; // multi-line ASCII Graph Solve report
    std::array<ConicMarker, 12> markers{};
    int marker_count = 0;
};

ConicAnalysis analyze_conic(int type, const std::array<double, 4> &params);

} // namespace pc
