#pragma once
#include "pc/ui.hpp"

namespace pc {
struct AppEntry {
    Page page;
    const char* id;      // stable command / JSON alias
    const char* label;   // tile label
    const char* shortLabel;
    const char* group;   // descriptive category
    int icon;
};
int app_count();
int app_page_count();
int app_page_size(int page);
int app_index_for_page(Page p);
const AppEntry& app_entry(int globalIndex);
const AppEntry* app_entry_for_page(Page p);
} // namespace pc
