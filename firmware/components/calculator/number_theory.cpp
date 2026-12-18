#include "pc/number_theory.hpp"
#include <algorithm>
#include <cstddef>
#include <limits>
#include <new>
#include <numeric>
#include <string>
#include <utility>
#include <vector>

namespace pc {
namespace {

#if defined(__SIZEOF_INT128__)
__extension__ typedef unsigned __int128 uint128_t;
#endif

uint64_t add_mod(uint64_t a, uint64_t b, uint64_t mod) {
    // Requires a < mod and b < mod, both reduced.
    return a >= mod - b ? a - (mod - b) : a + b;
}

uint64_t mul_mod(uint64_t a, uint64_t b, uint64_t mod) {
#if defined(__SIZEOF_INT128__)
    return static_cast<uint64_t>((static_cast<uint128_t>(a) * static_cast<uint128_t>(b)) % mod);
#else
    uint64_t result = 0;
    a %= mod;
    b %= mod;
    while (b != 0) {
        if ((b & 1u) != 0)
            result = add_mod(result, a, mod);
        b >>= 1;
        if (b != 0)
            a = add_mod(a, a, mod);
    }
    return result;
#endif
}

uint64_t pow_mod(uint64_t base, uint64_t exponent, uint64_t mod) {
    uint64_t result = 1 % mod;
    base %= mod;
    while (exponent != 0) {
        if ((exponent & 1u) != 0)
            result = mul_mod(result, base, mod);
        exponent >>= 1;
        if (exponent != 0)
            base = mul_mod(base, base, mod);
    }
    return result;
}

uint64_t pollard_brent(uint64_t n, uint64_t c, uint64_t seed) {
    if (n % 2 == 0)
        return 2;
    const uint64_t c_mod = c % n;
    auto f = [n, c_mod](uint64_t x) { return add_mod(mul_mod(x, x, n), c_mod, n); };
    uint64_t y = seed % n;
    if (y == 0)
        y = 1;
    uint64_t r = 1;
    uint64_t g = 1;
    uint64_t x = 0;
    uint64_t ys = 0;
    const uint64_t m = 128;
    const uint64_t max_steps = 4000000ULL;
    uint64_t steps = 0;

    while (g == 1 && steps < max_steps) {
        x = y;
        for (uint64_t i = 0; i < r && steps < max_steps; ++i) {
            y = f(y);
            ++steps;
        }
        uint64_t k = 0;
        uint64_t q = 1;
        while (k < r && g == 1 && steps < max_steps) {
            ys = y;
            uint64_t lim = std::min<uint64_t>(m, r - k);
            for (uint64_t i = 0; i < lim && steps < max_steps; ++i) {
                y = f(y);
                uint64_t diff = x > y ? x - y : y - x;
                q = mul_mod(q, diff, n);
                ++steps;
            }
            g = std::gcd(q, n);
            k += lim;
        }
        if (r > (1ULL << 61))
            break;
        r <<= 1;
    }
    if (g == n) {
        g = 1;
        for (int i = 0; i < 100000 && g == 1; ++i) {
            ys = f(ys);
            uint64_t diff = x > ys ? x - ys : ys - x;
            g = std::gcd(diff, n);
        }
    }
    if (g == 1 || g == n)
        return 0;
    return g;
}

bool factor_rec(uint64_t n, std::vector<uint64_t> &out, int depth) {
    if (n == 1)
        return true;
    if (depth > 64)
        return false;
    if (is_prime_u64(n)) {
        out.push_back(n);
        return true;
    }
    for (uint64_t c = 1; c <= 128; ++c) {
        uint64_t seed = 2 + c * 2 + (n % 97) % 13;
        uint64_t d = pollard_brent(n, c, seed);
        if (d > 1 && d < n) {
            if (!factor_rec(d, out, depth + 1))
                return false;
            return factor_rec(n / d, out, depth + 1);
        }
    }
    return false;
}

} // namespace

uint64_t gcd_u64(uint64_t a, uint64_t b) { return std::gcd(a, b); }

uint64_t lcm_u64(uint64_t a, uint64_t b) {
    if (a == 0 || b == 0)
        return 0;
    uint64_t g = std::gcd(a, b);
    uint64_t q = a / g;
    const uint64_t max = std::numeric_limits<uint64_t>::max();
    if (q > max / b)
        return 0;
    return q * b;
}

bool is_prime_u64(uint64_t n) {
    if (n < 2)
        return false;
    static const uint64_t small_primes[] = {2,  3,  5,  7,  11, 13, 17, 19,
                                            23, 29, 31, 37, 41, 43, 47, 53};
    for (uint64_t p : small_primes) {
        if (n == p)
            return true;
        if (n % p == 0)
            return false;
    }
    uint64_t d = n - 1;
    int s = 0;
    while ((d & 1u) == 0) {
        d >>= 1;
        ++s;
    }
    static const uint64_t bases[] = {2ULL,       325ULL,    9375ULL,    28178ULL,
                                     450775ULL,  9780504ULL, 1795265022ULL};
    for (uint64_t a : bases) {
        uint64_t base = a % n;
        if (base == 0)
            continue;
        uint64_t x = pow_mod(base, d, n);
        if (x == 1 || x == n - 1)
            continue;
        bool witness = true;
        for (int r = 1; r < s; ++r) {
            x = mul_mod(x, x, n);
            if (x == n - 1) {
                witness = false;
                break;
            }
            if (x == 1)
                return false;
        }
        if (witness)
            return false;
    }
    return true;
}

bool prime_factorize(uint64_t n, std::vector<std::pair<uint64_t, int>> &factors) {
    factors.clear();
    if (n < 2)
        return false;
#if defined(__cpp_exceptions)
    try {
#endif
        std::vector<uint64_t> raw;
        uint64_t remaining = n;
        // Strip small factors quickly (also removes all factors <= 1000).
        for (uint64_t p = 2; p <= 1000 && p * p <= remaining; p += (p == 2 ? 1 : 2)) {
            while (remaining % p == 0) {
                raw.push_back(p);
                remaining /= p;
            }
        }
        if (remaining > 1) {
            if (!factor_rec(remaining, raw, 0)) {
                // Bounded deterministic fallback: trial division up to 10^6,
                // enough for every composite <= 10^12.
                remaining = n;
                raw.clear();
                for (uint64_t p = 2; p <= 1000000ULL && p * p <= remaining; p += (p == 2 ? 1 : 2)) {
                    while (remaining % p == 0) {
                        raw.push_back(p);
                        remaining /= p;
                    }
                }
                if (remaining > 1) {
                    if (!is_prime_u64(remaining)) {
                        raw.clear();
                        return false;
                    }
                    raw.push_back(remaining);
                }
            }
        }
        if (raw.empty()) {
            // Should only happen for n < 2, already rejected.
            return false;
        }
        std::sort(raw.begin(), raw.end());
        for (uint64_t p : raw) {
            if (!factors.empty() && factors.back().first == p) {
                ++factors.back().second;
            } else {
                factors.push_back({p, 1});
            }
        }
        return !factors.empty();
#if defined(__cpp_exceptions)
    } catch (const std::bad_alloc &) {
        factors.clear();
        return false;
    } catch (...) {
        factors.clear();
        return false;
    }
#endif
}

std::string prime_factorization_text(uint64_t n) {
    if (n < 2)
        return "undefined";
#if defined(__cpp_exceptions)
    try {
#endif
        std::vector<std::pair<uint64_t, int>> factors;
        if (!prime_factorize(n, factors) || factors.empty())
            return "";
        std::string out;
        for (std::size_t i = 0; i < factors.size(); ++i) {
            if (i != 0)
                out += " * ";
            out += std::to_string(factors[i].first);
            if (factors[i].second > 1) {
                out += "^";
                out += std::to_string(factors[i].second);
            }
        }
        return out;
#if defined(__cpp_exceptions)
    } catch (...) {
        return "";
    }
#endif
}

} // namespace pc
