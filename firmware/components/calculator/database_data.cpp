#include "pc/database_data.hpp"

#include <cstddef>

namespace pc {
namespace {

// Standard atomic weights follow IUPAC conventional values (2021 abridged table) and
// common periodic-table values; bracketed mass numbers are approximated as doubles.
constexpr ElementInfo kElements[] = {
    {1, "H", "Hydrogen", 1.008, "Nonmetal"},
    {2, "He", "Helium", 4.002602, "Noble gas"},
    {3, "Li", "Lithium", 6.94, "Alkali metal"},
    {4, "Be", "Beryllium", 9.0121831, "Alkaline earth metal"},
    {5, "B", "Boron", 10.81, "Metalloid"},
    {6, "C", "Carbon", 12.011, "Nonmetal"},
    {7, "N", "Nitrogen", 14.007, "Nonmetal"},
    {8, "O", "Oxygen", 15.999, "Nonmetal"},
    {9, "F", "Fluorine", 18.998403163, "Halogen"},
    {10, "Ne", "Neon", 20.1797, "Noble gas"},
    {11, "Na", "Sodium", 22.98976928, "Alkali metal"},
    {12, "Mg", "Magnesium", 24.305, "Alkaline earth metal"},
    {13, "Al", "Aluminium", 26.9815385, "Post-transition metal"},
    {14, "Si", "Silicon", 28.085, "Metalloid"},
    {15, "P", "Phosphorus", 30.973761998, "Nonmetal"},
    {16, "S", "Sulfur", 32.06, "Nonmetal"},
    {17, "Cl", "Chlorine", 35.45, "Halogen"},
    {18, "Ar", "Argon", 39.948, "Noble gas"},
    {19, "K", "Potassium", 39.0983, "Alkali metal"},
    {20, "Ca", "Calcium", 40.078, "Alkaline earth metal"},
    {21, "Sc", "Scandium", 44.955908, "Transition metal"},
    {22, "Ti", "Titanium", 47.867, "Transition metal"},
    {23, "V", "Vanadium", 50.9415, "Transition metal"},
    {24, "Cr", "Chromium", 51.9961, "Transition metal"},
    {25, "Mn", "Manganese", 54.938044, "Transition metal"},
    {26, "Fe", "Iron", 55.845, "Transition metal"},
    {27, "Co", "Cobalt", 58.933194, "Transition metal"},
    {28, "Ni", "Nickel", 58.6934, "Transition metal"},
    {29, "Cu", "Copper", 63.546, "Transition metal"},
    {30, "Zn", "Zinc", 65.38, "Transition metal"},
    {31, "Ga", "Gallium", 69.723, "Post-transition metal"},
    {32, "Ge", "Germanium", 72.630, "Metalloid"},
    {33, "As", "Arsenic", 74.921595, "Metalloid"},
    {34, "Se", "Selenium", 78.971, "Nonmetal"},
    {35, "Br", "Bromine", 79.904, "Halogen"},
    {36, "Kr", "Krypton", 83.798, "Noble gas"},
    {37, "Rb", "Rubidium", 85.4678, "Alkali metal"},
    {38, "Sr", "Strontium", 87.62, "Alkaline earth metal"},
    {39, "Y", "Yttrium", 88.90584, "Transition metal"},
    {40, "Zr", "Zirconium", 91.224, "Transition metal"},
    {41, "Nb", "Niobium", 92.90637, "Transition metal"},
    {42, "Mo", "Molybdenum", 95.95, "Transition metal"},
    {43, "Tc", "Technetium", 98.0, "Transition metal"},
    {44, "Ru", "Ruthenium", 101.07, "Transition metal"},
    {45, "Rh", "Rhodium", 102.90550, "Transition metal"},
    {46, "Pd", "Palladium", 106.42, "Transition metal"},
    {47, "Ag", "Silver", 107.8682, "Transition metal"},
    {48, "Cd", "Cadmium", 112.414, "Transition metal"},
    {49, "In", "Indium", 114.818, "Post-transition metal"},
    {50, "Sn", "Tin", 118.710, "Post-transition metal"},
    {51, "Sb", "Antimony", 121.760, "Metalloid"},
    {52, "Te", "Tellurium", 127.60, "Metalloid"},
    {53, "I", "Iodine", 126.90447, "Halogen"},
    {54, "Xe", "Xenon", 131.293, "Noble gas"},
    {55, "Cs", "Caesium", 132.90545196, "Alkali metal"},
    {56, "Ba", "Barium", 137.327, "Alkaline earth metal"},
    {57, "La", "Lanthanum", 138.90547, "Lanthanide"},
    {58, "Ce", "Cerium", 140.116, "Lanthanide"},
    {59, "Pr", "Praseodymium", 140.90766, "Lanthanide"},
    {60, "Nd", "Neodymium", 144.242, "Lanthanide"},
    {61, "Pm", "Promethium", 145.0, "Lanthanide"},
    {62, "Sm", "Samarium", 150.36, "Lanthanide"},
    {63, "Eu", "Europium", 151.964, "Lanthanide"},
    {64, "Gd", "Gadolinium", 157.25, "Lanthanide"},
    {65, "Tb", "Terbium", 158.92535, "Lanthanide"},
    {66, "Dy", "Dysprosium", 162.500, "Lanthanide"},
    {67, "Ho", "Holmium", 164.93033, "Lanthanide"},
    {68, "Er", "Erbium", 167.259, "Lanthanide"},
    {69, "Tm", "Thulium", 168.93422, "Lanthanide"},
    {70, "Yb", "Ytterbium", 173.045, "Lanthanide"},
    {71, "Lu", "Lutetium", 174.9668, "Lanthanide"},
    {72, "Hf", "Hafnium", 178.49, "Transition metal"},
    {73, "Ta", "Tantalum", 180.94788, "Transition metal"},
    {74, "W", "Tungsten", 183.84, "Transition metal"},
    {75, "Re", "Rhenium", 186.207, "Transition metal"},
    {76, "Os", "Osmium", 190.23, "Transition metal"},
    {77, "Ir", "Iridium", 192.217, "Transition metal"},
    {78, "Pt", "Platinum", 195.084, "Transition metal"},
    {79, "Au", "Gold", 196.966570, "Transition metal"},
    {80, "Hg", "Mercury", 200.592, "Transition metal"},
    {81, "Tl", "Thallium", 204.38, "Post-transition metal"},
    {82, "Pb", "Lead", 207.2, "Post-transition metal"},
    {83, "Bi", "Bismuth", 208.98040, "Post-transition metal"},
    {84, "Po", "Polonium", 209.0, "Post-transition metal"},
    {85, "At", "Astatine", 210.0, "Halogen"},
    {86, "Rn", "Radon", 222.0, "Noble gas"},
    {87, "Fr", "Francium", 223.0, "Alkali metal"},
    {88, "Ra", "Radium", 226.0, "Alkaline earth metal"},
    {89, "Ac", "Actinium", 227.0, "Actinide"},
    {90, "Th", "Thorium", 232.0377, "Actinide"},
    {91, "Pa", "Protactinium", 231.03588, "Actinide"},
    {92, "U", "Uranium", 238.02891, "Actinide"},
    {93, "Np", "Neptunium", 237.0, "Actinide"},
    {94, "Pu", "Plutonium", 244.0, "Actinide"},
    {95, "Am", "Americium", 243.0, "Actinide"},
    {96, "Cm", "Curium", 247.0, "Actinide"},
    {97, "Bk", "Berkelium", 247.0, "Actinide"},
    {98, "Cf", "Californium", 251.0, "Actinide"},
    {99, "Es", "Einsteinium", 252.0, "Actinide"},
    {100, "Fm", "Fermium", 257.0, "Actinide"},
    {101, "Md", "Mendelevium", 258.0, "Actinide"},
    {102, "No", "Nobelium", 259.0, "Actinide"},
    {103, "Lr", "Lawrencium", 266.0, "Actinide"},
    {104, "Rf", "Rutherfordium", 267.0, "Transition metal"},
    {105, "Db", "Dubnium", 268.0, "Transition metal"},
    {106, "Sg", "Seaborgium", 269.0, "Transition metal"},
    {107, "Bh", "Bohrium", 270.0, "Transition metal"},
    {108, "Hs", "Hassium", 269.0, "Transition metal"},
    {109, "Mt", "Meitnerium", 278.0, "Transition metal"},
    {110, "Ds", "Darmstadtium", 281.0, "Transition metal"},
    {111, "Rg", "Roentgenium", 282.0, "Transition metal"},
    {112, "Cn", "Copernicium", 285.0, "Transition metal"},
    {113, "Nh", "Nihonium", 286.0, "Post-transition metal"},
    {114, "Fl", "Flerovium", 289.0, "Post-transition metal"},
    {115, "Mc", "Moscovium", 290.0, "Post-transition metal"},
    {116, "Lv", "Livermorium", 293.0, "Post-transition metal"},
    {117, "Ts", "Tennessine", 294.0, "Halogen"},
    {118, "Og", "Oganesson", 294.0, "Noble gas"},
};

// CODATA 2018 recommended values (SI exact definitions where applicable).
constexpr PhysicalConstantInfo kConstants[] = {
    {"c", "speed of light in vacuum", "299792458", 299792458.0, "m/s"},
    {"h", "Planck constant", "6.62607015e-34", 6.62607015e-34, "J s"},
    {"hbar", "reduced Planck constant", "1.054571817e-34", 1.054571817e-34, "J s"},
    {"e", "elementary charge", "1.602176634e-19", 1.602176634e-19, "C"},
    {"N_A", "Avogadro constant", "6.02214076e23", 6.02214076e23, "mol^-1"},
    {"k", "Boltzmann constant", "1.380649e-23", 1.380649e-23, "J K^-1"},
    {"R", "molar gas constant", "8.31446261815324", 8.31446261815324,
     "J mol^-1 K^-1"},
    {"G", "Newtonian constant of gravitation", "6.67430e-11", 6.67430e-11,
     "m^3 kg^-1 s^-2"},
    {"m_e", "electron mass", "9.1093837015e-31", 9.1093837015e-31, "kg"},
    {"m_p", "proton mass", "1.67262192369e-27", 1.67262192369e-27, "kg"},
    {"m_n", "neutron mass", "1.67492749804e-27", 1.67492749804e-27, "kg"},
    {"u", "atomic mass constant", "1.66053906660e-27", 1.66053906660e-27, "kg"},
    {"epsilon_0", "vacuum electric permittivity", "8.8541878128e-12",
     8.8541878128e-12, "F m^-1"},
    {"mu_0", "vacuum magnetic permeability", "1.25663706212e-6", 1.25663706212e-6,
     "N A^-2"},
    {"F", "Faraday constant", "96485.33212", 96485.33212, "C mol^-1"},
    {"sigma", "Stefan-Boltzmann constant", "5.670374419e-8", 5.670374419e-8,
     "W m^-2 K^-4"},
    {"R_inf", "Rydberg constant", "10973731.568160", 10973731.568160, "m^-1"},
    {"a_0", "Bohr radius", "5.29177210903e-11", 5.29177210903e-11, "m"},
    {"Phi_0", "magnetic flux quantum", "2.067833848e-15", 2.067833848e-15, "Wb"},
    {"G_0", "conductance quantum", "7.748091729e-5", 7.748091729e-5, "S"},
    {"eV", "electron volt", "1.602176634e-19", 1.602176634e-19, "J"},
    {"g", "standard acceleration of gravity", "9.80665", 9.80665, "m s^-2"},
    {"atm", "standard atmosphere", "101325", 101325.0, "Pa"},
    {"V_m", "molar volume of ideal gas (273.15 K, 100 kPa)", "2.271095464e-2",
     2.271095464e-2, "m^3 mol^-1"},
    {"alpha", "fine-structure constant", "7.2973525693e-3", 7.2973525693e-3, "1"},
    {"mu_B", "Bohr magneton", "9.2740100783e-24", 9.2740100783e-24, "J T^-1"},
    {"mu_N", "nuclear magneton", "5.0507837461e-27", 5.0507837461e-27, "J T^-1"},
    {"lambda_C", "Compton wavelength of electron", "2.42631023867e-12",
     2.42631023867e-12, "m"},
    {"r_e", "classical electron radius", "2.8179403262e-15", 2.8179403262e-15, "m"},
    {"K_J", "Josephson constant", "4.835978484e14", 4.835978484e14, "Hz V^-1"},
    {"R_K", "von Klitzing constant", "25812.8074593", 25812.8074593045, "ohm"},
    {"b_Wien", "Wien wavelength displacement law constant", "2.897771955e-3",
     2.897771955e-3, "m K"},
    {"Z_0", "characteristic impedance of vacuum", "376.730313668", 376.730313668,
     "ohm"},
    {"c_1", "first radiation constant", "3.741771852e-16", 3.741771852e-16,
     "W m^2"},
    {"c_2", "second radiation constant", "1.438776877e-2", 1.438776877e-2, "m K"},
};

constexpr int kElementCount = static_cast<int>(sizeof(kElements) / sizeof(kElements[0]));
constexpr int kConstantCount =
    static_cast<int>(sizeof(kConstants) / sizeof(kConstants[0]));

char ascii_lower(char c) {
    return (c >= 'A' && c <= 'Z') ? static_cast<char>(c - 'A' + 'a') : c;
}

bool ascii_iequals(std::string_view a, std::string_view b) {
    if (a.size() != b.size())
        return false;
    for (size_t i = 0; i < a.size(); ++i) {
        if (ascii_lower(a[i]) != ascii_lower(b[i]))
            return false;
    }
    return true;
}

bool ascii_iequals(const char *a, std::string_view b) {
    return a && ascii_iequals(std::string_view(a), b);
}

struct ElectronOrbital {
    unsigned char n;
    char l;
    unsigned char cap;
};

constexpr ElectronOrbital kOrbitals[19] = {
    {1, 's', 2},  {2, 's', 2},  {2, 'p', 6},  {3, 's', 2},  {3, 'p', 6},
    {4, 's', 2},  {3, 'd', 10}, {4, 'p', 6},  {5, 's', 2},  {4, 'd', 10},
    {5, 'p', 6},  {6, 's', 2},  {4, 'f', 14}, {5, 'd', 10}, {6, 'p', 6},
    {7, 's', 2},  {5, 'f', 14}, {6, 'd', 10}, {7, 'p', 6},
};

bool fill_orbitals(int z, int occ[19]) {
    if (z < 1 || z > 118) return false;
    int left = z;
    for (int i = 0; i < 19; ++i) {
        const int cap = kOrbitals[i].cap;
        const int take = left < cap ? left : cap;
        occ[i] = take;
        left -= take;
    }
    switch (z) {
    // Ground-state orbital occupation exceptions.
    case 24: --occ[5]; ++occ[6]; break;                    // Cr 4s1 3d5
    case 29: --occ[5]; ++occ[6]; break;                    // Cu 4s1 3d10
    case 41: --occ[8]; ++occ[9]; break;                    // Nb 5s1 4d4
    case 42: --occ[8]; ++occ[9]; break;                    // Mo 5s1 4d5
    case 44: --occ[8]; ++occ[9]; break;                    // Ru 5s1 4d7
    case 45: --occ[8]; ++occ[9]; break;                    // Rh 5s1 4d8
    case 46: occ[8] -= 2; occ[9] += 2; break;              // Pd 5s0 4d10
    case 47: --occ[8]; ++occ[9]; break;                    // Ag 5s1 4d10
    case 57: --occ[12]; ++occ[13]; break;                  // La 5d1 6s2
    case 58: --occ[12]; ++occ[13]; break;                  // Ce 4f1 5d1 6s2
    case 64: --occ[12]; ++occ[13]; break;                  // Gd 4f7 5d1 6s2
    case 78: --occ[11]; ++occ[13]; break;                  // Pt 6s1 5d9
    case 79: --occ[11]; ++occ[13]; break;                  // Au 6s1 5d10
    case 89: --occ[16]; ++occ[17]; break;                  // Ac 6d1 7s2
    case 90: occ[16] -= 2; occ[17] += 2; break;            // Th 6d2 7s2
    case 91: --occ[16]; ++occ[17]; break;                  // Pa 5f2 6d1 7s2
    case 92: --occ[16]; ++occ[17]; break;                  // U 5f3 6d1 7s2
    case 93: --occ[16]; ++occ[17]; break;                  // Np 5f4 6d1 7s2
    case 96: --occ[16]; ++occ[17]; break;                  // Cm 5f7 6d1 7s2
    case 103: --occ[17]; ++occ[18]; break;                 // Lr 7p1
    default: break;
    }
    return true;
}

} // namespace

int element_count() { return kElementCount; }

const ElementInfo &element_by_index(int index) {
    static const ElementInfo kInvalid = {0, "", "", 0.0, ""};
    if (index < 0 || index >= kElementCount)
        return kInvalid;
    return kElements[index];
}

const ElementInfo *find_element(int z) {
    if (z < 1 || z > kElementCount)
        return nullptr;
    return &kElements[z - 1];
}

const ElementInfo *find_element_symbol(std::string_view symbol) {
    // Exact match takes precedence, then ASCII case-insensitive fallback.
    for (int i = 0; i < kElementCount; ++i) {
        if (symbol == kElements[i].symbol)
            return &kElements[i];
    }
    for (int i = 0; i < kElementCount; ++i) {
        if (ascii_iequals(kElements[i].symbol, symbol))
            return &kElements[i];
    }
    return nullptr;
}

const ElementInfo *find_element_name(std::string_view name) {
    for (int i = 0; i < kElementCount; ++i) {
        if (ascii_iequals(kElements[i].name, name))
            return &kElements[i];
    }
    return nullptr;
}

std::string element_electron_configuration(int z) {
    int occ[19] = {};
    if (!fill_orbitals(z, occ)) return {};
    struct Core { int z; const char *symbol; };
    static constexpr Core kCores[] = {
        {2, "He"}, {10, "Ne"}, {18, "Ar"}, {36, "Kr"}, {54, "Xe"}, {86, "Rn"}};
    int coreIdx = -1;
    for (int i = 0; i < 6; ++i) if (z > kCores[i].z) coreIdx = i;
    int coreOcc[19] = {};
    if (coreIdx >= 0) fill_orbitals(kCores[coreIdx].z, coreOcc);
    static constexpr unsigned char kOrder[19] = {
        0, 1, 2, 3, 4, 6, 5, 7, 9, 12, 8, 10, 13, 16, 11, 14, 17, 15, 18};
    std::string out;
    if (coreIdx >= 0) {
        out.push_back('[');
        out += kCores[coreIdx].symbol;
        out.push_back(']');
    }
    bool hadTerm = false;
    for (int k = 0; k < 19; ++k) {
        const int idx = kOrder[k];
        const int count = occ[idx] - coreOcc[idx];
        if (count <= 0) continue;
        if (hadTerm) out.push_back(' ');
        out.push_back(static_cast<char>('0' + kOrbitals[idx].n));
        out.push_back(kOrbitals[idx].l);
        if (count >= 10) {
            out.push_back('1');
            out.push_back(static_cast<char>('0' + count - 10));
        } else {
            out.push_back(static_cast<char>('0' + count));
        }
        hadTerm = true;
    }
    return out;
}

int element_shell_counts(int z, int out[7]) {
    int occ[19] = {};
    if (out) for (int i = 0; i < 7; ++i) out[i] = 0;
    if (!fill_orbitals(z, occ)) return 0;
    int shells[7] = {};
    for (int i = 0; i < 19; ++i)
        if (occ[i] > 0) shells[kOrbitals[i].n - 1] += occ[i];
    int count = 0;
    for (int i = 0; i < 7; ++i) {
        if (out) out[i] = shells[i];
        if (shells[i] > 0) count = i + 1;
    }
    return count;
}

bool element_bracket_mass(int z) {
    return z == 43 || z == 61 || (z >= 84 && z <= 89) || (z >= 93 && z <= 118);
}

int physical_constant_count() { return kConstantCount; }

const PhysicalConstantInfo &physical_constant(int index) {
    static const PhysicalConstantInfo kInvalid = {"", "", "", 0.0, ""};
    if (index < 0 || index >= kConstantCount)
        return kInvalid;
    return kConstants[index];
}

const PhysicalConstantInfo *find_physical_constant(std::string_view symbol) {
    // Exact match takes precedence over case-insensitive lookup so symbols that
    // differ only by case (such as "G" and "g") resolve unambiguously.
    for (int i = 0; i < kConstantCount; ++i) {
        if (symbol == kConstants[i].symbol)
            return &kConstants[i];
    }
    for (int i = 0; i < kConstantCount; ++i) {
        if (ascii_iequals(kConstants[i].symbol, symbol))
            return &kConstants[i];
    }
    return nullptr;
}

const PhysicalConstantInfo *find_physical_constant_by_name(std::string_view name) {
    for (int i = 0; i < kConstantCount; ++i) {
        if (ascii_iequals(kConstants[i].name, name))
            return &kConstants[i];
    }
    return nullptr;
}

} // namespace pc
