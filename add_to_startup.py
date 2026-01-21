"""
Скрипт для добавления программы в автозагрузку Windows
Запустите этот скрипт один раз от имени администратора (если потребуется)
"""

import os
import sys
import winreg
import shutil

def add_to_startup():
    """Добавление программы в автозагрузку Windows"""
    try:
        # Получаем путь к текущему скрипту
        script_dir = os.path.dirname(os.path.abspath(__file__))
        main_script = os.path.join(script_dir, "main.py")
        python_exe = sys.executable
        
        # Проверяем существование main.py
        if not os.path.exists(main_script):
            print("Ошибка: файл main.py не найден!")
            return False
        
        # Создаем bat-файл для запуска
        bat_file = os.path.join(script_dir, "startup_task_reminder.bat")
        with open(bat_file, 'w', encoding='utf-8') as f:
            f.write(f'@echo off\n')
            f.write(f'cd /d "{script_dir}"\n')
            f.write(f'"{python_exe}" "{main_script}"\n')
        
        # Путь к реестру автозагрузки
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        key_name = "TaskReminder"
        
        # Открываем ключ реестра
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            key_path,
            0,
            winreg.KEY_SET_VALUE
        )
        
        # Устанавливаем значение
        winreg.SetValueEx(
            key,
            key_name,
            0,
            winreg.REG_SZ,
            bat_file
        )
        
        winreg.CloseKey(key)
        
        print("✓ Программа успешно добавлена в автозагрузку!")
        print(f"  Путь: {bat_file}")
        print("\nПрограмма будет запускаться автоматически при входе в Windows.")
        print("Для удаления из автозагрузки запустите remove_from_startup.py")
        
        return True
        
    except PermissionError:
        print("Ошибка: Недостаточно прав для изменения реестра.")
        print("Попробуйте запустить скрипт от имени администратора.")
        return False
    except Exception as e:
        print(f"Ошибка при добавлении в автозагрузку: {e}")
        return False

def remove_from_startup():
    """Удаление программы из автозагрузки"""
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        key_name = "TaskReminder"
        
        # Открываем ключ реестра
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            key_path,
            0,
            winreg.KEY_SET_VALUE
        )
        
        # Удаляем значение
        try:
            winreg.DeleteValue(key, key_name)
            print("✓ Программа успешно удалена из автозагрузки!")
        except FileNotFoundError:
            print("Программа не была в автозагрузке.")
        
        winreg.CloseKey(key)
        
        # Удаляем bat-файл
        script_dir = os.path.dirname(os.path.abspath(__file__))
        bat_file = os.path.join(script_dir, "startup_task_reminder.bat")
        if os.path.exists(bat_file):
            try:
                os.remove(bat_file)
            except:
                pass
        
        return True
        
    except Exception as e:
        print(f"Ошибка при удалении из автозагрузки: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Добавление Task Reminder в автозагрузку Windows")
    print("=" * 50)
    print()
    
    if len(sys.argv) > 1 and sys.argv[1] == "remove":
        remove_from_startup()
    else:
        add_to_startup()
    
    input("\nНажмите Enter для выхода...")




