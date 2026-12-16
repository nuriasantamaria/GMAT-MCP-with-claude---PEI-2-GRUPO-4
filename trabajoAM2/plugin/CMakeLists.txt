# CMake propio para compilar el plugin libGBS.dll fuera del sistema de
# compilacion de GMAT. Reproduce lo que hace la macro _SETUPPLUGIN de GMAT
# (plugins/CMakeLists.txt) y las opciones globales del CMakeLists raiz.
#
# Variables que hay que pasar (compilar.bat ya lo hace):
#   GMAT_SRC       cabeceras de GMAT (plugin/dependencias/GMAT-<version>), solo se usan .hpp
#   GMAT_LIBS      carpeta con libGmatBase.lib y libGmatUtil.lib (generar_libs.py)
#   CSPICE_INCLUDE carpeta con SpiceUsr.h (cspice.zip de NAIF, version N0067)

cmake_minimum_required(VERSION 3.20)
project(GBSPlugin CXX)

set(CMAKE_CXX_STANDARD 17)          # GMAT se compila en C++17
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)     # Debug no es compatible con las DLL de GMAT
endif()

# --- Cabeceras de GMAT: todas las carpetas de src/base y src/gmatutil -------
file(GLOB_RECURSE GMAT_HEADERS
     "${GMAT_SRC}/src/base/*.hpp" "${GMAT_SRC}/src/base/*.h"
     "${GMAT_SRC}/src/gmatutil/*.hpp" "${GMAT_SRC}/src/gmatutil/*.h")
set(GMAT_INCLUDE_DIRS "")
foreach(h ${GMAT_HEADERS})
  get_filename_component(d "${h}" DIRECTORY)
  list(APPEND GMAT_INCLUDE_DIRS "${d}")
endforeach()
list(REMOVE_DUPLICATES GMAT_INCLUDE_DIRS)
# Cabeceras de CSPICE (NASA/JPL): las piden SolarSystem y CelestialBody
list(APPEND GMAT_INCLUDE_DIRS "${CSPICE_INCLUDE}")

# --- Fuentes del plugin ------------------------------------------------------
set(PLUGIN_DIRS
    src/include
    src/instrumentacion
    src/integradores
    src/integradores/didacticos
    src/factoria
    src/plugin)
set(PLUGIN_SRCS
    src/factoria/GBSFactory.cpp
    src/plugin/GmatPluginFunctions.cpp
    src/integradores/GBS.cpp
    src/integradores/BulirschStoerGMAT.cpp
    src/instrumentacion/ContadorEvaluaciones.cpp
    src/integradores/BulirschStoerCorregido.cpp
    src/integradores/didacticos/Euler.cpp
    src/integradores/didacticos/RK4.cpp
)

add_library(GBS SHARED ${PLUGIN_SRCS})
set_target_properties(GBS PROPERTIES PREFIX "lib")   # GMAT espera libXXX.dll
target_include_directories(GBS PRIVATE ${PLUGIN_DIRS} ${GMAT_INCLUDE_DIRS})

# Mismas definiciones con las que se compilo GMAT (si no coinciden, las clases
# no tienen la misma forma en memoria y GMAT se cae al cargar el plugin)
target_compile_definitions(GBS PRIVATE
    _DYNAMICLINK PROPAGATOR_EXPORTS
    NO_GCC_PRAGMA UNICODE _UNICODE USE_64_BIT_LONGS __USE_SPICE__)
target_compile_options(GBS PRIVATE /wd4430 /wd4251 /wd4231 /wd4996 /EHsc /utf-8)

target_link_libraries(GBS PRIVATE
    "${GMAT_LIBS}/libGmatBase.lib"
    "${GMAT_LIBS}/libGmatUtil.lib")
