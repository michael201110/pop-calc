#include "pc/pylite.hpp"
#include "pc/math_helpers.hpp"

#include <algorithm>
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <memory>
#include <new>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace pc {
namespace {

// ---------------------------------------------------------------------------
// Hard limits (kept local so the public header stays small and stable).
// ---------------------------------------------------------------------------
constexpr std::size_t kMaxTokens = 16384;
constexpr int kMaxParseDepth = 64;
constexpr int kMaxAstNodes = 2048;
constexpr int kMaxEvalDepth = 128;
constexpr int kMaxFormatDepth = 32;
constexpr int kMaxCompareDepth = 32;
constexpr int kMaxElifClauses = 64;
constexpr std::size_t kMaxParams = 8;
constexpr std::size_t kMaxCallArgs = 32;
constexpr std::size_t kMaxVariables = 256;
constexpr std::size_t kMaxLiveStringBytes = 262144; // 256 KiB live string data
constexpr std::size_t kMaxLiveListItems = 8192;      // live list slots, all lists
constexpr std::size_t kMaxDrawTextBytes = 16384;     // live draw_string text
constexpr double kMaxDrawCoordinate = 1.0e6;         // keeps UI int scaling safe
constexpr long long kMaxRangeAbs = 1000000000LL;
constexpr double kPi = 3.141592653589793238462643383279502884;
constexpr double kE = 2.718281828459045235360287471352662498;

// ---------------------------------------------------------------------------
// Error reporting
// ---------------------------------------------------------------------------
struct Error {
    bool failed = false;
    int line = 0;
    std::string kind;
    std::string message;

    void set(int ln, const char *k, std::string msg) {
        if (failed)
            return;
        failed = true;
        line = ln;
        kind = k;
        message = std::move(msg);
    }

    std::string format() const {
        std::string out;
        if (line > 0)
            out += "line " + std::to_string(line) + ": ";
        out += kind + ": " + message;
        return out;
    }
};

struct CounterGuard {
    int &value;
    explicit CounterGuard(int &v) : value(v) { ++value; }
    ~CounterGuard() { --value; }
    CounterGuard(const CounterGuard &) = delete;
    CounterGuard &operator=(const CounterGuard &) = delete;
};

// ---------------------------------------------------------------------------
// Lexer
// ---------------------------------------------------------------------------
enum class Tok { Name, Number, String, Op, Newline, Indent, Dedent, End };

struct Token {
    Tok kind = Tok::End;
    std::string text;
    double number = 0;
    int line = 1;
};

bool is_digit(char c) { return c >= '0' && c <= '9'; }

bool is_ident_start(unsigned char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c == '_' || c >= 0x80;
}

bool is_ident_continue(unsigned char c) { return is_ident_start(c) || is_digit(static_cast<char>(c)); }

int hex_digit(char c) {
    if (c >= '0' && c <= '9')
        return c - '0';
    if (c >= 'a' && c <= 'f')
        return c - 'a' + 10;
    if (c >= 'A' && c <= 'F')
        return c - 'A' + 10;
    return -1;
}

class Lexer {
  public:
    explicit Lexer(std::string_view source) : src_(source) {}

    bool run() {
        const std::size_t n = src_.size();
        while (true) {
            if (at_line_start_ && brackets_.empty()) {
                int width = 0;
                bool seen_space = false, seen_tab = false;
                while (pos_ < n && (src_[pos_] == ' ' || src_[pos_] == '\t')) {
                    const char ch = src_[pos_++];
                    if (ch == ' ') {
                        seen_space = true;
                        width += 1;
                    } else {
                        seen_tab = true;
                        width += 4 - (width % 4);
                    }
                }
                if (pos_ >= n)
                    break;
                const char ch = src_[pos_];
                if (ch == '\n' || ch == '\r') {
                    consume_newline();
                    continue; // blank line: no INDENT/DEDENT, no NEWLINE
                }
                if (ch == '#') {
                    skip_comment();
                    if (pos_ < n)
                        consume_newline();
                    continue; // comment-only line is blank for indentation
                }
                if (seen_space && seen_tab) {
                    err_.set(line_, "IndentationError",
                             "inconsistent use of tabs and spaces in indentation");
                    return false;
                }
                if (seen_space || seen_tab) {
                    const char style = seen_tab ? '\t' : ' ';
                    if (indent_style_ == 0)
                        indent_style_ = style;
                    else if (indent_style_ != style) {
                        err_.set(line_, "IndentationError",
                                 "inconsistent use of tabs and spaces in indentation");
                        return false;
                    }
                }
                if (width > indents_.back()) {
                    indents_.push_back(width);
                    if (!emit(Tok::Indent, "", line_))
                        return false;
                } else if (width < indents_.back()) {
                    while (indents_.size() > 1 && width < indents_.back()) {
                        indents_.pop_back();
                        if (!emit(Tok::Dedent, "", line_))
                            return false;
                    }
                    if (width != indents_.back()) {
                        err_.set(line_, "IndentationError",
                                 "unindent does not match any outer indentation level");
                        return false;
                    }
                }
                at_line_start_ = false;
                continue; // process the first token of this line
            }
            if (pos_ >= n)
                break;
            const char c = src_[pos_];
            if (c == ' ' || c == '\t') {
                ++pos_;
                continue;
            }
            if (c == '#') {
                skip_comment();
                continue;
            }
            if (c == '\n' || c == '\r') {
                const int nl_line = line_;
                consume_newline();
                if (brackets_.empty()) {
                    if (line_has_token_) {
                        if (!emit(Tok::Newline, "", nl_line))
                            return false;
                        line_has_token_ = false;
                    }
                    at_line_start_ = true;
                }
                continue;
            }
            if (c == '\\') {
                const std::size_t next = pos_ + 1;
                if (next < n && (src_[next] == '\n' || src_[next] == '\r')) {
                    pos_ = next;
                    consume_newline();
                    at_line_start_ = false;
                    continue;
                }
                err_.set(line_, "SyntaxError",
                         "unexpected character after line continuation character");
                return false;
            }
            if (c == '(' || c == '[') {
                brackets_.push_back(c);
                bracket_lines_.push_back(line_);
                ++pos_;
                if (!emit(Tok::Op, std::string(1, c), line_))
                    return false;
                line_has_token_ = true;
                continue;
            }
            if (c == ')' || c == ']') {
                const char expected = c == ')' ? '(' : '[';
                if (brackets_.empty()) {
                    err_.set(line_, "SyntaxError", std::string("unmatched '") + c + "'");
                    return false;
                }
                if (brackets_.back() != expected) {
                    err_.set(line_, "SyntaxError",
                             std::string("closing '") + c + "' does not match opening '" +
                                 brackets_.back() + "'");
                    return false;
                }
                brackets_.pop_back();
                bracket_lines_.pop_back();
                ++pos_;
                if (!emit(Tok::Op, std::string(1, c), line_))
                    return false;
                line_has_token_ = true;
                continue;
            }
            if (c == '"' || c == '\'') {
                if (!lex_string())
                    return false;
                continue;
            }
            if (is_digit(c) || (c == '.' && pos_ + 1 < n && is_digit(src_[pos_ + 1]))) {
                if (!lex_number())
                    return false;
                continue;
            }
            if (is_ident_start(static_cast<unsigned char>(c))) {
                const std::size_t start = pos_;
                while (pos_ < n && is_ident_continue(static_cast<unsigned char>(src_[pos_])))
                    ++pos_;
                if (!emit(Tok::Name, std::string(src_.substr(start, pos_ - start)), line_))
                    return false;
                line_has_token_ = true;
                continue;
            }
            if (is_op_start(c)) {
                if (!lex_op())
                    return false;
                continue;
            }
            std::string shown;
            const unsigned char uc = static_cast<unsigned char>(c);
            if (uc >= 32 && uc < 127) {
                shown = "'";
                shown.push_back(c);
                shown.push_back('\'');
            } else {
                char buf[24];
                std::snprintf(buf, sizeof(buf), "byte 0x%02X", static_cast<unsigned>(uc));
                shown = buf;
            }
            if (c == '{' || c == '}')
                err_.set(line_, "SyntaxError",
                         "unexpected character " + shown + " (dicts and sets are not supported)");
            else
                err_.set(line_, "SyntaxError", "unexpected character " + shown);
            return false;
        }

        if (!brackets_.empty()) {
            err_.set(bracket_lines_.back(), "SyntaxError",
                     std::string("unclosed '") + brackets_.back() + "'");
            return false;
        }
        if (line_has_token_) {
            if (!emit(Tok::Newline, "", line_))
                return false;
            line_has_token_ = false;
        }
        while (indents_.size() > 1) {
            indents_.pop_back();
            if (!emit(Tok::Dedent, "", line_))
                return false;
        }
        if (!emit(Tok::End, "", line_))
            return false;
        return !err_.failed;
    }

    const std::vector<Token> &tokens() const { return tokens_; }
    const Error &error() const { return err_; }

  private:
    std::string_view src_;
    std::size_t pos_ = 0;
    int line_ = 1;
    std::vector<Token> tokens_;
    std::vector<char> brackets_;
    std::vector<int> bracket_lines_;
    std::vector<int> indents_{0};
    char indent_style_ = 0;
    bool at_line_start_ = true;
    bool line_has_token_ = false;
    Error err_;

    bool emit(Tok kind, std::string text, int line, double number = 0) {
        if (tokens_.size() >= kMaxTokens) {
            err_.set(line, "SyntaxError",
                     "program is too large (limit " + std::to_string(kMaxTokens) + " tokens)");
            return false;
        }
        Token tok;
        tok.kind = kind;
        tok.text = std::move(text);
        tok.number = number;
        tok.line = line;
        tokens_.push_back(std::move(tok));
        return true;
    }

    void consume_newline() {
        if (src_[pos_] == '\r' && pos_ + 1 < src_.size() && src_[pos_ + 1] == '\n')
            pos_ += 2;
        else
            pos_ += 1;
        ++line_;
    }

    void skip_comment() {
        while (pos_ < src_.size() && src_[pos_] != '\n' && src_[pos_] != '\r')
            ++pos_;
    }

    static bool is_op_start(char c) {
        switch (c) {
        case '+':
        case '-':
        case '*':
        case '/':
        case '%':
        case '=':
        case '<':
        case '>':
        case '!':
        case ',':
        case ':':
        case '.':
        case ';':
            return true;
        default:
            return false;
        }
    }

    bool lex_op() {
        const std::size_t n = src_.size();
        static const char *const three_ops[] = {"//=", "**="};
        for (const char *op : three_ops) {
            if (pos_ + 2 < n && src_.compare(pos_, 3, op) == 0) {
                pos_ += 3;
                if (!emit(Tok::Op, op, line_))
                    return false;
                line_has_token_ = true;
                return true;
            }
        }
        static const char *const two_ops[] = {"**", "//", "==", "!=", "<=",
                                              ">=", "+=", "-=", "*=", "/=", "%="};
        for (const char *op : two_ops) {
            if (pos_ + 1 < n && src_[pos_] == op[0] && src_[pos_ + 1] == op[1]) {
                pos_ += 2;
                if (!emit(Tok::Op, op, line_))
                    return false;
                line_has_token_ = true;
                return true;
            }
        }
        const char c = src_[pos_];
        if (c == '!') {
            err_.set(line_, "SyntaxError", "unexpected character '!' (use 'not' or '!=')");
            return false;
        }
        ++pos_;
        if (!emit(Tok::Op, std::string(1, c), line_))
            return false;
        line_has_token_ = true;
        return true;
    }

    bool append_string_byte(std::string &value, char ch, int start_line) {
        if (value.size() >= pc::kPyLiteMaxStringBytes) {
            err_.set(start_line, "SyntaxError",
                     "string literal is too long (limit " +
                         std::to_string(pc::kPyLiteMaxStringBytes) + " bytes)");
            return false;
        }
        value.push_back(ch);
        return true;
    }

    bool lex_string() {
        const std::size_t n = src_.size();
        const int start_line = line_;
        const char quote = src_[pos_++];
        std::string value;
        while (true) {
            if (pos_ >= n) {
                err_.set(start_line, "SyntaxError", "unterminated string literal");
                return false;
            }
            const char ch = src_[pos_];
            if (ch == quote) {
                ++pos_;
                break;
            }
            if (ch == '\n' || ch == '\r') {
                err_.set(start_line, "SyntaxError", "unterminated string literal");
                return false;
            }
            if (ch == '\\') {
                ++pos_;
                if (pos_ >= n) {
                    err_.set(start_line, "SyntaxError", "unterminated string literal");
                    return false;
                }
                const char esc = src_[pos_];
                if (esc == '\n' || esc == '\r') {
                    consume_newline(); // escaped newline continues the literal
                    continue;
                }
                ++pos_;
                if (esc == 'x') {
                    if (pos_ + 1 >= n) {
                        err_.set(start_line, "SyntaxError", "invalid \\x escape sequence");
                        return false;
                    }
                    const int hi = hex_digit(src_[pos_]);
                    const int lo = hex_digit(src_[pos_ + 1]);
                    if (hi < 0 || lo < 0) {
                        err_.set(start_line, "SyntaxError", "invalid \\x escape sequence");
                        return false;
                    }
                    pos_ += 2;
                    if (!append_string_byte(value, static_cast<char>((hi << 4) | lo), start_line))
                        return false;
                    continue;
                }
                char out = 0;
                bool simple = true;
                switch (esc) {
                case 'n':
                    out = '\n';
                    break;
                case 't':
                    out = '\t';
                    break;
                case 'r':
                    out = '\r';
                    break;
                case '\\':
                    out = '\\';
                    break;
                case '\'':
                    out = '\'';
                    break;
                case '"':
                    out = '"';
                    break;
                case '0':
                    out = '\0';
                    break;
                case 'a':
                    out = '\a';
                    break;
                case 'b':
                    out = '\b';
                    break;
                case 'f':
                    out = '\f';
                    break;
                case 'v':
                    out = '\v';
                    break;
                default:
                    simple = false;
                    break;
                }
                if (simple) {
                    if (!append_string_byte(value, out, start_line))
                        return false;
                } else {
                    // Unknown escapes keep the backslash, like Python's raw-ish fallback.
                    if (!append_string_byte(value, '\\', start_line))
                        return false;
                    if (!append_string_byte(value, esc, start_line))
                        return false;
                }
                continue;
            }
            ++pos_;
            if (!append_string_byte(value, ch, start_line))
                return false;
        }
        if (!emit(Tok::String, std::move(value), start_line))
            return false;
        line_has_token_ = true;
        return true;
    }

