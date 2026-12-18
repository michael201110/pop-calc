#include "pc/finance.hpp"
#include "pc/math_helpers.hpp"

#include <algorithm>
#include <cmath>
#include <string>

namespace pc {
namespace {

constexpr int kMaxCashFlows = 10000;
constexpr int kMaxPeriods = 1000000;
constexpr int kMaxLife = 100000;
constexpr double kMaxLogExp = 709.0; // exp(709) is finite, exp(710) overflows

bool is_integer(double v) {
    return std::isfinite(v) && floor_calc(v) == v;
}

int sign_of(double v) {
    return (v > 0.0) - (v < 0.0);
}

// Converts years * periodsPerYear into a whole number of periods in [1, kMaxPeriods].
bool compute_periods(double years, double periodsPerYear, int &periods, std::string &error) {
    if (!is_integer(periodsPerYear) || periodsPerYear < 1.0 ||
        periodsPerYear > static_cast<double>(kMaxPeriods)) {
        error = "payments per year must be an integer between 1 and 1000000";
        return false;
    }
    double total = years * periodsPerYear;
    if (!std::isfinite(total)) {
        error = "number of payments is not finite";
        return false;
    }
    double rounded = round_calc(total);
    double tolerance = 1e-9 * std::max(1.0, std::fabs(total));
    if (std::fabs(total - rounded) > tolerance) {
        error = "years * payments per year must be a whole number of payments";
        return false;
    }
    if (rounded < 1.0 || rounded > static_cast<double>(kMaxPeriods)) {
        error = "number of payments must be between 1 and 1000000";
        return false;
    }
    periods = static_cast<int>(rounded);
    return true;
}

// ---------------------------------------------------------------------------
// Calendar helpers (Howard Hinnant's civil calendar algorithms)
// ---------------------------------------------------------------------------

long long days_from_civil(int y, int m, int d) {
    y -= (m <= 2) ? 1 : 0;
    const int era = (y >= 0 ? y : y - 399) / 400;
    const unsigned yoe = static_cast<unsigned>(y - era * 400);
    const unsigned doy =
        static_cast<unsigned>((153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1);
    const unsigned doe = yoe * 365u + yoe / 4u - yoe / 100u + doy;
    return static_cast<long long>(era) * 146097LL + static_cast<long long>(doe) - 719468LL;
}

void civil_from_days(long long z, int &y, int &m, int &d) {
    z += 719468LL;
    const long long era = (z >= 0 ? z : z - 146096LL) / 146097LL;
    const unsigned doe = static_cast<unsigned>(z - era * 146097LL);
    const unsigned yoe =
        (doe - doe / 1460u + doe / 36524u - doe / 146096u) / 365u;
    y = static_cast<int>(yoe) + static_cast<int>(era) * 400;
    const unsigned doy = doe - (365u * yoe + yoe / 4u - yoe / 100u);
    const unsigned mp = (5u * doy + 2u) / 153u;
    d = static_cast<int>(doy - (153u * mp + 2u) / 5u + 1u);
    m = static_cast<int>(mp) + (mp < 10u ? 3 : -9);
    y += (m <= 2) ? 1 : 0;
}

// ---------------------------------------------------------------------------
// IRR polynomial evaluation: NPV(u) = sum flows[t] / u^t with x = 1/u.
// ---------------------------------------------------------------------------
double cash_flow_poly(const std::vector<double> &flows, double x) {
    double acc = flows.back();
    for (int i = static_cast<int>(flows.size()) - 2; i >= 0; --i)
        acc = flows[static_cast<size_t>(i)] + acc * x;
    return acc;
}

bool try_bracket_root(const std::vector<double> &flows, double u_lo, double u_hi,
                      double &root_u, int &iterations) {
    if (u_lo > u_hi)
        std::swap(u_lo, u_hi);
    if (!(u_lo > 0.0) || !(u_hi > 0.0) || !std::isfinite(u_lo) || !std::isfinite(u_hi))
        return false;
    double f_lo = cash_flow_poly(flows, 1.0 / u_lo);
    double f_hi = cash_flow_poly(flows, 1.0 / u_hi);
    if (f_lo == 0.0 && std::isfinite(f_lo)) {
        root_u = u_lo;
        return true;
    }
    if (f_hi == 0.0 && std::isfinite(f_hi)) {
        root_u = u_hi;
        return true;
    }
    int s_lo = sign_of(f_lo);
    int s_hi = sign_of(f_hi);
    if (s_lo == 0 || s_hi == 0 || s_lo == s_hi)
        return false;
    for (int it = 0; it < 200; ++it) {
        double mid = u_lo + (u_hi - u_lo) * 0.5;
        if (mid == u_lo || mid == u_hi)
            break;
        double f_mid = cash_flow_poly(flows, 1.0 / mid);
        ++iterations;
        if (f_mid == 0.0) {
            u_lo = u_hi = mid;
            break;
        }
        int s_mid = sign_of(f_mid);
        if (s_mid == 0) {
            u_lo = u_hi = mid;
            break;
        }
        if (s_mid == s_lo) {
            u_lo = mid;
            f_lo = f_mid;
            s_lo = s_mid;
        } else {
            u_hi = mid;
            f_hi = f_mid;
            s_hi = s_mid;
        }
    }
    (void)f_lo;
    (void)f_hi;
    root_u = u_lo + (u_hi - u_lo) * 0.5;
    return std::isfinite(root_u);
}

} // namespace

bool is_leap_year(int year) {
    return (year % 4 == 0 && year % 100 != 0) || (year % 400 == 0);
}

int days_in_month(int year, int month) {
    static const int kDays[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    if (month < 1 || month > 12)
        return 0;
    if (month == 2 && is_leap_year(year))
        return 29;
    return kDays[month - 1];
}

bool valid_date(int year, int month, int day) {
    if (year < 1 || year > 9999 || month < 1 || month > 12)
        return false;
    return day >= 1 && day <= days_in_month(year, month);
}

DaysResult days_between(int year1, int month1, int day1, int year2, int month2, int day2) {
    DaysResult result;
    if (!valid_date(year1, month1, day1)) {
        result.error = "start date is not a valid Gregorian date";
        return result;
    }
    if (!valid_date(year2, month2, day2)) {
        result.error = "end date is not a valid Gregorian date";
        return result;
    }
    long long diff = days_from_civil(year2, month2, day2) -
                     days_from_civil(year1, month1, day1);
    result.ok = true;
    result.days = static_cast<int>(diff);
    result.error.clear();
    return result;
}

DateResult add_days_to_date(int year, int month, int day, long long offsetDays) {
    DateResult result;
    if (!valid_date(year, month, day)) {
        result.error = "start date is not a valid Gregorian date";
        return result;
    }
    if (offsetDays < -4000000LL || offsetDays > 4000000LL) {
        result.error = "day offset is out of supported range";
        return result;
    }
    int y = 0, m = 0, d = 0;
    civil_from_days(days_from_civil(year, month, day) + offsetDays, y, m, d);
    if (y < 1 || y > 9999) {
        result.error = "resulting date is outside supported years 1 to 9999";
        return result;
    }
    result.ok = true;
    result.year = y;
    result.month = m;
    result.day = d;
    result.error.clear();
    return result;
}

SimpleInterestResult simple_interest(double principal, double annualRatePct, double years) {
    SimpleInterestResult result;
    result.principal = principal;
    result.ratePct = annualRatePct;
    result.years = years;
    if (!std::isfinite(principal) || !std::isfinite(annualRatePct) || !std::isfinite(years)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (principal < 0.0) {
        result.error = "principal must be non-negative";
        return result;
    }
    if (years < 0.0) {
        result.error = "years must be non-negative";
        return result;
    }
    double interest = principal * (annualRatePct / 100.0) * years;
    double future = principal + interest;
    if (!std::isfinite(interest) || !std::isfinite(future)) {
        result.error = "result is not finite";
        return result;
    }
    result.ok = true;
    result.interest = interest;
    result.futureValue = future;
    result.error.clear();
    return result;
}

CompoundInterestResult compound_interest(double principal, double annualRatePct, double years,
                                         double periodsPerYear) {
    CompoundInterestResult result;
    result.principal = principal;
    result.annualRatePct = annualRatePct;
    result.years = years;
    result.periodsPerYear = periodsPerYear;
    if (!std::isfinite(principal) || !std::isfinite(annualRatePct) || !std::isfinite(years) ||
        !std::isfinite(periodsPerYear)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (principal < 0.0) {
        result.error = "principal must be non-negative";
        return result;
    }
    if (years < 0.0) {
        result.error = "years must be non-negative";
        return result;
    }
    if (!is_integer(periodsPerYear) || periodsPerYear < 1.0 ||
        periodsPerYear > static_cast<double>(kMaxPeriods)) {
        result.error = "periods per year must be an integer between 1 and 1000000";
        return result;
    }
    double n = periodsPerYear;
    double periodic_rate = annualRatePct / (100.0 * n);
    if (!(periodic_rate > -1.0)) {
        result.error = "periodic interest rate must exceed -100%";
        return result;
    }
    double total_periods = n * years;
    if (!std::isfinite(total_periods)) {
        result.error = "number of periods is not finite";
        return result;
    }
    double log_period_base = log1p_calc(periodic_rate);
    double log_growth = total_periods * log_period_base;
    double log_effective = n * log_period_base;
    if (!std::isfinite(log_growth) || !std::isfinite(log_effective)) {
        result.error = "result is not finite";
        return result;
    }
    if (log_growth > kMaxLogExp || log_effective > kMaxLogExp) {
        result.error = "result overflows double precision";
        return result;
    }
    double growth = exp_calc(log_growth);
    double future = principal * growth;
    double effective = expm1_calc(log_effective) * 100.0;
    double interest = future - principal;
    if (!std::isfinite(growth) || !std::isfinite(future) || !std::isfinite(interest) ||
        !std::isfinite(effective)) {
        result.error = "result is not finite";
        return result;
    }
    result.ok = true;
    result.futureValue = future;
    result.interest = interest;
    result.effectiveAnnualRatePct = effective;
    result.periodicRatePct = periodic_rate * 100.0;
    result.totalPeriods = total_periods;
    result.error.clear();
    return result;
}

CashFlowResult net_present_value(double ratePct, const std::vector<double> &flows) {
    CashFlowResult result;
    result.ratePct = ratePct;
    if (!std::isfinite(ratePct)) {
        result.error = "discount rate must be finite";
        return result;
    }
    if (!(ratePct > -100.0)) {
        result.error = "discount rate must exceed -100%";
        return result;
    }
    if (flows.empty()) {
        result.error = "at least one cash flow is required";
        return result;
    }
    if (flows.size() > static_cast<size_t>(kMaxCashFlows)) {
        result.error = "too many cash flows (maximum 10000)";
        return result;
    }
    for (size_t i = 0; i < flows.size(); ++i) {
        if (!std::isfinite(flows[i])) {
            result.error = "cash flows must be finite";
            return result;
        }
    }
    double npv = flows[0];
    if (ratePct != 0.0) {
        double inv = 1.0 / (1.0 + ratePct / 100.0);
        double discount = inv;
        for (size_t t = 1; t < flows.size(); ++t) {
            npv += flows[t] * discount;
            discount *= inv;
            if (!std::isfinite(npv) || !std::isfinite(discount)) {
                result.error = "net present value overflows double precision";
                return result;
            }
        }
    } else {
        for (size_t t = 1; t < flows.size(); ++t) {
            npv += flows[t];
            if (!std::isfinite(npv)) {
                result.error = "net present value overflows double precision";
                return result;
            }
        }
    }
    if (!std::isfinite(npv)) {
        result.error = "net present value is not finite";
        return result;
    }
    result.ok = true;
    result.npv = npv;
    result.error.clear();
    return result;
}

IrrResult internal_rate_of_return(const std::vector<double> &flows) {
    IrrResult result;
    if (flows.size() < 2) {
        result.error = "at least two cash flows are required";
        return result;
    }
    if (flows.size() > static_cast<size_t>(kMaxCashFlows)) {
        result.error = "too many cash flows (maximum 10000)";
        return result;
    }
    bool has_positive = false, has_negative = false;
    for (size_t i = 0; i < flows.size(); ++i) {
        if (!std::isfinite(flows[i])) {
            result.error = "cash flows must be finite";
            return result;
        }
        if (flows[i] > 0.0)
            has_positive = true;
        if (flows[i] < 0.0)
            has_negative = true;
    }
    if (!has_positive || !has_negative) {
        result.error = "cash flows must include at least one negative and one positive value";
        return result;
    }
    // First check r = 0 (u = 1).
    double at_zero = cash_flow_poly(flows, 1.0);
    if (at_zero == 0.0 && std::isfinite(at_zero)) {
        result.ok = true;
        result.irrPct = 0.0;
        result.iterations = 0;
        result.error.clear();
        return result;
    }
    // Search logarithmically outward from u = 1 (r = 0), so the root closest to 0
    // is found first if multiple roots exist.
    constexpr double kStep = 0.05; // 0.05 decades per grid step
    constexpr int kSteps = 240;    // u in [10^-12, 10^12]
    double prev_pos_u = 1.0, prev_pos_f = at_zero;
    double prev_neg_u = 1.0, prev_neg_f = at_zero;
    for (int k = 1; k <= kSteps; ++k) {
        double factor = pow_calc(10.0, k * kStep);
        // Positive side: u increases.
        double u_pos = factor;
        double f_pos = cash_flow_poly(flows, 1.0 / u_pos);
        if ((f_pos == 0.0 && std::isfinite(f_pos)) ||
            (sign_of(f_pos) != 0 && sign_of(prev_pos_f) != 0 &&
             sign_of(f_pos) != sign_of(prev_pos_f))) {
            double root_u = 0.0;
            if (f_pos == 0.0 && std::isfinite(f_pos)) {
                root_u = u_pos;
            } else if (!try_bracket_root(flows, prev_pos_u, u_pos, root_u, result.iterations)) {
                result.error = "IRR bisection failed";
                return result;
            }
            double irr_pct = (root_u - 1.0) * 100.0;
            if (!std::isfinite(irr_pct)) {
                result.error = "IRR result is not finite";
                return result;
            }
            result.ok = true;
            result.irrPct = irr_pct;
            result.error.clear();
            return result;
        }
        prev_pos_u = u_pos;
        prev_pos_f = f_pos;

        // Negative side: u decreases from 1 toward 1e-12.
        double u_neg = 1.0 / factor;
        double f_neg = cash_flow_poly(flows, 1.0 / u_neg);
        if ((f_neg == 0.0 && std::isfinite(f_neg)) ||
            (sign_of(f_neg) != 0 && sign_of(prev_neg_f) != 0 &&
             sign_of(f_neg) != sign_of(prev_neg_f))) {
            double root_u = 0.0;
            if (f_neg == 0.0 && std::isfinite(f_neg)) {
                root_u = u_neg;
            } else if (!try_bracket_root(flows, u_neg, prev_neg_u, root_u, result.iterations)) {
                result.error = "IRR bisection failed";
                return result;
            }
            double irr_pct = (root_u - 1.0) * 100.0;
            if (!std::isfinite(irr_pct)) {
                result.error = "IRR result is not finite";
                return result;
            }
            result.ok = true;
            result.irrPct = irr_pct;
            result.error.clear();
            return result;
        }
        prev_neg_u = u_neg;
        prev_neg_f = f_neg;
    }
    result.error = "no IRR found in search range";
    return result;
}

AmortizationResult amortization(double principal, double annualRatePct, double years,
                                double paymentsPerYear) {
    AmortizationResult result;
    result.principal = principal;
    result.annualRatePct = annualRatePct;
    result.years = years;
    result.paymentsPerYear = paymentsPerYear;
    if (!std::isfinite(principal) || !std::isfinite(annualRatePct) || !std::isfinite(years) ||
        !std::isfinite(paymentsPerYear)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (!(principal > 0.0)) {
        result.error = "principal must be positive";
        return result;
    }
    if (annualRatePct < 0.0) {
        result.error = "annual interest rate must be non-negative";
        return result;
    }
    if (!(years > 0.0)) {
        result.error = "years must be positive";
        return result;
    }
    int n = 0;
    if (!compute_periods(years, paymentsPerYear, n, result.error))
        return result;
    double rate = annualRatePct / 100.0 / paymentsPerYear;
    double payment;
    if (rate == 0.0) {
        payment = principal / static_cast<double>(n);
    } else {
        double denom = -expm1_calc(-static_cast<double>(n) * log1p_calc(rate));
        if (!(denom > 0.0) || !std::isfinite(denom)) {
            result.error = "cannot compute payment for these inputs";
            return result;
        }
        payment = principal * rate / denom;
    }
    double total_paid = payment * static_cast<double>(n);
    double total_interest = total_paid - principal;
    if (!std::isfinite(payment) || !std::isfinite(total_paid) ||
        !std::isfinite(total_interest)) {
        result.error = "result is not finite";
        return result;
    }
    result.ok = true;
    result.numberOfPayments = n;
    result.payment = payment;
    result.totalPaid = total_paid;
    result.totalInterest = total_interest;
    result.error.clear();
    return result;
}

RateConversionResult rate_convert(bool aprToEffective, double ratePct, double periodsPerYear) {
    RateConversionResult result;
    result.inputRatePct = ratePct;
    result.periodsPerYear = periodsPerYear;
    if (!std::isfinite(ratePct) || !std::isfinite(periodsPerYear)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (!is_integer(periodsPerYear) || periodsPerYear < 1.0 ||
        periodsPerYear > static_cast<double>(kMaxPeriods)) {
        result.error = "compounding periods per year must be an integer between 1 and 1000000";
        return result;
    }
    double n = periodsPerYear;
    double output = 0.0;
    if (aprToEffective) {
        double periodic = ratePct / (100.0 * n);
        if (!(periodic > -1.0)) {
            result.error = "nominal rate is too low for this compounding frequency";
            return result;
        }
        double log_effective = n * log1p_calc(periodic);
        if (!std::isfinite(log_effective) || log_effective > kMaxLogExp) {
            result.error = "effective rate overflows double precision";
            return result;
        }
        output = expm1_calc(log_effective) * 100.0;
    } else {
        double growth = 1.0 + ratePct / 100.0;
        if (!(growth > 0.0)) {
            result.error = "effective annual rate must exceed -100%";
            return result;
        }
        double log_growth = log1p_calc(ratePct / 100.0);
        if (!std::isfinite(log_growth)) {
            result.error = "effective annual rate is not finite";
            return result;
        }
        output = n * expm1_calc(log_growth / n) * 100.0;
    }
    if (!std::isfinite(output)) {
        result.error = "converted rate is not finite";
        return result;
    }
    result.ok = true;
    result.outputRatePct = output;
    result.error.clear();
    return result;
}

CostSellMarginResult cost_sell_margin(double cost, double sell) {
    CostSellMarginResult result;
    result.cost = cost;
    result.sell = sell;
    if (!std::isfinite(cost) || !std::isfinite(sell)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (!(cost > 0.0)) {
        result.error = "cost must be positive";
        return result;
    }
    if (!(sell > 0.0)) {
        result.error = "selling price must be positive";
        return result;
    }
    double profit = sell - cost;
    double margin = profit / sell * 100.0;
    double markup = profit / cost * 100.0;
    if (!std::isfinite(margin) || !std::isfinite(markup) || !std::isfinite(profit)) {
        result.error = "result is not finite";
        return result;
    }
    result.ok = true;
    result.profit = profit;
    result.marginPct = margin;
    result.markupPct = markup;
    result.error.clear();
    return result;
}

CostSellMarginResult sell_from_cost_margin(double cost, double marginPct) {
    CostSellMarginResult result;
    result.cost = cost;
    result.marginPct = marginPct;
    if (!std::isfinite(cost) || !std::isfinite(marginPct)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (!(cost > 0.0)) {
        result.error = "cost must be positive";
        return result;
    }
    if (!(marginPct < 100.0)) {
        result.error = "margin must be less than 100%";
        return result;
    }
    double sell = cost / (1.0 - marginPct / 100.0);
    double profit = sell - cost;
    double markup = profit / cost * 100.0;
    if (!std::isfinite(sell) || !std::isfinite(profit) || !std::isfinite(markup) ||
        !(sell > 0.0)) {
        result.error = "result is not finite";
        return result;
    }
    result.ok = true;
    result.sell = sell;
    result.profit = profit;
    result.markupPct = markup;
    result.error.clear();
    return result;
}

CostSellMarginResult cost_from_sell_margin(double sell, double marginPct) {
    CostSellMarginResult result;
    result.sell = sell;
    result.marginPct = marginPct;
    if (!std::isfinite(sell) || !std::isfinite(marginPct)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (!(sell > 0.0)) {
        result.error = "selling price must be positive";
        return result;
    }
    if (!(marginPct < 100.0)) {
        result.error = "margin must be less than 100%";
        return result;
    }
    double cost = sell * (1.0 - marginPct / 100.0);
    if (!(cost > 0.0) || !std::isfinite(cost)) {
        result.error = "resulting cost is not positive and finite";
        return result;
    }
    double profit = sell - cost;
    double markup = profit / cost * 100.0;
    if (!std::isfinite(profit) || !std::isfinite(markup)) {
        result.error = "result is not finite";
        return result;
    }
    result.ok = true;
    result.cost = cost;
    result.profit = profit;
    result.markupPct = markup;
    result.error.clear();
    return result;
}

DepreciationResult depreciation(DepreciationMethod method, double cost, double salvage,
                                double lifeYears, double year, double decliningFactor) {
    DepreciationResult result;
    result.cost = cost;
    result.salvage = salvage;
    result.lifeYears = lifeYears;
    result.year = year;
    if (!std::isfinite(cost) || !std::isfinite(salvage) || !std::isfinite(lifeYears) ||
        !std::isfinite(year)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (cost < 0.0) {
        result.error = "cost must be non-negative";
        return result;
    }
    if (salvage < 0.0) {
        result.error = "salvage value must be non-negative";
        return result;
    }
    if (salvage > cost) {
        result.error = "salvage value cannot exceed cost";
        return result;
    }
    if (!is_integer(lifeYears) || lifeYears < 1.0 ||
        lifeYears > static_cast<double>(kMaxLife)) {
        result.error = "life must be an integer between 1 and 100000 years";
        return result;
    }
    if (!is_integer(year) || year < 1.0 || year > lifeYears) {
        result.error = "year must be an integer between 1 and life";
        return result;
    }
    double life = lifeYears;
    double y = year;
    double dep = 0.0, accumulated = 0.0, book = 0.0;
    switch (method) {
    case DepreciationMethod::StraightLine: {
        double annual = (cost - salvage) / life;
        dep = annual;
        accumulated = annual * y;
        book = cost - accumulated;
        if (year == lifeYears) {
            accumulated = cost - salvage;
            book = salvage;
        }
        break;
    }
    case DepreciationMethod::SumOfYearsDigits: {
        double total = cost - salvage;
        double sum_years = life * (life + 1.0) / 2.0;
        if (!(sum_years > 0.0) || !std::isfinite(sum_years)) {
            result.error = "invalid life for sum-of-years-digits depreciation";
            return result;
        }
        dep = total * (life - y + 1.0) / sum_years;
        double cum_factor = y * (2.0 * life - y + 1.0) / 2.0 / sum_years;
        accumulated = total * cum_factor;
        book = cost - accumulated;
        if (year == lifeYears) {
            accumulated = total;
            book = salvage;
        }
        break;
    }
    case DepreciationMethod::DecliningBalance: {
        if (!std::isfinite(decliningFactor) || !(decliningFactor > 0.0)) {
            result.error = "declining balance factor must be positive and finite";
            return result;
        }
        double rate = decliningFactor / life;
        if (!std::isfinite(rate)) {
            result.error = "declining balance rate is not finite";
            return result;
        }
        book = cost;
        accumulated = 0.0;
        int target_year = static_cast<int>(year);
        for (int k = 1; k <= target_year; ++k) {
            double remaining = book - salvage;
            if (remaining <= 0.0) {
                dep = 0.0;
                continue;
            }
            dep = book * rate;
            if (!std::isfinite(dep) || dep > remaining)
                dep = remaining;
            if (dep < 0.0)
                dep = 0.0;
            book -= dep;
            if (book < salvage)
                book = salvage;
            accumulated = cost - book;
        }
        break;
    }
    default:
        result.error = "unknown depreciation method";
        return result;
    }
    if (!std::isfinite(dep) || !std::isfinite(accumulated) || !std::isfinite(book)) {
        result.error = "result is not finite";
        return result;
    }
    if (book < salvage - 1e-9 * std::max(1.0, cost))
        book = salvage;
    result.ok = true;
    result.depreciation = dep;
    result.accumulatedDepreciation = accumulated;
    result.bookValue = book;
    result.error.clear();
    return result;
}

BondResult bond_price(double face, double annualCouponPct, double annualYieldPct, double years,
                      double paymentsPerYear) {
    BondResult result;
    result.face = face;
    result.annualCouponPct = annualCouponPct;
    result.annualYieldPct = annualYieldPct;
    result.years = years;
    result.paymentsPerYear = paymentsPerYear;
    if (!std::isfinite(face) || !std::isfinite(annualCouponPct) ||
        !std::isfinite(annualYieldPct) || !std::isfinite(years) ||
        !std::isfinite(paymentsPerYear)) {
        result.error = "inputs must be finite";
        return result;
    }
    if (!(face > 0.0)) {
        result.error = "face value must be positive";
        return result;
    }
    if (annualCouponPct < 0.0) {
        result.error = "annual coupon rate must be non-negative";
        return result;
    }
    if (!(years > 0.0)) {
        result.error = "years must be positive";
        return result;
    }
    int n = 0;
    if (!compute_periods(years, paymentsPerYear, n, result.error))
        return result;
    double ppy = paymentsPerYear;
    double periodic_yield = annualYieldPct / (100.0 * ppy);
    if (!(periodic_yield > -1.0)) {
        result.error = "market yield is too low for this payment frequency";
        return result;
    }
    double coupon = face * (annualCouponPct / 100.0) / ppy;
    if (!std::isfinite(coupon) || coupon < 0.0) {
        result.error = "coupon payment is not finite";
        return result;
    }
    double total_coupons = coupon * static_cast<double>(n);
    double pv_coupons = 0.0, pv_face = 0.0, price = 0.0;
    if (periodic_yield == 0.0) {
        pv_coupons = total_coupons;
        pv_face = face;
        price = total_coupons + face;
    } else {
        double x = -static_cast<double>(n) * log1p_calc(periodic_yield);
        if (!std::isfinite(x)) {
            result.error = "bond price is not finite";
            return result;
        }
        if (x > kMaxLogExp) {
            result.error = "bond price overflows double precision";
            return result;
        }
        double discount = (x < -745.0) ? 0.0 : exp_calc(x);
        double annuity = -expm1_calc(x) / periodic_yield;
        pv_coupons = coupon * annuity;
        pv_face = face * discount;
        price = pv_coupons + pv_face;
    }
    if (!std::isfinite(total_coupons) || !std::isfinite(pv_coupons) ||
        !std::isfinite(pv_face) || !std::isfinite(price)) {
        result.error = "bond price is not finite";
        return result;
    }
    result.ok = true;
    result.numberOfPayments = n;
    result.couponPayment = coupon;
    result.totalCoupons = total_coupons;
    result.presentValueCoupons = pv_coupons;
    result.presentValueFace = pv_face;
    result.price = price;
    result.error.clear();
    return result;
}

} // namespace pc
