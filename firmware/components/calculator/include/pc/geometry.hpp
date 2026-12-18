#pragma once
#include <array>
#include <cstdint>
#include <string>
#include <string_view>

namespace pc {

// Bounded dynamic-geometry scene (16 shapes, up to 16 points for strokes, 8 vertices for polygons).
// kind: 0 Point, 1 Segment, 2 Line, 3 Ray, 4 Vector, 5 Circle, 6 Polygon, 7 Stroke (2..16 points).
// Circle stores centre at point 0 and a point on the circumference at point 1.
struct GeoShape {
    int kind = 0;
    int count = 0;
    std::array<double, 16> x{};
    std::array<double, 16> y{};
    bool hidden = false;
    bool locked = false;
    uint8_t color = 0; // 0 default, 1..9 palette index
    std::string label; // static label (<=16 chars)
    std::string expr;  // optional dynamic label expression (<=32 chars)
};

struct GeometryScene {
    static constexpr int kMaxShapes = 16;
    std::array<GeoShape, kMaxShapes> shapes{};
    int count = 0;
};

void geo_template(GeometryScene &scene, int shape);
void geo_clear(GeometryScene &scene);
bool geo_add_point(GeometryScene &scene, double x, double y);
bool geo_add_segment(GeometryScene &scene, double x1, double y1, double x2, double y2, int kind = 1);
bool geo_add_circle(GeometryScene &scene, double cx, double cy, double radius);
bool geo_add_circle_through(GeometryScene &scene, double cx, double cy, double px, double py);
bool geo_add_polygon(GeometryScene &scene, const double *xs, const double *ys, int n);
bool geo_add_regular_polygon(GeometryScene &scene, double cx, double cy, double radius, int sides);
bool geo_add_stroke(GeometryScene &scene, const double *xs, const double *ys, int n);
bool geo_add_bezier(GeometryScene &scene, double x0, double y0, double x1, double y1,
                    double x2, double y2, double x3, double y3);
bool geo_add_midpoint(GeometryScene &scene, int index);
bool geo_add_perpendicular_bisector(GeometryScene &scene, int index);
bool geo_add_parallel(GeometryScene &scene, int index, double px, double py);
bool geo_add_perpendicular(GeometryScene &scene, int index, double px, double py);
bool geo_add_intersections(GeometryScene &scene, int a, int b);
bool geo_delete(GeometryScene &scene, int index);
bool geo_translate(GeometryScene &scene, int index, double dx, double dy);
bool geo_reflect(GeometryScene &scene, int index, char axis); // 'X', 'Y', 'O'
bool geo_rotate(GeometryScene &scene, int index, double degrees, double cx, double cy);
bool geo_dilate(GeometryScene &scene, int index, double factor, double cx, double cy);
bool geo_move_vertex(GeometryScene &scene, int index, int vertex, double x, double y);
bool geo_set_label(GeometryScene &scene, int index, std::string_view label);
bool geo_set_expr(GeometryScene &scene, int index, std::string_view expr);
bool geo_set_hidden(GeometryScene &scene, int index, bool hidden);
bool geo_set_locked(GeometryScene &scene, int index, bool locked);
bool geo_set_color(GeometryScene &scene, int index, int color);
int geo_hit_test(const GeometryScene &scene, double x, double y, double tolerance);
std::string geo_measure(const GeoShape &shape, int index);
std::string geo_serialize(const GeometryScene &scene);
bool geo_deserialize(std::string_view data, GeometryScene &scene);

} // namespace pc