    bool lex_number() {
        const std::size_t n = src_.size();
        const std::size_t start = pos_;
        const int ln = line_;
        while (pos_ < n && is_digit(src_[pos_]))
            ++pos_;
        if (pos_ < n && src_[pos_] == '.') {
            ++pos_;
            while (pos_ < n && is_digit(src_[pos_]))
                ++pos_;
        }
        if (pos_ < n && (src_[pos_] == 'e' || src_[pos_] == 'E')) {
            ++pos_;
            if (pos_ < n && (src_[pos_] == '+' || src_[pos_] == '-'))
                ++pos_;
            const std::size_t digit_start = pos_;
            while (pos_ < n && is_digit(src_[pos_]))
                ++pos_;
            if (pos_ == digit_start) {
                err_.set(ln, "SyntaxError", "invalid numeric literal");
                return false;
            }
        }
        const std::string text(src_.substr(start, pos_ - start));
        errno = 0;
        char *end = nullptr;
        const double value = parse_double_calc(text.c_str(), &end);
        if (!end || *end != '\0' || !std::isfinite(value)) {
            err_.set(ln, "SyntaxError", "numeric literal is out of range: " + text);
            return false;
        }
        if (!emit(Tok::Number, text, ln, value))
            return false;
        line_has_token_ = true;
        return true;
    }
};

// ---------------------------------------------------------------------------
// AST and parser
// ---------------------------------------------------------------------------
struct Expr {
    enum class Kind {
        Number,
        String,
        Bool,
        None,
        Name,
        List,
        Unary,
        Binary,
        Logical,
        Compare,
        Index,
        Slice,
        Call,
        MethodCall,
        Attribute
    };
    Kind kind = Kind::None;
    int line = 0;
    double number = 0;
    bool boolean = false;
    std::string text; // name / string value / operator / method / attribute
    std::vector<std::unique_ptr<Expr>> items; // list items, call args, compare operands
    std::vector<std::string> ops;             // compare operators
    std::unique_ptr<Expr> left, right, third;
};

struct Stmt {
    enum class Kind {
        Expr,
        Assign,
        AugAssign,
        If,
        While,
        For,
        Break,
        Continue,
        Pass,
        Def,
        Return
    };
    Kind kind = Kind::Expr;
    int line = 0;
    std::string name; // def name / for target
    std::string op;   // augmented assignment base operator
    std::unique_ptr<Expr> expr, target;
    std::vector<std::string> params;
    std::vector<std::unique_ptr<Stmt>> body, orelse;
};

struct Program {
    std::vector<std::unique_ptr<Stmt>> stmts;
};

bool is_reserved(std::string_view s) {
    return s == "and" || s == "or" || s == "not" || s == "if" || s == "elif" ||
           s == "else" || s == "while" || s == "for" || s == "in" || s == "break" ||
           s == "continue" || s == "pass" || s == "def" || s == "return" ||
           s == "True" || s == "False" || s == "None";
}

bool is_unsupported_keyword(std::string_view s) {
    return s == "import" || s == "from" || s == "class" || s == "try" || s == "except" ||
           s == "finally" || s == "with" || s == "as" || s == "lambda" || s == "yield" ||
           s == "global" || s == "nonlocal" || s == "del" || s == "raise" ||
           s == "assert" || s == "is" || s == "async" || s == "await";
}

bool is_compare_op(std::string_view s) {
    return s == "<" || s == "<=" || s == ">" || s == ">=" || s == "==" || s == "!=";
}

class Parser {
  public:
    explicit Parser(const std::vector<Token> &tokens) : t_(tokens) {}

    std::unique_ptr<Program> parse() {
        auto program = std::make_unique<Program>();
        if (!parse_program(*program))
            return nullptr;
        return program;
    }

    const Error &error() const { return err_; }

  private:
    const std::vector<Token> &t_;
    std::size_t pos_ = 0;
    Error err_;
    int depth_ = 0;
    int stmt_depth_ = 0;
    int nodes_ = 0;
    int loop_depth_ = 0;
    int function_depth_ = 0;

    const Token &peek(std::size_t offset = 0) const {
        const std::size_t i = pos_ + offset;
        return t_[i < t_.size() ? i : t_.size() - 1];
    }
    bool at_end() const { return peek().kind == Tok::End; }
    bool failed() const { return err_.failed; }

    void syntax_error(int line, std::string msg) {
        err_.set(line, "SyntaxError", std::move(msg));
    }
    void error(int line, const char *kind, std::string msg) {
        err_.set(line, kind, std::move(msg));
    }

    bool check_op(std::string_view s) const {
        return peek().kind == Tok::Op && peek().text == s;
    }
    bool check_kw(std::string_view s) const {
        return peek().kind == Tok::Name && peek().text == s;
    }
    bool match_op(std::string_view s) {
        if (!check_op(s))
            return false;
        ++pos_;
        return true;
    }
    bool match_kw(std::string_view s) {
        if (!check_kw(s))
            return false;
        ++pos_;
        return true;
    }
    bool expect_op(std::string_view s) {
        if (match_op(s))
            return true;
        syntax_error(peek().line, "expected '" + std::string(s) + "'");
        return false;
    }
    bool expect_identifier(std::string &out, const char *what) {
        const Token &tok = peek();
        if (tok.kind != Tok::Name) {
            syntax_error(tok.line, std::string("expected ") + what);
            return false;
        }
        if (is_reserved(tok.text)) {
            syntax_error(tok.line, "invalid use of keyword '" + tok.text + "' as " + what);
            return false;
        }
        if (is_unsupported_keyword(tok.text)) {
            syntax_error(tok.line, "'" + tok.text + "' is not supported in PyLite");
            return false;
        }
        out = tok.text;
        ++pos_;
        return true;
    }

    std::unique_ptr<Expr> make_expr(Expr::Kind kind, int line) {
        if (nodes_ >= kMaxAstNodes) {
            syntax_error(line, "program is too complex (limit " + std::to_string(kMaxAstNodes) +
                                   " syntax nodes)");
            return nullptr;
        }
        auto e = std::make_unique<Expr>();
        e->kind = kind;
        e->line = line;
        ++nodes_;
        return e;
    }
    std::unique_ptr<Stmt> make_stmt(Stmt::Kind kind, int line) {
        if (nodes_ >= kMaxAstNodes) {
            syntax_error(line, "program is too complex (limit " + std::to_string(kMaxAstNodes) +
                                   " syntax nodes)");
            return nullptr;
        }
        auto s = std::make_unique<Stmt>();
        s->kind = kind;
        s->line = line;
        ++nodes_;
        return s;
    }

    // ---- statements -------------------------------------------------------
    bool parse_program(Program &program) {
        while (!at_end()) {
            if (peek().kind == Tok::Newline) {
                ++pos_;
                continue;
            }
            if (peek().kind == Tok::Dedent) {
                syntax_error(peek().line, "unexpected dedent");
                return false;
            }
            if (peek().kind == Tok::Indent) {
                error(peek().line, "IndentationError", "unexpected indent");
                return false;
            }
            if (!parse_line_item(program.stmts, true))
                return false;
        }
        return true;
    }

    bool parse_line_item(std::vector<std::unique_ptr<Stmt>> &out, bool allow_def) {
        if (peek().kind == Tok::Indent) {
            error(peek().line, "IndentationError", "unexpected indent");
            return false;
        }
        if (stmt_depth_ >= kMaxParseDepth) {
            syntax_error(peek().line,
                         "block nesting is too deep (limit " + std::to_string(kMaxParseDepth) + ")");
            return false;
        }
        CounterGuard guard(stmt_depth_);
        if (peek().kind == Tok::Name) {
            const std::string &kw = peek().text;
            if (kw == "if")
                return parse_if(out);
            if (kw == "while")
                return parse_while(out);
            if (kw == "for")
                return parse_for(out);
            if (kw == "def") {
                if (!allow_def) {
                    syntax_error(peek().line, "functions must be defined at top level");
                    return false;
                }
                return parse_def(out);
            }
            if (kw == "elif" || kw == "else") {
                syntax_error(peek().line, "'" + kw + "' without matching 'if'");
                return false;
            }
        }
        return parse_simple_line(out);
    }

    bool parse_suite_after_colon(std::vector<std::unique_ptr<Stmt>> &body) {
        if (!expect_op(":"))
            return false;
        if (peek().kind != Tok::Newline)
            return parse_simple_line(body); // inline suite: if x: print(1); y = 2
        ++pos_; // consume NEWLINE
        if (peek().kind != Tok::Indent) {
            error(peek().line, "IndentationError", "expected an indented block");
            return false;
        }
        ++pos_; // consume INDENT
        while (true) {
            if (at_end()) {
                syntax_error(peek().line, "expected end of block");
                return false;
            }
            if (peek().kind == Tok::Dedent) {
                ++pos_;
                return true;
            }
            if (peek().kind == Tok::Newline) {
                ++pos_;
                continue;
            }
            if (peek().kind == Tok::Indent) {
                error(peek().line, "IndentationError", "unexpected indent");
                return false;
            }
            if (!parse_line_item(body, false))
                return false;
        }
    }

    bool parse_simple_line(std::vector<std::unique_ptr<Stmt>> &out) {
        bool any = false;
        while (true) {
            if (at_end() || peek().kind == Tok::Newline || peek().kind == Tok::Dedent) {
                if (!any) {
                    syntax_error(peek().line, "expected a statement");
                    return false;
                }
                if (peek().kind == Tok::Newline)
                    ++pos_;
                return true;
            }
            if (peek().kind == Tok::Indent) {
                error(peek().line, "IndentationError", "unexpected indent");
                return false;
            }
            auto stmt = parse_simple_stmt();
            if (!stmt)
                return false;
            out.push_back(std::move(stmt));
            any = true;
            if (match_op(";")) {
                if (peek().kind == Tok::Newline) {
                    ++pos_;
                    return true;
                }
                if (at_end())
                    return true;
                continue;
            }
            if (peek().kind == Tok::Newline) {
                ++pos_;
                return true;
            }
            if (at_end())
                return true;
            syntax_error(peek().line, "expected newline or ';'");
            return false;
        }
    }

    bool validate_lvalue(const Expr &target, int line) {
        if (target.kind == Expr::Kind::Name || target.kind == Expr::Kind::Index)
            return true;
        if (target.kind == Expr::Kind::Slice) {
            syntax_error(line, "slice assignment is not supported");
            return false;
        }
        if (target.kind == Expr::Kind::List) {
            syntax_error(line, "multiple assignment targets are not supported");
            return false;
        }
        syntax_error(line, "cannot assign to this expression");
        return false;
    }

    std::unique_ptr<Stmt> parse_simple_stmt() {
        const Token tok = peek();
        if (tok.kind == Tok::Name) {
            if (tok.text == "pass") {
                ++pos_;
                return make_stmt(Stmt::Kind::Pass, tok.line);
            }
            if (tok.text == "break") {
                if (loop_depth_ <= 0) {
                    syntax_error(tok.line, "'break' outside loop");
                    return nullptr;
                }
                ++pos_;
                return make_stmt(Stmt::Kind::Break, tok.line);
            }
            if (tok.text == "continue") {
                if (loop_depth_ <= 0) {
                    syntax_error(tok.line, "'continue' outside loop");
                    return nullptr;
                }
                ++pos_;
                return make_stmt(Stmt::Kind::Continue, tok.line);
            }
            if (tok.text == "return") {
                if (function_depth_ <= 0) {
                    syntax_error(tok.line, "'return' outside function");
                    return nullptr;
                }
                ++pos_;
                auto stmt = make_stmt(Stmt::Kind::Return, tok.line);
                if (!stmt)
                    return nullptr;
                if (!at_end() && peek().kind != Tok::Newline && peek().kind != Tok::Dedent &&
                    !check_op(";")) {
                    stmt->expr = parse_expr();
                    if (!stmt->expr)
                        return nullptr;
                }
                return stmt;
            }
            if (tok.text == "if" || tok.text == "while" || tok.text == "for" ||
                tok.text == "def" || tok.text == "elif" || tok.text == "else") {
                syntax_error(tok.line,
                             "compound statement '" + tok.text + "' is not allowed here");
                return nullptr;
            }
        }

        auto first = parse_expr();
        if (!first)
            return nullptr;
        const int first_line = first->line;

        if (match_op("=")) {
            if (!validate_lvalue(*first, first_line))
                return nullptr;
            auto rhs = parse_expr();
            if (!rhs)
                return nullptr;
            if (check_op("=")) {
                syntax_error(peek().line, "chained assignment is not supported");
                return nullptr;
            }
            auto stmt = make_stmt(Stmt::Kind::Assign, first_line);
            if (!stmt)
                return nullptr;
            stmt->target = std::move(first);
            stmt->expr = std::move(rhs);
            return stmt;
        }

        if (peek().kind == Tok::Op) {
            const std::string &op = peek().text;
            if (op == "+=" || op == "-=" || op == "*=" || op == "/=" || op == "//=" ||
                op == "%=" || op == "**=") {
                const int op_line = peek().line;
                ++pos_;
                if (!validate_lvalue(*first, op_line))
                    return nullptr;
                auto rhs = parse_expr();
                if (!rhs)
                    return nullptr;
                auto stmt = make_stmt(Stmt::Kind::AugAssign, first_line);
                if (!stmt)
                    return nullptr;
                stmt->op = op.substr(0, op.size() - 1);
                stmt->target = std::move(first);
                stmt->expr = std::move(rhs);
                return stmt;
            }
        }

        auto stmt = make_stmt(Stmt::Kind::Expr, first_line);
        if (!stmt)
            return nullptr;
        stmt->expr = std::move(first);
        return stmt;
    }

    bool parse_if(std::vector<std::unique_ptr<Stmt>> &out) {
        const Token kw = peek();
        ++pos_;
        auto stmt = make_stmt(Stmt::Kind::If, kw.line);
        if (!stmt)
            return false;
        stmt->expr = parse_expr();
        if (!stmt->expr)
            return false;
        if (!parse_suite_after_colon(stmt->body))
            return false;
        Stmt *tail = stmt.get();
        int elif_count = 0;
        while (check_kw("elif")) {
            if (++elif_count > kMaxElifClauses) {
                syntax_error(peek().line,
                             "too many 'elif' clauses (limit " +
                                 std::to_string(kMaxElifClauses) + ")");
                return false;
            }
            const Token ekw = peek();
            ++pos_;
            auto next = make_stmt(Stmt::Kind::If, ekw.line);
            if (!next)
                return false;
            next->expr = parse_expr();
            if (!next->expr)
                return false;
            if (!parse_suite_after_colon(next->body))
                return false;
            tail->orelse.push_back(std::move(next));
            tail = tail->orelse.back().get();
        }
        if (match_kw("else")) {
            if (!parse_suite_after_colon(tail->orelse))
                return false;
        }
        out.push_back(std::move(stmt));
        return true;
    }

    bool parse_while(std::vector<std::unique_ptr<Stmt>> &out) {
        const Token kw = peek();
        ++pos_;
        auto stmt = make_stmt(Stmt::Kind::While, kw.line);
        if (!stmt)
            return false;
        stmt->expr = parse_expr();
        if (!stmt->expr)
            return false;
        ++loop_depth_;
        const bool ok = parse_suite_after_colon(stmt->body);
        --loop_depth_;
        if (!ok)
            return false;
        out.push_back(std::move(stmt));
        return true;
    }

    bool parse_for(std::vector<std::unique_ptr<Stmt>> &out) {
        const Token kw = peek();
        ++pos_;
        auto stmt = make_stmt(Stmt::Kind::For, kw.line);
        if (!stmt)
            return false;
        if (!expect_identifier(stmt->name, "loop variable"))
            return false;
        if (!match_kw("in")) {
            syntax_error(peek().line, "expected 'in' in for statement");
            return false;
        }
        stmt->expr = parse_expr();
        if (!stmt->expr)
            return false;
        ++loop_depth_;
        const bool ok = parse_suite_after_colon(stmt->body);
        --loop_depth_;
        if (!ok)
            return false;
        out.push_back(std::move(stmt));
        return true;
    }

