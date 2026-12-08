# Math backend shortlist

Primary sources reviewed20 October2026. No third-party library is integrated or benchmarked on P4 in this phase.

| Candidate | Verified purpose | Integration assessment |
| --- | --- | --- |
| [TinyExpr](https://github.com/codeplea/tinyexpr) | Small C parser/evaluator, variable binding and reusable compiled expressions | Useful lightweight future comparator; check grammar/power semantics, allocation/error contract and licence. Compiled-expression reuse could avoid reparsing every graph sample |
| [muParser](https://github.com/beltoforion/muparser) | C/C++ numeric parser, optional OpenMP | Mature alternative; configure embedded build without assuming desktop parallelism. Audit exceptions/allocation and cross-build size before adoption |
| [Boost.Multiprecision](https://www.boost.org/doc/libs/latest/libs/multiprecision/doc/html/index.html) | Integer, decimal/binary floating and external backends | Candidate for explicit precision/value types, not a CAS. Select a backend and benchmark code size, heap/stack and operations |
| [MPFR](https://www.mpfr.org/) | Multiple-precision floating arithmetic with controlled rounding | Candidate when rounding guarantees matter; port/dependency/licence review and bounded allocation needed; no automatic exact symbolic arithmetic |

Retain the small tested binary64 parser for the foundation. Keep value/evaluation contracts separate from UI and physical keys. Add exact/rational or arbitrary-precision backends only with explicit syntax, representation, conversion/rounding and error policies. No HP Prime equivalence or C6 speedup is inferred. Full-system string-allocation failure recovery and an allocator/compiled-AST policy remain future robustness work; framebuffer allocation failure and input/history/nesting bounds are already tested.
