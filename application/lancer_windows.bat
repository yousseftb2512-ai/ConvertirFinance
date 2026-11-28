@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Installer Python 3.11 ou 3.12 depuis python.org, puis relancer. & pause & exit /b 1)
if not exist .venv\Scripts\python.exe python -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt || (pause & exit /b 1)
where tesseract >nul 2>nul || if exist "%ProgramFiles%\Tesseract-OCR\tesseract.exe" set "PATH=%ProgramFiles%\Tesseract-OCR;%PATH%"
where tesseract >nul 2>nul || echo ATTENTION : Tesseract non trouve. L'OCR necessite Tesseract avec fra et eng.
echo Ouvrir http://127.0.0.1:8000 dans votre navigateur une fois le serveur demarre.
.venv\Scripts\python.exe app.py
pause
