idf_component_register(SRCS "math_layout.cpp" "ui.cpp" "ui_draw.cpp" "ui_render.cpp" "apps_extra.cpp" "interaction.cpp" "session.cpp" "runtime.cpp" "photo_runtime.cpp" "throw_stubs.cpp" INCLUDE_DIRS "include" REQUIRES board calculator input display power storage camera media pthread)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)

# Compiler stack-frame evidence; no runtime instrumentation overhead.
target_compile_options(${COMPONENT_LIB} PRIVATE -fstack-usage)