    bool parse_def(std::vector<std::unique_ptr<Stmt>> &out) {
        const Token kw = peek();
        ++pos_;
        auto stmt = make_stmt(Stmt::Kind::Def, kw.line);
        if (!stmt)
            return false;
        if (!expect_identifier(stmt->name, "function name"))
            return false;
        if (!expect_op("("))
            return false;
        if (!check_op(")")) {
            while (true) {
                std::string param;
                if (!expect_identifier(param, "parameter name"))
                    return false;
                if (stmt->params.size() >= kMaxParams) {
                    syntax_error(peek().line,
                                 "too many parameters (limit " + std::to_string(kMaxParams) + ")");
                    return false;
                }
                for (const std::string &existing : stmt->params) {
                    if (existing == param) {
                        syntax_error(peek().line, "duplicate parameter name '" + param + "'");
                        return false;
                    }
                }
                stmt->params.push_back(param);
                if (match_op(",")) {
                    if (check_op(")"))
                        break;
                    continue;
                }
                break;
            }
        }
        if (!expect_op(")"))
            return false;
        ++function_depth_;
        const int saved_loop_depth = loop_depth_;
        loop_depth_ = 0;
        const bool ok = parse_suite_after_colon(stmt->body);
        loop_depth_ = saved_loop_depth;
        --function_depth_;
        if (!ok)
            return false;
        out.push_back(std::move(stmt));
        return true;
    }

    // ---- expressions ------------------------------------------------------
    std::unique_ptr<Expr> parse_expr() {
        if (depth_ >= kMaxParseDepth) {
            syntax_error(peek().line,
                         "expression is nested too deeply (limit " +
                             std::to_string(kMaxParseDepth) + ")");
            return nullptr;
        }
        CounterGuard guard(depth_);
        return parse_or();
    }

    std::unique_ptr<Expr> parse_or() {
        auto left = parse_and();
        if (!left)
            return nullptr;
        while (check_kw("or")) {
            const Token op = peek();
            ++pos_;
            auto right = parse_and();
            if (!right)
                return nullptr;
            auto e = make_expr(Expr::Kind::Logical, op.line);
            if (!e)
                return nullptr;
            e->text = "or";
            e->left = std::move(left);
            e->right = std::move(right);
            left = std::move(e);
        }
        return left;
    }

    std::unique_ptr<Expr> parse_and() {
        auto left = parse_not();
        if (!left)
            return nullptr;
        while (check_kw("and")) {
            const Token op = peek();
            ++pos_;
            auto right = parse_not();
            if (!right)
                return nullptr;
            auto e = make_expr(Expr::Kind::Logical, op.line);
            if (!e)
                return nullptr;
            e->text = "and";
            e->left = std::move(left);
            e->right = std::move(right);
            left = std::move(e);
        }
        return left;
    }

    std::unique_ptr<Expr> parse_not() {
        if (check_kw("not")) {
            if (depth_ >= kMaxParseDepth) {
                syntax_error(peek().line,
                             "expression is nested too deeply (limit " +
                                 std::to_string(kMaxParseDepth) + ")");
                return nullptr;
            }
            CounterGuard guard(depth_);
            const Token op = peek();
            ++pos_;
            auto operand = parse_not();
            if (!operand)
                return nullptr;
            auto e = make_expr(Expr::Kind::Unary, op.line);
            if (!e)
                return nullptr;
            e->text = "not";
            e->left = std::move(operand);
            return e;
        }
        return parse_comparison();
    }

    std::unique_ptr<Expr> parse_comparison() {
        auto left = parse_additive();
        if (!left)
            return nullptr;
        std::unique_ptr<Expr> cmp;
        while (peek().kind == Tok::Op && is_compare_op(peek().text)) {
            const Token op = peek();
            ++pos_;
            auto right = parse_additive();
            if (!right)
                return nullptr;
            if (!cmp) {
                cmp = make_expr(Expr::Kind::Compare, op.line);
                if (!cmp)
                    return nullptr;
                cmp->left = std::move(left);
            }
            cmp->ops.push_back(op.text);
            cmp->items.push_back(std::move(right));
        }
        if (!cmp) {
            if (check_kw("is")) {
                syntax_error(peek().line, "'is' is not supported (use ==)");
                return nullptr;
            }
            if (check_kw("in")) {
                syntax_error(peek().line, "the 'in' operator is not supported");
                return nullptr;
            }
            return left;
        }
        return cmp;
    }

    std::unique_ptr<Expr> parse_additive() {
        auto left = parse_multiplicative();
        if (!left)
            return nullptr;
        while (check_op("+") || check_op("-")) {
            const Token op = peek();
            ++pos_;
            auto right = parse_multiplicative();
            if (!right)
                return nullptr;
            auto e = make_expr(Expr::Kind::Binary, op.line);
            if (!e)
                return nullptr;
            e->text = op.text;
            e->left = std::move(left);
            e->right = std::move(right);
            left = std::move(e);
        }
        return left;
    }

    std::unique_ptr<Expr> parse_multiplicative() {
        auto left = parse_unary();
        if (!left)
            return nullptr;
        while (check_op("*") || check_op("/") || check_op("//") || check_op("%")) {
            const Token op = peek();
            ++pos_;
            auto right = parse_unary();
            if (!right)
                return nullptr;
            auto e = make_expr(Expr::Kind::Binary, op.line);
            if (!e)
                return nullptr;
            e->text = op.text;
            e->left = std::move(left);
            e->right = std::move(right);
            left = std::move(e);
        }
        return left;
    }

    std::unique_ptr<Expr> parse_unary() {
        if (depth_ >= kMaxParseDepth) {
            syntax_error(peek().line,
                         "expression is nested too deeply (limit " +
                             std::to_string(kMaxParseDepth) + ")");
            return nullptr;
        }
        CounterGuard guard(depth_);
        if (check_op("+") || check_op("-")) {
            const Token op = peek();
            ++pos_;
            auto operand = parse_unary();
            if (!operand)
                return nullptr;
            auto e = make_expr(Expr::Kind::Unary, op.line);
            if (!e)
                return nullptr;
            e->text = op.text;
            e->left = std::move(operand);
            return e;
        }
        return parse_power();
    }

    std::unique_ptr<Expr> parse_power() {
        auto base = parse_postfix();
        if (!base)
            return nullptr;
        if (check_op("**")) {
            const Token op = peek();
            ++pos_;
            auto exponent = parse_unary(); // right-associative, binds tighter than unary
            if (!exponent)
                return nullptr;
            auto e = make_expr(Expr::Kind::Binary, op.line);
            if (!e)
                return nullptr;
            e->text = "**";
            e->left = std::move(base);
            e->right = std::move(exponent);
            return e;
        }
        return base;
    }

    std::vector<std::unique_ptr<Expr>> parse_call_args() {
        std::vector<std::unique_ptr<Expr>> args;
        if (match_op(")"))
            return args;
        while (true) {
            if (args.size() >= kMaxCallArgs) {
                syntax_error(peek().line,
                             "too many arguments (limit " + std::to_string(kMaxCallArgs) + ")");
                return args;
            }
            auto arg = parse_expr();
            if (!arg)
                return args;
            args.push_back(std::move(arg));
            if (match_op(",")) {
                if (check_op(")")) {
                    ++pos_;
                    return args;
                }
                continue;
            }
            if (check_op("=")) {
                syntax_error(peek().line, "keyword arguments are not supported");
                return args;
            }
            if (!expect_op(")"))
                return args;
            return args;
        }
    }

    std::unique_ptr<Expr> parse_postfix() {
        auto expr = parse_primary();
        if (!expr)
            return nullptr;
        while (true) {
            if (check_op("(")) {
                const Token lp = peek();
                ++pos_;
                auto args = parse_call_args();
                if (failed())
                    return nullptr;
                auto e = make_expr(Expr::Kind::Call, lp.line);
                if (!e)
                    return nullptr;
                e->left = std::move(expr);
                e->items = std::move(args);
                expr = std::move(e);
                continue;
            }
            if (check_op("[")) {
                const Token lb = peek();
                ++pos_;
                if (match_op(":")) {
                    auto e = make_expr(Expr::Kind::Slice, lb.line);
                    if (!e)
                        return nullptr;
                    e->left = std::move(expr);
                    if (check_op(":")) {
                        syntax_error(peek().line, "slice step is not supported");
                        return nullptr;
                    }
                    if (!check_op("]")) {
                        e->third = parse_expr();
                        if (!e->third)
                            return nullptr;
                    }
                    if (check_op(":")) {
                        syntax_error(peek().line, "slice step is not supported");
                        return nullptr;
                    }
                    if (!expect_op("]"))
                        return nullptr;
                    expr = std::move(e);
                    continue;
                }
                auto first = parse_expr();
                if (!first)
                    return nullptr;
                if (match_op(":")) {
                    auto e = make_expr(Expr::Kind::Slice, lb.line);
                    if (!e)
                        return nullptr;
                    e->left = std::move(expr);
                    e->right = std::move(first);
                    if (check_op(":")) {
                        syntax_error(peek().line, "slice step is not supported");
                        return nullptr;
                    }
                    if (!check_op("]")) {
                        e->third = parse_expr();
                        if (!e->third)
                            return nullptr;
                    }
                    if (check_op(":")) {
                        syntax_error(peek().line, "slice step is not supported");
                        return nullptr;
                    }
                    if (!expect_op("]"))
                        return nullptr;
                    expr = std::move(e);
                    continue;
                }
                if (!expect_op("]"))
                    return nullptr;
                auto e = make_expr(Expr::Kind::Index, lb.line);
                if (!e)
                    return nullptr;
                e->left = std::move(expr);
                e->right = std::move(first);
                expr = std::move(e);
                continue;
            }
            if (match_op(".")) {
                std::string attr;
                if (!expect_identifier(attr, "attribute name"))
                    return nullptr;
                if (check_op("(")) {
                    const Token lp = peek();
                    ++pos_;
                    auto args = parse_call_args();
                    if (failed())
                        return nullptr;
                    auto e = make_expr(Expr::Kind::MethodCall, lp.line);
                    if (!e)
                        return nullptr;
                    e->left = std::move(expr);
                    e->text = attr;
                    e->items = std::move(args);
                    expr = std::move(e);
                } else {
                    auto e = make_expr(Expr::Kind::Attribute, expr->line);
                    if (!e)
                        return nullptr;
                    e->left = std::move(expr);
                    e->text = attr;
                    expr = std::move(e);
                }
                continue;
            }
            break;
        }
        return expr;
    }

    std::unique_ptr<Expr> parse_primary() {
        const Token tok = peek();
        if (tok.kind == Tok::Number) {
            ++pos_;
            auto e = make_expr(Expr::Kind::Number, tok.line);
            if (!e)
                return nullptr;
            e->number = tok.number;
            return e;
        }
        if (tok.kind == Tok::String) {
            ++pos_;
            auto e = make_expr(Expr::Kind::String, tok.line);
            if (!e)
                return nullptr;
            e->text = tok.text;
            return e;
        }
        if (tok.kind == Tok::Name) {
            if (tok.text == "True" || tok.text == "False") {
                ++pos_;
                auto e = make_expr(Expr::Kind::Bool, tok.line);
                if (!e)
                    return nullptr;
                e->boolean = tok.text == "True";
                return e;
            }
            if (tok.text == "None") {
                ++pos_;
                return make_expr(Expr::Kind::None, tok.line);
            }
            if (is_reserved(tok.text)) {
                syntax_error(tok.line, "unexpected keyword '" + tok.text + "'");
                return nullptr;
            }
            if (is_unsupported_keyword(tok.text)) {
                if (tok.text == "import")
                    syntax_error(tok.line,
                                 "'import' is not supported in PyLite (math, random and "
                                 "casioplot are built in)");
                else
                    syntax_error(tok.line, "'" + tok.text + "' is not supported in PyLite");
                return nullptr;
            }
            ++pos_;
            auto e = make_expr(Expr::Kind::Name, tok.line);
            if (!e)
                return nullptr;
            e->text = tok.text;
            return e;
        }
        if (check_op("(")) {
            ++pos_;
            if (check_op(")")) {
                syntax_error(tok.line,
                             "empty parentheses are not supported (tuples are not supported)");
                return nullptr;
            }
            auto inner = parse_expr();
            if (!inner)
                return nullptr;
            if (!expect_op(")"))
                return nullptr;
            return inner;
        }
        if (check_op("[")) {
            ++pos_;
            auto e = make_expr(Expr::Kind::List, tok.line);
            if (!e)
                return nullptr;
            if (match_op("]"))
                return e;
            while (true) {
                if (e->items.size() >= pc::kPyLiteMaxListLength) {
                    syntax_error(peek().line,
                                 "list literal is too long (limit " +
                                     std::to_string(pc::kPyLiteMaxListLength) + " items)");
                    return nullptr;
                }
                auto item = parse_expr();
                if (!item)
                    return nullptr;
                e->items.push_back(std::move(item));
                if (match_op(",")) {
                    if (match_op("]"))
                        return e;
                    continue;
                }
                if (!expect_op("]"))
                    return nullptr;
                return e;
            }
        }
        if (tok.kind == Tok::End)
            syntax_error(tok.line, "unexpected end of input");
        else
            syntax_error(tok.line, "invalid syntax");
        return nullptr;
    }
};

// ---------------------------------------------------------------------------
// Values, memory budget and small helpers
// ---------------------------------------------------------------------------
enum class VType { None, Bool, Number, String, List, Range };

struct Budget {
    std::size_t string_bytes = 0;
    std::size_t list_items = 0;
};

struct SharedString {
    std::shared_ptr<Budget> budget;
    std::string value;

    SharedString(std::shared_ptr<Budget> b, std::string s)
        : budget(std::move(b)), value(std::move(s)) {}
    ~SharedString() { budget->string_bytes -= value.size(); }
    SharedString(const SharedString &) = delete;
    SharedString &operator=(const SharedString &) = delete;
};

struct Value;
struct ListObj;

struct Value {
    VType type = VType::None;
    bool boolean = false;
    double number = 0;
    std::shared_ptr<const SharedString> text;
    std::shared_ptr<ListObj> list;
    long long rstart = 0, rstop = 0, rstep = 1, rlen = 0;
};

struct ListObj {
    std::shared_ptr<Budget> budget;
    std::vector<Value> items;

