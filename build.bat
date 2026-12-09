@echo off
title Build Quick QR Scanner
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --onefile --noconsole --name QuickQRScanner app.py
echo.
echo Build complete. Your EXE is in the dist folder.
pause
