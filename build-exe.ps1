# Builds a standalone Simple Sticky Notes.exe (no Python install required to run it).
# Run from Windows PowerShell, from the repo root: .\build-exe.ps1
# Output: dist\Simple Sticky Notes.exe

$ErrorActionPreference = "Stop"

python -m pip install --quiet pyinstaller
python -m PyInstaller --onefile --windowed --icon assets\app.ico --add-data "assets\fonts;assets\fonts" --name "Simple Sticky Notes" main.py

Write-Host "Built: dist\Simple Sticky Notes.exe"
