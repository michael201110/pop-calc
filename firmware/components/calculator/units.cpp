#include "pc/units.hpp"
#include <cctype>
#include <cmath>
#include <cstdio>
#include <new>
#include <string>

namespace pc {
namespace {

constexpr double kPi = 3.14159265358979323846;
constexpr int kTemperatureCategory = 2;

const Unit kLength[] = {
    {"m", "Meter", 1.0},
    {"km", "Kilometer", 1000.0},
    {"cm", "Centimeter", 0.01},
    {"mm", "Millimeter", 0.001},
    {"um", "Micrometer", 1e-6},
    {"nm", "Nanometer", 1e-9},
    {"mi", "Mile", 1609.344},
    {"yd", "Yard", 0.9144},
    {"ft", "Foot", 0.3048},
    {"in", "Inch", 0.0254},
    {"nmi", "Nautical mile", 1852.0},
    {"ly", "Light-year", 9.4607304725808e15},
    {"au", "Astronomical unit", 149597870700.0},
};

const Unit kMass[] = {
    {"kg", "Kilogram", 1.0},
    {"g", "Gram", 0.001},
    {"mg", "Milligram", 1e-6},
    {"ug", "Microgram", 1e-9},
    {"t", "Metric ton", 1000.0},
    {"lb", "Pound", 0.45359237},
    {"oz", "Ounce", 0.028349523125},
    {"st", "Stone", 6.35029318},
    {"ct", "Carat", 0.0002},
    {"ton", "Short ton", 907.18474},
};

// Temperature factors are placeholders; convert_unit() handles the affine
// Celsius / Fahrenheit / Kelvin relations.
const Unit kTemperature[] = {
    {"C", "Celsius", 1.0},
    {"F", "Fahrenheit", 1.0},
    {"K", "Kelvin", 1.0},
};

const Unit kTime[] = {
    {"s", "Second", 1.0},
    {"ms", "Millisecond", 1e-3},
    {"us", "Microsecond", 1e-6},
    {"ns", "Nanosecond", 1e-9},
    {"min", "Minute", 60.0},
    {"h", "Hour", 3600.0},
    {"day", "Day", 86400.0},
    {"week", "Week", 604800.0},
    {"year", "Year", 31557600.0},
};

const Unit kSpeed[] = {
    {"m/s", "Meter per second", 1.0},
    {"km/h", "Kilometer per hour", 1000.0 / 3600.0},
    {"mph", "Mile per hour", 1609.344 / 3600.0},
    {"knot", "Knot", 1852.0 / 3600.0},
    {"ft/s", "Foot per second", 0.3048},
    {"km/s", "Kilometer per second", 1000.0},
    {"c", "Speed of light", 299792458.0},
    {"mach", "Mach (sea level)", 340.3},
};

const Unit kArea[] = {
    {"m2", "Square meter", 1.0},
    {"cm2", "Square centimeter", 1e-4},
    {"mm2", "Square millimeter", 1e-6},
    {"km2", "Square kilometer", 1e6},
    {"ha", "Hectare", 1e4},
    {"acre", "Acre", 4046.8564224},
    {"ft2", "Square foot", 0.09290304},
    {"in2", "Square inch", 0.00064516},
    {"mi2", "Square mile", 2589988.110336},
    {"yd2", "Square yard", 0.83612736},
};

const Unit kVolume[] = {
    {"L", "Liter", 1.0},
    {"mL", "Milliliter", 0.001},
    {"m3", "Cubic meter", 1000.0},
    {"cm3", "Cubic centimeter", 0.001},
    {"gal", "US gallon", 3.785411784},
    {"qt", "US quart", 0.946352946},
    {"pt", "US pint", 0.473176473},
    {"cup", "US cup", 0.2365882365},
    {"fl oz", "US fluid ounce", 0.0295735295625},
    {"tbsp", "US tablespoon", 0.01478676478125},
    {"tsp", "US teaspoon", 0.00492892159375},
    {"impgal", "Imperial gallon", 4.54609},
    {"bbl", "Oil barrel", 158.987294928},
};

const Unit kEnergy[] = {
    {"J", "Joule", 1.0},
    {"kJ", "Kilojoule", 1000.0},
    {"MJ", "Megajoule", 1e6},
    {"cal", "Calorie (thermochemical)", 4.184},
    {"kcal", "Kilocalorie", 4184.0},
    {"Wh", "Watt-hour", 3600.0},
    {"kWh", "Kilowatt-hour", 3.6e6},
    {"eV", "Electronvolt", 1.602176634e-19},
    {"BTU", "British thermal unit (IT)", 1055.05585262},
    {"ftlb", "Foot-pound force", 1.3558179483314004},
    {"erg", "Erg", 1e-7},
};

const Unit kPressure[] = {
    {"Pa", "Pascal", 1.0},
    {"kPa", "Kilopascal", 1000.0},
    {"MPa", "Megapascal", 1e6},
    {"bar", "Bar", 1e5},
    {"mbar", "Millibar", 100.0},
    {"atm", "Atmosphere", 101325.0},
    {"mmHg", "Millimeter of mercury", 133.322387415},
    {"torr", "Torr", 101325.0 / 760.0},
    {"psi", "Pound per square inch", 6894.757293168361},
    {"inHg", "Inch of mercury", 3386.389},
};

const Unit kPower[] = {
    {"W", "Watt", 1.0},
    {"mW", "Milliwatt", 0.001},
    {"kW", "Kilowatt", 1000.0},
    {"MW", "Megawatt", 1e6},
    {"hp", "Mechanical horsepower", 745.6998715822702},
    {"hpM", "Metric horsepower", 735.49875},
    {"BTU/h", "BTU per hour", 1055.05585262 / 3600.0},
    {"ftlb/s", "Foot-pound per second", 1.3558179483314004},
    {"cal/s", "Calorie per second", 4.184},
};

const Unit kAngle[] = {
    {"deg", "Degree", kPi / 180.0},
    {"rad", "Radian", 1.0},
    {"grad", "Gradian", kPi / 200.0},
    {"arcmin", "Arcminute", kPi / 10800.0},
    {"arcsec", "Arcsecond", kPi / 648000.0},
    {"rev", "Revolution", 2.0 * kPi},
    {"mrad", "Milliradian", 1e-3},
    {"mil", "NATO mil", 2.0 * kPi / 6400.0},
    {"quad", "Quadrant (90 degrees)", kPi / 2.0},
};

const Unit kData[] = {
    {"bit", "Bit", 0.125},
    {"byte", "Byte", 1.0},
    {"KB", "Kilobyte (1000)", 1e3},
    {"MB", "Megabyte (1000^2)", 1e6},
    {"GB", "Gigabyte (1000^3)", 1e9},
    {"TB", "Terabyte (1000^4)", 1e12},
    {"KiB", "Kibibyte (1024)", 1024.0},
    {"MiB", "Mebibyte (1024^2)", 1048576.0},
    {"GiB", "Gibibyte (1024^3)", 1073741824.0},
    {"TiB", "Tebibyte (1024^4)", 1099511627776.0},
    {"kbit", "Kilobit (1000 bits)", 125.0},
    {"Mbit", "Megabit (1000^2 bits)", 125000.0},
    {"Gbit", "Gigabit (1000^3 bits)", 125000000.0},
};

struct Category {
    const char *name;
    const Unit *units;
    int count;
};

template <std::size_t N> constexpr int count_of(const Unit (&)[N]) { return static_cast<int>(N); }

const Category kCategories[] = {
    {"Length", kLength, count_of(kLength)},
    {"Mass", kMass, count_of(kMass)},
    {"Temperature", kTemperature, count_of(kTemperature)},
    {"Time", kTime, count_of(kTime)},
    {"Speed", kSpeed, count_of(kSpeed)},
    {"Area", kArea, count_of(kArea)},
    {"Volume", kVolume, count_of(kVolume)},
    {"Energy", kEnergy, count_of(kEnergy)},
    {"Pressure", kPressure, count_of(kPressure)},
    {"Power", kPower, count_of(kPower)},
    {"Angle", kAngle, count_of(kAngle)},
    {"Data", kData, count_of(kData)},
};
constexpr int kCategoryCount = static_cast<int>(sizeof(kCategories) / sizeof(kCategories[0]));

struct Alias {
    int category;
    int unit;
    const char *text;
};

const Alias kAliases[] = {
    // Length
    {0, 0, "meter"}, {0, 0, "meters"}, {0, 0, "metre"}, {0, 0, "metres"},
    {0, 1, "kilometer"}, {0, 1, "kilometers"}, {0, 1, "kilometre"}, {0, 1, "kilometres"},
    {0, 2, "centimeter"}, {0, 2, "centimeters"}, {0, 2, "centimetre"}, {0, 2, "centimetres"},
    {0, 3, "millimeter"}, {0, 3, "millimeters"}, {0, 3, "millimetre"}, {0, 3, "millimetres"},
    {0, 4, "micrometer"}, {0, 4, "micrometers"}, {0, 4, "micron"}, {0, 4, "microns"},
    {0, 5, "nanometer"}, {0, 5, "nanometers"}, {0, 5, "nanometre"}, {0, 5, "nanometres"},
    {0, 6, "mile"}, {0, 6, "miles"},
    {0, 7, "yard"}, {0, 7, "yards"},
    {0, 8, "foot"}, {0, 8, "feet"},
    {0, 9, "inch"}, {0, 9, "inches"},
    {0, 10, "nautical mile"}, {0, 10, "nautical miles"},
    {0, 11, "light year"}, {0, 11, "light-year"}, {0, 11, "lightyear"}, {0, 11, "light years"},
    {0, 12, "astronomical unit"}, {0, 12, "astronomical units"},
    // Mass
    {1, 0, "kilogram"}, {1, 0, "kilograms"}, {1, 0, "kilo"}, {1, 0, "kilos"},
    {1, 1, "gram"}, {1, 1, "grams"}, {1, 1, "gm"},
    {1, 2, "milligram"}, {1, 2, "milligrams"},
    {1, 3, "microgram"}, {1, 3, "micrograms"}, {1, 3, "mcg"},
    {1, 4, "tonne"}, {1, 4, "tonnes"}, {1, 4, "metric ton"}, {1, 4, "metric tons"},
    {1, 5, "pound"}, {1, 5, "pounds"}, {1, 5, "lbs"},
    {1, 6, "ounce"}, {1, 6, "ounces"},
    {1, 7, "stone"}, {1, 7, "stones"},
    {1, 8, "carat"}, {1, 8, "carats"},
    {1, 9, "short ton"}, {1, 9, "short tons"}, {1, 9, "us ton"},
    // Temperature
    {2, 0, "degC"}, {2, 0, "deg C"}, {2, 0, "celsius"}, {2, 0, "centigrade"},
    {2, 1, "degF"}, {2, 1, "deg F"}, {2, 1, "fahrenheit"},
    {2, 2, "kelvin"}, {2, 2, "degK"},
    // Time
    {3, 0, "sec"}, {3, 0, "secs"}, {3, 0, "second"}, {3, 0, "seconds"},
    {3, 1, "millisecond"}, {3, 1, "milliseconds"}, {3, 1, "msec"},
    {3, 2, "microsecond"}, {3, 2, "microseconds"}, {3, 2, "usec"},
    {3, 3, "nanosecond"}, {3, 3, "nanoseconds"}, {3, 3, "nsec"},
    {3, 4, "mins"}, {3, 4, "minute"}, {3, 4, "minutes"},
    {3, 5, "hr"}, {3, 5, "hrs"}, {3, 5, "hour"}, {3, 5, "hours"},
    {3, 6, "days"}, {3, 6, "d"},
    {3, 7, "weeks"}, {3, 7, "wk"},
    {3, 8, "years"}, {3, 8, "yr"}, {3, 8, "yrs"}, {3, 8, "julian year"},
    // Speed
    {4, 0, "mps"}, {4, 0, "meters per second"}, {4, 0, "metres per second"},
    {4, 1, "kph"}, {4, 1, "kmh"}, {4, 1, "km/hr"}, {4, 1, "kilometers per hour"},
    {4, 1, "kilometres per hour"},
    {4, 2, "mi/h"}, {4, 2, "miles per hour"},
    {4, 3, "knots"}, {4, 3, "kn"}, {4, 3, "kt"},
    {4, 4, "fps"}, {4, 4, "feet per second"}, {4, 4, "foot per second"},
    {4, 5, "kmps"},
    {4, 6, "lightspeed"}, {4, 6, "speed of light"},
    {4, 7, "mach number"},
    // Area
    {5, 0, "m^2"}, {5, 0, "sq m"}, {5, 0, "square meter"}, {5, 0, "square metre"},
    {5, 0, "square meters"}, {5, 0, "square metres"},
    {5, 1, "cm^2"}, {5, 1, "sq cm"}, {5, 1, "square centimeter"}, {5, 1, "square centimetre"},
    {5, 2, "mm^2"}, {5, 2, "sq mm"}, {5, 2, "square millimeter"}, {5, 2, "square millimetre"},
    {5, 3, "km^2"}, {5, 3, "sq km"}, {5, 3, "square kilometer"}, {5, 3, "square kilometre"},
    {5, 4, "hectare"}, {5, 4, "hectares"},
    {5, 5, "acres"},
    {5, 6, "ft^2"}, {5, 6, "sq ft"}, {5, 6, "square foot"}, {5, 6, "square feet"},
    {5, 7, "in^2"}, {5, 7, "sq in"}, {5, 7, "square inch"}, {5, 7, "square inches"},
    {5, 8, "mi^2"}, {5, 8, "sq mi"}, {5, 8, "square mile"}, {5, 8, "square miles"},
    {5, 9, "yd^2"}, {5, 9, "sq yd"}, {5, 9, "square yard"}, {5, 9, "square yards"},
    // Volume
    {6, 0, "liter"}, {6, 0, "liters"}, {6, 0, "litre"}, {6, 0, "litres"},
    {6, 1, "milliliter"}, {6, 1, "milliliters"}, {6, 1, "millilitre"}, {6, 1, "millilitres"},
    {6, 2, "m^3"}, {6, 2, "cubic meter"}, {6, 2, "cubic metre"}, {6, 2, "cubic meters"},
    {6, 2, "cubic metres"},
    {6, 3, "cm^3"}, {6, 3, "cubic centimeter"}, {6, 3, "cubic centimetre"}, {6, 3, "cc"},
    {6, 4, "gallon"}, {6, 4, "gallons"}, {6, 4, "us gal"}, {6, 4, "us gallon"},
    {6, 4, "us gallons"},
    {6, 5, "quart"}, {6, 5, "quarts"}, {6, 5, "us qt"},
    {6, 6, "pint"}, {6, 6, "pints"}, {6, 6, "us pt"},
    {6, 7, "cups"}, {6, 7, "us cup"},
    {6, 8, "floz"}, {6, 8, "fl_oz"}, {6, 8, "fluid ounce"}, {6, 8, "fluid ounces"},
    {6, 8, "us fl oz"},
    {6, 9, "tablespoon"}, {6, 9, "tablespoons"}, {6, 9, "tbs"},
    {6, 10, "teaspoon"}, {6, 10, "teaspoons"},
    {6, 11, "imperial gallon"}, {6, 11, "imperial gallons"}, {6, 11, "uk gallon"},
    {6, 11, "uk gal"},
    {6, 12, "barrel"}, {6, 12, "barrels"}, {6, 12, "oil barrel"},
    // Energy
    {7, 0, "joule"}, {7, 0, "joules"},
    {7, 1, "kilojoule"}, {7, 1, "kilojoules"},
    {7, 2, "megajoule"}, {7, 2, "megajoules"},
    {7, 3, "calorie"}, {7, 3, "calories"},
    {7, 4, "kilocalorie"}, {7, 4, "kilocalories"}, {7, 4, "food calorie"},
    {7, 5, "watt hour"}, {7, 5, "watt-hour"}, {7, 5, "watthour"},
    {7, 6, "kilowatt hour"}, {7, 6, "kilowatt-hour"},
    {7, 7, "electronvolt"}, {7, 7, "electron volts"}, {7, 7, "electron-volt"},
    {7, 8, "btu"}, {7, 8, "british thermal unit"},
    {7, 9, "ft-lb"}, {7, 9, "ft-lbf"}, {7, 9, "ft*lbf"}, {7, 9, "ft lbf"},
    {7, 9, "ft lb"}, {7, 9, "foot pound"}, {7, 9, "foot-pound"}, {7, 9, "foot pounds"},
    {7, 9, "foot-pound force"},
    {7, 10, "ergs"},
    // Pressure
    {8, 0, "pascal"}, {8, 0, "pascals"},
    {8, 1, "kilopascal"}, {8, 1, "kilopascals"},
    {8, 2, "megapascal"}, {8, 2, "megapascals"},
    {8, 3, "bars"},
    {8, 4, "millibar"}, {8, 4, "millibars"}, {8, 4, "mb"},
    {8, 5, "atmosphere"}, {8, 5, "atmospheres"}, {8, 5, "atms"},
    {8, 6, "mm hg"}, {8, 6, "mmhg"}, {8, 6, "millimeter of mercury"},
    {8, 7, "torrs"},
    {8, 8, "pounds per square inch"},
    {8, 9, "in hg"}, {8, 9, "inhg"}, {8, 9, "inch of mercury"},
    // Power
    {9, 0, "watt"}, {9, 0, "watts"},
    {9, 1, "milliwatt"}, {9, 1, "milliwatts"},
    {9, 2, "kilowatt"}, {9, 2, "kilowatts"},
    {9, 3, "megawatt"}, {9, 3, "megawatts"},
    {9, 4, "horsepower"}, {9, 4, "mechanical horsepower"}, {9, 4, "imperial hp"},
    {9, 5, "metric horsepower"}, {9, 5, "metric hp"}, {9, 5, "ps"},
    {9, 6, "btu/h"}, {9, 6, "btu/hr"}, {9, 6, "btu per hour"},
    {9, 7, "ft-lb/s"}, {9, 7, "foot-pound per second"},
    {9, 8, "calorie per second"},
    // Angle
    {10, 0, "degree"}, {10, 0, "degrees"},
    {10, 1, "radian"}, {10, 1, "radians"},
    {10, 2, "gradian"}, {10, 2, "gradians"}, {10, 2, "gon"}, {10, 2, "gons"},
    {10, 2, "grads"},
    {10, 3, "arcminute"}, {10, 3, "arcminutes"}, {10, 3, "arc minute"},
    {10, 4, "arcsecond"}, {10, 4, "arcseconds"}, {10, 4, "arc second"},
    {10, 5, "revolution"}, {10, 5, "revolutions"}, {10, 5, "turn"}, {10, 5, "turns"},
    {10, 5, "cycle"}, {10, 5, "cycles"},
    {10, 6, "milliradian"}, {10, 6, "milliradians"},
    {10, 7, "nato mil"}, {10, 7, "mils"},
    {10, 8, "quadrant"}, {10, 8, "quadrants"}, {10, 8, "right angle"},
    // Data
    {11, 0, "bits"},
    {11, 1, "bytes"},
    {11, 2, "kilobyte"}, {11, 2, "kilobytes"},
    {11, 3, "megabyte"}, {11, 3, "megabytes"},
    {11, 4, "gigabyte"}, {11, 4, "gigabytes"},
    {11, 5, "terabyte"}, {11, 5, "terabytes"},
    {11, 6, "kibibyte"}, {11, 6, "kibibytes"},
    {11, 7, "mebibyte"}, {11, 7, "mebibytes"},
    {11, 8, "gibibyte"}, {11, 8, "gibibytes"},
    {11, 9, "tebibyte"}, {11, 9, "tebibytes"},
    {11, 10, "kilobit"}, {11, 10, "kilobits"},
    {11, 11, "megabit"}, {11, 11, "megabits"},
    {11, 12, "gigabit"}, {11, 12, "gigabits"},
};
constexpr std::size_t kAliasCount = sizeof(kAliases) / sizeof(kAliases[0]);

bool valid_category(int category) { return category >= 0 && category < kCategoryCount; }

std::string trim_copy(std::string_view text) {
    std::size_t begin = 0;
    std::size_t end = text.size();
    while (begin < end && std::isspace(static_cast<unsigned char>(text[begin])))
        ++begin;
    while (end > begin && std::isspace(static_cast<unsigned char>(text[end - 1])))
        --end;
    std::string out;
    out.reserve(end - begin);
    for (std::size_t i = begin; i < end; ++i) {
        char c = text[i];
        if (c == '\t' || c == '\n' || c == '\r')
            c = ' ';
        out.push_back(c);
    }
    return out;
}

std::string lowercase(std::string_view text) {
    std::string out;
    out.reserve(text.size());
    for (char c : text)
        out.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
    return out;
}

bool same_ignoring_case(std::string_view a, std::string_view b) {
    if (a.size() != b.size())
        return false;
    for (std::size_t i = 0; i < a.size(); ++i) {
        if (std::tolower(static_cast<unsigned char>(a[i])) !=
            std::tolower(static_cast<unsigned char>(b[i])))
            return false;
    }
    return true;
}

int temperature_index(const Unit &u) {
    if (u.id[0] == 'C' && u.id[1] == '\0')
        return 0;
    if (u.id[0] == 'F' && u.id[1] == '\0')
        return 1;
    return 2;
}

double to_kelvin(double value, int index) {
    switch (index) {
    case 0:
        return value + 273.15;
    case 1:
        return (value - 32.0) * (5.0 / 9.0) + 273.15;
    default:
        return value;
    }
}

double from_kelvin(double kelvin, int index) {
    switch (index) {
    case 0:
        return kelvin - 273.15;
    case 1:
        return (kelvin - 273.15) * (9.0 / 5.0) + 32.0;
    default:
        return kelvin;
    }
}

} // namespace

int unit_category_count() { return kCategoryCount; }

const char *unit_category_name(int category) {
    return valid_category(category) ? kCategories[category].name : "";
}

int unit_count(int category) {
    return valid_category(category) ? kCategories[category].count : 0;
}

const Unit &unit_at(int category, int index) {
    static const Unit invalid = {"", "", 0.0};
    if (!valid_category(category))
        return invalid;
    const Category &c = kCategories[category];
    if (index < 0 || index >= c.count)
        return invalid;
    return c.units[index];
}

int find_unit_category(std::string_view nameOrId) {
#if defined(__cpp_exceptions)
    try {
#endif
        std::string raw = trim_copy(nameOrId);
        if (raw.empty())
            return -1;
        // Exact-case name match first, then case-insensitive.
        for (int i = 0; i < kCategoryCount; ++i) {
            if (raw == kCategories[i].name)
                return i;
        }
        for (int i = 0; i < kCategoryCount; ++i) {
            if (same_ignoring_case(raw, kCategories[i].name))
                return i;
        }
#if defined(__cpp_exceptions)
    } catch (...) {
    }
#endif
    return -1;
}

int find_unit(int category, std::string_view nameOrId) {
    if (!valid_category(category))
        return -1;
#if defined(__cpp_exceptions)
    try {
#endif
        std::string raw = trim_copy(nameOrId);
        if (raw.empty())
            return -1;
        // Common single-letter data symbols whose case is significant.
        if (category == 11) {
            if (raw == "B")
                return 1; // byte
            if (raw == "b")
                return 0; // bit
        }
        std::string key = lowercase(raw);
        const Category &c = kCategories[category];
        // 1. Exact-case id or name so SI case distinctions survive
        //    (e.g. "mW" milliwatt vs "MW" megawatt).
        for (int i = 0; i < c.count; ++i) {
            if (raw == c.units[i].id || raw == c.units[i].name)
                return i;
        }
        // 2. Case-insensitive id or name.
        for (int i = 0; i < c.count; ++i) {
            if (same_ignoring_case(key, c.units[i].id) || same_ignoring_case(key, c.units[i].name))
                return i;
        }
        // 3. Case-insensitive aliases.
        for (std::size_t i = 0; i < kAliasCount; ++i) {
            if (kAliases[i].category == category && same_ignoring_case(key, kAliases[i].text)) {
                if (kAliases[i].unit >= 0 && kAliases[i].unit < c.count)
                    return kAliases[i].unit;
            }
        }
#if defined(__cpp_exceptions)
    } catch (...) {
    }
#endif
    return -1;
}

bool convert_unit(double value, int category, int from, int to, double &out, std::string &error) {
    out = 0.0;
    error.clear();
#if defined(__cpp_exceptions)
    try {
#endif
        if (!valid_category(category)) {
            error = "Invalid unit category";
            return false;
        }
        const Category &c = kCategories[category];
        if (from < 0 || from >= c.count) {
            error = "Invalid source unit";
            return false;
        }
        if (to < 0 || to >= c.count) {
            error = "Invalid target unit";
            return false;
        }
        if (!std::isfinite(value)) {
            error = "Input value must be finite";
            return false;
        }
        double result = 0.0;
        if (category == kTemperatureCategory) {
            int from_temp = temperature_index(c.units[from]);
            int to_temp = temperature_index(c.units[to]);
            if (from == to)
                result = value;
            else
                result = from_kelvin(to_kelvin(value, from_temp), to_temp);
        } else {
            const double ratio = c.units[from].factor / c.units[to].factor;
            result = value * ratio;
        }
        if (!std::isfinite(result)) {
            error = "Result is not finite (out of range)";
            return false;
        }
        out = result;
        error.clear();
        return true;
#if defined(__cpp_exceptions)
    } catch (const std::bad_alloc &) {
        out = 0.0;
        error = "Out of memory";
        return false;
    } catch (...) {
        out = 0.0;
        error = "Conversion failed";
        return false;
    }
#endif
}

std::string format_unit_result(double value, int digits) {
#if defined(__cpp_exceptions)
    try {
#endif
        if (std::isnan(value))
            return "NaN";
        if (std::isinf(value))
            return value < 0 ? "-inf" : "inf";
        digits = digits < 1 ? 1 : (digits > 17 ? 17 : digits);
        if (value == 0.0)
            value = 0.0; // normalize negative zero
        char buffer[64];
        std::snprintf(buffer, sizeof(buffer), "%.*g", digits, value);
        return std::string(buffer);
#if defined(__cpp_exceptions)
    } catch (...) {
        return "";
    }
#endif
}

} // namespace pc
