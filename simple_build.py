"""
Простой скрипт сборки
"""

import PyInstaller.__main__
import os
import sys

# Текущая директория
current_dir = os.path.dirname(os.path.abspath(__file__))

# Проверяем существование run.py
run_py_path = os.path.join(current_dir, "run.py")
if not os.path.exists(run_py_path):
    print(f"ОШИБКА: Файл {run_py_path} не найден!")
    print("Создайте файл run.py с содержимым из инструкции.")
    sys.exit(1)

# Основные параметры сборки
args = [
    run_py_path,
    '--name=GoGame',
    '--onefile',  # Один исполняемый файл
    '--windowed',  # Без консоли
    '--clean',
    '--noconfirm',

    # Добавляем файлы и папки
    f'--add-data={os.path.join(current_dir, "client")}{os.pathsep}client',

    # Иконка (если есть)
    # '--icon=icon.ico',

    # Скрытые импорты
    '--hidden-import=PyQt5.QtCore',
    '--hidden-import=PyQt5.QtGui',
    '--hidden-import=PyQt5.QtWidgets',
    '--hidden-import=asyncio',
    '--hidden-import=asyncio.windows_events',
    '--hidden-import=numpy',
    '--hidden-import=numpy.core._dtype_ctypes',
    '--hidden-import=numpy.core._multiarray_umath',
    '--hidden-import=client.gui',
    '--hidden-import=client.logic',
    '--hidden-import=client.utils',

    # Исключения
    '--exclude-module=tkinter',
    '--exclude-module=matplotlib',

    # Runtime hook
    # '--runtime-hook=runtime_hook.py',
]

print("Начинаем сборку приложения...")
print(f"Текущая директория: {current_dir}")
print(f"Исходный файл: {run_py_path}")

# Запускаем сборку
try:
    PyInstaller.__main__.run(args)
    print("\n✅ Сборка завершена!")
    print(f"📁 Исполняемый файл находится в папке: {os.path.join(current_dir, 'dist', 'GoGame.exe')}")
except Exception as e:
    print(f"\n❌ Ошибка при сборке: {e}")
    import traceback
    traceback.print_exc()