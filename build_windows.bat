@echo off
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --windowed --name WorldClocks main.py
echo Done: dist\WorldClocks\WorldClocks.exe
