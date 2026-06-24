@echo off
set PYTHON_BIN=%PYTHON_BIN%
if "%PYTHON_BIN%"=="" set PYTHON_BIN=python

%PYTHON_BIN% -m pip install pyinstaller
%PYTHON_BIN% -m PyInstaller --noconfirm --windowed --name ChessFlow --add-data "assets;assets" --add-data "data;data" launcher.py
