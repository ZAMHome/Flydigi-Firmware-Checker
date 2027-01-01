Flydigi Firmware Checker — macOS build

Сборка предназначена для Apple Silicon (M1/M2/M3/M4 и новее), ARM64.

1. Распакуйте архив в отдельную папку на Mac.
2. Откройте Терминал и выполните:
   cd "/путь/к/Flydigi_Firmware_Checker_macOS_Build"
   chmod +x Собрать_macOS.command
   ./Собрать_macOS.command
3. Дождитесь окончания сборки. Приложение появится в папке dist:
   Flydigi Firmware Checker.app
4. Перенесите .app в Applications (Программы).

Требования:
- macOS на Apple Silicon;
- Python 3 с поддержкой Tkinter;
- системный curl (входит в macOS);
- интернет для установки PyInstaller при первой сборке.

Скрипт создаёт локальное виртуальное окружение .venv и устанавливает PyInstaller
в него, не изменяя системные пакеты Python.

Если macOS заблокирует первый запуск: Finder → правый клик по приложению → Открыть.

Приложение использует системный curl и не отключает проверку TLS-сертификата.
