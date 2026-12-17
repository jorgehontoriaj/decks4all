cmake_minimum_required(VERSION 3.16)

if(NOT DEFINED VITASDK AND DEFINED ENV{VITASDK})
  set(VITASDK "$ENV{VITASDK}" CACHE PATH "VitaSDK installation")
endif()
if(NOT DEFINED VITASDK)
  message(FATAL_ERROR "Set VITASDK to the VitaSDK installation directory")
endif()

if(NOT DEFINED CMAKE_TOOLCHAIN_FILE)
  set(CMAKE_TOOLCHAIN_FILE "${VITASDK}/share/vita.toolchain.cmake" CACHE PATH "VitaSDK toolchain")
endif()

project(decks4all C)
include("${VITASDK}/share/vita.cmake" REQUIRED)
find_package(SDL2 REQUIRED)

get_filename_component(OD2_ROOT "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
set(VITA_TITLEID "OD2D40001" CACHE STRING "PS Vita title ID")
set(VITA_VERSION "01.57" CACHE STRING "PS Vita app version (MM.mm)")
set(VITA_APP_NAME "decks4all")

set(OD2_SOURCES
  "${OD2_ROOT}/src/main.c"
  "${OD2_ROOT}/src/engine.c"
  "${OD2_ROOT}/src/track.c"
  "${OD2_ROOT}/src/analysis.c"
  "${OD2_ROOT}/src/library.c"
  "${OD2_ROOT}/src/ui.c"
  "${OD2_ROOT}/src/settings.c"
  "${OD2_ROOT}/src/fx.c"
  "${OD2_ROOT}/src/editor.c"
  "${OD2_ROOT}/src/mapping.c"
  "${OD2_ROOT}/src/fonts.c"
  "${OD2_ROOT}/src/third.c"
  "${OD2_ROOT}/src/plat.c"
  "${OD2_ROOT}/src/key.c"
  "${OD2_ROOT}/src/stems.c"
  "${OD2_ROOT}/src/cover.c"
  "${OD2_ROOT}/src/link.c"
  "${OD2_ROOT}/src/dvs.c"
  "${OD2_ROOT}/src/rekordbox.c"
  "${OD2_ROOT}/src/playlist.c"
  "${OD2_ROOT}/src/cuering.c"
  "${OD2_ROOT}/src/m4a.c"
  "${OD2_ROOT}/third_party/yxml/yxml.c"
  "${OD2_ROOT}/third_party/xwax/lut.c"
  "${OD2_ROOT}/third_party/xwax/timecoder.c"
  "${OD2_ROOT}/third_party/alac/alac_dec.c"
  "${OD2_ROOT}/third_party/alac/ag_dec.c"
  "${OD2_ROOT}/third_party/alac/dp_dec.c"
  "${OD2_ROOT}/third_party/alac/matrix_dec.c"
  "${OD2_ROOT}/third_party/alac/ALACBitUtilities.c"
)
file(GLOB OD2_FAAD_SOURCES "${OD2_ROOT}/third_party/faad2/libfaad/*.c")
list(APPEND OD2_SOURCES ${OD2_FAAD_SOURCES})

add_executable(decks4all ${OD2_SOURCES})
target_include_directories(decks4all PRIVATE "${OD2_ROOT}/src")
target_compile_options(decks4all PRIVATE
  -O2
  -fno-math-errno
  -Wno-misleading-indentation
  -Wno-unused-function
)
target_link_libraries(decks4all PRIVATE SDL2::SDL2 SceNet_stub SceNetCtl_stub SceSysmodule_stub m)

file(MAKE_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/sce_sys")
configure_file(
  "${CMAKE_CURRENT_LIST_DIR}/icon0.png"
  "${CMAKE_CURRENT_BINARY_DIR}/sce_sys/icon0.png"
  COPYONLY
)

vita_create_self(decks4all.self decks4all)
vita_create_vpk(decks4all.vpk ${VITA_TITLEID} decks4all.self
  VERSION ${VITA_VERSION}
  NAME ${VITA_APP_NAME}
  FILE "${CMAKE_CURRENT_BINARY_DIR}/sce_sys/icon0.png" sce_sys/icon0.png
)
