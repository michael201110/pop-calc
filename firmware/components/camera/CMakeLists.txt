idf_component_register(SRCS "camera.cpp" "camera_motion.cpp" INCLUDE_DIRS "include" REQUIRES board)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
