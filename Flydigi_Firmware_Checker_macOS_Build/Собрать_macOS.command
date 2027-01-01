#!/bin/bash
set -e
cd "$(dirname "$0")"

APP_NAME="Flydigi Firmware Checker"
SCRIPT="Flydigi_Firmware_Checker_curl.py"

printf '\n=== Flydigi Firmware Checker — сборка macOS ===\n\n'

if ! command -v python3 >/dev/null 2>&1; then
  echo "ОШИБКА: python3 не найден. Установите Python 3 с python.org и повторите запуск."
  read -r -p "Нажмите Enter для выхода..."
  exit 1
fi

if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  echo "ОШИБКА: в выбранном Python отсутствует Tkinter."
  echo "Установите Python с https://www.python.org/downloads/macos/ (с Tkinter),"
  echo "затем повторно запустите этот файл."
  read -r -p "Нажмите Enter для выхода..."
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "ОШИБКА: системный curl не найден."
  read -r -p "Нажмите Enter для выхода..."
  exit 1
fi

if [ ! -f "$SCRIPT" ]; then
  echo "ОШИБКА: не найден файл $SCRIPT"
  read -r -p "Нажмите Enter для выхода..."
  exit 1
fi

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
PY="$(pwd)/.venv/bin/python"
"$PY" -m pip install --upgrade pip pyinstaller

"$PY" -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --target-architecture arm64 \
  --name "$APP_NAME" \
  "$SCRIPT"

APP_PATH="$(pwd)/dist/${APP_NAME}.app"
if [ -d "$APP_PATH" ]; then
  echo
  echo "ГОТОВО! Приложение собрано:"
  echo "$APP_PATH"
  echo
  echo "Откройте папку dist и перенесите приложение в Программы (Applications)."
  echo "При первом запуске: правый клик по приложению → Открыть."
else
  echo "ОШИБКА: PyInstaller завершился, но .app не найден."
  exit 1
fi

read -r -p "Нажмите Enter для закрытия..."