    ListObj(std::shared_ptr<Budget> b, std::vector<Value> &&v)
        : budget(std::move(b)), items(std::move(v)) {}
    ~ListObj() { budget->list_items -= items.size(); }
    ListObj(const ListObj &) = delete;
    ListObj &operator=(const ListObj &) = delete;
};

Value none_value() { return Value{}; }

Value bool_value(bool b) {
    Value v;
    v.type = VType::Bool;
    v.boolean = b;
    return v;
}

Value number_value(double d) {
    Value v;
    v.type = VType::Number;
    v.number = d;
    return v;
}

Value range_value(long long start, long long stop, long long step, long long len) {
    Value v;
    v.type = VType::Range;
    v.rstart = start;
    v.rstop = stop;
    v.rstep = step;
    v.rlen = len;
    return v;
}

const std::string &text_of(const Value &v) {
    static const std::string empty;
    return v.text ? v.text->value : empty;
}

const char *type_name(const Value &v) {
    switch (v.type) {
    case VType::None:
        return "NoneType";
    case VType::Bool:
        return "bool";
    case VType::Number:
        return "number";
    case VType::String:
        return "string";
    case VType::List:
        return "list";
    case VType::Range:
        return "range";
    }
    return "value";
}

bool as_numeric(const Value &v, double &out) {
    if (v.type == VType::Number) {
        out = v.number;
        return true;
    }
    if (v.type == VType::Bool) {
        out = v.boolean ? 1.0 : 0.0;
        return true;
    }
    return false;
}

bool truthy(const Value &v) {
    switch (v.type) {
    case VType::None:
        return false;
    case VType::Bool:
        return v.boolean;
    case VType::Number:
        return v.number != 0.0;
    case VType::String:
        return !text_of(v).empty();
    case VType::List:
        return v.list && !v.list->items.empty();
    case VType::Range:
        return v.rlen > 0;
    }
    return false;
}

// Returns the length in bytes of the valid UTF-8 sequence at s[i]. Invalid
// bytes are treated as a one-byte unit so arbitrary byte strings round-trip.
std::size_t utf8_sequence_size(const std::string &s, std::size_t i) {
    const std::size_t n = s.size();
    if (i >= n)
        return 0;
    const unsigned char c = static_cast<unsigned char>(s[i]);
    if (c < 0x80)
        return 1;
    auto cont = [&](std::size_t k) {
        return i + k < n && (static_cast<unsigned char>(s[i + k]) & 0xC0) == 0x80;
    };
    if (c >= 0xC2 && c <= 0xDF && n - i >= 2 && cont(1))
        return 2;
    if (n - i >= 3 && cont(1) && cont(2)) {
        const unsigned char b1 = static_cast<unsigned char>(s[i + 1]);
        if (c == 0xE0 && b1 >= 0xA0 && b1 <= 0xBF)
            return 3;
        if ((c >= 0xE1 && c <= 0xEC) || c == 0xEE || c == 0xEF)
            return 3;
        if (c == 0xED && b1 >= 0x80 && b1 <= 0x9F)
            return 3;
    }
    if (n - i >= 4 && cont(2) && cont(3)) {
        const unsigned char b1 = static_cast<unsigned char>(s[i + 1]);
        if (c == 0xF0 && b1 >= 0x90 && b1 <= 0xBF)
            return 4;
        if (c >= 0xF1 && c <= 0xF3 && b1 >= 0x80 && b1 <= 0xBF)
            return 4;
        if (c == 0xF4 && b1 >= 0x80 && b1 <= 0x8F)
            return 4;
    }
    return 1;
}

void utf8_decode_at(const std::string &s, std::size_t i, std::uint32_t &cp, std::size_t &len) {
    len = utf8_sequence_size(s, i);
    if (len == 0) {
        cp = 0;
        return;
    }
    const unsigned char c = static_cast<unsigned char>(s[i]);
    if (len == 1) {
        cp = c;
    } else if (len == 2) {
        cp = ((static_cast<std::uint32_t>(c) & 0x1Fu) << 6) |
             (static_cast<unsigned char>(s[i + 1]) & 0x3Fu);
    } else if (len == 3) {
        cp = ((static_cast<std::uint32_t>(c) & 0x0Fu) << 12) |
             ((static_cast<unsigned char>(s[i + 1]) & 0x3Fu) << 6) |
             (static_cast<unsigned char>(s[i + 2]) & 0x3Fu);
    } else {
        cp = ((static_cast<std::uint32_t>(c) & 0x07u) << 18) |
             ((static_cast<unsigned char>(s[i + 1]) & 0x3Fu) << 12) |
             ((static_cast<unsigned char>(s[i + 2]) & 0x3Fu) << 6) |
             (static_cast<unsigned char>(s[i + 3]) & 0x3Fu);
    }
}

void utf8_offsets(const std::string &s, std::vector<std::size_t> &offsets) {
    offsets.clear();
    offsets.reserve(s.size() + 1);
    offsets.push_back(0);
    std::size_t i = 0;
    while (i < s.size()) {
        i += utf8_sequence_size(s, i);
        offsets.push_back(i);
    }
}

long long utf8_length(const std::string &s) {
    long long count = 0;
    std::size_t i = 0;
    while (i < s.size()) {
        i += utf8_sequence_size(s, i);
        ++count;
    }
    return count;
}

void utf8_encode(std::uint32_t cp, std::string &out) {
    out.clear();
    if (cp <= 0x7F) {
        out.push_back(static_cast<char>(cp));
    } else if (cp <= 0x7FF) {
        out.push_back(static_cast<char>(0xC0u | (cp >> 6)));
        out.push_back(static_cast<char>(0x80u | (cp & 0x3Fu)));
    } else if (cp <= 0xFFFF) {
        out.push_back(static_cast<char>(0xE0u | (cp >> 12)));
        out.push_back(static_cast<char>(0x80u | ((cp >> 6) & 0x3Fu)));
        out.push_back(static_cast<char>(0x80u | (cp & 0x3Fu)));
    } else {
        out.push_back(static_cast<char>(0xF0u | (cp >> 18)));
        out.push_back(static_cast<char>(0x80u | ((cp >> 12) & 0x3Fu)));
        out.push_back(static_cast<char>(0x80u | ((cp >> 6) & 0x3Fu)));
        out.push_back(static_cast<char>(0x80u | (cp & 0x3Fu)));
    }
}

// Integral doubles (|v| < 1e18) print as integers without a trailing ".0".
std::string format_number(double value) {
    if (value == 0.0)
        return "0";
    if (std::isfinite(value) && std::fabs(value) < 1.0e18 && trunc_calc(value) == value) {
        const long long n = static_cast<long long>(value);
        char buf[32];
        std::snprintf(buf, sizeof(buf), "%lld", n);
        return buf;
    }
    char buf[48];
    std::snprintf(buf, sizeof(buf), "%.15g", value);
    return buf;
}

std::string trim_ascii(std::string_view s) {
    auto ws = [](char c) {
        return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\f' || c == '\v';
    };
    std::size_t a = 0, b = s.size();
    while (a < b && ws(s[a]))
        ++a;
    while (b > a && ws(s[b - 1]))
        --b;
    return std::string(s.substr(a, b - a));
}

std::string shortened(std::string_view s) {
    if (s.size() <= 32)
        return std::string(s);
    return std::string(s.substr(0, 32)) + "...";
}

double round_half_even(double x) {
    const double f = floor_calc(x);
    const double diff = x - f;
    if (diff < 0.5)
        return f;
    if (diff > 0.5)
        return f + 1.0;
    if (fmod_calc(f, 2.0) == 0.0)
        return f;
    return f + 1.0;
}

struct Flow {
    enum class Kind { Normal, Break, Continue, Return };
    Kind kind = Kind::Normal;
    Value value;
};

class Runtime {
  public:
    Runtime(const Program &program, PyRunResult &result, int max_steps, std::size_t max_output,
            std::size_t max_draw)
        : program_(program), result_(result), max_steps_(max_steps), max_output_(max_output),
          max_draw_(max_draw), budget_(std::make_shared<Budget>()) {}

    bool run() {
        Flow flow;
        if (!exec_block(program_.stmts, flow)) {
            result_.ok = false;
            result_.error = err_.format();
            result_.steps = steps_;
            return false;
        }
        result_.ok = true;
        result_.steps = steps_;
        return true;
    }

  private:
    using Scope = std::vector<std::pair<std::string, Value>>;

    const Program &program_;
    PyRunResult &result_;
    int max_steps_;
    std::size_t max_output_;
    std::size_t max_draw_;
    int steps_ = 0;
    Error err_;
    std::shared_ptr<Budget> budget_;
    Scope globals_;
    std::vector<Scope> frames_;
    std::vector<std::pair<std::string, const Stmt *>> functions_;
    int eval_depth_ = 0;
    std::size_t draw_text_bytes_ = 0;
    double turtle_x_ = 96.0, turtle_y_ = 192.0, turtle_heading_ = 0.0;
    std::uint32_t rng_state_ = 0x12345678u;

    bool fail(int line, const char *kind, std::string msg) {
        err_.set(line, kind, std::move(msg));
        return false;
    }

    bool tick(int line) {
        if (steps_ >= max_steps_)
            return fail(line, "RuntimeError",
                        "step limit exceeded (" + std::to_string(max_steps_) + ")");
        ++steps_;
        result_.steps = steps_;
        return true;
    }

    // ---- strings and lists (heap budget enforced on creation/growth) ------
    bool make_string(std::string s, Value &out, int line) {
        if (s.size() > pc::kPyLiteMaxStringBytes)
            return fail(line, "RuntimeError",
                        "string too long (limit " +
                            std::to_string(pc::kPyLiteMaxStringBytes) + " bytes)");
        if (budget_->string_bytes > kMaxLiveStringBytes - s.size())
            return fail(line, "RuntimeError", "memory limit exceeded (string storage)");
        auto obj = std::make_shared<SharedString>(budget_, std::move(s));
        budget_->string_bytes += obj->value.size();
        Value v;
        v.type = VType::String;
        v.text = std::move(obj);
        out = std::move(v);
        return true;
    }

    bool make_list(std::vector<Value> &&items, Value &out, int line) {
        if (items.size() > pc::kPyLiteMaxListLength)
            return fail(line, "RuntimeError",
                        "list too long (limit " + std::to_string(pc::kPyLiteMaxListLength) +
                            " items)");
        if (budget_->list_items > kMaxLiveListItems - items.size())
            return fail(line, "RuntimeError", "memory limit exceeded (list storage)");
        auto obj = std::make_shared<ListObj>(budget_, std::move(items));
        budget_->list_items += obj->items.size();
        Value v;
        v.type = VType::List;
        v.list = std::move(obj);
        out = std::move(v);
        return true;
    }

    bool append_list(const Value &list, Value item, int line) {
        if (!list.list)
            return fail(line, "RuntimeError", "invalid list value");
        if (list.list->items.size() >= pc::kPyLiteMaxListLength)
            return fail(line, "RuntimeError",
                        "list too long (limit " + std::to_string(pc::kPyLiteMaxListLength) +
                            " items)");
        if (budget_->list_items >= kMaxLiveListItems)
            return fail(line, "RuntimeError", "memory limit exceeded (list storage)");
        list.list->items.push_back(std::move(item));
        budget_->list_items += 1;
        return true;
    }

    bool string_too_long(int line) {
        return fail(line, "RuntimeError",
                    "string too long (limit " + std::to_string(pc::kPyLiteMaxStringBytes) +
                        " bytes)");
    }

    bool number_result(double value, Value &out, int line) {
        if (!std::isfinite(value))
            return fail(line, "RuntimeError", "numeric overflow");
        out = number_value(value);
        return true;
    }

    // ---- scopes and functions ---------------------------------------------
    static Value *find_slot(Scope &scope, std::string_view name) {
        for (auto &slot : scope) {
            if (slot.first == name)
                return &slot.second;
        }
        return nullptr;
    }
    static const Value *find_slot(const Scope &scope, std::string_view name) {
        for (const auto &slot : scope) {
            if (slot.first == name)
                return &slot.second;
        }
        return nullptr;
    }

    const Value *lookup_var(std::string_view name) const {
        if (!frames_.empty()) {
            if (const Value *v = find_slot(frames_.back(), name))
                return v;
        }
        return find_slot(globals_, name);
    }

    const Stmt *find_function(std::string_view name) const {
        for (const auto &entry : functions_) {
            if (entry.first == name)
                return entry.second;
        }
        return nullptr;
    }

    void erase_function(std::string_view name) {
        for (std::size_t i = 0; i < functions_.size(); ++i) {
            if (functions_[i].first == name) {
                functions_.erase(functions_.begin() + static_cast<std::ptrdiff_t>(i));
                return;
            }
        }
    }

    bool set_var(const std::string &name, Value value, int line) {
        if (frames_.empty()) {
            for (std::size_t i = 0; i < globals_.size(); ++i) {
                if (globals_[i].first == name) {
                    globals_[i].second = std::move(value);
                    erase_function(name);
                    return true;
                }
            }
            if (globals_.size() >= kMaxVariables)
                return fail(line, "RuntimeError",
                            "too many variables (limit " + std::to_string(kMaxVariables) + ")");
            erase_function(name);
            globals_.emplace_back(name, std::move(value));
            return true;
        }
        Scope &locals = frames_.back();
        if (Value *existing = find_slot(locals, name)) {
            *existing = std::move(value);
            return true;
        }
        if (locals.size() >= kMaxVariables)
            return fail(line, "RuntimeError",
                        "too many variables (limit " + std::to_string(kMaxVariables) + ")");
        locals.emplace_back(name, std::move(value));
        return true;
    }

    bool define_function(const std::string &name, const Stmt *fn) {
        for (std::size_t i = 0; i < globals_.size(); ++i) {
            if (globals_[i].first == name) {
                globals_.erase(globals_.begin() + static_cast<std::ptrdiff_t>(i));
                break;
            }
        }
        for (auto &entry : functions_) {
            if (entry.first == name) {
                entry.second = fn;
                return true;
            }
        }
        functions_.emplace_back(name, fn);
        return true;
    }

    bool call_user_function(const Stmt &fn, std::vector<Value> &args, Value &out, int line) {
        if (args.size() != fn.params.size()) {
            const std::size_t n = fn.params.size();
            return fail(line, "TypeError",
                        fn.name + "() takes " + std::to_string(n) +
                            (n == 1 ? " argument" : " arguments") + " (" +
                            std::to_string(args.size()) + " given)");
        }
        if (static_cast<int>(frames_.size()) >= pc::kPyLiteMaxCallDepth)
            return fail(line, "RuntimeError",
                        "maximum recursion depth exceeded (limit " +
                            std::to_string(pc::kPyLiteMaxCallDepth) + ")");
        Scope locals;
        locals.reserve(fn.params.size());
        for (std::size_t i = 0; i < fn.params.size(); ++i)
            locals.emplace_back(fn.params[i], std::move(args[i]));
        frames_.push_back(std::move(locals));
        Flow flow;
        const bool ok = exec_block(fn.body, flow);
        Value result;
        if (ok) {
            if (flow.kind == Flow::Kind::Return)
                result = std::move(flow.value);
            else
                result = none_value();
        }
        frames_.pop_back();
        if (!ok)
            return false;
        out = std::move(result);
        return true;
    }

    // ---- output -----------------------------------------------------------
    bool emit_output(std::string_view piece, int line) {
        const std::size_t size = result_.output.size();
        if (size <= max_output_ && piece.size() <= max_output_ - size) {
            result_.output.append(piece.data(), piece.size());
            return true;
        }
        const std::size_t room = size <= max_output_ ? max_output_ - size : 0;
        if (room > 0)
            result_.output.append(piece.data(), room);
        return fail(line, "RuntimeError",
                    "output limit exceeded (" + std::to_string(max_output_) + " bytes)");
    }

    bool append_formatted(std::string &out, std::string_view piece, int line) {
        if (out.size() > pc::kPyLiteMaxStringBytes ||
            piece.size() > pc::kPyLiteMaxStringBytes - out.size())
            return string_too_long(line);
        out.append(piece.data(), piece.size());
        return true;
    }

    bool append_quoted(std::string_view s, std::string &out, int line) {
        if (!append_formatted(out, "'", line))
            return false;
        for (char raw : s) {
            const unsigned char ch = static_cast<unsigned char>(raw);
            if (ch == '\\') {
                if (!append_formatted(out, "\\\\", line))
                    return false;
            } else if (ch == '\'') {
                if (!append_formatted(out, "\\'", line))
                    return false;
            } else if (ch == '\n') {
                if (!append_formatted(out, "\\n", line))
                    return false;
            } else if (ch == '\r') {
                if (!append_formatted(out, "\\r", line))
                    return false;
            } else if (ch == '\t') {
                if (!append_formatted(out, "\\t", line))
                    return false;
            } else if (ch < 0x20 || ch == 0x7F) {
                char buf[8];
                std::snprintf(buf, sizeof(buf), "\\x%02x", static_cast<unsigned>(ch));
                if (!append_formatted(out, buf, line))
                    return false;
            } else {
                const char one = static_cast<char>(ch);
                if (!append_formatted(out, std::string_view(&one, 1), line))
                    return false;
            }
        }
        return append_formatted(out, "'", line);
    }

