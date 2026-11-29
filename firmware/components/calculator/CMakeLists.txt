idf_component_register(SRCS "advanced.cpp" "calculator.cpp" "expression.cpp" "graph.cpp" INCLUDE_DIRS "include")
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)

# Compiler stack-frame evidence; no runtime instrumentation overhead.
target_compile_options(${COMPONENT_LIB} PRIVATE -fstack-usage)
