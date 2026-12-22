#pragma once
#include "pc/calculator.hpp"
#include "pc/expression.hpp"
#include <array>
#include <complex>
namespace pc {
struct AnalysisResult {
    double value = 0, error = 0;
    int evaluations = 0;
    bool ok = false;
    std::string message;
};
AnalysisResult find_root(std::string_view, double lo, double hi, const Environment & = {});
AnalysisResult numerical_derivative(std::string_view, double x, const Environment & = {});
AnalysisResult numerical_integral(std::string_view, double lo, double hi, const Environment & = {});
AnalysisResult find_extremum(std::string_view, double lo, double hi, bool maximum = false,
                             const Environment & = {});
struct QuadraticResult {
    std::array<std::complex<double>, 2> roots{};
    int count = 0;
    bool ok = false;
    std::string message;
};
QuadraticResult solve_quadratic(double a, double b, double c);
struct SymbolicResult {
    std::string expression, conditions, error;
    bool ok = false;
};
SymbolicResult symbolic(std::string_view operation, std::string_view expression);
class Matrix {
    std::array<double, 64> data_{};

  public:
    int rows = 0, cols = 0;
    Matrix(int r = 0, int c = 0) : rows(r >= 1 && r <= 8 ? r : 0), cols(c >= 1 && c <= 8 ? c : 0) {}
    double &at(int r, int c) { return data_[r * 8 + c]; }
    double at(int r, int c) const { return data_[r * 8 + c]; }
    bool valid() const;
    Matrix transpose() const;
};
struct MatrixResult {
    Matrix matrix;
    double determinant = 0;
    bool ok = false;
    std::string error;
};
MatrixResult matrix_add(const Matrix &, const Matrix &, bool subtract = false);
MatrixResult matrix_multiply(const Matrix &, const Matrix &);
MatrixResult matrix_inverse(const Matrix &);
MatrixResult solve_linear(const Matrix &, const Matrix &rhs);
struct StatisticsResult {
    double mean = 0, median = 0, sample_variance = 0, population_variance = 0, min = 0, max = 0,
           q1 = 0, q3 = 0;
    bool ok = false;
    std::string error;
};
StatisticsResult statistics(const double *, unsigned count);
} // namespace pc
