#pragma once
#include <string>
#include <vector>

namespace pc {

// ---------------------------------------------------------------------------
// Simple interest: I = P * (r/100) * t, FV = P + I
// ---------------------------------------------------------------------------
struct SimpleInterestResult {
    bool ok = false;
    double interest = 0, futureValue = 0, principal = 0, ratePct = 0, years = 0;
    std::string error;
};
SimpleInterestResult simple_interest(double principal, double annualRatePct, double years);

// ---------------------------------------------------------------------------
// Compound interest
//   periodic rate i = (annualRatePct / 100) / periodsPerYear
//   futureValue = principal * (1 + i)^(periodsPerYear * years)
//   interest = futureValue - principal
//   effectiveAnnualRatePct = ((1 + i)^periodsPerYear - 1) * 100
// periodsPerYear must be a whole number in [1, 1000000]; i must exceed -1.
// ---------------------------------------------------------------------------
struct CompoundInterestResult {
    bool ok = false;
    double principal = 0, annualRatePct = 0, years = 0, periodsPerYear = 0;
    double futureValue = 0, interest = 0, effectiveAnnualRatePct = 0;
    double periodicRatePct = 0, totalPeriods = 0;
    std::string error;
};
CompoundInterestResult compound_interest(double principal, double annualRatePct, double years,
                                         double periodsPerYear);

// ---------------------------------------------------------------------------
// Cash flows: flows[0] occurs at t = 0, flows[t] at t = t periods.
// ratePct is the discount rate per period in percent (must exceed -100).
// At most 10,000 finite cash flows are accepted.
// ---------------------------------------------------------------------------
struct CashFlowResult {
    bool ok = false;
    double npv = 0, ratePct = 0;
    std::string error;
};
CashFlowResult net_present_value(double ratePct, const std::vector<double> &flows);

struct IrrResult {
    bool ok = false;
    double irrPct = 0; // internal rate of return per period, in percent
    int iterations = 0;
    std::string error;
};
// Finds a per-period IRR (percent) for a sequence of cash flows with at least one
// negative and one positive value. Searches u = 1 + r over u in [1e-12, 1e12]
// (rate -100% < r <= 1e12 - 1) and returns the root nearest r = 0 if several
// brackets exist. Multiple sign changes can produce multiple IRRs.
IrrResult internal_rate_of_return(const std::vector<double> &flows);

// ---------------------------------------------------------------------------
// Level-payment amortization
//   totalPayments = years * paymentsPerYear (must be a whole number in [1, 1e6])
//   payment = P * i / (1 - (1 + i)^(-totalPayments)), or P / N when i == 0
// ---------------------------------------------------------------------------
struct AmortizationResult {
    bool ok = false;
    double principal = 0, annualRatePct = 0, years = 0, paymentsPerYear = 0;
    double payment = 0, totalPaid = 0, totalInterest = 0;
    int numberOfPayments = 0;
    std::string error;
};
AmortizationResult amortization(double principal, double annualRatePct, double years,
                                double paymentsPerYear);

// ---------------------------------------------------------------------------
// Interest rate conversion
//   aprToEffective = true:  nominal APR % -> effective annual %
//       out = ((1 + r/(100*n))^n - 1) * 100
//   aprToEffective = false: effective annual % -> nominal APR %
//       out = n * ((1 + R/100)^(1/n) - 1) * 100
// periodsPerYear must be a whole number in [1, 1e6].
// ---------------------------------------------------------------------------
struct RateConversionResult {
    bool ok = false;
    double inputRatePct = 0, outputRatePct = 0, periodsPerYear = 0;
    std::string error;
};
RateConversionResult rate_convert(bool aprToEffective, double ratePct, double periodsPerYear);

// ---------------------------------------------------------------------------
// Cost / sell / margin
//   profit = sell - cost
//   marginPct = profit / sell * 100
//   markupPct = profit / cost * 100
// cost_sell_margin requires cost > 0 and sell > 0.
// sell_from_cost_margin: sell = cost / (1 - marginPct/100); requires marginPct < 100.
// cost_from_sell_margin: cost = sell * (1 - marginPct/100); requires marginPct < 100.
// ---------------------------------------------------------------------------
struct CostSellMarginResult {
    bool ok = false;
    double cost = 0, sell = 0, marginPct = 0, markupPct = 0, profit = 0;
    std::string error;
};
CostSellMarginResult cost_sell_margin(double cost, double sell);
CostSellMarginResult sell_from_cost_margin(double cost, double marginPct);
CostSellMarginResult cost_from_sell_margin(double sell, double marginPct);

// ---------------------------------------------------------------------------
// Gregorian calendar date calculations (proleptic Gregorian, years 1..9999)
// ---------------------------------------------------------------------------
struct DaysResult {
    bool ok = false;
    int days = 0; // second date minus first date; negative if second is earlier
    std::string error;
};
bool is_leap_year(int year);
bool valid_date(int year, int month, int day);
int days_in_month(int year, int month);
DaysResult days_between(int year1, int month1, int day1, int year2, int month2, int day2);

// Adds a signed number of days to a valid date. The result must stay within years
// 1..9999; |offsetDays| must be at most 4,000,000.
struct DateResult {
    bool ok = false;
    int year = 0, month = 0, day = 0;
    std::string error;
};
DateResult add_days_to_date(int year, int month, int day, long long offsetDays);

// ---------------------------------------------------------------------------
// Depreciation
//   StraightLine:        (cost - salvage) / life each year
//   DecliningBalance:    rate = decliningFactor / life applied to opening book value,
//                        with depreciation capped so book value never falls below
//                        salvage (no automatic switch to straight line)
//   SumOfYearsDigits:    (cost - salvage) * (life - year + 1) / (life*(life+1)/2)
// Requires 0 <= salvage <= cost, whole-number life in [1, 100000], and whole-number
// year in [1, life]. Book value is measured at the end of the requested year.
// ---------------------------------------------------------------------------
enum class DepreciationMethod { StraightLine, DecliningBalance, SumOfYearsDigits };

struct DepreciationResult {
    bool ok = false;
    double cost = 0, salvage = 0, lifeYears = 0, year = 0;
    double depreciation = 0, accumulatedDepreciation = 0, bookValue = 0;
    std::string error;
};
DepreciationResult depreciation(DepreciationMethod method, double cost, double salvage,
                                double lifeYears, double year, double decliningFactor = 2.0);

// ---------------------------------------------------------------------------
// Coupon bond price
//   face, annual coupon %, annual market yield %, years, payments per year.
//   totalPayments = years * paymentsPerYear must be a whole number in [1, 1e6].
//   couponPayment = face * (couponPct/100) / paymentsPerYear
//   price = couponPayment * (1 - (1+i)^-N)/i + face * (1+i)^-N,  i = yield/(100*ppy)
//   (price = couponPayment*N + face when i == 0). Periodic yield i must exceed -1.
//   totalCoupons is the undiscounted sum of coupon payments; presentValueFace and
//   presentValueCoupons are the discounted components of price.
// ---------------------------------------------------------------------------
struct BondResult {
    bool ok = false;
    double face = 0, annualCouponPct = 0, annualYieldPct = 0, years = 0, paymentsPerYear = 0;
    double couponPayment = 0, price = 0, totalCoupons = 0;
    double presentValueCoupons = 0, presentValueFace = 0;
    int numberOfPayments = 0;
    std::string error;
};
BondResult bond_price(double face, double annualCouponPct, double annualYieldPct, double years,
                      double paymentsPerYear);

} // namespace pc
