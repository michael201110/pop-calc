idf_component_register(SRCS "display.cpp" "transport.cpp" INCLUDE_DIRS "include" REQUIRES board heap)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)

# Compiler stack-frame evidence; no runtime instrumentation overhead.
target_compile_options(${COMPONENT_LIB} PRIVATE -fstack-usage)