    bool format_value(const Value &v, bool quote_strings, int depth, std::string &out,
                      int line) {
        switch (v.type) {
        case VType::None:
            return append_formatted(out, "None", line);
        case VType::Bool:
            return append_formatted(out, v.boolean ? "True" : "False", line);
        case VType::Number:
            return append_formatted(out, format_number(v.number), line);
        case VType::String:
            if (!quote_strings)
                return append_formatted(out, text_of(v), line);
            return append_quoted(text_of(v), out, line);
        case VType::List: {
            if (depth > kMaxFormatDepth)
                return append_formatted(out, "[...]", line);
            if (!append_formatted(out, "[", line))
                return false;
            const auto &items = v.list->items;
            for (std::size_t i = 0; i < items.size(); ++i) {
                if (i > 0 && !append_formatted(out, ", ", line))
                    return false;
                if (!format_value(items[i], true, depth + 1, out, line))
                    return false;
            }
            return append_formatted(out, "]", line);
        }
        case VType::Range: {
            std::string s = "range(" + format_number(static_cast<double>(v.rstart)) + ", " +
                            format_number(static_cast<double>(v.rstop));
            if (v.rstep != 1)
                s += ", " + format_number(static_cast<double>(v.rstep));
            s += ")";
            return append_formatted(out, s, line);
        }
        }
        return append_formatted(out, "?", line);
    }

    // ---- comparison and arithmetic ----------------------------------------
    bool values_equal(const Value &l, const Value &r, int depth, bool &eq, int line) {
        // Count recursive element comparisons so cyclic/deep lists cannot burn
        // unbounded CPU without consuming the step budget.
        if (!tick(line))
            return false;
        double a = 0, b = 0;
        if (as_numeric(l, a) && as_numeric(r, b)) {
            eq = a == b;
            return true;
        }
        if (l.type != r.type) {
            eq = false;
            return true;
        }
        switch (l.type) {
        case VType::None:
            eq = true;
            return true;
        case VType::String:
            eq = text_of(l) == text_of(r);
            return true;
        case VType::Range:
            eq = l.rstart == r.rstart && l.rstop == r.rstop && l.rstep == r.rstep;
            return true;
        case VType::List: {
            if (l.list == r.list) {
                eq = true;
                return true;
            }
            if (depth >= kMaxCompareDepth)
                return fail(line, "RuntimeError",
                            "list comparison is nested too deeply (possible cycle)");
            if (l.list->items.size() != r.list->items.size()) {
                eq = false;
                return true;
            }
            for (std::size_t i = 0; i < l.list->items.size(); ++i) {
                bool item_eq = false;
                if (!values_equal(l.list->items[i], r.list->items[i], depth + 1, item_eq, line))
                    return false;
                if (!item_eq) {
                    eq = false;
                    return true;
                }
            }
            eq = true;
            return true;
        }
        default:
            eq = false;
            return true;
        }
    }

    bool compare_values(const Value &l, std::string_view op, const Value &r, bool &result,
                        int line) {
        if (op == "==" || op == "!=") {
            bool eq = false;
            if (!values_equal(l, r, 0, eq, line))
                return false;
            result = (op == "==") ? eq : !eq;
            return true;
        }
        double a = 0, b = 0;
        if (as_numeric(l, a) && as_numeric(r, b)) {
            if (op == "<")
                result = a < b;
            else if (op == "<=")
                result = a <= b;
            else if (op == ">")
                result = a > b;
            else if (op == ">=")
                result = a >= b;
            else
                return fail(line, "RuntimeError", "internal error: unknown comparison");
            return true;
        }
        if (l.type == VType::String && r.type == VType::String) {
            const int cmp = text_of(l).compare(text_of(r));
            if (op == "<")
                result = cmp < 0;
            else if (op == "<=")
                result = cmp <= 0;
            else if (op == ">")
                result = cmp > 0;
            else if (op == ">=")
                result = cmp >= 0;
            else
                return fail(line, "RuntimeError", "internal error: unknown comparison");
            return true;
        }
        return fail(line, "TypeError",
                    "'" + std::string(op) + "' not supported between instances of '" +
                        type_name(l) + "' and '" + type_name(r) + "'");
    }

    bool binary_type_error(std::string_view op, const Value &l, const Value &r, int line) {
        return fail(line, "TypeError",
                    "unsupported operand type(s) for " + std::string(op) + ": '" +
                        type_name(l) + "' and '" + type_name(r) + "'");
    }

    bool apply_binary(std::string_view op, const Value &l, const Value &r, Value &out,
                      int line) {
        double a = 0, b = 0;
        const bool ln = as_numeric(l, a);
        const bool rn = as_numeric(r, b);

        if (op == "+") {
            if (ln && rn)
                return number_result(a + b, out, line);
            if (l.type == VType::String && r.type == VType::String) {
                const std::string &ls = text_of(l);
                const std::string &rs = text_of(r);
                if (ls.size() > pc::kPyLiteMaxStringBytes ||
                    rs.size() > pc::kPyLiteMaxStringBytes - ls.size())
                    return string_too_long(line);
                return make_string(ls + rs, out, line);
            }
            if (l.type == VType::List && r.type == VType::List) {
                const auto &li = l.list->items;
                const auto &ri = r.list->items;
                if (li.size() > pc::kPyLiteMaxListLength ||
                    ri.size() > pc::kPyLiteMaxListLength - li.size())
                    return fail(line, "RuntimeError",
                                "list too long (limit " +
                                    std::to_string(pc::kPyLiteMaxListLength) + " items)");
                std::vector<Value> items;
                items.reserve(li.size() + ri.size());
                items.insert(items.end(), li.begin(), li.end());
                items.insert(items.end(), ri.begin(), ri.end());
                return make_list(std::move(items), out, line);
            }
            return binary_type_error(op, l, r, line);
        }

        if (op == "-") {
            if (ln && rn)
                return number_result(a - b, out, line);
            return binary_type_error(op, l, r, line);
        }

        if (op == "*") {
            if (ln && rn)
                return number_result(a * b, out, line);
            if (l.type == VType::String || r.type == VType::String) {
                const Value &sv = l.type == VType::String ? l : r;
                const Value &nv = l.type == VType::String ? r : l;
                double count_d = 0;
                if (!as_numeric(nv, count_d) || trunc_calc(count_d) != count_d)
                    return fail(line, "TypeError", "can't multiply string by non-integer");
                const std::string &s = text_of(sv);
                if (count_d <= 0.0 || s.empty())
                    return make_string(std::string(), out, line);
                if (count_d > static_cast<double>(pc::kPyLiteMaxStringBytes))
                    return string_too_long(line);
                const std::size_t count = static_cast<std::size_t>(count_d);
                if (s.size() > pc::kPyLiteMaxStringBytes / count)
                    return string_too_long(line);
                std::string result;
                result.reserve(s.size() * count);
                for (std::size_t i = 0; i < count; ++i)
                    result += s;
                return make_string(std::move(result), out, line);
            }
            if (l.type == VType::List || r.type == VType::List) {
                const Value &lv = l.type == VType::List ? l : r;
                const Value &nv = l.type == VType::List ? r : l;
                double count_d = 0;
                if (!as_numeric(nv, count_d) || trunc_calc(count_d) != count_d)
                    return fail(line, "TypeError", "can't multiply list by non-integer");
                const auto &src = lv.list->items;
                if (count_d <= 0.0 || src.empty())
                    return make_list(std::vector<Value>(), out, line);
                if (count_d > static_cast<double>(pc::kPyLiteMaxListLength))
                    return fail(line, "RuntimeError",
                                "list too long (limit " +
                                    std::to_string(pc::kPyLiteMaxListLength) + " items)");
                const std::size_t count = static_cast<std::size_t>(count_d);
                if (src.size() > pc::kPyLiteMaxListLength / count)
                    return fail(line, "RuntimeError",
                                "list too long (limit " +
                                    std::to_string(pc::kPyLiteMaxListLength) + " items)");
                std::vector<Value> items;
                items.reserve(src.size() * count);
                for (std::size_t i = 0; i < count; ++i)
                    items.insert(items.end(), src.begin(), src.end());
                return make_list(std::move(items), out, line);
            }
            return binary_type_error(op, l, r, line);
        }

        if (op == "/" || op == "//" || op == "%" || op == "**") {
            if (!(ln && rn))
                return binary_type_error(op, l, r, line);
            if (op == "/") {
                if (b == 0.0)
                    return fail(line, "ZeroDivisionError", "division by zero");
                return number_result(a / b, out, line);
            }
            if (op == "//") {
                if (b == 0.0)
                    return fail(line, "ZeroDivisionError", "division by zero");
                return number_result(floor_calc(a / b), out, line);
            }
            if (op == "%") {
                if (b == 0.0)
                    return fail(line, "ZeroDivisionError", "modulo by zero");
                double rem = fmod_calc(a, b);
                if (rem != 0.0 && ((rem < 0.0) != (b < 0.0)))
                    rem += b;
                return number_result(rem, out, line);
            }
            if (a == 0.0 && b < 0.0)
                return fail(line, "ZeroDivisionError",
                            "0 cannot be raised to a negative power");
            if (a < 0.0 && trunc_calc(b) != b)
                return fail(line, "ValueError", "math domain error");
            return number_result(pow_calc(a, b), out, line);
        }
        return fail(line, "RuntimeError", "internal error: unknown operator");
    }

    // ---- indexing helpers -------------------------------------------------
    bool resolve_index(const Value &idxv, long long len, long long &out_idx, const char *what,
                       int line) {
        double d = 0;
        if (idxv.type == VType::Bool)
            d = idxv.boolean ? 1.0 : 0.0;
        else if (idxv.type == VType::Number)
            d = idxv.number;
        else
            return fail(line, "TypeError",
                        std::string(what) + " indices must be integers, not " +
                            type_name(idxv));
        if (trunc_calc(d) != d)
            return fail(line, "TypeError", std::string(what) + " indices must be integers");
        if (d < -1.0e15 || d > 1.0e15)
            return fail(line, "IndexError", std::string(what) + " index out of range");
        long long i = static_cast<long long>(d);
        if (i < 0)
            i += len;
        if (i < 0 || i >= len)
            return fail(line, "IndexError", std::string(what) + " index out of range");
        out_idx = i;
        return true;
    }

    bool eval_slice_bound(const Expr *bound, long long len, long long fallback,
                          long long &out) {
        if (!bound) {
            out = fallback;
            return true;
        }
        Value v;
        if (!eval_expr(*bound, v))
            return false;
        double d = 0;
        if (v.type == VType::Bool)
            d = v.boolean ? 1.0 : 0.0;
        else if (v.type == VType::Number)
            d = v.number;
        else
            return fail(bound->line, "TypeError", "slice indices must be integers");
        if (trunc_calc(d) != d)
            return fail(bound->line, "TypeError", "slice indices must be integers");
        if (d <= -static_cast<double>(len)) {
            out = 0;
            return true;
        }
        if (d >= static_cast<double>(len)) {
            out = len;
            return true;
        }
        long long i = static_cast<long long>(d);
        if (i < 0)
            i += len;
        out = i;
        return true;
    }

    // ---- execution --------------------------------------------------------
    bool exec_block(const std::vector<std::unique_ptr<Stmt>> &body, Flow &flow) {
        for (const auto &stmt : body) {
            if (!exec_stmt(*stmt, flow))
                return false;
            if (flow.kind != Flow::Kind::Normal)
                return true;
        }
        return true;
    }

    bool assign_target(const Expr &target, Value value) {
        if (target.kind == Expr::Kind::Name)
            return set_var(target.text, std::move(value), target.line);
        if (target.kind == Expr::Kind::Index) {
            Value container;
            if (!eval_expr(*target.left, container))
                return false;
            Value idxv;
            if (!eval_expr(*target.right, idxv))
                return false;
            if (container.type != VType::List)
                return fail(target.line, "TypeError",
                            "'" + std::string(type_name(container)) +
                                "' object does not support item assignment");
            long long idx = 0;
            if (!resolve_index(idxv, static_cast<long long>(container.list->items.size()), idx,
                               "list", target.line))
                return false;
            container.list->items[static_cast<std::size_t>(idx)] = std::move(value);
            return true;
        }
        return fail(target.line, "SyntaxError", "invalid assignment target");
    }

    bool exec_aug_assign(const Stmt &s) {
        const Expr &target = *s.target;
        if (target.kind == Expr::Kind::Name) {
            const Value *old = lookup_var(target.text);
            if (!old)
                return fail(target.line, "NameError", target.text + " is not defined");
            Value lhs = *old;
            Value rhs;
            if (!eval_expr(*s.expr, rhs))
                return false;
            Value result;
            if (!apply_binary(s.op, lhs, rhs, result, target.line))
                return false;
            return set_var(target.text, std::move(result), target.line);
        }
        if (target.kind == Expr::Kind::Index) {
            Value container;
            if (!eval_expr(*target.left, container))
                return false;
            Value idxv;
            if (!eval_expr(*target.right, idxv))
                return false;
            if (container.type != VType::List)
                return fail(target.line, "TypeError",
                            "'" + std::string(type_name(container)) +
                                "' object does not support item assignment");
            long long idx = 0;
            if (!resolve_index(idxv, static_cast<long long>(container.list->items.size()), idx,
                               "list", target.line))
                return false;
            Value lhs = container.list->items[static_cast<std::size_t>(idx)];
            Value rhs;
            if (!eval_expr(*s.expr, rhs))
                return false;
            Value result;
            if (!apply_binary(s.op, lhs, rhs, result, target.line))
                return false;
            container.list->items[static_cast<std::size_t>(idx)] = std::move(result);
            return true;
        }
        return fail(target.line, "SyntaxError", "invalid assignment target");
    }

    bool exec_while(const Stmt &s, Flow &flow) {
        while (true) {
            Value cond;
            if (!eval_expr(*s.expr, cond))
                return false;
            if (!truthy(cond))
                return true;
            Flow body_flow;
            if (!exec_block(s.body, body_flow))
                return false;
            if (body_flow.kind == Flow::Kind::Break)
                return true;
            if (body_flow.kind == Flow::Kind::Continue)
                continue;
            if (body_flow.kind == Flow::Kind::Return) {
                flow = std::move(body_flow);
                return true;
            }
        }
    }

    bool exec_for(const Stmt &s, Flow &flow) {
        Value iterable;
        if (!eval_expr(*s.expr, iterable))
            return false;
        if (iterable.type == VType::Range) {
            for (long long idx = 0; idx < iterable.rlen; ++idx) {
                if (!tick(s.line))
                    return false;
                const long long iv = iterable.rstart + idx * iterable.rstep;
                if (!set_var(s.name, number_value(static_cast<double>(iv)), s.line))
                    return false;
                Flow f;
                if (!exec_block(s.body, f))
                    return false;
                if (f.kind == Flow::Kind::Break)
                    return true;
                if (f.kind == Flow::Kind::Return) {
                    flow = std::move(f);
                    return true;
                }
                // Continue and Normal both advance to the next item.
            }
            return true;
        }
        if (iterable.type == VType::List) {
            std::shared_ptr<ListObj> list = iterable.list;
            for (std::size_t idx = 0; idx < list->items.size(); ++idx) {
                if (!tick(s.line))
                    return false;
                if (!set_var(s.name, list->items[idx], s.line))
                    return false;
                Flow f;
                if (!exec_block(s.body, f))
                    return false;
                if (f.kind == Flow::Kind::Break)
                    return true;
                if (f.kind == Flow::Kind::Return) {
                    flow = std::move(f);
                    return true;
                }
            }
            return true;
        }
        if (iterable.type == VType::String) {
            const std::string &str = text_of(iterable);
            std::vector<std::size_t> offsets;
            utf8_offsets(str, offsets);
            for (std::size_t cp = 0; cp + 1 < offsets.size(); ++cp) {
                if (!tick(s.line))
                    return false;
                Value cv;
                if (!make_string(str.substr(offsets[cp], offsets[cp + 1] - offsets[cp]), cv,
                                 s.line))
                    return false;
                if (!set_var(s.name, std::move(cv), s.line))
                    return false;
                Flow f;
                if (!exec_block(s.body, f))
                    return false;
                if (f.kind == Flow::Kind::Break)
                    return true;
                if (f.kind == Flow::Kind::Return) {
                    flow = std::move(f);
                    return true;
                }
            }
            return true;
        }
        return fail(s.line, "TypeError",
                    "'" + std::string(type_name(iterable)) + "' object is not iterable");
    }

