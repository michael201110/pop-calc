idf_component_register(SRCS "storage.cpp" "session.cpp" INCLUDE_DIRS "include" REQUIRES board calculator)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)

target_compile_options(${COMPONENT_LIB} PRIVATE -fstack-usage)
