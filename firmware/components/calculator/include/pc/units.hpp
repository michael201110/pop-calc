#pragma once
#include <string>
#include <string_view>

namespace pc {

// A unit within a category. `factor` is the multiplier that converts a value
// in this unit to the category's base unit. Temperatures are affine rather
// than purely multiplicative and are handled specially by convert_unit().
struct Unit {
    const char *id;    // short ASCII symbol, e.g. "km", "degC" is not used; "C"
    const char *name;  // human-readable ASCII name
    double factor;     // value_in_base = value_in_unit * factor
};

// Categories (12): Length, Mass, Temperature, Time, Speed, Area, Volume,
// Energy, Pressure, Power, Angle, Data.
//
// Base units: Length m, Mass kg, Temperature K (affine), Time s, Speed m/s,
// Area m2, Volume L, Energy J, Pressure Pa, Power W, Angle rad, Data byte.
// Volume uses US liquid measures for gal/qt/pt/cup/fl oz/tbsp/tsp; "impgal" is
// the imperial gallon. "cal" is the thermochemical calorie (4.184 J), "BTU"
// is the International Table BTU, "year" is the Julian year (365.25 days),
// and "mach" is 340.3 m/s (approximate sea-level value). "KB/MB/GB/TB" use
// decimal powers of 1000; "KiB/MiB/GiB/TiB" use powers of 1024.

int unit_category_count();
const char *unit_category_name(int category);
int unit_count(int category);
const Unit &unit_at(int category, int index);

// Case-insensitive lookup (leading/trailing whitespace ignored). Common
// aliases such as "meters", "degC", "fl oz", "kph", "sq ft" are accepted.
// find_unit_category() searches category names and returns -1 if not found.
// find_unit() searches id, name and aliases inside `category`, returning -1
// if the category or unit is unknown.
int find_unit_category(std::string_view nameOrId);
int find_unit(int category, std::string_view nameOrId);

// Convert `value` from unit index `from` to unit index `to` in `category`.
// Temperature conversions are affine (C/F/K) and all other conversions are
// multiplicative. Input and output must be finite; absolute zero is not
// enforced. On failure returns false with `out = 0` and a non-empty `error`.
// On success returns true, writes the converted value to `out`, and clears
// `error`.
bool convert_unit(double value, int category, int from, int to, double &out, std::string &error);

// Format a conversion result with up to `digits` significant digits (clamped
// to 1..17). Non-finite values are shown as "NaN", "inf" or "-inf".
std::string format_unit_result(double value, int digits = 10);

} // namespace pc
