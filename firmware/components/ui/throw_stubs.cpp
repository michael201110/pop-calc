// Firmware builds without C++ exceptions (CONFIG_COMPILER_CXX_EXCEPTIONS is
// disabled). libstdc++ still references its out-of-line throw helpers from
// std::string/vector/shared_ptr/new. Replacing those helpers with tiny abort
// stubs avoids linking the unused exception class/typeinfo machinery (~6 KiB).
#if defined(ESP_PLATFORM)
#include <cstdlib>

extern "C" {
[[noreturn]] void pc_throw_bad_alloc() asm("_ZSt17__throw_bad_allocv");
[[noreturn]] void pc_throw_bad_array_new_length() asm("_ZSt28__throw_bad_array_new_lengthv");
[[noreturn]] void pc_throw_bad_function_call() asm("_ZSt25__throw_bad_function_callv");
[[noreturn]] void pc_throw_logic_error(const char *) asm("_ZSt19__throw_logic_errorPKc");
[[noreturn]] void pc_throw_length_error(const char *) asm("_ZSt20__throw_length_errorPKc");
[[noreturn]] void pc_throw_out_of_range(const char *) asm("_ZSt20__throw_out_of_rangePKc");
[[noreturn]] void pc_throw_out_of_range_fmt(const char *, ...) asm("_ZSt24__throw_out_of_range_fmtPKcz");
[[noreturn]] void pc_throw_invalid_argument(const char *) asm("_ZSt24__throw_invalid_argumentPKc");
[[noreturn]] void pc_throw_system_error(int) asm("_ZSt20__throw_system_errori");

[[noreturn]] void pc_throw_bad_alloc() { std::abort(); }
[[noreturn]] void pc_throw_bad_array_new_length() { std::abort(); }
[[noreturn]] void pc_throw_bad_function_call() { std::abort(); }
[[noreturn]] void pc_throw_logic_error(const char *) { std::abort(); }
[[noreturn]] void pc_throw_length_error(const char *) { std::abort(); }
[[noreturn]] void pc_throw_out_of_range(const char *) { std::abort(); }
[[noreturn]] void pc_throw_out_of_range_fmt(const char *, ...) { std::abort(); }
[[noreturn]] void pc_throw_invalid_argument(const char *) { std::abort(); }
[[noreturn]] void pc_throw_system_error(int) { std::abort(); }
}
#endif
