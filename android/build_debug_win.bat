@echo off
setlocal EnableExtensions

rem AIDEN Android debug build helper. This is best-effort on Windows 7.
rem Required: JDK 17, Gradle 8.9, Android SDK Platform 35 and Build Tools 34.0.0.

set "ANDROID_PROJECT=%~dp0"
set "SDK_ROOT=%ANDROID_SDK_ROOT%"
if not defined SDK_ROOT set "SDK_ROOT=%ANDROID_HOME%"

echo.
echo AIDEN Android build environment check
 echo --------------------------------------

ver | findstr /C:"6.1." >nul
if not errorlevel 1 (
  echo WARNING: Windows 7 detected.
  echo Current Gradle documentation lists Windows 10/11 as supported platforms.
  echo Windows 7 may fail even when the required files are installed.
  echo Recommended reliable path: .github\workflows\android-debug-apk.yml on GitHub Actions.
  echo.
)

java -version >nul 2>&1
if errorlevel 1 (
  echo ERROR: Java not found. Install a 64-bit JDK 17 and set JAVA_HOME/PATH.
  exit /b 10
)
java -version 2>&1 | findstr /C:"17." >nul
if errorlevel 1 (
  echo ERROR: The active Java runtime is not verified as JDK 17.
  echo Android Gradle Plugin 8.x requires JDK 17.
  exit /b 11
)
javac -version 2>&1 | findstr /C:"17." >nul
if errorlevel 1 (
  echo ERROR: javac 17 was not found. A JDK is required; a JRE alone is not enough.
  exit /b 16
)

gradle --version 2>nul | findstr /C:"Gradle 8.9" >nul
if errorlevel 1 (
  echo ERROR: Gradle 8.9 was not found on PATH.
  echo Install Gradle 8.9, then add its bin folder to PATH.
  echo Official distribution: https://services.gradle.org/distributions/gradle-8.9-bin.zip
  echo Official SHA-256: d725d707bfabd4dfdc958c624003b3c80accc03f7037b5122c4b1d0ef15cecab
  exit /b 12
)

if not defined SDK_ROOT (
  echo ERROR: Set ANDROID_SDK_ROOT or ANDROID_HOME to the Android SDK folder.
  exit /b 13
)
if not exist "%SDK_ROOT%\platforms\android-35\android.jar" (
  echo ERROR: Android SDK Platform 35 is missing.
  exit /b 14
)
if not exist "%SDK_ROOT%\build-tools\34.0.0\aapt.exe" (
  echo ERROR: Android Build Tools 34.0.0 are missing.
  exit /b 15
)

echo.
echo Environment checks passed. Running assembleDebug...

gradle --no-daemon --stacktrace --warning-mode all -p "%ANDROID_PROJECT%" :app:assembleDebug
if errorlevel 1 (
  echo.
  echo BUILD FAILED. Review the Gradle error above.
  exit /b 20
)

echo.
echo BUILD SUCCEEDED.
echo APK: %ANDROID_PROJECT%app\build\outputs\apk\debug\app-debug.apk
exit /b 0
