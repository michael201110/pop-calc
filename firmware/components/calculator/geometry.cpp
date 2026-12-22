#include "pc/geometry.hpp"
#include "pc/math_helpers.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include "pc/fast_stream.hpp"

namespace pc {
namespace {
constexpr double kPi = 3.14159265358979323846;

std::string fmt(double v) {
    if (!std::isfinite(v)) return "undefined";
    if (std::abs(v) < 1e-10) v = 0;
    char buf[48];
    std::snprintf(buf, sizeof buf, "%.6g", v);
    return buf;
}

bool add_raw(GeometryScene &scene, const GeoShape &shape) {
    if (scene.count >= GeometryScene::kMaxShapes) return false;
    scene.shapes[static_cast<std::size_t>(scene.count++)] = shape;
    return true;
}

bool is_line_kind(int kind) { return kind >= 1 && kind <= 4; }

void add_edge(GeometryScene &scene, double x1, double y1, double x2, double y2) {
    geo_add_segment(scene, x1, y1, x2, y2, 1);
}

bool line_params(const GeoShape &shape, double &px, double &py, double &dx, double &dy) {
    if (!is_line_kind(shape.kind) || shape.count < 2) return false;
    px = shape.x[0]; py = shape.y[0];
    dx = shape.x[1] - px; dy = shape.y[1] - py;
    return std::abs(dx) + std::abs(dy) > 1e-12;
}

bool accepts_t(const GeoShape &shape, double t) {
    if (shape.kind == 1) return t >= -1e-10 && t <= 1.0 + 1e-10;
    if (shape.kind == 3) return t >= -1e-10;
    return true;
}

bool circle_data(const GeoShape &shape, double &cx, double &cy, double &r) {
    if (shape.kind != 5 || shape.count < 2) return false;
    cx = shape.x[0]; cy = shape.y[0];
    const double dx = shape.x[1] - cx, dy = shape.y[1] - cy;
    r = std::sqrt(dx * dx + dy * dy);
    return r > 1e-12;
}
} // namespace

void geo_clear(GeometryScene &scene) { scene = GeometryScene{}; }

void geo_template(GeometryScene &scene, int shape) {
    geo_clear(scene);
    shape = ((shape % 4) + 4) % 4;
    if (shape == 0) {
        geo_add_point(scene, -3, -2);
        geo_add_point(scene, 3, -2);
        geo_add_point(scene, -0.5, 2);
        add_edge(scene, -3, -2, 3, -2);
        add_edge(scene, 3, -2, -0.5, 2);
        add_edge(scene, -0.5, 2, -3, -2);
    } else if (shape == 1) {
        geo_add_circle(scene, -0.5, 0, 1.6);
        geo_add_segment(scene, -0.5, 0, 3.6, 2.4, 1);
        geo_add_segment(scene, 1.1, -1.6, 1.1, 1.6, 2); // tangent x = 1.1
    } else if (shape == 2) {
        geo_add_point(scene, -2.5, -1.5);
        geo_add_point(scene, 2.5, -1.5);
        geo_add_point(scene, -2.5, 1.8);
        add_edge(scene, -2.5, -1.5, 2.5, -1.5);
        add_edge(scene, 2.5, -1.5, -2.5, 1.8);
        add_edge(scene, -2.5, 1.8, -2.5, -1.5);
    } else {
        const double qx[] = {-2.5, 2.5, 3.0, -1.5};
        const double qy[] = {-1.5, -1.5, 1.5, 1.8};
        geo_add_polygon(scene, qx, qy, 4);
    }
}

bool geo_add_point(GeometryScene &scene, double x, double y) {
    if (!std::isfinite(x) || !std::isfinite(y) || std::abs(x) > 1e6 || std::abs(y) > 1e6) return false;
    GeoShape s;
    s.kind = 0; s.count = 1; s.x[0] = x; s.y[0] = y;
    return add_raw(scene, s);
}

bool geo_add_segment(GeometryScene &scene, double x1, double y1, double x2, double y2, int kind) {
    if (kind < 1 || kind > 4) return false;
    if (!std::isfinite(x1) || !std::isfinite(y1) || !std::isfinite(x2) || !std::isfinite(y2)) return false;
    if (std::abs(x1 - x2) + std::abs(y1 - y2) < 1e-12) return false;
    GeoShape s;
    s.kind = kind; s.count = 2;
    s.x[0] = x1; s.y[0] = y1; s.x[1] = x2; s.y[1] = y2;
    return add_raw(scene, s);
}

bool geo_add_circle(GeometryScene &scene, double cx, double cy, double radius) {
    if (!std::isfinite(radius) || radius <= 1e-12 || !std::isfinite(cx) || !std::isfinite(cy)) return false;
    return geo_add_circle_through(scene, cx, cy, cx + radius, cy);
}

bool geo_add_circle_through(GeometryScene &scene, double cx, double cy, double px, double py) {
    if (!std::isfinite(cx) || !std::isfinite(cy) || !std::isfinite(px) || !std::isfinite(py)) return false;
    const double dx = px - cx, dy = py - cy;
    if (std::sqrt(dx * dx + dy * dy) < 1e-12) return false;
    GeoShape s;
    s.kind = 5; s.count = 2;
    s.x[0] = cx; s.y[0] = cy; s.x[1] = px; s.y[1] = py;
    return add_raw(scene, s);
}

bool geo_add_polygon(GeometryScene &scene, const double *xs, const double *ys, int n) {
    if (!xs || !ys || n < 3 || n > 8) return false;
    GeoShape s;
    s.kind = 6; s.count = n;
    for (int i = 0; i < n; ++i) {
        if (!std::isfinite(xs[i]) || !std::isfinite(ys[i])) return false;
        s.x[static_cast<std::size_t>(i)] = xs[i];
        s.y[static_cast<std::size_t>(i)] = ys[i];
    }
    return add_raw(scene, s);
}

bool geo_add_regular_polygon(GeometryScene &scene, double cx, double cy, double radius, int sides) {
    if (!std::isfinite(cx) || !std::isfinite(cy) || !std::isfinite(radius) || radius <= 1e-12 ||
        sides < 3 || sides > 12)
        return false;
    std::array<double, 12> xs{}, ys{};
    for (int i = 0; i < sides; ++i) {
        const double a = 2 * kPi * i / sides + kPi / 2;
        xs[static_cast<std::size_t>(i)] = cx + radius * std::cos(a);
        ys[static_cast<std::size_t>(i)] = cy + radius * std::sin(a);
    }
    return geo_add_polygon(scene, xs.data(), ys.data(), sides);
}

bool geo_add_stroke(GeometryScene &scene, const double *xs, const double *ys, int n) {
    if (!xs || !ys || n < 2 || n > 16) return false;
    bool nonZero = false;
    GeoShape s;
    s.kind = 7; s.count = n;
    for (int i = 0; i < n; ++i) {
        if (!std::isfinite(xs[i]) || !std::isfinite(ys[i]) ||
            std::abs(xs[i]) > 1e6 || std::abs(ys[i]) > 1e6) return false;
        s.x[static_cast<std::size_t>(i)] = xs[i];
        s.y[static_cast<std::size_t>(i)] = ys[i];
        if (i > 0 && (std::abs(xs[i] - xs[i - 1]) + std::abs(ys[i] - ys[i - 1])) > 1e-12) nonZero = true;
    }
    if (!nonZero) return false;
    return add_raw(scene, s);
}

bool geo_add_bezier(GeometryScene &scene, double x0, double y0, double x1, double y1,
                    double x2, double y2, double x3, double y3) {
    const double ctrl[] = {x0, y0, x1, y1, x2, y2, x3, y3};
    for (double v : ctrl) if (!std::isfinite(v) || std::abs(v) > 1e6) return false;
    if (std::abs(x0 - x3) + std::abs(y0 - y3) +
        std::abs(x1 - x2) + std::abs(y1 - y2) < 1e-12) return false;
    std::array<double, 16> xs{}, ys{};
    for (int i = 0; i < 16; ++i) {
        const double t = i / 15.0, u = 1.0 - t;
        xs[static_cast<std::size_t>(i)] = u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x3;
        ys[static_cast<std::size_t>(i)] = u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y3;
    }
    return geo_add_stroke(scene, xs.data(), ys.data(), 16);
}

bool geo_add_midpoint(GeometryScene &scene, int index) {
    if (index < 0 || index >= scene.count) return false;
    const auto &s = scene.shapes[static_cast<std::size_t>(index)];
    if (!is_line_kind(s.kind) && s.kind != 6) return false;
    double x1 = 0, y1 = 0, x2 = 0, y2 = 0;
    if (s.kind == 6) {
        x1 = s.x[0]; y1 = s.y[0]; x2 = s.x[1]; y2 = s.y[1];
    } else {
        x1 = s.x[0]; y1 = s.y[0]; x2 = s.x[1]; y2 = s.y[1];
    }
    return geo_add_point(scene, (x1 + x2) / 2.0, (y1 + y2) / 2.0);
}

bool geo_add_perpendicular_bisector(GeometryScene &scene, int index) {
    if (index < 0 || index >= scene.count) return false;
    const auto &s = scene.shapes[static_cast<std::size_t>(index)];
    if (!is_line_kind(s.kind)) return false;
    const double dx = s.x[1] - s.x[0], dy = s.y[1] - s.y[0];
    if (std::abs(dx) + std::abs(dy) < 1e-12) return false;
    const double mx = (s.x[0] + s.x[1]) / 2.0, my = (s.y[0] + s.y[1]) / 2.0;
    return geo_add_segment(scene, mx - dy, my + dx, mx + dy, my - dx, 2);
}

bool geo_add_parallel(GeometryScene &scene, int index, double px, double py) {
    if (index < 0 || index >= scene.count) return false;
    const auto &s = scene.shapes[static_cast<std::size_t>(index)];
    double sx, sy, dx, dy;
    if (!line_params(s, sx, sy, dx, dy)) return false;
    return geo_add_segment(scene, px, py, px + dx, py + dy, 2);
}

bool geo_add_perpendicular(GeometryScene &scene, int index, double px, double py) {
    if (index < 0 || index >= scene.count) return false;
    const auto &s = scene.shapes[static_cast<std::size_t>(index)];
    double sx, sy, dx, dy;
    if (!line_params(s, sx, sy, dx, dy)) return false;
    return geo_add_segment(scene, px, py, px - dy, py + dx, 2);
}

bool geo_add_intersections(GeometryScene &scene, int ia, int ib) {
    if (ia < 0 || ib < 0 || ia >= scene.count || ib >= scene.count || ia == ib) return false;
    const auto &a = scene.shapes[static_cast<std::size_t>(ia)];
    const auto &b = scene.shapes[static_cast<std::size_t>(ib)];
    std::array<std::pair<double, double>, 3> pts{};
    int found = 0;
    double apx, apy, adx, ady, bpx, bpy, bdx, bdy;
    const bool aline = line_params(a, apx, apy, adx, ady);
    const bool bline = line_params(b, bpx, bpy, bdx, bdy);
    if (aline && bline) {
        const double den = adx * bdy - ady * bdx;
        if (std::abs(den) > 1e-12) {
            const double t = ((bpx - apx) * bdy - (bpy - apy) * bdx) / den;
            const double u = ((bpx - apx) * ady - (bpy - apy) * adx) / den;
            if (accepts_t(a, t) && accepts_t(b, u)) {
                pts[static_cast<std::size_t>(found++)] = {apx + t * adx, apy + t * ady};
            }
        }
    } else if (aline || bline) {
        const auto &line = aline ? a : b;
        const auto &circle = aline ? b : a;
        double lpx, lpy, ldx, ldy, cx, cy, r;
        if (!line_params(line, lpx, lpy, ldx, ldy) || !circle_data(circle, cx, cy, r)) return false;
        const double fx = lpx - cx, fy = lpy - cy;
        const double A = ldx * ldx + ldy * ldy;
        const double B = 2 * (fx * ldx + fy * ldy);
        const double C = fx * fx + fy * fy - r * r;
        const double disc = B * B - 4 * A * C;
        if (disc >= -1e-10) {
            const double sd = std::sqrt(std::max(0.0, disc));
            const double ts[2] = {(-B - sd) / (2 * A), (-B + sd) / (2 * A)};
            for (double t : ts) {
                if (found > 0 && std::abs(ts[0] - ts[1]) < 1e-10) break;
                if (!accepts_t(line, t)) continue;
                pts[static_cast<std::size_t>(found++)] = {lpx + t * ldx, lpy + t * ldy};
                if (found >= 2) break;
            }
        }
    } else if (a.kind == 5 && b.kind == 5) {
        double c1x, c1y, r1, c2x, c2y, r2;
        if (!circle_data(a, c1x, c1y, r1) || !circle_data(b, c2x, c2y, r2)) return false;
        const double dx = c2x - c1x, dy = c2y - c1y;
        const double d = std::sqrt(dx * dx + dy * dy);
        if (d > 1e-12 && d <= r1 + r2 + 1e-10 && d >= std::abs(r1 - r2) - 1e-10) {
            const double aDist = (r1 * r1 - r2 * r2 + d * d) / (2 * d);
            const double h = std::sqrt(std::max(0.0, r1 * r1 - aDist * aDist));
            const double mx = c1x + aDist * dx / d, my = c1y + aDist * dy / d;
            pts[static_cast<std::size_t>(found++)] = {mx + h * dy / d, my - h * dx / d};
            if (h > 1e-10) pts[static_cast<std::size_t>(found++)] = {mx - h * dy / d, my + h * dx / d};
        }
    }
    if (found == 0) return false;
    bool added = false;
    for (int i = 0; i < found; ++i)
        added = geo_add_point(scene, pts[static_cast<std::size_t>(i)].first, pts[static_cast<std::size_t>(i)].second) || added;
    return added;
}

bool geo_delete(GeometryScene &scene, int index) {
    if (index < 0 || index >= scene.count) return false;
    if (scene.shapes[static_cast<std::size_t>(index)].locked) return false;
    for (int i = index; i + 1 < scene.count; ++i)
        scene.shapes[static_cast<std::size_t>(i)] = scene.shapes[static_cast<std::size_t>(i + 1)];
    if (scene.count > 0) --scene.count;
    scene.shapes[static_cast<std::size_t>(scene.count)] = {};
    return true;
}

bool geo_translate(GeometryScene &scene, int index, double dx, double dy) {
    if (index < 0 || index >= scene.count || !std::isfinite(dx) || !std::isfinite(dy)) return false;
    auto &s = scene.shapes[static_cast<std::size_t>(index)];
    if (s.locked) return false;
    for (int i = 0; i < s.count; ++i) { s.x[static_cast<std::size_t>(i)] += dx; s.y[static_cast<std::size_t>(i)] += dy; }
    return true;
}

bool geo_reflect(GeometryScene &scene, int index, char axis) {
    if (index < 0 || index >= scene.count) return false;
    auto &s = scene.shapes[static_cast<std::size_t>(index)];
    if (s.locked) return false;
    for (int i = 0; i < s.count; ++i) {
        auto &x = s.x[static_cast<std::size_t>(i)];
        auto &y = s.y[static_cast<std::size_t>(i)];
        if (axis == 'X' || axis == 'x') y = -y;
        else if (axis == 'Y' || axis == 'y') x = -x;
        else if (axis == 'O' || axis == 'o' || axis == '0') { x = -x; y = -y; }
        else return false;
    }
    return true;
}

bool geo_rotate(GeometryScene &scene, int index, double degrees, double cx, double cy) {
    if (index < 0 || index >= scene.count || !std::isfinite(degrees) || !std::isfinite(cx) || !std::isfinite(cy))
        return false;
    auto &s = scene.shapes[static_cast<std::size_t>(index)];
    if (s.locked) return false;
    const double a = degrees * kPi / 180.0, c = std::cos(a), sn = std::sin(a);
    for (int i = 0; i < s.count; ++i) {
        const double x = s.x[static_cast<std::size_t>(i)] - cx;
        const double y = s.y[static_cast<std::size_t>(i)] - cy;
        s.x[static_cast<std::size_t>(i)] = cx + x * c - y * sn;
        s.y[static_cast<std::size_t>(i)] = cy + x * sn + y * c;
    }
    return true;
}

bool geo_dilate(GeometryScene &scene, int index, double factor, double cx, double cy) {
    if (index < 0 || index >= scene.count || !std::isfinite(factor) || std::abs(factor) < 1e-12 ||
        std::abs(factor) > 1e6 || !std::isfinite(cx) || !std::isfinite(cy))
        return false;
    auto &s = scene.shapes[static_cast<std::size_t>(index)];
    if (s.locked) return false;
    for (int i = 0; i < s.count; ++i) {
        s.x[static_cast<std::size_t>(i)] = cx + (s.x[static_cast<std::size_t>(i)] - cx) * factor;
        s.y[static_cast<std::size_t>(i)] = cy + (s.y[static_cast<std::size_t>(i)] - cy) * factor;
    }
    return true;
}

bool geo_move_vertex(GeometryScene &scene, int index, int vertex, double x, double y) {
    if (index < 0 || index >= scene.count || !std::isfinite(x) || !std::isfinite(y) ||
        std::abs(x) > 1e6 || std::abs(y) > 1e6)
        return false;
    auto &s = scene.shapes[static_cast<std::size_t>(index)];
    if (s.locked || vertex < 0 || vertex >= s.count) return false;
    const double ox = s.x[static_cast<std::size_t>(vertex)];
    const double oy = s.y[static_cast<std::size_t>(vertex)];
    s.x[static_cast<std::size_t>(vertex)] = x;
    s.y[static_cast<std::size_t>(vertex)] = y;
    bool ok = true;
    if (s.kind == 0) ok = vertex == 0;
    else if (s.kind >= 1 && s.kind <= 4) {
        if (s.count != 2) ok = false;
        else ok = std::abs(s.x[1] - s.x[0]) + std::abs(s.y[1] - s.y[0]) > 1e-12;
    } else if (s.kind == 5) {
        if (s.count != 2) ok = false;
        else {
            const double dx = s.x[1] - s.x[0], dy = s.y[1] - s.y[0];
            ok = std::sqrt(dx * dx + dy * dy) > 1e-12;
        }
    } else if (s.kind == 6) {
        ok = s.count >= 3 && s.count <= 8;
        if (ok) {
            // Reject a vertex that collapses two consecutive polygon vertices.
            for (int i = 0; i < s.count; ++i) {
                const int j = (i + 1) % s.count;
                if (std::abs(s.x[static_cast<std::size_t>(i)] - s.x[static_cast<std::size_t>(j)]) +
                        std::abs(s.y[static_cast<std::size_t>(i)] - s.y[static_cast<std::size_t>(j)]) < 1e-12) {
                    ok = false;
                    break;
                }
            }
        }
    } else if (s.kind == 7) {
        ok = s.count >= 2 && s.count <= 16;
        if (ok && vertex + 1 < s.count &&
            std::abs(s.x[static_cast<std::size_t>(vertex)] - s.x[static_cast<std::size_t>(vertex + 1)]) +
                std::abs(s.y[static_cast<std::size_t>(vertex)] - s.y[static_cast<std::size_t>(vertex + 1)]) < 1e-12)
            ok = false;
        if (ok && vertex > 0 &&
            std::abs(s.x[static_cast<std::size_t>(vertex)] - s.x[static_cast<std::size_t>(vertex - 1)]) +
                std::abs(s.y[static_cast<std::size_t>(vertex)] - s.y[static_cast<std::size_t>(vertex - 1)]) < 1e-12)
            ok = false;
    } else ok = false;
    if (!ok) {
        s.x[static_cast<std::size_t>(vertex)] = ox;
        s.y[static_cast<std::size_t>(vertex)] = oy;
    }
    return ok;
}

bool geo_set_label(GeometryScene &scene, int index, std::string_view label) {
    if (index < 0 || index >= scene.count || label.size() > 16) return false;
    for (unsigned char c : label) if (c < 32 || c > 126) return false;
    scene.shapes[static_cast<std::size_t>(index)].label = std::string(label);
    return true;
}

bool geo_set_expr(GeometryScene &scene, int index, std::string_view expr) {
    if (index < 0 || index >= scene.count || expr.size() > 32) return false;
    for (unsigned char c : expr) if (c < 32 || c > 126) return false;
    scene.shapes[static_cast<std::size_t>(index)].expr = std::string(expr);
    return true;
}

bool geo_set_hidden(GeometryScene &scene, int index, bool hidden) {
    if (index < 0 || index >= scene.count) return false;
    scene.shapes[static_cast<std::size_t>(index)].hidden = hidden;
    return true;
}

bool geo_set_locked(GeometryScene &scene, int index, bool locked) {
    if (index < 0 || index >= scene.count) return false;
    scene.shapes[static_cast<std::size_t>(index)].locked = locked;
    return true;
}

bool geo_set_color(GeometryScene &scene, int index, int color) {
    if (index < 0 || index >= scene.count || color < 0 || color > 9) return false;
    scene.shapes[static_cast<std::size_t>(index)].color = static_cast<uint8_t>(color);
    return true;
}

int geo_hit_test(const GeometryScene &scene, double x, double y, double tolerance) {
    if (!std::isfinite(x) || !std::isfinite(y) || !(tolerance > 0)) return -1;
    int best = -1;
    double bestDist = tolerance;
    for (int i = 0; i < scene.count; ++i) {
        const auto &s = scene.shapes[static_cast<std::size_t>(i)];
        if (s.hidden || s.count <= 0) continue;
        double dist = 1e9;
        if (s.kind == 0) {
            dist = hypot_calc(x - s.x[0], y - s.y[0]);
        } else if (s.kind >= 1 && s.kind <= 4) {
            const double dx = s.x[1] - s.x[0], dy = s.y[1] - s.y[0];
            const double len2 = dx * dx + dy * dy;
            if (len2 > 1e-18) {
                double t = ((x - s.x[0]) * dx + (y - s.y[0]) * dy) / len2;
                if (s.kind == 1 || s.kind == 4) t = std::clamp(t, 0.0, 1.0);
                else if (s.kind == 3) t = std::max(t, 0.0);
                const double px = s.x[0] + t * dx, py = s.y[0] + t * dy;
                dist = hypot_calc(x - px, y - py);
            }
        } else if (s.kind == 5) {
            double cx, cy, r;
            if (circle_data(s, cx, cy, r)) dist = std::abs(hypot_calc(x - cx, y - cy) - r);
        } else if (s.kind == 6 || s.kind == 7) {
            const int segCount = s.kind == 7 ? s.count - 1 : s.count;
            for (int k = 0; k < segCount; ++k) {
                const int j = s.kind == 7 ? k + 1 : (k + 1) % s.count;
                const double x1 = s.x[static_cast<std::size_t>(k)], y1 = s.y[static_cast<std::size_t>(k)];
                const double dx = s.x[static_cast<std::size_t>(j)] - x1;
                const double dy = s.y[static_cast<std::size_t>(j)] - y1;
                const double len2 = dx * dx + dy * dy;
                double t = len2 > 1e-18 ? ((x - x1) * dx + (y - y1) * dy) / len2 : 0.0;
                t = std::clamp(t, 0.0, 1.0);
                const double d = hypot_calc(x - (x1 + t * dx), y - (y1 + t * dy));
                dist = std::min(dist, d);
            }
        }
        if (dist <= bestDist) {
            bestDist = dist;
            best = i;
        }
    }
    return best;
}

std::string geo_measure(const GeoShape &s, int index) {
    FastOut out;
    out << "OBJECT " << (index + 1) << "  ";
    if (s.kind == 0) {
        out << "POINT\n(" << fmt(s.x[0]) << ", " << fmt(s.y[0]) << ")";
    } else if (s.kind >= 1 && s.kind <= 4) {
        static const char *names[] = {"", "SEGMENT", "LINE", "RAY", "VECTOR"};
        const double dx = s.x[1] - s.x[0], dy = s.y[1] - s.y[0];
        const double len = std::sqrt(dx * dx + dy * dy);
        out << names[s.kind] << "\nLENGTH " << fmt(len) << "\nSLOPE " << (std::abs(dx) < 1e-12 ? std::string("undefined") : fmt(dy / dx))
            << "\nA(" << fmt(s.x[0]) << ", " << fmt(s.y[0]) << ")\nB(" << fmt(s.x[1]) << ", " << fmt(s.y[1]) << ")";
    } else if (s.kind == 5) {
        const double dx = s.x[1] - s.x[0], dy = s.y[1] - s.y[0];
        const double r = std::sqrt(dx * dx + dy * dy);
        out << "CIRCLE\nCENTER (" << fmt(s.x[0]) << ", " << fmt(s.y[0]) << ")\nRADIUS " << fmt(r)
            << "\nAREA " << fmt(kPi * r * r) << "\nCIRCUMFERENCE " << fmt(2 * kPi * r);
    } else if (s.kind == 6) {
        double perim = 0, area = 0;
        for (int i = 0; i < s.count; ++i) {
            const int j = (i + 1) % s.count;
            const double dx = s.x[static_cast<std::size_t>(j)] - s.x[static_cast<std::size_t>(i)];
            const double dy = s.y[static_cast<std::size_t>(j)] - s.y[static_cast<std::size_t>(i)];
            perim += std::sqrt(dx * dx + dy * dy);
            area += s.x[static_cast<std::size_t>(i)] * s.y[static_cast<std::size_t>(j)] -
                    s.x[static_cast<std::size_t>(j)] * s.y[static_cast<std::size_t>(i)];
        }
        out << (s.count == 3 ? "TRIANGLE" : s.count == 4 ? "QUADRILATERAL" : "POLYGON") << " (" << s.count << ")\nPERIMETER "
            << fmt(perim) << "\nAREA " << fmt(std::abs(area) / 2.0);
    } else if (s.kind == 7) {
        double length = 0;
        for (int i = 0; i + 1 < s.count; ++i) {
            const double dx = s.x[static_cast<std::size_t>(i + 1)] - s.x[static_cast<std::size_t>(i)];
            const double dy = s.y[static_cast<std::size_t>(i + 1)] - s.y[static_cast<std::size_t>(i)];
            length += std::sqrt(dx * dx + dy * dy);
        }
        const int last = s.count - 1;
        out << "STROKE (" << s.count << " pts)\nLENGTH " << fmt(length)
            << "\nSTART(" << fmt(s.x[0]) << ", " << fmt(s.y[0]) << ")\nEND("
            << fmt(s.x[static_cast<std::size_t>(last)]) << ", " << fmt(s.y[static_cast<std::size_t>(last)]) << ")";
    }
    return out.str();
}

std::string geo_serialize(const GeometryScene &scene) {
    FastOut out;
    out << "GEO4 " << scene.count << '\n';
    for (int i = 0; i < scene.count; ++i) {
        const auto &s = scene.shapes[static_cast<std::size_t>(i)];
        if (s.count < 1 || s.count > 16 || s.kind < 0 || s.kind > 7) continue;
        if (s.kind == 0 && s.count != 1) continue;
        if (s.kind >= 1 && s.kind <= 5 && s.count != 2) continue;
        if (s.kind == 6 && (s.count < 3 || s.count > 8)) continue;
        if (s.kind == 7 && (s.count < 2 || s.count > 16)) continue;
        out << s.kind << ' ' << s.count << ' ' << (s.hidden ? 1 : 0) << ' ' << int(s.color) << ' '
            << (s.locked ? 1 : 0) << ' ' << quoted(s.label) << ' ' << quoted(s.expr);
        for (int j = 0; j < s.count; ++j) {
            out << ' ' << setprecision(12) << s.x[static_cast<std::size_t>(j)] << ' '
                << s.y[static_cast<std::size_t>(j)];
        }
        out << '\n';
    }
    return out.str();
}

bool geo_deserialize(std::string_view data, GeometryScene &scene) {
    FastIn in{std::string(data)};
    std::string magic;
    int count = 0;
    if (!(in >> magic >> count) || (magic != "GEO1" && magic != "GEO2" && magic != "GEO3" && magic != "GEO4") ||
        count < 0 || count > GeometryScene::kMaxShapes)
        return false;
    const bool v2 = magic == "GEO2" || magic == "GEO3" || magic == "GEO4";
    const bool v3 = magic == "GEO3" || magic == "GEO4";
    const bool v4 = magic == "GEO4";
    GeometryScene tmp;
    for (int i = 0; i < count; ++i) {
        int kind = 0, n = 0, hidden = 0;
        if (!(in >> kind >> n >> hidden) || kind < 0 || kind > (v4 ? 7 : 6) || n < 1 || n > (v4 ? 16 : 8) ||
            (hidden != 0 && hidden != 1)) return false;
        if (kind == 0 && n != 1) return false;
        if ((kind >= 1 && kind <= 5) && n != 2) return false;
        if (kind == 6 && (n < 3 || n > 8)) return false;
        if (kind == 7 && (n < 2 || n > 16)) return false;
        GeoShape s;
        s.kind = kind; s.count = n; s.hidden = hidden != 0;
        if (v2) {
            int color = 0, locked = 0;
            if (!(in >> color >> locked >> quoted(s.label)) || color < 0 || color > 9 ||
                (locked != 0 && locked != 1) || s.label.size() > 16)
                return false;
            for (unsigned char c : s.label) if (c < 32 || c > 126) return false;
            s.color = static_cast<uint8_t>(color);
            s.locked = locked != 0;
            if (v3) {
                if (!(in >> quoted(s.expr)) || s.expr.size() > 32) return false;
                for (unsigned char c : s.expr) if (c < 32 || c > 126) return false;
            }
        }
        for (int j = 0; j < n; ++j)
            if (!(in >> s.x[static_cast<std::size_t>(j)] >> s.y[static_cast<std::size_t>(j)]) ||
                !std::isfinite(s.x[static_cast<std::size_t>(j)]) ||
                !std::isfinite(s.y[static_cast<std::size_t>(j)]))
                return false;
        tmp.shapes[static_cast<std::size_t>(tmp.count++)] = s;
    }
    std::string tail;
    if (in >> tail) return false;
    scene = tmp;
    return true;
}

} // namespace pc
