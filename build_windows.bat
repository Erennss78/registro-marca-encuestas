@echo off
REM ============================================================
REM  Compila la app a un .exe de Windows con un solo doble clic.
REM  Crea un entorno aislado, instala todo y genera dist\*.exe
REM ============================================================
cd /d "%~dp0"

echo.
echo === [1/4] Buscando Python ===
where py >nul 2>nul
if %errorlevel%==0 ( set "PYEXE=py -3" ) else ( set "PYEXE=python" )
%PYEXE% --version
if %errorlevel% neq 0 (
  echo.
  echo No se encontro Python. Instalalo desde https://www.python.org/downloads/
  echo  ^(marca "Add Python to PATH" durante la instalacion^).
  pause
  exit /b 1
)

echo.
echo === [2/4] Creando entorno e instalando dependencias ===
%PYEXE% -m venv .venv
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
if %errorlevel% neq 0 (
  echo.
  echo Fallo la instalacion de dependencias.
  pause
  exit /b 1
)

echo.
echo === [3/4] Compilando el ejecutable ===
python build.py
if %errorlevel% neq 0 (
  echo.
  echo Fallo la compilacion.
  pause
  exit /b 1
)

echo.
echo === [4/4] Listo ===
echo El programa esta en la carpeta:  dist\
echo Abre:  dist\Encuestas Registro de Marca.exe
echo.
pause
