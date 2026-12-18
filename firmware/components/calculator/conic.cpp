#include "pc/conic.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include "pc/fast_stream.hpp"

namespace pc {
namespace {
constexpr double kEps = 1e-12;

std::string fmt(double v) {
    if (!std::isfinite(v)) return "undefined";
    if (std::abs(v) < 1e-12) v = 0;
    char buf[48];
    std::snprintf(buf, sizeof buf, "%.8g", v);
    return buf;
}

std::string point(double x, double y) {
    return "(" + fmt(x) + ", " + fmt(y) + ")";
}

void add_marker(ConicAnalysis &out, double x, double y, char label) {
    if (!std::isfinite(x) || !std::isfinite(y) || out.marker_count >= 12) return;
    out.markers[static_cast<std::size_t>(out.marker_count++)] = {x, y, label};
}

void line(ConicAnalysis &out, const std::string &s) {
    if (!out.text.empty()) out.text += '\n';
    out.text += s;
}

std::string intercept_x(const std::string &label, bool ok, double a, double b) {
    if (!ok) return label + ": NONE";
    if (std::abs(a - b) < 1e-10) return label + ": x = " + fmt(a);
    return label + ": x = " + fmt(std::min(a, b)) + ", " + fmt(std::max(a, b));
}
} // namespace

ConicAnalysis analyze_conic(int type, const std::array<double, 4> &p) {
    ConicAnalysis out;
    for (double v : p) {
        if (!std::isfinite(v)) {
            out.error = "Non-finite conic parameter";
            return out;
        }
    }
    if (type < 0 || type > 3) {
        out.error = "Unknown conic type";
        return out;
    }
    const double pi = 3.14159265358979323846;
    if (type == 0) {
        const double r = std::abs(p[0]), h = p[2], k = p[3];
        if (std::abs(r) < kEps) {
            out.error = "Circle radius must be nonzero";
            return out;
        }
        line(out, "TYPE: CIRCLE");
        line(out, "CENTER: " + point(h, k));
        line(out, "RADIUS: " + fmt(r));
        line(out, "ECCENTRICITY: 0");
        line(out, "AREA: " + fmt(pi * r * r));
        line(out, "CIRCUMFERENCE: " + fmt(2 * pi * r));
        const bool xok = r * r - k * k >= -1e-12;
        const double dx = xok ? std::sqrt(std::max(0.0, r * r - k * k)) : 0;
        line(out, intercept_x("X-INTERCEPTS", xok, h - dx, h + dx));
        const bool yok = r * r - h * h >= -1e-12;
        const double dy = yok ? std::sqrt(std::max(0.0, r * r - h * h)) : 0;
        line(out, yok ? (std::abs(dy) < 1e-10 ? "Y-INTERCEPTS: y = " + fmt(k)
                                               : "Y-INTERCEPTS: y = " + fmt(k - dy) + ", " + fmt(k + dy))
                      : std::string("Y-INTERCEPTS: NONE"));
        add_marker(out, h, k, 'C');
        add_marker(out, h + r, k, 'R');
        add_marker(out, h - r, k, 'L');
        add_marker(out, h, k + r, 'T');
        add_marker(out, h, k - r, 'B');
        out.ok = true;
        return out;
    }
    if (type == 1) {
        const double a = std::abs(p[0]), b = std::abs(p[1]), h = p[2], k = p[3];
        if (a < kEps || b < kEps) {
            out.error = "Ellipse semi-axes must be nonzero";
            return out;
        }
        const double major = std::max(a, b), minor = std::min(a, b);
        const double c = std::sqrt(std::max(0.0, major * major - minor * minor));
        const bool xmajor = a >= b;
        const double fx1 = xmajor ? h - c : h, fx2 = xmajor ? h + c : h;
        const double fy1 = xmajor ? k : k - c, fy2 = xmajor ? k : k + c;
        line(out, "TYPE: ELLIPSE");
        line(out, "CENTER: " + point(h, k));
        line(out, "SEMI-AXIS X: " + fmt(a) + "  SEMI-AXIS Y: " + fmt(b));
        line(out, "VERTICES: " + point(h - a, k) + ", " + point(h + a, k) + ", " +
                      point(h, k - b) + ", " + point(h, k + b));
        line(out, "FOCI: " + point(fx1, fy1) + ", " + point(fx2, fy2));
        line(out, "ECCENTRICITY: " + fmt(c / major));
        const bool xok = a * a - k * k >= -1e-12;
        const double dx = xok ? a * std::sqrt(std::max(0.0, 1.0 - (k * k) / (a * a))) : 0;
        line(out, intercept_x("X-INTERCEPTS", xok, h - dx, h + dx));
        const bool yok = b * b - h * h >= -1e-12;
        const double dy = yok ? b * std::sqrt(std::max(0.0, 1.0 - (h * h) / (b * b))) : 0;
        line(out, yok ? (std::abs(dy) < 1e-10 ? "Y-INTERCEPTS: y = " + fmt(k)
                                               : "Y-INTERCEPTS: y = " + fmt(k - dy) + ", " + fmt(k + dy))
                      : std::string("Y-INTERCEPTS: NONE"));
        add_marker(out, h, k, 'C');
        add_marker(out, fx1, fy1, 'F');
        add_marker(out, fx2, fy2, 'F');
        add_marker(out, h - a, k, 'V');
        add_marker(out, h + a, k, 'V');
        add_marker(out, h, k - b, 'V');
        add_marker(out, h, k + b, 'V');
        out.ok = true;
        return out;
    }
    if (type == 2) {
        const double a = p[0], h = p[1], k = p[2];
        if (std::abs(a) < kEps) {
            out.error = "Parabola coefficient a must be nonzero";
            return out;
        }
        const double f = 1.0 / (4.0 * a);
        line(out, "TYPE: PARABOLA");
        line(out, "EQUATION: y = " + fmt(a) + "(x - " + fmt(h) + ")^2 + " + fmt(k));
        line(out, "VERTEX: " + point(h, k));
        line(out, "AXIS OF SYMMETRY: x = " + fmt(h));
        line(out, "FOCUS: " + point(h, k + f));
        line(out, "DIRECTRIX: y = " + fmt(k - f));
        line(out, "LATUS RECTUM: " + fmt(std::abs(1.0 / a)));
        line(out, "ECCENTRICITY: 1");
        const double r = -k / a;
        if (r >= -1e-12) {
            const double dx = std::sqrt(std::max(0.0, r));
            line(out, intercept_x("X-INTERCEPTS", true, h - dx, h + dx));
        } else {
            line(out, "X-INTERCEPTS: NONE");
        }
        line(out, "Y-INTERCEPT: y = " + fmt(a * h * h + k));
        add_marker(out, h, k, 'V');
        add_marker(out, h, k + f, 'F');
        add_marker(out, h - f, k + f, 'L');
        add_marker(out, h + f, k + f, 'L');
        out.ok = true;
        return out;
    }
    // Hyperbola (horizontal transverse axis).
    const double a = std::abs(p[0]), b = std::abs(p[1]), h = p[2], k = p[3];
    if (a < kEps || b < kEps) {
        out.error = "Hyperbola semi-axes must be nonzero";
        return out;
    }
    const double c = std::sqrt(a * a + b * b);
    line(out, "TYPE: HYPERBOLA");
    line(out, "CENTER: " + point(h, k));
    line(out, "SEMI-AXIS X: " + fmt(a) + "  SEMI-AXIS Y: " + fmt(b));
    line(out, "VERTICES: " + point(h - a, k) + ", " + point(h + a, k));
    line(out, "FOCI: " + point(h - c, k) + ", " + point(h + c, k));
    line(out, "ECCENTRICITY: " + fmt(c / a));
    line(out, "ASYMPTOTES: y = " + fmt(k) + " + " + fmt(b / a) + "(x - " + fmt(h) + ")  and  y = " +
                  fmt(k) + " - " + fmt(b / a) + "(x - " + fmt(h) + ")");
    line(out, "LATUS RECTUM: " + fmt(2.0 * b * b / a));
    line(out, "X-INTERCEPTS: x = " + fmt(h - a) + ", " + fmt(h + a));
    const double rr = (h * h) / (a * a) - 1.0;
    if (rr >= -1e-12) {
        const double dy = b * std::sqrt(std::max(0.0, rr));
        line(out, std::abs(dy) < 1e-10 ? "Y-INTERCEPTS: y = " + fmt(k)
                                       : "Y-INTERCEPTS: y = " + fmt(k - dy) + ", " + fmt(k + dy));
    } else {
        line(out, "Y-INTERCEPTS: NONE");
    }
    add_marker(out, h, k, 'C');
    add_marker(out, h - a, k, 'V');
    add_marker(out, h + a, k, 'V');
    add_marker(out, h - c, k, 'F');
    add_marker(out, h + c, k, 'F');
    out.ok = true;
    return out;
}

} // namespace pc