    bool exec_stmt(const Stmt &s, Flow &flow) {
        if (!tick(s.line))
            return false;
        switch (s.kind) {
        case Stmt::Kind::Expr: {
            Value v;
            return eval_expr(*s.expr, v);
        }
        case Stmt::Kind::Assign: {
            Value v;
            if (!eval_expr(*s.expr, v))
                return false;
            return assign_target(*s.target, std::move(v));
        }
        case Stmt::Kind::AugAssign:
            return exec_aug_assign(s);
        case Stmt::Kind::If: {
            Value cond;
            if (!eval_expr(*s.expr, cond))
                return false;
            if (truthy(cond))
                return exec_block(s.body, flow);
            return exec_block(s.orelse, flow);
        }
        case Stmt::Kind::While:
            return exec_while(s, flow);
        case Stmt::Kind::For:
            return exec_for(s, flow);
        case Stmt::Kind::Break:
            flow.kind = Flow::Kind::Break;
            return true;
        case Stmt::Kind::Continue:
            flow.kind = Flow::Kind::Continue;
            return true;
        case Stmt::Kind::Pass:
            return true;
        case Stmt::Kind::Def:
            return define_function(s.name, &s);
        case Stmt::Kind::Return: {
            Value v;
            if (s.expr) {
                if (!eval_expr(*s.expr, v))
                    return false;
            } else {
                v = none_value();
            }
            flow.kind = Flow::Kind::Return;
            flow.value = std::move(v);
            return true;
        }
        }
        return fail(s.line, "RuntimeError", "internal error: unknown statement");
    }

    // ---- expression evaluation --------------------------------------------
    bool eval_args(const std::vector<std::unique_ptr<Expr>> &exprs, std::vector<Value> &out,
                   int line) {
        (void)line;
        out.clear();
        out.reserve(exprs.size());
        for (const auto &expr : exprs) {
            Value v;
            if (!eval_expr(*expr, v))
                return false;
            out.push_back(std::move(v));
        }
        return true;
    }

    bool eval_expr(const Expr &e, Value &out) {
        if (!tick(e.line))
            return false;
        if (eval_depth_ >= kMaxEvalDepth)
            return fail(e.line, "RuntimeError",
                        "expression is nested too deeply (limit " +
                            std::to_string(kMaxEvalDepth) + ")");
        CounterGuard guard(eval_depth_);
        switch (e.kind) {
        case Expr::Kind::Number:
            out = number_value(e.number);
            return true;
        case Expr::Kind::String:
            return make_string(e.text, out, e.line);
        case Expr::Kind::Bool:
            out = bool_value(e.boolean);
            return true;
        case Expr::Kind::None:
            out = none_value();
            return true;
        case Expr::Kind::Name: {
            if (const Value *v = lookup_var(e.text)) {
                out = *v;
                return true;
            }
            if (e.text == "pi") {
                out = number_value(kPi);
                return true;
            }
            if (e.text == "e") {
                out = number_value(kE);
                return true;
            }
            return fail(e.line, "NameError", e.text + " is not defined");
        }
        case Expr::Kind::List: {
            std::vector<Value> items;
            items.reserve(e.items.size());
            for (const auto &item : e.items) {
                Value v;
                if (!eval_expr(*item, v))
                    return false;
                items.push_back(std::move(v));
            }
            return make_list(std::move(items), out, e.line);
        }
        case Expr::Kind::Unary: {
            Value operand;
            if (!eval_expr(*e.left, operand))
                return false;
            if (e.text == "not") {
                out = bool_value(!truthy(operand));
                return true;
            }
            double d = 0;
            if (!as_numeric(operand, d))
                return fail(e.line, "TypeError",
                            "bad operand type for unary " + e.text + ": '" +
                                type_name(operand) + "'");
            if (e.text == "-")
                d = -d;
            out = number_value(d);
            return true;
        }
        case Expr::Kind::Binary: {
            Value l, r, res;
            if (!eval_expr(*e.left, l))
                return false;
            if (!eval_expr(*e.right, r))
                return false;
            if (!apply_binary(e.text, l, r, res, e.line))
                return false;
            out = std::move(res);
            return true;
        }
        case Expr::Kind::Logical: {
            Value l;
            if (!eval_expr(*e.left, l))
                return false;
            if (e.text == "and") {
                if (!truthy(l)) {
                    out = std::move(l);
                    return true;
                }
                return eval_expr(*e.right, out);
            }
            if (truthy(l)) {
                out = std::move(l);
                return true;
            }
            return eval_expr(*e.right, out);
        }
        case Expr::Kind::Compare: {
            Value left;
            if (!eval_expr(*e.left, left))
                return false;
            for (std::size_t i = 0; i < e.ops.size(); ++i) {
                Value right;
                if (!eval_expr(*e.items[i], right))
                    return false;
                bool res = false;
                if (!compare_values(left, e.ops[i], right, res, e.items[i]->line))
                    return false;
                if (!res) {
                    out = bool_value(false);
                    return true;
                }
                left = std::move(right);
            }
            out = bool_value(true);
            return true;
        }
        case Expr::Kind::Index: {
            Value container, idxv;
            if (!eval_expr(*e.left, container))
                return false;
            if (!eval_expr(*e.right, idxv))
                return false;
            if (container.type == VType::List) {
                long long idx = 0;
                if (!resolve_index(idxv,
                                   static_cast<long long>(container.list->items.size()), idx,
                                   "list", e.line))
                    return false;
                out = container.list->items[static_cast<std::size_t>(idx)];
                return true;
            }
            if (container.type == VType::String) {
                const std::string &s = text_of(container);
                std::vector<std::size_t> offsets;
                utf8_offsets(s, offsets);
                long long idx = 0;
                if (!resolve_index(idxv, static_cast<long long>(offsets.size()) - 1, idx,
                                   "string", e.line))
                    return false;
                return make_string(s.substr(offsets[static_cast<std::size_t>(idx)],
                                            offsets[static_cast<std::size_t>(idx) + 1] -
                                                offsets[static_cast<std::size_t>(idx)]),
                                   out, e.line);
            }
            if (container.type == VType::Range) {
                long long idx = 0;
                if (!resolve_index(idxv, container.rlen, idx, "range", e.line))
                    return false;
                const long long val = container.rstart + idx * container.rstep;
                out = number_value(static_cast<double>(val));
                return true;
            }
            return fail(e.line, "TypeError",
                        "'" + std::string(type_name(container)) +
                            "' object is not subscriptable");
        }
        case Expr::Kind::Slice: {
            Value container;
            if (!eval_expr(*e.left, container))
                return false;
            if (container.type != VType::List && container.type != VType::String)
                return fail(e.line, "TypeError",
                            "'" + std::string(type_name(container)) +
                                "' object is not subscriptable");
            if (container.type == VType::String) {
                const std::string &s = text_of(container);
                std::vector<std::size_t> offsets;
                utf8_offsets(s, offsets);
                const long long len = static_cast<long long>(offsets.size()) - 1;
                long long lo = 0, hi = len;
                if (!eval_slice_bound(e.right.get(), len, 0, lo))
                    return false;
                if (!eval_slice_bound(e.third.get(), len, len, hi))
                    return false;
                if (hi < lo)
                    hi = lo;
                return make_string(
                    s.substr(offsets[static_cast<std::size_t>(lo)],
                             offsets[static_cast<std::size_t>(hi)] -
                                 offsets[static_cast<std::size_t>(lo)]),
                    out, e.line);
            }
            const long long len =
                static_cast<long long>(container.list->items.size());
            long long lo = 0, hi = len;
            if (!eval_slice_bound(e.right.get(), len, 0, lo))
                return false;
            if (!eval_slice_bound(e.third.get(), len, len, hi))
                return false;
            if (hi < lo)
                hi = lo;
            std::vector<Value> items;
            items.reserve(static_cast<std::size_t>(hi - lo));
            for (long long i = lo; i < hi; ++i)
                items.push_back(container.list->items[static_cast<std::size_t>(i)]);
            return make_list(std::move(items), out, e.line);
        }
        case Expr::Kind::Call:
            return eval_call(e, out);
        case Expr::Kind::MethodCall:
            return eval_method_call(e, out);
        case Expr::Kind::Attribute:
            return eval_attribute(e, out);
        }
        return fail(e.line, "RuntimeError", "internal error: unknown expression");
    }

    // ---- call dispatch -----------------------------------------------------
    static bool is_math_function(std::string_view s) {
        return s == "sin" || s == "cos" || s == "tan" || s == "asin" || s == "acos" ||
               s == "atan" || s == "sqrt" || s == "log" || s == "log10" || s == "exp" ||
               s == "floor" || s == "ceil";
    }
    static bool is_draw_function(std::string_view s) {
        return s == "set_pixel" || s == "draw_line" || s == "draw_string" ||
               s == "clear_screen" || s == "draw_rect" || s == "draw_rectangle" ||
               s == "draw_circle";
    }
    static bool is_random_function(std::string_view s) {
        return s == "random" || s == "randint" || s == "seed";
    }
    static bool is_turtle_function(std::string_view s) {
        return s == "forward" || s == "backward" || s == "left" || s == "right";
    }
    static bool is_builtin_name(std::string_view s) {
        if (s == "print" || s == "len" || s == "range" || s == "abs" || s == "min" ||
            s == "max" || s == "sum" || s == "round" || s == "int" || s == "float" ||
            s == "str" || s == "ord" || s == "chr")
            return true;
        return is_math_function(s) || is_draw_function(s) || is_random_function(s) ||
               is_turtle_function(s);
    }
    static bool module_has_method(std::string_view module, std::string_view method) {
        if (module == "casioplot")
            return is_draw_function(method);
        if (module == "math")
            return is_math_function(method);
        if (module == "random")
            return is_random_function(method);
        return false;
    }

    bool eval_call(const Expr &e, Value &out) {
        if (e.left->kind != Expr::Kind::Name)
            return fail(e.line, "TypeError", "expression is not callable");
        const std::string &name = e.left->text;
        if (lookup_var(name) != nullptr)
            return fail(e.line, "TypeError", "'" + name + "' is not callable");
        const Stmt *fn = find_function(name);
        if (!fn && !is_builtin_name(name))
            return fail(e.line, "NameError", name + " is not defined");
        std::vector<Value> args;
        if (!eval_args(e.items, args, e.line))
            return false;
        if (fn)
            return call_user_function(*fn, args, out, e.line);
        return call_builtin(name, args, out, e.line);
    }

    bool eval_method_call(const Expr &e, Value &out) {
        if (e.left->kind == Expr::Kind::Name) {
            const std::string &base = e.left->text;
            if (lookup_var(base) == nullptr &&
                (base == "casioplot" || base == "math" || base == "random")) {
                if (!module_has_method(base, e.text))
                    return fail(e.line, "AttributeError",
                                "module '" + base + "' has no attribute '" + e.text + "'");
                std::vector<Value> args;
                if (!eval_args(e.items, args, e.line))
                    return false;
                return call_builtin(e.text, args, out, e.line);
            }
        }
        Value recv;
        if (!eval_expr(*e.left, recv))
            return false;
        if (recv.type == VType::List) {
            if (e.text != "append")
                return fail(e.line, "AttributeError",
                            "'list' object has no attribute '" + e.text + "'");
            std::vector<Value> args;
            if (!eval_args(e.items, args, e.line))
                return false;
            if (args.size() != 1)
                return fail(e.line, "TypeError",
                            "append() takes exactly 1 argument (" +
                                std::to_string(args.size()) + " given)");
            if (!append_list(recv, std::move(args[0]), e.line))
                return false;
            out = none_value();
            return true;
        }
        if (recv.type == VType::String) {
            if (e.text != "join")
                return fail(e.line, "AttributeError",
                            "'string' object has no attribute '" + e.text + "'");
            std::vector<Value> args;
            if (!eval_args(e.items, args, e.line))
                return false;
            return builtin_join(recv, args, out, e.line);
        }
        return fail(e.line, "AttributeError",
                    "'" + std::string(type_name(recv)) + "' object has no attribute '" +
                        e.text + "'");
    }

    bool eval_attribute(const Expr &e, Value &out) {
        if (e.left->kind == Expr::Kind::Name) {
            const std::string &base = e.left->text;
            if (lookup_var(base) == nullptr) {
                if (base == "math") {
                    if (e.text == "pi") {
                        out = number_value(kPi);
                        return true;
                    }
                    if (e.text == "e") {
                        out = number_value(kE);
                        return true;
                    }
                    return fail(e.line, "AttributeError",
                                "module 'math' has no attribute '" + e.text + "'");
                }
                if (base == "casioplot" || base == "random")
                    return fail(e.line, "AttributeError",
                                "module '" + base + "' has no attribute '" + e.text + "'");
            }
        }
        Value base_val;
        if (!eval_expr(*e.left, base_val))
            return false;
        return fail(e.line, "AttributeError",
                    "'" + std::string(type_name(base_val)) + "' object has no attribute '" +
                        e.text + "'");
    }

    // ---- built-in helpers --------------------------------------------------
    bool check_argc(const char *fname, const std::vector<Value> &args, std::size_t lo,
                    std::size_t hi, int line) {
        if (args.size() >= lo && args.size() <= hi)
            return true;
        std::string expected;
        if (lo == hi)
            expected = std::to_string(lo) + (lo == 1 ? " argument" : " arguments");
        else
            expected = std::to_string(lo) + " to " + std::to_string(hi) + " arguments";
        return fail(line, "TypeError",
                    std::string(fname) + "() takes " + expected + " (" +
                        std::to_string(args.size()) + " given)");
    }

    bool want_number(const std::vector<Value> &args, std::size_t i, const char *fname,
                     double &out, int line) {
        if (as_numeric(args[i], out))
            return true;
        return fail(line, "TypeError",
                    std::string(fname) + "() argument " + std::to_string(i + 1) +
                        " must be a number, not '" + type_name(args[i]) + "'");
    }

    bool want_int(const std::vector<Value> &args, std::size_t i, const char *fname,
                  long long &out, int line) {
        const Value &v = args[i];
        double d = 0;
        if (!as_numeric(v, d))
            return fail(line, "TypeError",
                        std::string(fname) + "() argument " + std::to_string(i + 1) +
                            " must be an integer, not '" + type_name(v) + "'");
        if (trunc_calc(d) != d)
            return fail(line, "TypeError",
                        std::string(fname) + "() argument " + std::to_string(i + 1) +
                            " must be an integer");
        if (d < -9.0e15 || d > 9.0e15)
            return fail(line, "ValueError",
                        std::string(fname) + "() argument " + std::to_string(i + 1) +
                            " is out of range");
        out = static_cast<long long>(d);
        return true;
    }

