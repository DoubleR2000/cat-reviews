@echo off
rem Builds rtdll.dll from aaa_rt.c. Run it from a "x64 Native Tools Command Prompt for VS".
rem Needs Microsoft's C compiler (free: Visual Studio Build Tools, "Desktop development with C++").
rem Argument 1: the folder where RealTest is installed. Its RTDLL folder holds rtdll.h.
if "%~1"=="" (echo usage: build.cmd "the RealTest folder" & exit /b 2)
if not exist "%~1\RTDLL\rtdll.h" (echo no RTDLL\rtdll.h in %~1 & exit /b 2)
pushd "%~dp0"
cl /nologo /O2 /fp:precise /MT /W4 /LD /I "%~1\RTDLL" aaa_rt.c /Fe:rtdll.dll
set RESULT=%errorlevel%
del aaa_rt.obj rtdll.exp rtdll.lib 2>nul
popd
if not "%RESULT%"=="0" exit /b %RESULT%
echo.
echo Built rtdll.dll. Copy it into your RealTest folder, then restart RealTest.
echo RealTest loads one file of that name: if you already have your own rtdll.dll, do not overwrite it.
