cmake_minimum_required(VERSION 3.13)
if(NOT DEFINED PICO_SDK_PATH)
  set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
set(PICO_BOARD pico CACHE STRING "")
include(${PICO_SDK_PATH}/pico_sdk_init.cmake)
project(canard_sensors C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_executable(canard_sensors src/main.c src/vl53.c src/tmf8820.c src/gyro.c src/link.c)
target_include_directories(canard_sensors PRIVATE ${CMAKE_CURRENT_BINARY_DIR})
target_compile_options(canard_sensors PRIVATE -Wall -Wextra -Werror)
target_link_libraries(canard_sensors
  pico_stdlib hardware_adc hardware_i2c hardware_uart hardware_irq hardware_watchdog)
# UART0 et USB sont réservés : pas de stdio.
pico_enable_stdio_uart(canard_sensors 0)
pico_enable_stdio_usb(canard_sensors 0)

# Le .uf2 est produit par bin2uf2.py : évite de compiler picotool sur l'hôte.
pico_add_bin_output(canard_sensors)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_custom_command(TARGET canard_sensors POST_BUILD
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_LIST_DIR}/bin2uf2.py
          canard_sensors.bin canard_sensors.uf2)
