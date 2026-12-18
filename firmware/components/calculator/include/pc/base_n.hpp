#pragma once
#include <cstdint>
#include <string>
#include <string_view>

namespace pc {

// Base-N integer expression evaluator for 32-bit unsigned / two's-complement
// values. All arithmetic is performed modulo 2^32 (the low 32 bits of the
// result are kept), so overflow wraps deterministically.
//
// Literals:
//   decimal digits            (leading zeros are still decimal)
//   0x... / 0X...             hexadecimal, A-F case-insensitive
//   0b... / 0B...             binary
//   0o... / 0O...             octal
// Literals must fit in an unsigned 32-bit value; larger literals are errors.
//
// Operators, from lowest to highest precedence (all left-associative except
// unary operators):
//   |  OR
//   ^  XOR
//   &  AND
//   << >>                     shifts; a shift count >= 32 produces 0
//   +  -
//   *  /  %                   unsigned divide / remainder; zero divisor errors
//   unary + - ~ NOT           NOT is bitwise complement, '-' wraps modulo 2^32
//   ( ... )
// Word operators AND, OR, XOR, NOT are ASCII case-insensitive. Right shift is
// a logical (zero-filling) shift. There is no exponentiation operator.
//
// Limits: expression length <= 256 characters, nesting / unary chain depth
// <= 48. On failure the function returns false, result is set to 0, and error
// describes the problem (with a 1-based position where applicable).
bool evaluate_base_n(std::string_view expression, uint32_t &result, std::string &error);

// Format an unsigned 32-bit value in base 2, 8, 10 or 16 using uppercase hex
// digits and no prefix. Unsupported bases return an empty string.
std::string format_base_n(uint32_t value, int base);

// Compose a compact multi-base summary, e.g.
// "HEX FF  DEC 255  OCT 377  BIN 11111111".
std::string format_base_n_all(uint32_t value);

} // namespace pc
