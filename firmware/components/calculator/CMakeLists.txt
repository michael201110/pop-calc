idf_component_register(SRCS "advanced.cpp" "calculator.cpp" "expression.cpp" "graph.cpp" "base_n.cpp" "units.cpp" "number_theory.cpp" "complex_calc.cpp" "polynomial.cpp" "distributions.cpp" "stats_extra.cpp" "finance.cpp" "database_data.cpp" "pylite.cpp" "conic.cpp" "geometry.cpp" "math_helpers.cpp" INCLUDE_DIRS "include")
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)

# Compiler stack-frame evidence; no runtime instrumentation overhead.
target_compile_options(${COMPONENT_LIB} PRIVATE -fstack-usage)
