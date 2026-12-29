@echo off
chcp 65001 >nul
echo Building Tabassur...
python -m pip install -r requirements.txt pyinstaller
pyinstaller --onefile --windowed --name Tabassur --icon assets\icon.ico --add-data "data;data" --add-data "assets;assets" main.py
echo.
echo Done. The EXE is in the dist folder.
pause