    bool want_draw_number(const std::vector<Value> &args, std::size_t i, const char *fname,
                          double &out, int line) {
        if (!want_number(args, i, fname, out, line))
            return false;
        if (!std::isfinite(out) || std::fabs(out) > kMaxDrawCoordinate)
            return fail(line, "ValueError",
                        std::string(fname) +
                            "() drawing coordinates/sizes must be within +/-1000000");
        return true;
    }

    bool want_color(const std::vector<Value> &args, std::size_t i, const char *fname,
                    int &color, int default_color, int line) {
        if (i >= args.size()) {
            color = default_color;
            return true;
        }
        long long c = 0;
        if (!want_int(args, i, fname, c, line))
            return false;
        if (c < 0 || c > 15)
            return fail(line, "ValueError", "color index must be an integer from 0 to 15");
        color = static_cast<int>(c);
        return true;
    }

    bool builtin_print(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("print", args, 0, kMaxCallArgs, line))
            return false;
        for (std::size_t i = 0; i < args.size(); ++i) {
            if (i > 0 && !emit_output(" ", line))
                return false;
            std::string piece;
            if (!format_value(args[i], false, 0, piece, line))
                return false;
            if (!emit_output(piece, line))
                return false;
        }
        if (!emit_output("\n", line))
            return false;
        out = none_value();
        return true;
    }

    bool builtin_len(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("len", args, 1, 1, line))
            return false;
        const Value &v = args[0];
        double n = 0;
        if (v.type == VType::String)
            n = static_cast<double>(utf8_length(text_of(v)));
        else if (v.type == VType::List)
            n = static_cast<double>(v.list->items.size());
        else if (v.type == VType::Range)
            n = static_cast<double>(v.rlen);
        else
            return fail(line, "TypeError",
                        "object of type '" + std::string(type_name(v)) + "' has no len()");
        out = number_value(n);
        return true;
    }

    bool builtin_range(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("range", args, 1, 3, line))
            return false;
        auto get_arg = [&](std::size_t idx, long long &value) {
            const Value &v = args[idx];
            double d = 0;
            if (v.type == VType::Bool)
                d = v.boolean ? 1.0 : 0.0;
            else if (v.type == VType::Number)
                d = v.number;
            else
                return fail(line, "TypeError",
                            "range() arguments must be integers, not '" + std::string(type_name(v)) +
                                "'");
            if (trunc_calc(d) != d)
                return fail(line, "TypeError", "range() arguments must be integers");
            if (d < -static_cast<double>(kMaxRangeAbs) ||
                d > static_cast<double>(kMaxRangeAbs))
                return fail(line, "ValueError",
                            "range() arguments must be between -1000000000 and 1000000000");
            value = static_cast<long long>(d);
            return true;
        };
        long long start = 0, stop = 0, step = 1;
        if (args.size() == 1) {
            if (!get_arg(0, stop))
                return false;
        } else if (args.size() == 2) {
            if (!get_arg(0, start) || !get_arg(1, stop))
                return false;
        } else {
            if (!get_arg(0, start) || !get_arg(1, stop) || !get_arg(2, step))
                return false;
            if (step == 0)
                return fail(line, "ValueError", "range() arg 3 must not be zero");
        }
        long long len = 0;
        if (step > 0) {
            if (start < stop)
                len = (stop - start - 1) / step + 1;
        } else {
            if (start > stop)
                len = (start - stop - 1) / (-step) + 1;
        }
        out = range_value(start, stop, step, len);
        return true;
    }

    bool builtin_abs(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("abs", args, 1, 1, line))
            return false;
        double x = 0;
        if (!want_number(args, 0, "abs", x, line))
            return false;
        out = number_value(std::fabs(x));
        return true;
    }

    bool builtin_minmax(bool want_max, const std::vector<Value> &args, Value &out, int line) {
        const char *fname = want_max ? "max" : "min";
        if (!check_argc(fname, args, 1, kMaxCallArgs, line))
            return false;
        const std::string cmp_op = want_max ? ">" : "<";
        if (args.size() == 1) {
            const Value &seq = args[0];
            auto empty_error = [&]() {
                return fail(line, "ValueError",
                            std::string(fname) + "() arg is an empty sequence");
            };
            if (seq.type == VType::List) {
                const auto &items = seq.list->items;
                if (items.empty())
                    return empty_error();
                Value best = items[0];
                for (std::size_t i = 1; i < items.size(); ++i) {
                    bool take = false;
                    if (!compare_values(items[i], cmp_op, best, take, line))
                        return false;
                    if (take)
                        best = items[i];
                }
                out = std::move(best);
                return true;
            }
            if (seq.type == VType::Range) {
                if (seq.rlen == 0)
                    return empty_error();
                const long long last = seq.rstart + (seq.rlen - 1) * seq.rstep;
                long long best;
                if (want_max)
                    best = seq.rstep > 0 ? last : seq.rstart;
                else
                    best = seq.rstep > 0 ? seq.rstart : last;
                out = number_value(static_cast<double>(best));
                return true;
            }
            if (seq.type == VType::String) {
                const std::string &s = text_of(seq);
                if (s.empty())
                    return empty_error();
                std::size_t best_start = 0, best_end = 0;
                std::size_t i = 0;
                bool first = true;
                while (i < s.size()) {
                    const std::size_t len = utf8_sequence_size(s, i);
                    if (first) {
                        best_start = i;
                        best_end = i + len;
                        first = false;
                    } else {
                        const std::string_view cur(s.data() + i, len);
                        const std::string_view best(s.data() + best_start, best_end - best_start);
                        if (want_max ? (cur > best) : (cur < best)) {
                            best_start = i;
                            best_end = i + len;
                        }
                    }
                    i += len;
                }
                return make_string(s.substr(best_start, best_end - best_start), out, line);
            }
            return fail(line, "TypeError",
                        "'" + std::string(type_name(seq)) + "' object is not iterable");
        }
        Value best = args[0];
        for (std::size_t i = 1; i < args.size(); ++i) {
            bool take = false;
            if (!compare_values(args[i], cmp_op, best, take, line))
                return false;
            if (take)
                best = args[i];
        }
        out = std::move(best);
        return true;
    }

    bool builtin_sum(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("sum", args, 1, 2, line))
            return false;
        double total = 0;
        if (args.size() == 2) {
            if (!want_number(args, 1, "sum", total, line))
                return false;
        }
        const Value &seq = args[0];
        if (seq.type == VType::List) {
            for (const Value &item : seq.list->items) {
                double d = 0;
                if (!as_numeric(item, d))
                    return fail(line, "TypeError",
                                "sum() argument must contain only numbers, not '" +
                                    std::string(type_name(item)) + "'");
                total += d;
                if (!std::isfinite(total))
                    return fail(line, "RuntimeError", "numeric overflow");
            }
            out = number_value(total);
            return true;
        }
        if (seq.type == VType::Range) {
            if (seq.rlen == 0) {
                out = number_value(total);
                return true;
            }
            const double n = static_cast<double>(seq.rlen);
            const double first = static_cast<double>(seq.rstart);
            const double step = static_cast<double>(seq.rstep);
            const double series = n * (2.0 * first + (n - 1.0) * step) / 2.0;
            total += series;
            if (!std::isfinite(total))
                return fail(line, "RuntimeError", "numeric overflow");
            out = number_value(total);
            return true;
        }
        if (seq.type == VType::String)
            return fail(line, "TypeError", "sum() can't sum strings");
        return fail(line, "TypeError",
                    "'" + std::string(type_name(seq)) + "' object is not iterable");
    }

    bool builtin_round(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("round", args, 1, 2, line))
            return false;
        double x = 0;
        if (!want_number(args, 0, "round", x, line))
            return false;
        if (args.size() == 1) {
            out = number_value(round_half_even(x));
            return true;
        }
        long long digits = 0;
        if (!want_int(args, 1, "round", digits, line))
            return false;
        if (digits > 300) {
            out = number_value(x);
            return true;
        }
        if (digits < -300) {
            out = number_value(0.0);
            return true;
        }
        if (digits >= 0) {
            const double factor = pow_calc(10.0, static_cast<double>(digits));
            if (!std::isfinite(factor)) {
                out = number_value(x);
                return true;
            }
            const double scaled = x * factor;
            if (!std::isfinite(scaled)) {
                out = number_value(x);
                return true;
            }
            const double r = round_half_even(scaled) / factor;
            out = number_value(std::isfinite(r) ? r : x);
            return true;
        }
        const double factor = pow_calc(10.0, static_cast<double>(-digits));
        if (!std::isfinite(factor)) {
            out = number_value(0.0);
            return true;
        }
        const double r = round_half_even(x / factor) * factor;
        if (!std::isfinite(r))
            return fail(line, "RuntimeError", "numeric overflow");
        out = number_value(r);
        return true;
    }

    bool builtin_int(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("int", args, 1, 1, line))
            return false;
        const Value &v = args[0];
        if (v.type == VType::Number) {
            double r = trunc_calc(v.number);
            if (r == 0.0)
                r = 0.0;
            out = number_value(r);
            return true;
        }
        if (v.type == VType::Bool) {
            out = number_value(v.boolean ? 1.0 : 0.0);
            return true;
        }
        if (v.type == VType::String) {
            const std::string t = trim_ascii(text_of(v));
            auto invalid = [&]() {
                return fail(line, "ValueError",
                            "invalid literal for int(): '" + shortened(t) + "'");
            };
            if (t.empty())
                return invalid();
            std::size_t i = 0;
            if (t[0] == '+' || t[0] == '-')
                i = 1;
            if (i >= t.size())
                return invalid();
            for (; i < t.size(); ++i) {
                if (!is_digit(t[i]))
                    return invalid();
            }
            char *end = nullptr;
            const double d = parse_double_calc(t.c_str(), &end);
            if (!end || *end != '\0')
                return invalid();
            if (!std::isfinite(d))
                return fail(line, "RuntimeError", "numeric overflow");
            out = number_value(d == 0.0 ? 0.0 : d);
            return true;
        }
        return fail(line, "TypeError",
                    "int() argument must be a number, bool, or string, not '" +
                        std::string(type_name(v)) + "'");
    }

    bool builtin_float(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("float", args, 1, 1, line))
            return false;
        const Value &v = args[0];
        if (v.type == VType::Number) {
            out = v;
            return true;
        }
        if (v.type == VType::Bool) {
            out = number_value(v.boolean ? 1.0 : 0.0);
            return true;
        }
        if (v.type == VType::String) {
            const std::string t = trim_ascii(text_of(v));
            auto invalid = [&]() {
                return fail(line, "ValueError",
                            "could not convert string to float: '" + shortened(t) + "'");
            };
            if (t.empty())
                return invalid();
            for (char c : t) {
                if (!(is_digit(c) || c == '+' || c == '-' || c == '.' || c == 'e' || c == 'E'))
                    return invalid();
            }
            char *end = nullptr;
            const double d = parse_double_calc(t.c_str(), &end);
            if (!end || end == t.c_str() || *end != '\0')
                return invalid();
            if (!std::isfinite(d)) {
                if (std::isnan(d))
                    return invalid();
                return fail(line, "RuntimeError", "numeric overflow");
            }
            out = number_value(d == 0.0 ? 0.0 : d);
            return true;
        }
        return fail(line, "TypeError",
                    "float() argument must be a number, bool, or string, not '" +
                        std::string(type_name(v)) + "'");
    }

    bool builtin_str(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("str", args, 1, 1, line))
            return false;
        std::string s;
        if (!format_value(args[0], false, 0, s, line))
            return false;
        return make_string(std::move(s), out, line);
    }

    bool builtin_ord(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("ord", args, 1, 1, line))
            return false;
        if (args[0].type != VType::String)
            return fail(line, "TypeError",
                        "ord() expected a string, not '" + std::string(type_name(args[0])) + "'");
        const std::string &s = text_of(args[0]);
        if (s.empty())
            return fail(line, "TypeError",
                        "ord() expected a character, but string of length 0 found");
        std::uint32_t cp = 0;
        std::size_t len = 0;
        utf8_decode_at(s, 0, cp, len);
        if (len != s.size())
            return fail(line, "TypeError",
                        "ord() expected a single character, but string of length " +
                            std::to_string(utf8_length(s)) + " found");
        out = number_value(static_cast<double>(cp));
        return true;
    }

    bool builtin_chr(const std::vector<Value> &args, Value &out, int line) {
        if (!check_argc("chr", args, 1, 1, line))
            return false;
        long long n = 0;
        if (!want_int(args, 0, "chr", n, line))
            return false;
        if (n < 0 || n > 0x10FFFF)
            return fail(line, "ValueError", "chr() argument is not in range(0x110000)");
        if (n >= 0xD800 && n <= 0xDFFF)
            return fail(line, "ValueError", "chr() argument is a surrogate code point");
        std::string encoded;
        utf8_encode(static_cast<std::uint32_t>(n), encoded);
        return make_string(std::move(encoded), out, line);
    }

    bool builtin_math(const std::string &name, const std::vector<Value> &args, Value &out,
                      int line) {
        if (name == "log") {
            if (!check_argc("log", args, 1, 2, line))
                return false;
            double x = 0;
            if (!want_number(args, 0, "log", x, line))
                return false;
            if (!(x > 0.0))
                return fail(line, "ValueError", "math domain error");
            double result = 0;
            if (args.size() == 2) {
                double base = 0;
                if (!want_number(args, 1, "log", base, line))
                    return false;
                if (!(base > 0.0) || base == 1.0)
                    return fail(line, "ValueError", "math domain error");
                result = log_calc(x) / log_calc(base);
            } else {
                result = log_calc(x);
            }
            return number_result(result, out, line);
        }
        if (!check_argc(name.c_str(), args, 1, 1, line))
            return false;
        double x = 0;
        if (!want_number(args, 0, name.c_str(), x, line))
            return false;
        double result = 0;
        if (name == "sin") {
            result = std::sin(x);
        } else if (name == "cos") {
            result = std::cos(x);
        } else if (name == "tan") {
            result = std::tan(x);
        } else if (name == "asin") {
            if (x < -1.0 || x > 1.0)
                return fail(line, "ValueError", "math domain error");
            result = asin_calc(x);
        } else if (name == "acos") {
            if (x < -1.0 || x > 1.0)
                return fail(line, "ValueError", "math domain error");
            result = acos_calc(x);
        } else if (name == "atan") {
            result = atan_calc(x);
        } else if (name == "sqrt") {
            if (x < 0.0)
                return fail(line, "ValueError", "math domain error");
            result = std::sqrt(x);
        } else if (name == "log10") {
            if (!(x > 0.0))
                return fail(line, "ValueError", "math domain error");
            result = log10_calc(x);
        } else if (name == "exp") {
            result = exp_calc(x);
        } else if (name == "floor") {
            result = floor_calc(x);
        } else if (name == "ceil") {
            result = ceil_calc(x);
        } else {
            return fail(line, "RuntimeError", "internal error: unknown math function");
        }
        return number_result(result, out, line);
    }

    bool push_draw(PyDrawCommand cmd, int line) {
        if (result_.draw.size() >= max_draw_)
            return fail(line, "RuntimeError",
                        "drawing limit exceeded (" + std::to_string(max_draw_) + " commands)");
        if (!cmd.text.empty()) {
            if (cmd.text.size() > kMaxDrawTextBytes - draw_text_bytes_)
                return fail(line, "RuntimeError",
                            "drawing text limit exceeded (" +
                                std::to_string(kMaxDrawTextBytes) + " bytes)");
            draw_text_bytes_ += cmd.text.size();
        }
        result_.draw.push_back(std::move(cmd));
        return true;
    }

    bool builtin_draw(const std::string &name, const std::vector<Value> &args, Value &out,
                      int line) {
        PyDrawCommand cmd;
        if (name == "set_pixel") {
            if (!check_argc(name.c_str(), args, 2, 3, line))
                return false;
            double x = 0, y = 0;
            int color = 0;
            if (!want_draw_number(args, 0, name.c_str(), x, line) ||
                !want_draw_number(args, 1, name.c_str(), y, line) ||
                !want_color(args, 2, name.c_str(), color, 1, line))
                return false;
            cmd.type = PyDrawCommand::Type::Pixel;
            cmd.a = x;
            cmd.b = y;
            cmd.c = color;
            cmd.color = color;
        } else if (name == "draw_line") {
            if (!check_argc(name.c_str(), args, 4, 5, line))
                return false;
            double x1 = 0, y1 = 0, x2 = 0, y2 = 0;
            int color = 0;
            if (!want_draw_number(args, 0, name.c_str(), x1, line) ||
                !want_draw_number(args, 1, name.c_str(), y1, line) ||
                !want_draw_number(args, 2, name.c_str(), x2, line) ||
                !want_draw_number(args, 3, name.c_str(), y2, line) ||
                !want_color(args, 4, name.c_str(), color, 1, line))
                return false;
            cmd.type = PyDrawCommand::Type::Line;
            cmd.a = x1;
            cmd.b = y1;
            cmd.c = x2;
            cmd.d = y2;
            cmd.color = color;
        } else if (name == "draw_string") {
            if (!check_argc(name.c_str(), args, 3, 4, line))
                return false;
            double x = 0, y = 0;
            int color = 0;
            if (!want_draw_number(args, 0, name.c_str(), x, line) ||
                !want_draw_number(args, 1, name.c_str(), y, line))
                return false;
            if (args[2].type != VType::String)
                return fail(line, "TypeError",
                            "draw_string() argument 3 must be a string, not '" +
                                std::string(type_name(args[2])) + "'");
            if (!want_color(args, 3, name.c_str(), color, 1, line))
                return false;
            cmd.type = PyDrawCommand::Type::Text;
            cmd.a = x;
            cmd.b = y;
            cmd.c = color;
            cmd.text = text_of(args[2]);
            cmd.color = color;
        } else if (name == "draw_rect" || name == "draw_rectangle") {
            if (!check_argc(name.c_str(), args, 4, 5, line))
                return false;
            double x = 0, y = 0, w = 0, h = 0;
            int color = 0;
            if (!want_draw_number(args, 0, name.c_str(), x, line) ||
                !want_draw_number(args, 1, name.c_str(), y, line) ||
                !want_draw_number(args, 2, name.c_str(), w, line) ||
                !want_draw_number(args, 3, name.c_str(), h, line) ||
                !want_color(args, 4, name.c_str(), color, 1, line))
                return false;
            cmd.type = PyDrawCommand::Type::Rect;
            cmd.a = x;
            cmd.b = y;
            cmd.c = w;
            cmd.d = h;
            cmd.color = color;
        } else if (name == "draw_circle") {
            if (!check_argc(name.c_str(), args, 3, 4, line))
                return false;
            double cx = 0, cy = 0, r = 0;
            int color = 0;
            if (!want_draw_number(args, 0, name.c_str(), cx, line) ||
                !want_draw_number(args, 1, name.c_str(), cy, line) ||
                !want_draw_number(args, 2, name.c_str(), r, line) ||
                !want_color(args, 3, name.c_str(), color, 1, line))
                return false;
            cmd.type = PyDrawCommand::Type::Circle;
            cmd.a = cx;
            cmd.b = cy;
            cmd.c = r;
            cmd.d = color;
            cmd.color = color;
        } else if (name == "clear_screen") {
            if (!check_argc(name.c_str(), args, 0, 1, line))
                return false;
            int color = 0;
            if (!want_color(args, 0, name.c_str(), color, 0, line))
                return false;
            cmd.type = PyDrawCommand::Type::Clear;
            cmd.c = color;
            cmd.color = color;
        } else {
            return fail(line, "RuntimeError", "internal error: unknown drawing function");
        }
        if (!push_draw(std::move(cmd), line))
            return false;
        out = none_value();
        return true;
    }

    bool builtin_turtle(const std::string &name, const std::vector<Value> &args, Value &out,
                        int line) {
        if (!check_argc(name.c_str(), args, 1, 1, line))
            return false;
        double value = 0;
        if (!want_number(args, 0, name.c_str(), value, line))
            return false;
        if (name == "left" || name == "right") {
            const double raw =
                name == "left" ? turtle_heading_ - value : turtle_heading_ + value;
            if (!std::isfinite(raw))
                return fail(line, "RuntimeError", "turtle heading overflow");
            turtle_heading_ = fmod_calc(raw, 360.0);
            out = none_value();
            return true;
        }
        const double dist = name == "backward" ? -value : value;
        const double rad = turtle_heading_ * (kPi / 180.0);
        const double nx = turtle_x_ + dist * std::cos(rad);
        const double ny = turtle_y_ + dist * std::sin(rad);
        if (!std::isfinite(nx) || !std::isfinite(ny) || std::fabs(nx) > kMaxDrawCoordinate ||
            std::fabs(ny) > kMaxDrawCoordinate)
            return fail(line, "ValueError",
                        "turtle coordinates must be finite and within +/-1000000");
        PyDrawCommand cmd;
        cmd.type = PyDrawCommand::Type::Line;
        cmd.a = turtle_x_;
        cmd.b = turtle_y_;
        cmd.c = nx;
        cmd.d = ny;
        cmd.color = 1; // default white foreground
        if (!push_draw(std::move(cmd), line))
            return false;
        turtle_x_ = nx;
        turtle_y_ = ny;
        out = none_value();
        return true;
    }

    std::uint32_t next_random_u32() {
        rng_state_ = rng_state_ * 1664525u + 1013904223u;
        return rng_state_;
    }

    bool builtin_random(const std::string &name, const std::vector<Value> &args, Value &out,
                        int line) {
        if (name == "random") {
            if (!check_argc("random", args, 0, 0, line))
                return false;
            out = number_value(static_cast<double>(next_random_u32()) / 4294967296.0);
            return true;
        }
        if (name == "seed") {
            if (!check_argc("seed", args, 1, 1, line))
                return false;
            long long n = 0;
            if (!want_int(args, 0, "seed", n, line))
                return false;
            rng_state_ = static_cast<std::uint32_t>(static_cast<std::uint64_t>(n));
            out = none_value();
            return true;
        }
        if (name == "randint") {
            if (!check_argc("randint", args, 2, 2, line))
                return false;
            long long a = 0, b = 0;
            if (!want_int(args, 0, "randint", a, line) ||
                !want_int(args, 1, "randint", b, line))
                return false;
            if (a > b)
                return fail(line, "ValueError",
                            "empty range for randint(a, b) (a must be <= b)");
            if (a < -kMaxRangeAbs || b > kMaxRangeAbs || b - a > 2000000000LL)
                return fail(line, "ValueError", "randint() bounds are out of range");
            const std::uint64_t span = static_cast<std::uint64_t>(b - a) + 1u;
            const long long value =
                a + static_cast<long long>(static_cast<std::uint64_t>(next_random_u32()) % span);
            out = number_value(static_cast<double>(value));
            return true;
        }
        return fail(line, "RuntimeError", "internal error: unknown random function");
    }

    bool append_join_part(std::string &result, const std::string &sep, std::string_view piece,
                          bool with_sep, int line) {
        if (with_sep) {
            if (sep.size() > pc::kPyLiteMaxStringBytes - result.size())
                return string_too_long(line);
            result.append(sep);
        }
        if (piece.size() > pc::kPyLiteMaxStringBytes - result.size())
            return string_too_long(line);
        result.append(piece.data(), piece.size());
        return true;
    }

    bool builtin_join(const Value &sep_value, const std::vector<Value> &args, Value &out,
                      int line) {
        if (args.size() != 1)
            return fail(line, "TypeError",
                        "join() takes exactly 1 argument (" + std::to_string(args.size()) +
                            " given)");
        const std::string &sep = text_of(sep_value);
        const Value &seq = args[0];
        std::string result;
        if (seq.type == VType::List) {
            const auto &items = seq.list->items;
            for (std::size_t i = 0; i < items.size(); ++i) {
                if (items[i].type != VType::String)
                    return fail(line, "TypeError",
                                "sequence item " + std::to_string(i) + ": expected string, " +
                                    type_name(items[i]) + " found");
                if (!append_join_part(result, sep, text_of(items[i]), i > 0, line))
                    return false;
            }
            return make_string(std::move(result), out, line);
        }
        if (seq.type == VType::String) {
            const std::string &s = text_of(seq);
            std::vector<std::size_t> offsets;
            utf8_offsets(s, offsets);
            for (std::size_t cp = 0; cp + 1 < offsets.size(); ++cp) {
                const std::string_view piece(s.data() + offsets[cp],
                                             offsets[cp + 1] - offsets[cp]);
                if (!append_join_part(result, sep, piece, cp > 0, line))
                    return false;
            }
            return make_string(std::move(result), out, line);
        }
        return fail(line, "TypeError",
                    "join() expects a list or string, not '" + std::string(type_name(seq)) +
                        "'");
    }

    bool call_builtin(const std::string &name, const std::vector<Value> &args, Value &out,
                      int line) {
        if (name == "print")
            return builtin_print(args, out, line);
        if (name == "len")
            return builtin_len(args, out, line);
        if (name == "range")
            return builtin_range(args, out, line);
        if (name == "abs")
            return builtin_abs(args, out, line);
        if (name == "min")
            return builtin_minmax(false, args, out, line);
        if (name == "max")
            return builtin_minmax(true, args, out, line);
        if (name == "sum")
            return builtin_sum(args, out, line);
        if (name == "round")
            return builtin_round(args, out, line);
        if (name == "int")
            return builtin_int(args, out, line);
        if (name == "float")
            return builtin_float(args, out, line);
        if (name == "str")
            return builtin_str(args, out, line);
        if (name == "ord")
            return builtin_ord(args, out, line);
        if (name == "chr")
            return builtin_chr(args, out, line);
        if (is_math_function(name))
            return builtin_math(name, args, out, line);
        if (is_draw_function(name))
            return builtin_draw(name, args, out, line);
        if (is_turtle_function(name))
            return builtin_turtle(name, args, out, line);
        if (is_random_function(name))
            return builtin_random(name, args, out, line);
        return fail(line, "NameError", name + " is not defined");
    }
};

