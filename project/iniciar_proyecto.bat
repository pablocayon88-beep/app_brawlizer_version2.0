@echo off
setlocal
cd /d "%~dp0"

echo ===================================================
echo   Encendiendo Brawlyzer (Modo Rapido)
echo ===================================================
echo.

:: ---------------------------------------------------------------
:: Primera ejecucion: si no existe el entorno virtual de Python,
:: lo crea e instala las dependencias. Las siguientes veces se
:: salta este paso porque backend\venv ya existe.
:: ---------------------------------------------------------------
:: Un venv copiado desde otro PC (o cuyo Python se desinstalo) tiene python.exe
:: pero no arranca. Se comprueba que funcione de verdad; si no, se recrea.
rem ---------------------------------------------------------------
rem Buscar un Python que funcione DE VERDAD.
rem En Windows, "python" suele ser un atajo de la Microsoft Store
rem (carpeta WindowsApps) que existe pero esta roto o no instalado, y
rem entonces falla con "no puede encontrar el archivo ...python.exe".
rem Orden: 1) lanzador "py"  2) "python" del PATH  3) carpeta de usuario.
rem ---------------------------------------------------------------
set "PY="
set "PYARG="
py -3 -c "import sys" <nul >nul 2>nul
if not errorlevel 1 (
    set "PY=py"
    set "PYARG=-3"
)
if not defined PY (
    python -c "import sys" <nul >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    for /d %%D in ("%LOCALAPPDATA%\Python\pythoncore-*") do (
        if exist "%%D\python.exe" set "PY=%%D\python.exe"
    )
)

set VENV_OK=0
if exist "backend\venv\Scripts\python.exe" (
    backend\venv\Scripts\python.exe -c "import sys" >nul 2>nul
    if not errorlevel 1 set VENV_OK=1
)
if "%VENV_OK%"=="0" (
    if exist "backend\venv" (
        echo [Backend] El entorno virtual existente no funciona ^(se copio desde otro PC?^). Recreandolo...
        rmdir /s /q "backend\venv"
    )
    echo [Backend] Primera vez: creando entorno virtual e instalando dependencias...
    if not defined PY (
        echo.
        echo ERROR: no encuentro un Python que funcione.
        echo   - Instala Python desde https://www.python.org/downloads/
        echo   - O desactiva el atajo roto de la Store: Configuracion, Aplicaciones,
        echo     Configuracion avanzada de aplicaciones, Alias de ejecucion de
        echo     aplicaciones, y apaga "python.exe" y "python3.exe".
        pause
        exit /b 1
    )
    echo [Backend] Usando Python: %PY% %PYARG%
    "%PY%" %PYARG% -m venv backend\venv
    if errorlevel 1 (
        echo.
        echo ERROR: no se pudo crear el entorno virtual.
        echo Comprueba que Python este instalado y funcione.
        pause
        exit /b 1
    )
    :: Se llama al python.exe del venv DIRECTAMENTE (sin "activate"), asi
    :: nunca depende de una ruta absoluta grabada que se rompa si renombras
    :: la carpeta del proyecto mas adelante.
    backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    if errorlevel 1 (
        echo.
        echo ERROR: fallo la instalacion de dependencias de Python.
        pause
        exit /b 1
    )
) else (
    echo [Backend] Entorno virtual ya existe, no se reinstala nada.
    rem Si la instalacion anterior se corto a medias, completa lo que falte.
    backend\venv\Scripts\python.exe -c "import fastapi, uvicorn, sklearn, pandas, numpy, joblib, requests, dotenv" >nul 2>nul
    if errorlevel 1 (
        echo [Backend] Faltan dependencias de Python, instalando...
        backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    )
)

if not exist "backend\.env" (
    if exist "backend\.env.example" (
        echo [Backend] Creando backend\.env a partir de .env.example...
        copy "backend\.env.example" "backend\.env" >nul
    )
)

