cmake_minimum_required(VERSION 3.18)
project(bpsk_sim LANGUAGES CXX)

find_package(pybind11 REQUIRED)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(bpsk_sim_exe
    cpp/bpsk_sim.cpp
)

target_compile_options(bpsk_sim_exe PRIVATE
    $<$<CXX_COMPILER_ID:MSVC>:/W4>
    $<$<NOT:$<CXX_COMPILER_ID:MSVC>>:-Wall -Wextra -Wpedantic>
)

pybind11_add_module(bpsk_sim
    cpp/bpsk_bindings.cpp
)

target_compile_options(bpsk_sim PRIVATE
    $<$<CXX_COMPILER_ID:MSVC>:/W4>
    $<$<NOT:$<CXX_COMPILER_ID:MSVC>>:-Wall -Wextra -Wpedantic>
)

if(WIN32)
    set_target_properties(bpsk_sim PROPERTIES
        PREFIX ""
    )
endif()
