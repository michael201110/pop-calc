#pragma once
#include <string>
#include <string_view>

namespace pc {

// Periodic table entry. atomicMass is the IUPAC standard atomic weight where one
// exists; for elements without a standard atomic weight (radioactive/synthetic) it is
// the mass number of a representative/longest-lived isotope as a double.
struct ElementInfo {
    int z;
    const char *symbol;
    const char *name;
    double atomicMass;
    const char *category;
};

// 118 elements ordered by atomic number Z = 1..118.
int element_count();
// Returns the element at zero-based index, or a sentinel entry (z = 0, empty strings)
// when index is out of range.
const ElementInfo &element_by_index(int index);
// Returns nullptr if not found. Z must be in [1, 118].
const ElementInfo *find_element(int z);
// Symbol lookup is ASCII case-insensitive ("He", "HE", "he" all match helium).
const ElementInfo *find_element_symbol(std::string_view symbol);
// English name lookup is ASCII case-insensitive exact match.
const ElementInfo *find_element_name(std::string_view name);
// Ground-state electron configuration in compact noble-gas shorthand
// (e.g. "[Ar]3d6 4s2"); empty string for an invalid Z.
std::string element_electron_configuration(int z);
// Electron counts per principal shell (periods 1..7); returns the number of
// populated shells (0 for an invalid Z). out must have room for 7 ints.
int element_shell_counts(int z, int out[7]);
// True when the element has no standard atomic weight in the bundled table
// and the UI should show its representative mass number in brackets.
bool element_bracket_mass(int z);

// CODATA fundamental physical constant. Symbols are ASCII-safe identifiers suitable
// for storing the value into a calculator variable. Units are ASCII-safe.
struct PhysicalConstantInfo {
    const char *symbol;
    const char *name;
    const char *valueText;
    double value;
    const char *unit;
};

int physical_constant_count();
// Returns the constant at zero-based index, or a sentinel entry (empty strings, 0)
// when index is out of range.
const PhysicalConstantInfo &physical_constant(int index);
// Symbol/name lookup prefers an exact match and otherwise falls back to ASCII
// case-insensitive exact match; returns nullptr if absent.
const PhysicalConstantInfo *find_physical_constant(std::string_view symbol);
const PhysicalConstantInfo *find_physical_constant_by_name(std::string_view name);

} // namespace pc
