#include "pc/math_helpers.hpp"
#include <cctype>
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace pc {

double trunc_calc(double x) {
    if (!std::isfinite(x) || std::abs(x) >= 4503599627370496.0) return x;
    return static_cast<double>(static_cast<long long>(x));
}

double floor_calc(double x) {
    const double t = trunc_calc(x);
    return t > x ? t - 1.0 : t;
}

double ceil_calc(double x) {
    const double t = trunc_calc(x);
    return t < x ? t + 1.0 : t;
}

double round_calc(double x) {
    if (!std::isfinite(x) || std::abs(x) >= 4503599627370496.0) return x;
    return x >= 0.0 ? floor_calc(x + 0.5) : ceil_calc(x - 0.5);
}

double parse_double_calc(const char *s, char **end) {
    const char *p = s ? s : "";
    while (*p && std::isspace(static_cast<unsigned char>(*p))) ++p;
    const char *start = p;
    bool neg = false;
    if (*p == '+' || *p == '-') { neg = *p == '-'; ++p; }
    auto ci = [](char c) { return static_cast<char>(std::tolower(static_cast<unsigned char>(c))); };
    if (ci(p[0]) == 'i' && ci(p[1]) == 'n' && ci(p[2]) == 'f') {
        p += 3;
        if (ci(p[0]) == 'i' && ci(p[1]) == 'n' && ci(p[2]) == 'i' && ci(p[3]) == 't' && ci(p[4]) == 'y') p += 5;
        if (end) *end = const_cast<char *>(p);
        return neg ? -std::numeric_limits<double>::infinity() : std::numeric_limits<double>::infinity();
    }
    if (ci(p[0]) == 'n' && ci(p[1]) == 'a' && ci(p[2]) == 'n') {
        p += 3;
        if (end) *end = const_cast<char *>(p);
        return std::numeric_limits<double>::quiet_NaN();
    }
    unsigned long long mant = 0;
    int sig = 0, exp10 = 0;
    bool seenNonZero = false, sawDigit = false;
    auto digit = [&](int d) {
        sawDigit = true;
        if (!seenNonZero && d == 0) return;
        seenNonZero = true;
        if (sig < 19) { mant = mant * 10 + static_cast<unsigned>(d); ++sig; }
        else ++exp10;
    };
    while (*p >= '0' && *p <= '9') { digit(*p - '0'); ++p; }
    if (*p == '.') {
        ++p;
        while (*p >= '0' && *p <= '9') {
            const int d = *p - '0';
            sawDigit = true;
            if (!seenNonZero && d == 0) { --exp10; ++p; continue; }
            seenNonZero = true;
            if (sig < 19) { mant = mant * 10 + static_cast<unsigned>(d); ++sig; --exp10; }
            ++p;
        }
    }
    if (!sawDigit) {
        if (end) *end = const_cast<char *>(start);
        return 0.0;
    }
    if (*p == 'e' || *p == 'E') {
        const char *save = p++;
        int esign = 1, e = 0;
        if (*p == '+' || *p == '-') { if (*p == '-') esign = -1; ++p; }
        const char *ed = p;
        while (*p >= '0' && *p <= '9') {
            if (e < 10000) e = e * 10 + (*p - '0');
            ++p;
        }
        if (p == ed) p = save;
        else exp10 += esign * e;
    }
    if (end) *end = const_cast<char *>(p);
    if (!seenNonZero) return neg ? -0.0 : 0.0;
    if (exp10 > 400) {
        errno = ERANGE;
        return neg ? -std::numeric_limits<double>::infinity() : std::numeric_limits<double>::infinity();
    }
    if (exp10 < -400) {
        errno = ERANGE;
        return neg ? -0.0 : 0.0;
    }
    static const double p10[23] = {1e0,1e1,1e2,1e3,1e4,1e5,1e6,1e7,1e8,1e9,1e10,1e11,
                                   1e12,1e13,1e14,1e15,1e16,1e17,1e18,1e19,1e20,1e21,1e22};
    double v = static_cast<double>(mant);
    int e = exp10;
    if (e > 0) {
        while (e > 22) { v *= 1e22; e -= 22; if (!std::isfinite(v)) break; }
        if (std::isfinite(v) && e > 0) v *= p10[e];
    } else if (e < 0) {
        while (e < -22) { v /= 1e22; e += 22; }
        if (e < 0) v /= p10[-e];
    }
    if (!std::isfinite(v)) errno = ERANGE;
    else if (v == 0.0) errno = ERANGE;
    return neg ? -v : v;
}

double exp_calc(double x) {
    if (std::isnan(x)) return x;
    if (std::isinf(x)) return x > 0.0 ? std::numeric_limits<double>::infinity() : 0.0;
    if (x > 709.782712893384) return std::numeric_limits<double>::infinity();
    if (x < -745.1332191019411) return 0.0;
    const double kd = round_calc(x * 1.4426950408889634);
    int k = static_cast<int>(kd);
    const double r = x - kd * 0.6931471803691238 - kd * 1.9082149292705877e-10;
    double term = 1.0, sum = 1.0;
    for (int n = 1; n <= 14; ++n) {
        term *= r / static_cast<double>(n);
        sum += term;
    }
    auto pow2 = [](int e) {
        uint64_t bits = static_cast<uint64_t>(e + 1023) << 52;
        double v;
        std::memcpy(&v, &bits, sizeof v);
        return v;
    };
    if (k > 1023) { sum *= pow2(1023); k -= 1023; }
    else if (k < -1022) { sum *= pow2(-1022); k += 1022; }
    return sum * pow2(k);
}

double log_calc(double x) {
    if (std::isnan(x) || x < 0.0) return std::numeric_limits<double>::quiet_NaN();
    if (x == 0.0) return -std::numeric_limits<double>::infinity();
    if (std::isinf(x)) return x;
    uint64_t bits;
    std::memcpy(&bits, &x, sizeof bits);
    int e = static_cast<int>((bits >> 52) & 0x7ffu) - 1023;
    if (e == -1023) { // subnormal: scale up, then retry decomposition
        x *= 4503599627370496.0;
        std::memcpy(&bits, &x, sizeof bits);
        e = static_cast<int>((bits >> 52) & 0x7ffu) - 1023 - 52;
    }
    bits = (1023ull << 52) | (bits & ((1ull << 52) - 1ull));
    double m;
    std::memcpy(&m, &bits, sizeof m);
    if (m > 1.4142135623730951) { m *= 0.5; ++e; }
    const double t = (m - 1.0) / (m + 1.0);
    const double t2 = t * t;
    double s = 1.0 / 21.0;
    for (int n = 19; n >= 1; n -= 2) s = 1.0 / static_cast<double>(n) + t2 * s;
    return static_cast<double>(e) * 0.6931471805599453 + 2.0 * t * s;
}

double atan_calc(double x) {
    if (std::isnan(x)) return x;
    constexpr double kPi = 3.14159265358979323846;
    if (std::isinf(x)) return x > 0.0 ? kPi * 0.5 : -kPi * 0.5;
    const bool neg = std::signbit(x);
    double ax = std::abs(x);
    const bool invert = ax > 1.0;
    if (invert) ax = 1.0 / ax;
    for (int i = 0; i < 3; ++i) ax = ax / (1.0 + std::sqrt(1.0 + ax * ax));
    const double a2 = ax * ax;
    double s = 1.0 / 21.0;
    for (int n = 19; n >= 3; n -= 2)
        s = (n % 4 == 1 ? 1.0 : -1.0) / static_cast<double>(n) + a2 * s;
    double r = ax * (1.0 + a2 * s);
    r *= 8.0;
    if (invert) r = kPi * 0.5 - r;
    return neg ? -r : r;
}

double atan2_calc(double y, double x) {
    constexpr double kPi = 3.14159265358979323846;
    if (std::isnan(y) || std::isnan(x)) return std::numeric_limits<double>::quiet_NaN();
    if (y == 0.0) {
        if (x < 0.0) return std::signbit(y) ? -kPi : kPi;
        return std::signbit(y) ? -0.0 : 0.0;
    }
    if (x == 0.0) return y > 0.0 ? kPi * 0.5 : -kPi * 0.5;
    if (std::isinf(y) && std::isinf(x)) {
        const double a = (y > 0.0 ? kPi * 0.75 : -kPi * 0.75);
        return x > 0.0 ? (y > 0.0 ? kPi * 0.25 : -kPi * 0.25) : a;
    }
    if (std::isinf(y)) return y > 0.0 ? kPi * 0.5 : -kPi * 0.5;
    if (std::isinf(x)) return x > 0.0 ? (std::signbit(y) ? -0.0 : 0.0) : (y > 0.0 ? kPi : -kPi);
    const double r = atan_calc(y / x);
    if (x > 0.0) return r;
    return y > 0.0 ? r + kPi : r - kPi;
}

double expm1_calc(double x) {
    if (!std::isfinite(x)) return exp_calc(x) - 1.0;
    if (std::abs(x) < 0.25) {
        double term = x, sum = x;
        for (int n = 2; n < 40; ++n) {
            term *= x / static_cast<double>(n);
            sum += term;
            if (std::abs(term) <= std::abs(sum) * 1e-17) break;
        }
        return sum;
    }
    return exp_calc(x) - 1.0;
}

double log1p_calc(double x) {
    if (!std::isfinite(x) || x <= -1.0) return log_calc(1.0 + x);
    if (std::abs(x) < 0.25) {
        double term = x, sum = 0.0;
        for (int n = 1; n < 80; ++n) {
            const double add = ((n & 1) ? 1.0 : -1.0) * term / static_cast<double>(n);
            sum += add;
            term *= x;
            if (std::abs(add) <= std::abs(sum) * 1e-17) break;
        }
        return sum;
    }
    return log_calc(1.0 + x);
}

double erfc_calc(double x) {
    if (std::isnan(x)) return x;
    if (x < 0.0) return 2.0 - erfc_calc(-x);
    if (x < 1.25) {
        // erf(x) alternating series, then erfc = 1 - erf.
        double term = x, sum = x;
        const double x2 = x * x;
        for (int n = 1; n < 80; ++n) {
            term *= -x2 / static_cast<double>(n);
            const double add = term / static_cast<double>(2 * n + 1);
            sum += add;
            if (std::abs(add) <= std::abs(sum) * 1e-17) break;
        }
        return 1.0 - 2.0 / std::sqrt(3.14159265358979323846264338327950288) * sum;
    }
    // Continued fraction for sqrt(pi) e^(x^2) erfc(x).
    double denom = x;
    for (int k = 100; k >= 1; --k)
        denom = x + (0.5 * k) / denom;
    return exp_calc(-x * x) / std::sqrt(3.14159265358979323846264338327950288) / denom;
}

double sinh_calc(double x) {
    return 0.5 * (expm1_calc(x) - expm1_calc(-x));
}

double cosh_calc(double x) {
    const double s = sinh_calc(0.5 * x);
    return 1.0 + 2.0 * s * s;
}

double tanh_calc(double x) {
    const double e = expm1_calc(-2.0 * std::abs(x));
    const double t = -e / (2.0 + e);
    return x < 0.0 ? -t : t;
}

double asinh_calc(double x) {
    const double a = std::abs(x);
    const double r = a > 1e154 ? log_calc(a) + 0.6931471805599453094
                               : log1p_calc(a + a * a / (1.0 + std::sqrt(1.0 + a * a)));
    return x < 0.0 ? -r : r;
}

double acosh_calc(double x) {
    if (x < 1.0) return std::sqrt(x - 1.0);
    if (x == 1.0) return 0.0;
    const double t = x - 1.0;
    return t > 1e154 ? log_calc(x) + 0.6931471805599453094
                     : log1p_calc(t + std::sqrt(t * (x + 1.0)));
}

double atanh_calc(double x) {
    if (x < -1.0 || x > 1.0) return std::sqrt(1.0 - x * x);
    if (x == 1.0) return std::numeric_limits<double>::infinity();
    if (x == -1.0) return -std::numeric_limits<double>::infinity();
    return 0.5 * log1p_calc(2.0 * x / (1.0 - x));
}

double fmod_calc(double a, double b) {
    if (b == 0.0 || !std::isfinite(a) || !std::isfinite(b))
        return std::numeric_limits<double>::quiet_NaN();
    return a - trunc_calc(a / b) * b;
}

double log10_calc(double x) { return log_calc(x) * 0.43429448190325182765; }

double asin_calc(double x) {
    if (std::isnan(x) || x < -1.0 || x > 1.0)
        return std::numeric_limits<double>::quiet_NaN();
    return atan2_calc(x, std::sqrt((1.0 - x) * (1.0 + x)));
}

double acos_calc(double x) {
    if (std::isnan(x) || x < -1.0 || x > 1.0)
        return std::numeric_limits<double>::quiet_NaN();
    return atan2_calc(std::sqrt((1.0 - x) * (1.0 + x)), x);
}

double pow_calc(double a, double b) {
    if (b == 0.0) return 1.0;
    if (std::isnan(a) || std::isnan(b)) return std::numeric_limits<double>::quiet_NaN();
    if (a == 1.0 || (std::abs(a) == 1.0 && std::isinf(b))) return 1.0;
    if (a == 0.0) return b < 0.0 ? std::numeric_limits<double>::infinity() : 0.0;
    bool neg = a < 0.0;
    if (neg) {
        if (floor_calc(b) != b) return std::numeric_limits<double>::quiet_NaN();
        if (fmod_calc(std::abs(b), 2.0) == 1.0) neg = true;
        else neg = false;
    }
    a = std::abs(a);
    double r = 0.0;
    if (floor_calc(b) == b && std::abs(b) <= 4096.0) {
        long long n = static_cast<long long>(std::abs(b));
        double base = b < 0.0 ? 1.0 / a : a;
        r = 1.0;
        while (n > 0) {
            if (n & 1) r *= base;
            n >>= 1;
            if (n) base *= base;
        }
    } else {
        r = exp_calc(b * log_calc(a));
    }
    return neg ? -r : r;
}

double remainder_calc(double x, double y) {
    const double ay = std::abs(y);
    if (ay == 0.0 || !std::isfinite(x) || !std::isfinite(ay)) return fmod_calc(x, y);
    return fmod_calc(x + 0.5 * ay, ay) - 0.5 * ay;
}

double hypot_calc(double x, double y) {
    if (std::isinf(x) || std::isinf(y)) return std::numeric_limits<double>::infinity();
    if (std::isnan(x) || std::isnan(y)) return std::numeric_limits<double>::quiet_NaN();
    x = std::abs(x); y = std::abs(y);
    if (x < y) { const double t = x; x = y; y = t; }
    if (x == 0.0) return 0.0;
    const double r = y / x;
    return x * std::sqrt(1.0 + r * r);
}

long long llround_calc(double x) {
    return x >= 0.0 ? static_cast<long long>(floor_calc(x + 0.5))
                    : static_cast<long long>(ceil_calc(x - 0.5));
}

int lround_calc(double x) { return static_cast<int>(llround_calc(x)); }

} // namespace pc
