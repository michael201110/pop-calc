#include "pc/expression.hpp"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <limits>
#include <numeric>
namespace pc {
namespace {
struct Reader {
    Expression &e;
    unsigned p = 0;
    int depth = 0;
    void ws() {
        while (p < e.source.size() && std::isspace(static_cast<unsigned char>(e.source[p])))
            ++p;
    }
    bool take(char c) {
        ws();
        if (p < e.source.size() && e.source[p] == c) {
            ++p;
            return true;
        }
        return false;
    }
    int node(NodeKind k, int a, int b, unsigned start, std::string text = {}) {
        if (e.count == 128) {
            e.error = "AST node limit (128)";
            return -1;
        }
        int n = e.count++;
        e.nodes[n] = {k, a, b, start, p, std::move(text)};
        return n;
    }
    int parse(int min = 0) {
        if (++depth > 48) {
            e.error = "AST depth limit (48)";
            --depth;
            return -1;
        }
        ws();
        unsigned start = p;
        int a = -1;
        if (take('-'))
            a = node(NodeKind::Neg, parse(25), -1, start);
        else if (take('+'))
            a = parse(25);
        else if (take('(')) {
            a = parse();
            if (!take(')'))
                e.error = "Missing parenthesis";
        } else if (p < e.source.size() &&
                   (std::isdigit(static_cast<unsigned char>(e.source[p])) || e.source[p] == '.')) {
            unsigned b = p;
            bool dot = false, digit = false;
            while (p < e.source.size() &&
                   (std::isdigit(static_cast<unsigned char>(e.source[p])) || e.source[p] == '.')) {
                if (e.source[p] == '.') {
                    if (dot)
                        break;
                    dot = true;
                } else
                    digit = true;
                ++p;
            }
            if (!digit)
                e.error = "Invalid number";
            if (p < e.source.size() && (e.source[p] == 'e' || e.source[p] == 'E')) {
                ++p;
                if (p < e.source.size() && (e.source[p] == '+' || e.source[p] == '-'))
                    ++p;
                auto exponent_begin = p;
                while (p < e.source.size() && std::isdigit(static_cast<unsigned char>(e.source[p])))
                    ++p;
                if (p == exponent_begin)
                    e.error = "Missing exponent digits";
            }
            a = node(NodeKind::Number, -1, -1, start, e.source.substr(b, p - b));
        } else if (p < e.source.size() && std::isalpha(static_cast<unsigned char>(e.source[p]))) {
            unsigned b = p;
            while (p < e.source.size() && std::isalpha(static_cast<unsigned char>(e.source[p])))
                ++p;
            std::string name = e.source.substr(b, p - b);
            if (take('(')) {
                int x = parse();
                int y = -1;
                if (take(','))
                    y = parse();
                if (!take(')'))
                    e.error = "Missing function parenthesis";
                a = node(NodeKind::Call, x, y, start, name);
            } else
                a = node(NodeKind::Name, -1, -1, start, name);
        } else
            e.error = "Expected expression";
        while (a >= 0 && e.error.empty()) {
            ws();
            if (p >= e.source.size())
                break;
            char c = e.source[p];
            int prec = c == '+' || c == '-' ? 10 : c == '*' || c == '/' ? 20 : c == '^' ? 30 : -1;
            if (prec < min)
                break;
            ++p;
            int b = parse(prec + (c == '^' ? 0 : 1));
            a = node(c == '+'   ? NodeKind::Add
                     : c == '-' ? NodeKind::Sub
                     : c == '*' ? NodeKind::Mul
                     : c == '/' ? NodeKind::Div
                                : NodeKind::Pow,
                     a, b, start);
        }
        --depth;
        return a;
    }
};
bool add64(int64_t a, int64_t b, int64_t &v) {
    return !__builtin_add_overflow(a, b, &v);
}
bool mul64(int64_t a, int64_t b, int64_t &v) {
    return !__builtin_mul_overflow(a, b, &v);
}
Rational bad() {
    return {0, 1, false};
}
Rational decimal(std::string_view s) {
    int64_t n = 0, d = 1;
    bool dot = false, digit = false;
    unsigned i = 0;
    for (; i < s.size(); ++i) {
        char c = s[i];
        if (c == 'e' || c == 'E')
            break;
        if (c == '.' && !dot) {
            dot = true;
            continue;
        }
        if (c < '0' || c > '9')
            return bad();
        digit = true;
        if (!mul64(n, 10, n) || !add64(n, c - '0', n) || (dot && !mul64(d, 10, d)))
            return bad();
    }
    if (!digit)
        return bad();
    int exp = 0, sign = 1;
    if (i < s.size()) {
        ++i;
        if (i < s.size() && (s[i] == '-' || s[i] == '+')) {
            sign = s[i] == '-' ? -1 : 1;
            ++i;
        }
        unsigned b = i;
        for (; i < s.size(); ++i) {
            if (s[i] < '0' || s[i] > '9' || exp > 18)
                return bad();
            exp = exp * 10 + s[i] - '0';
        }
        if (i == b || exp > 18)
            return bad();
    }
    for (int j = 0; j < exp; ++j)
        if (sign > 0 ? !mul64(n, 10, n) : !mul64(d, 10, d))
            return bad();
    return Rational::make(n, d);
}
ExactResult exact_node(const Expression &e, int i, int depth) {
    if (i < 0 || depth > 48)
        return {"", "Invalid exact AST", bad()};
    const auto &n = e.nodes[i];
    ExactResult r;
    if (n.kind == NodeKind::Number) {
        r.rational = decimal(n.text);
        r.supported = r.rational.valid;
        r.text = r.rational.text();
        if (!r.supported)
            r.error = "Exact integer range or literal unsupported";
        return r;
    }
    if (n.kind == NodeKind::Name) {
        if (n.text == "pi" || n.text == "e") {
            r.text = n.text;
            r.supported = r.symbolic = true;
        } else
            r.error = "Exact variables require a symbolic operation";
        return r;
    }
    auto a = exact_node(e, n.a, depth + 1);
    if (!a.supported)
        return a;
    if (n.kind == NodeKind::Neg) {
        if (a.symbolic) {
            a.text = "-(" + a.text + ")";
            return a;
        }
        if (a.rational.numerator == std::numeric_limits<int64_t>::min())
            return {"", "Exact overflow", bad()};
        a.rational.numerator = -a.rational.numerator;
        a.text = a.rational.text();
        return a;
    }
    if (n.kind == NodeKind::Call) {
        if (n.text != "sqrt" || n.b >= 0)
            return {"", "Exact function unsupported", bad()};
        if (a.symbolic)
            return {"sqrt(" + a.text + ")", "", {}, true, true};
        if (a.rational.numerator < 0)
            return {"", "Negative real square root", bad()};
        auto root = [](int64_t v) {
            int64_t q = static_cast<int64_t>(std::sqrt(static_cast<long double>(v)));
            while (q > 0 && q > v / q)
                --q;
            while (q < 3037000499LL && (q + 1) <= v / (q + 1))
                ++q;
            return q;
        };
        auto x = root(a.rational.numerator), y = root(a.rational.denominator);
        if (x * x == a.rational.numerator && y * y == a.rational.denominator)
            r.rational = Rational::make(x, y);
        else
            return {"sqrt(" + a.text + ")", "", {}, true, true};
    } else {
        auto b = exact_node(e, n.b, depth + 1);
        if (!b.supported)
            return b;
        if (n.kind == NodeKind::Div && !b.symbolic && b.rational.numerator == 0)
            return {"", "Division by zero", bad()};
        if (a.symbolic || b.symbolic) {
            return {e.serialize(i), "", {}, true, true};
        }
        if (n.kind == NodeKind::Add)
            r.rational = rational_add(a.rational, b.rational);
        else if (n.kind == NodeKind::Sub) {
            b.rational.numerator = -b.rational.numerator;
            r.rational = rational_add(a.rational, b.rational);
        } else if (n.kind == NodeKind::Mul)
            r.rational = rational_mul(a.rational, b.rational);
        else if (n.kind == NodeKind::Div)
            r.rational = rational_div(a.rational, b.rational);
        else if (n.kind == NodeKind::Pow) {
            if (b.rational.denominator != 1 || b.rational.numerator < -63 ||
                b.rational.numerator > 63)
                return {"", "Exact power limit / integer exponent required", bad()};
            auto base = a.rational;
            auto power = b.rational.numerator;
            if (power < 0) {
                base = rational_div(Rational::make(1), base);
                power = -power;
            }
            if (a.rational.numerator == 0 && power == 0)
                return {"", "Undefined 0^0", bad()};
            r.rational = Rational::make(1);
            for (int j = 0; j < power; ++j)
                r.rational = rational_mul(r.rational, base);
        } else
            return {"", "Exact operation unsupported", bad()};
    }
    r.supported = r.rational.valid;
    r.text = r.rational.text();
    if (!r.supported)
        r.error = "Exact 64-bit overflow";
    return r;
}
} // namespace
bool Expression::parse(std::string_view s) {
    count = 0;
    root = -1;
    error.clear();
    source = s;
    if (s.empty() || s.size() > 256) {
        error = "Expression length (1..256)";
        return false;
    }
    Reader r{*this};
    root = r.parse();
    r.ws();
    if (r.p != source.size() && error.empty())
        error = "Trailing token";
    if (!error.empty() || root < 0) {
        root = -1;
        return false;
    }
    return true;
}
std::string Expression::serialize(int i) const {
    if (i < 0)
        i = root;
    if (i < 0 || i >= count)
        return {};
    const auto &n = nodes[i];
    if (n.kind == NodeKind::Number || n.kind == NodeKind::Name)
        return n.text;
    if (n.kind == NodeKind::Neg)
        return "-(" + serialize(n.a) + ")";
    if (n.kind == NodeKind::Call)
        return n.text + "(" + serialize(n.a) + (n.b >= 0 ? "," + serialize(n.b) : "") + ")";
    auto op = n.kind == NodeKind::Add   ? "+"
              : n.kind == NodeKind::Sub ? "-"
              : n.kind == NodeKind::Mul ? "*"
              : n.kind == NodeKind::Div ? "/"
                                        : "^";
    return "(" + serialize(n.a) + op + serialize(n.b) + ")";
}
Rational Rational::make(int64_t n, int64_t d) {
    if (d == 0 || n == std::numeric_limits<int64_t>::min() ||
        d == std::numeric_limits<int64_t>::min())
        return bad();
    if (d < 0) {
        n = -n;
        d = -d;
    }
    auto g = std::gcd(n, d);
    return {n / g, d / g, true};
}
std::string Rational::text() const {
    return !valid ? ""
                  : std::to_string(numerator) +
                        (denominator == 1 ? "" : "/" + std::to_string(denominator));
}
double Rational::approximate() const {
    return valid ? double(numerator) / denominator : std::numeric_limits<double>::quiet_NaN();
}
Rational rational_literal(std::string_view text) {return text.size()<=256?decimal(text):bad();}
Rational rational_add(Rational a, Rational b) {
    if (!a.valid || !b.valid)
        return bad();
    auto g = std::gcd(a.denominator, b.denominator);
    int64_t x, y, n, d;
    if (!mul64(a.numerator, b.denominator / g, x) || !mul64(b.numerator, a.denominator / g, y) ||
        !add64(x, y, n) || !mul64(a.denominator, b.denominator / g, d))
        return bad();
    return Rational::make(n, d);
}
Rational rational_mul(Rational a, Rational b) {
    if (!a.valid || !b.valid)
        return bad();
    auto g = std::gcd(a.numerator, b.denominator), h = std::gcd(b.numerator, a.denominator);
    int64_t n, d;
    if (!mul64(a.numerator / g, b.numerator / h, n) ||
        !mul64(a.denominator / h, b.denominator / g, d))
        return bad();
    return Rational::make(n, d);
}
Rational rational_div(Rational a, Rational b) {
    return rational_mul(a, Rational::make(b.denominator, b.numerator));
}
ExactResult evaluate_exact(const Expression &e) {
    if (e.root < 0)
        return {"", e.error, bad()};
    return exact_node(e, e.root, 0);
}
bool ExpressionEditor::replace(std::string_view s) {
    if (s.size() > 256)
        return false;
    source = s;
    cursor = anchor = source.size();
    return true;
}
bool ExpressionEditor::insert(std::string_view s) {
    auto a = std::min(cursor, anchor), b = std::max(cursor, anchor);
    if (source.size() - (b - a) + s.size() > 256)
        return false;
    source.replace(a, b - a, s);
    cursor = anchor = a + s.size();
    return true;
}
void ExpressionEditor::left(bool select) {
    if (cursor)
        --cursor;
    if (!select)
        anchor = cursor;
}
void ExpressionEditor::right(bool select) {
    if (cursor < source.size())
        ++cursor;
    if (!select)
        anchor = cursor;
}
void ExpressionEditor::erase() {
    if (cursor != anchor) {
        insert("");
        return;
    }
    if (cursor) {
        source.erase(--cursor, 1);
        anchor = cursor;
    }
}
bool ExpressionEditor::slot(bool down) {
    Expression e;
    if (!e.parse(source))
        return false;
    int best = -1;
    unsigned length = 257;
    for (int i = 0; i < e.count; ++i) {
        auto &n = e.nodes[i];
        if ((n.kind == NodeKind::Div || n.kind == NodeKind::Pow || n.kind == NodeKind::Call) && cursor >= n.begin &&
            cursor <= n.end && n.end - n.begin < length) {
            best = i;
            length = n.end - n.begin;
        }
    }
    if (best < 0)
        return false;
    const auto &n = e.nodes[best];
    const auto &target = e.nodes[down && n.b>=0 ? n.b : n.a];
    anchor = target.begin;
    cursor = target.end;
    return true;
}
bool ExpressionEditor::fraction() {
    auto start = std::min(cursor, anchor);
    if (!insert("(0)/(1)"))
        return false;
    anchor = start + 1;
    cursor = start + 2;
    return true;
}
bool ExpressionEditor::power() {
    auto start = std::min(cursor, anchor);
    if (!insert("(0)^(1)"))
        return false;
    anchor = start + 5;
    cursor = start + 6;
    return true;
}
} // namespace pc
