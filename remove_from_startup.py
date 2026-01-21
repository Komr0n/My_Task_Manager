"""
Скрипт для удаления программы из автозагрузки Windows
"""

import sys
import os

# Импортируем функцию из add_to_startup
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_to_startup import remove_from_startup

if __name__ == "__main__":
    print("=" * 50)
    print("Удаление Task Reminder из автозагрузки Windows")
    print("=" * 50)
    print()
    remove_from_startup()
    input("\nНажмите Enter для выхода...")




