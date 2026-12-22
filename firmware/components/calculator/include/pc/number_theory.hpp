#pragma once
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

namespace pc {

// Greatest common divisor of two unsigned 64-bit values; gcd(0, 0) == 0.
uint64_t gcd_u64(uint64_t a, uint64_t b);

// Least common multiple. Returns 0 when either input is zero or when the
// mathematical result would exceed UINT64_MAX (overflow is guarded).
uint64_t lcm_u64(uint64_t a, uint64_t b);

// Deterministic primality test for all 64-bit unsigned integers using
// trial division by small primes followed by Miller-Rabin with the
// deterministic 64-bit base set {2, 325, 9375, 28178, 450775, 9780504,
// 1795265022}. 0 and 1 are not prime.
bool is_prime_u64(uint64_t n);

// Factor n into ascending prime powers. Returns false for n < 2 (clearing
// `factors`) and only if internal work limits or memory fail; otherwise
// returns true with factors sorted by ascending prime and exponents >= 1.
// Uses deterministic Miller-Rabin + deterministic-seed Pollard Rho (Brent
// variant) with bounded iterations, so 64-bit inputs are handled quickly and
// deterministically (in particular values up to 1e12 are effectively instant).
bool prime_factorize(uint64_t n, std::vector<std::pair<uint64_t, int>> &factors);

// ASCII factorization text such as "2^3 * 3^2 * 5". Returns "undefined" for
// n < 2 (matching prime_factorize's domain) and "" on allocation/algorithm
// failure.
std::string prime_factorization_text(uint64_t n);

} // namespace pc
