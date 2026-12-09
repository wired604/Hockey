@echo off
rem LANCER FRAPPE : fabrique dist\LancerFrappe.exe (a lancer dans ce dossier, sous Windows).
python -m pip install --upgrade pyinstaller pygame-ce
python -m PyInstaller --onefile --windowed --icon icon.ico --name LancerFrappe lancerfrappe.py
echo.
echo Termine : l'executable est dans dist\LancerFrappe.exe
pause
