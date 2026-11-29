#pragma once
#include <array>
#include <cstdint>
#include <string>
#include <string_view>
namespace pc {
enum class NodeKind { Number, Name, Add, Sub, Mul, Div, Pow, Neg, Call };
struct ExprNode {
    NodeKind kind = NodeKind::Number;
    int a = -1, b = -1;
    unsigned begin = 0, end = 0;
    std::string text;
};
// Explicit ownership; bounded node count, source length and parser recursion.
class Expression {
  public:
    std::array<ExprNode, 128> nodes{};
    int count = 0, root = -1;
    std::string source, error;
    bool parse(std::string_view);
    std::string serialize(int node = -1) const;
};
struct Rational {
    int64_t numerator = 0, denominator = 1;
    bool valid = true;
    static Rational make(int64_t, int64_t = 1);
    std::string text() const;
    double approximate() const;
};
Rational rational_literal(std::string_view);
Rational rational_add(Rational, Rational);
Rational rational_mul(Rational, Rational);
Rational rational_div(Rational, Rational);
struct ExactResult {
    std::string text, error;
    Rational rational;
    bool supported = false, symbolic = false;
};
ExactResult evaluate_exact(const Expression &);
// Editing uses source spans from the AST. Invalid intermediate text is retained.
class ExpressionEditor {
  public:
    std::string source;
    std::size_t cursor = 0, anchor = 0;
    bool replace(std::string_view);
    bool insert(std::string_view);
    void left(bool select = false);
    void right(bool select = false);
    void erase();
    bool slot(bool down);
    bool fraction();
    bool power();
};
} // namespace pc