:: ---------------------------------------------------------------
:: Primera ejecucion: si no existe node_modules, instala las
:: dependencias del frontend. Las siguientes veces se salta.
:: ---------------------------------------------------------------
if not exist "frontend\node_modules" (
    echo [Frontend] Primera vez: instalando dependencias de npm...
    pushd frontend
    call npm install --legacy-peer-deps
    if errorlevel 1 (
        echo.
        echo ERROR: fallo "npm install".
        echo Comprueba que Node.js este instalado y anadido al PATH.
        popd
        pause
        exit /b 1
    )
    popd
) else (
    echo [Frontend] node_modules ya existe, no se reinstala nada.
)

if not exist "frontend\.env" (
    if exist "frontend\.env.example" (
        echo [Frontend] Creando frontend\.env a partir de .env.example...
        copy "frontend\.env.example" "frontend\.env" >nul
    )
)

:: ---------------------------------------------------------------
:: Imagenes de brawlers/mapas y fuentes: se descargan UNA vez a disco
:: (backend\static y frontend\public\fonts). Si ya estan, no usa la red;
:: si no hay internet, lo reintenta en el siguiente arranque sin dar error.
:: ---------------------------------------------------------------
echo [Assets] Comprobando imagenes y fuentes locales...
backend\venv\Scripts\python.exe backend\scripts\download_assets.py

:: Aviso (no bloquea) si el modelo de IA no esta donde el backend lo busca.
if not exist "backend\ml_model\ia_brawl_stars.pkl" (
    findstr /b /c:"IA_MODEL_DIR=" /c:"IA_MODEL_URL=" "backend\.env" >nul 2>nul
    if errorlevel 1 (
        echo.
        echo [IA] AVISO: no encuentro backend\ml_model\ia_brawl_stars.pkl.
        echo      Copialo ahi, o define IA_MODEL_DIR / IA_MODEL_URL en backend\.env
        echo      ^(mira backend\ml_model\LEEME.txt^). Sin el modelo no hay recomendaciones.
    )
)

echo.
echo Instalacion lista. Arrancando servidores...
echo.

:: 1. Levantar el Backend (FastAPI)
:: Se invoca venv\Scripts\python.exe -m uvicorn en vez de "activate && uvicorn":
:: python.exe se localiza a si mismo en tiempo real (donde este fisicamente
:: ahora), asi que esto sigue funcionando aunque renombres la carpeta del
:: proyecto las veces que quieras, sin volver a generar el venv.
echo Iniciando Backend...
start "Brawlyzer Backend" cmd /k "cd backend && venv\Scripts\python.exe -m uvicorn server:app --reload --port 8000"

:: ---------------------------------------------------------------
:: Esperamos a que el Backend responda de verdad antes de abrir el
:: Frontend (carga un modelo de ~1GB, tarda unos segundos). Sin esto,
:: el navegador puede abrirse antes de tiempo y salir "Connection Refused".
:: ---------------------------------------------------------------
echo.
echo Esperando a que el Backend termine de cargar (modelo de ~1GB, puede tardar)...
set /a INTENTOS=0
:esperar_backend
set /a INTENTOS+=1
curl -s -f http://127.0.0.1:8000/api/ >nul 2>nul
if %errorlevel%==0 goto backend_listo
if %INTENTOS% GEQ 90 (
    echo.
    echo AVISO: el Backend tarda mas de 90 segundos. Sigo arrancando el
    echo Frontend igualmente; si la pagina sale vacia, recarga con Ctrl+Shift+R.
    goto backend_timeout
)
timeout /t 1 >nul
goto esperar_backend

:backend_listo
echo [Backend] Listo y respondiendo.
:backend_timeout

:: 2. Levantar el Frontend (React)
:: (npm start ya abre el navegador automaticamente)
echo Iniciando Frontend...
start "Brawlyzer Frontend" cmd /k "cd frontend && npm start"

echo.
echo Proceso lanzado con exito! Cerrando el lanzador...
timeout /t 3 >nul
