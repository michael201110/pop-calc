#pragma once
#include <cstddef>
// Counts C++ new/delete requested bytes in the native host process, excluding malloc/OS allocations.
std::size_t pc_allocation_live();
std::size_t pc_allocation_peak();
std::size_t pc_allocation_calls();
