@echo off
echo Creating build directory...
if not exist build mkdir build
cd build

echo Configuring project with CMake...
cmake .. -G "Visual Studio 16 2019" -A x64

echo Building project...
cmake --build . --config Release


echo Build completed!
cd ..
pause 