void run_pylite_impl(std::string_view source, int max_steps, std::size_t max_output,
                     std::size_t max_draw, PyRunResult &result) {
    if (source.size() > kPyLiteMaxSourceBytes) {
        result.error = "SyntaxError: source is too long (" + std::to_string(source.size()) +
                       " bytes, limit " + std::to_string(kPyLiteMaxSourceBytes) + " bytes)";
        return;
    }
    std::unique_ptr<Program> program;
    {
        // Token storage is only needed while parsing; release it before running
        // so peak heap stays lower on the device.
        Lexer lexer(source);
        if (!lexer.run()) {
            result.error = lexer.error().format();
            return;
        }
        Parser parser(lexer.tokens());
        program = parser.parse();
        if (!program) {
            result.error = parser.error().format();
            return;
        }
    }
    const int effective_steps = std::max(0, std::min(max_steps, kPyLiteMaxSteps));
    const std::size_t effective_output = std::min(max_output, kPyLiteMaxOutputBytes);
    const std::size_t effective_draw = std::min(max_draw, kPyLiteMaxDrawCommands);
    Runtime runtime(*program, result, effective_steps, effective_output, effective_draw);
    runtime.run();
}

} // namespace

PyRunResult run_pylite(std::string_view source, int max_steps, std::size_t max_output,
                       std::size_t max_draw) {
    PyRunResult result;
#if defined(__cpp_exceptions)
    try {
        run_pylite_impl(source, max_steps, max_output, max_draw, result);
    } catch (const std::bad_alloc &) {
        result.ok = false;
        try {
            result.error = "RuntimeError: out of memory";
        } catch (...) {
            result.error.clear();
        }
    } catch (...) {
        result.ok = false;
        try {
            result.error = "RuntimeError: internal error";
        } catch (...) {
            result.error.clear();
        }
    }
#else
    run_pylite_impl(source, max_steps, max_output, max_draw, result);
#endif
    return result;
}

std::string_view pylite_help_text() {
    static constexpr char kHelp[] =
        "PyLite - Python-style scripting for pop!calc\n"
        "\n"
        "Basics\n"
        "  x = 3; y = x * 2 + 1        numbers, strings, True/False/None, lists\n"
        "  print(\"answer:\", y)         comments start with #\n"
        "  if x > 2: / elif / else     blocks use 4 spaces or tabs, consistently\n"
        "  for i in range(5): ...      while cond: ...; break; continue; pass\n"
        "  def add(a, b): return a+b   top-level functions, up to 16 calls deep\n"
        "  a = [1, 2]; a.append(3); a[0] = 9; a[-1]; a[1:3]; s[0]; s[1:]\n"
        "  Operators: or and not, comparisons (chainable), + - * / // % **\n"
        "\n"
        "Built-in functions\n"
        "  print len range abs min max sum round int float str ord chr\n"
        "  sin cos tan asin acos atan sqrt log log10 exp floor ceil (radians)\n"
        "  constants: pi, e (also math.pi, math.e; math.sqrt(x) etc. work)\n"
        "  strings: + and *, s.join(list); lists: +, *, a.append(v)\n"
        "  random() -> 0..1, randint(a, b), seed(n) (deterministic LCG)\n"
        "\n"
        "Drawing (192x384 simulated screen; color index 0..15)\n"
        "  Shapes and turtle default to color 1 (white); clear_screen()\n"
        "  defaults to color 0 (black).\n"
        "  clear_screen([c])                set_pixel(x, y[, c])\n"
        "  draw_line(x1, y1, x2, y2[, c])   draw_string(x, y, text[, c])\n"
        "  draw_rect(x, y, w, h[, c])       draw_circle(cx, cy, r[, c])\n"
        "  Prefix any drawing call with casioplot. (e.g. casioplot.set_pixel)\n"
        "  Turtle: forward(d), backward(d), left(deg), right(deg)\n"
        "\n"
        "Sample\n"
        "  total = 0\n"
        "  for i in range(1, 6):\n"
        "      total += i * i\n"
        "  print(\"sum of squares:\", total)\n"
        "  clear_screen()\n"
        "  for i in range(6):\n"
        "      draw_line(96, 192, 96 + i * 14, 40 + i * 22, i + 1)\n"
        "  forward(40); right(90); forward(30)\n"
        "\n"
        "Limits: source 8 KB, 20000 steps by default, recursion 16, strings 4096\n"
        "bytes, lists 256 items, output 4096 bytes, drawing 2000 commands by\n"
        "default. Not supported: imports, classes, dicts, tuples, closures, keyword\n"
        "arguments, slice steps. Integral results print without a trailing \".0\"\n"
        "(e.g. 4 / 2 -> 2).\n";
    return std::string_view(kHelp, sizeof(kHelp) - 1);
}

} // namespace pc
