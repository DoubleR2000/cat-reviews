@echo off
rem Builds rtdll.dll from aaa_rt.c, with Microsoft's free C compiler. The README beside your_prices.py says how to get it.
rem   build.cmd                     when RealTest is in RealTest on your system drive
rem   build.cmd "D:\My RealTest"    when it is somewhere else
setlocal
set "RT=%~1"
if "%RT%"=="" set "RT=%SystemDrive%\RealTest"
if not exist "%RT%\RTDLL\rtdll.h" (echo No RTDLL\rtdll.h in "%RT%". Give your RealTest folder: build.cmd "the folder" & exit /b 2)
where cl >nul 2>nul
if not errorlevel 1 if /i "%VSCMD_ARG_TGT_ARCH%"=="x64" goto build
set "FINDER=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%FINDER%" goto nocompiler
set "VS="
for /f "usebackq delims=" %%i in (`"%FINDER%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%i"
if not defined VS goto nocompiler
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
where cl >nul 2>nul || goto nocompiler
:build
pushd "%~dp0"
cl /nologo /O2 /fp:precise /MT /W4 /LD /I "%RT%\RTDLL" aaa_rt.c /Fe:rtdll.dll
set "RESULT=%errorlevel%"
del aaa_rt.obj rtdll.exp rtdll.lib 2>nul
popd
if not "%RESULT%"=="0" (echo The build failed. & exit /b %RESULT%)
echo Built rtdll.dll, in this folder. Close RealTest and copy it into "%RT%".
if exist "%RT%\rtdll.dll" echo There is an rtdll.dll there already. RealTest loads one file of that name: keep a copy of yours first.
exit /b 0
:nocompiler
echo No C compiler found. Install Visual Studio with "Desktop development with C++", then run this again.
exit /b 3
