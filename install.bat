@echo off
echo ========================================
echo Установка Task Reminder
echo ========================================
echo.
echo Установка зависимостей...
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo ========================================
echo Установка завершена!
echo ========================================
echo.
echo Теперь вы можете:
echo 1. Запустить программу: python main.py
echo 2. Добавить в автозагрузку: python add_to_startup.py
echo.
pause




