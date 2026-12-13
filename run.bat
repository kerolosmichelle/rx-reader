@echo off
rem روشتي - تشغيل سريع على ويندوز. دوس عليه مرتين وخلاص.
rem
rem اللي بيعمله بالترتيب:
rem   1. يتأكد إن Python 3.10+ موجود
rem   2. يعمل .venv لو مش موجود
rem   3. ينزّل requirements.txt
rem   4. ينسخ .env.example لـ .env لو .env مش موجود
rem   5. يشغّل السيرفر في نافذة لوحدها ويفتح المتصفح على العنوان
rem
rem بورت تاني:  set PORT=8080  وبعدها شغّل الملف من نفس النافذة.

setlocal EnableExtensions

rem حماية: الملف ده ويندوز بس. مش بيستخدم PowerShell خالص، فمفيش أي اعتماد
rem عليه؛ الاعتماد الوحيد هو cmd + Python.
if not defined SystemRoot (
  echo خطأ: الملف ده بيتشغل على ويندوز بس، من cmd.
  echo على لينكس أو ماك استخدم: ./run.sh
  exit /b 1
)
if not exist "%SystemRoot%\System32\cmd.exe" (
  echo خطأ: cmd.exe مش موجود، الملف ده محتاج ويندوز سليم.
  exit /b 1
)

chcp 65001 >nul
cd /d "%~dp0"

if "%PORT%"=="" set "PORT=8000"
if "%HOST%"=="" set "HOST=127.0.0.1"
set "URL=http://%HOST%:%PORT%"
set "VENV_DIR=.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"

echo ============================================
echo   روشتي - تشغيل سريع
echo ============================================
echo.

rem ---------- 1) بايثون ----------
set "PY_CMD="
py -3 --version >nul 2>&1 && set "PY_CMD=py -3"
if not defined PY_CMD (
  python --version >nul 2>&1 && set "PY_CMD=python"
)
if not defined PY_CMD (
  echo خطأ: مفيش Python على الجهاز.
  echo نزّله من https://www.python.org/downloads/ وعلّم على "Add Python to PATH" في أول شاشة.
  echo.
  pause
  exit /b 1
)

%PY_CMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo خطأ: نسخة بايثون قديمة. المطلوب 3.10 أو أحدث.
  %PY_CMD% --version
  echo.
  pause
  exit /b 1
)
for /f "delims=" %%v in ('%PY_CMD% --version 2^>^&1') do echo بايثون: %%v
echo.

rem ---------- 2) البيئة الافتراضية ----------
if not exist "%VENV_PY%" (
  echo بنعمل بيئة افتراضية في %VENV_DIR% ...
  %PY_CMD% -m venv "%VENV_DIR%"
  if errorlevel 1 (
    echo خطأ: إنشاء الـ venv فشل. جرّب تعيد تثبيت بايثون مع خيار "pip".
    echo.
    pause
    exit /b 1
  )
)

rem ---------- 3) المتطلبات ----------
"%VENV_PY%" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
  "%VENV_PY%" -c "import fastapi, uvicorn, PIL, httpx, dotenv" >nul 2>&1
  if errorlevel 1 (
    echo خطأ: تثبيت المتطلبات فشل. اتأكد من الاتصال بالنت وجرّب تاني.
    echo.
    pause
    exit /b 1
  )
  echo تحذير: تثبيت المتطلبات فشل، بس المكتبات موجودة خلاص - بنكمل.
)
echo المتطلبات جاهزة.

rem ---------- 4) ملف الإعدادات ----------
if not exist ".env" (
  copy /y ".env.example" ".env" >nul
  echo اتعمل .env من .env.example ^(من غير أي مفتاح - MOCK_MODE=auto يعني قراءة تجريبية^).
) else (
  echo .env موجود، مش هلمسه.
)

rem ---------- 5) السيرفر والمتصفح ----------
rem كود الخروج 0 = البورت مشغول، 1 = فاضي
"%VENV_PY%" -c "import socket,sys; s=socket.socket(); s.settimeout(1); sys.exit(0 if s.connect_ex(('127.0.0.1', int(sys.argv[1]))) == 0 else 1)" %PORT%
if not errorlevel 1 (
  echo.
  echo خطأ: البورت %PORT% مشغول. اقفل البرنامج اللي شغال عليه، أو شغّل:
  echo    set PORT=8080
  echo    run.bat
  echo.
  pause
  exit /b 1
)

echo.
echo بنشغّل السيرفر في نافذة لوحدها على %URL%
start "روشتي - السيرفر" cmd /k ""%VENV_PY%" -m uvicorn app.main:app --host %HOST% --port %PORT%"

"%VENV_PY%" scripts\wait_for_server.py "%URL%" --timeout 60
if errorlevel 1 (
  echo.
  echo تحذير: السيرفر مش بيرد على %URL%/api/v1/health - بص على نافذة السيرفر.
  echo.
  pause
  exit /b 1
)

start "" "%URL%/"
echo.
echo السيرفر شغال على %URL%
echo اقفل نافذة "روشتي - السيرفر" عشان توقفه.
echo.
pause
endlocal
