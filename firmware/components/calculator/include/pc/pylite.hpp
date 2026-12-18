#pragma once
#include <cstddef>
#include <string>
#include <string_view>
#include <vector>

namespace pc {

// One simulated drawing operation emitted by a PyLite script. PyLite never
// touches a display: the caller scales/maps these commands to the UI.
//
// Field layout by Type (the extra `color` field is authoritative; `c` mirrors
// it where the geometry leaves room, for convenience):
//   Clear : color (0-15, default 0)                     [c = color]
//   Pixel : a=x, b=y, c=color                           [color]
//   Line  : a=x1, b=y1, c=x2, d=y2                      [color]
//   Rect  : a=x, b=y, c=width, d=height                 [color]
//   Circle: a=center_x, b=center_y, c=radius            [d = color, color]
//   Text  : a=x, b=y, c=color, text=string              [color]
// Coordinates are floating point in the Casio-like 192x384 drawing space;
// the caller may scale/clip. Coordinates/sizes must be within +/-1,000,000 so
// UI integer scaling stays safe. Explicit colors must be integers 0-15. An
// omitted color uses palette index 1 (white foreground) for pixels/lines/
// shapes/text and for turtle strokes, and index 0 (black background) for
// clear_screen().
struct PyDrawCommand {
    enum class Type { Clear, Pixel, Line, Rect, Circle, Text };
    Type type = Type::Pixel;
    double a = 0, b = 0, c = 0, d = 0; // coordinates/sizes/color index
    std::string text;
    int color = 0; // 0-15, authoritative color index
};

struct PyRunResult {
    bool ok = false;
    std::string output;               // joined print() output (bounded)
    std::string error;                // "line N: Kind: detail" when possible
    std::vector<PyDrawCommand> draw;  // bounded drawing commands
    int steps = 0;
};

// Limits enforced by the implementation. Caller-supplied limits are clamped
// to these hard ceilings; the defaults are the values below.
inline constexpr std::size_t kPyLiteMaxSourceBytes = 8192;
inline constexpr int kPyLiteMaxSteps = 1000000;
inline constexpr std::size_t kPyLiteMaxOutputBytes = 65536;
inline constexpr std::size_t kPyLiteMaxDrawCommands = 10000;
inline constexpr std::size_t kPyLiteMaxStringBytes = 4096;
inline constexpr std::size_t kPyLiteMaxListLength = 256;
inline constexpr int kPyLiteMaxCallDepth = 16;
// Additional internal caps: 2048 syntax nodes, expression/evaluation nesting
// 64/128, 256 variables per scope, 8 parameters, 32 call arguments, 64 elif
// clauses, 256 KiB live string data, 8192 live list slots across all lists,
// 16 KiB of draw text.
// Hitting output, draw, step or memory limits stops the script with ok=false
// and preserves whatever bounded output/draw commands were produced so far.

// Run a bounded Python-subset script. Never throws; all failures are reported
// in PyRunResult::error with ok == false. Empty/whitespace-only source returns
// ok == true with no output. Integral numeric values are printed without a
// trailing ".0" (e.g. 4 / 2 prints "2"); other values use up to 15 significant
// digits.
PyRunResult run_pylite(std::string_view source, int max_steps = 20000,
                       std::size_t max_output = 4096, std::size_t max_draw = 2000);

// ASCII-only quick reference and sample script for the on-device help screen.
std::string_view pylite_help_text();

} // namespace pc
