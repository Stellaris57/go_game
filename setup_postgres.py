#!/usr/bin/env python3
"""
Скрипт для настройки PostgreSQL базы данных
"""

import os
import sys
import subprocess
import getpass
from pathlib import Path
import asyncio

# Добавляем путь к проекту
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


async def setup_postgresql():
    """Настройка PostgreSQL базы данных"""
    print("=" * 60)
    print("Настройка PostgreSQL для Go Game")
    print("=" * 60)

    # Запрашиваем данные для подключения
    print("\nВведите параметры подключения к PostgreSQL:")

    host = input("Хост (по умолчанию localhost): ").strip() or "localhost"
    port = input("Порт (по умолчанию 5432): ").strip() or "5432"
    database = input("Имя базы данных (по умолчанию gogame): ").strip() or "gogame"
    username = input("Имя пользователя PostgreSQL: ").strip()
    password = getpass.getpass("Пароль пользователя PostgreSQL: ")

    if not username:
        print("❌ Имя пользователя обязательно!")
        return

    # Формируем URL подключения
    database_url = f"postgresql+asyncpg://{username}:{password}@{host}:{port}/{database}"

    print(f"\nURL подключения: {database_url}")

    # Проверяем подключение и создаем базу данных
    try:
        # Проверяем, установлен ли PostgreSQL
        check_psql()

        # Создаем базу данных
        if create_postgres_database(host, port, database, username, password):
            # Инициализируем таблицы
            if await initialize_database(database_url):
                update_config_file(database_url)
                print("\n✅ PostgreSQL настроен успешно!")
            else:
                print("\n❌ Ошибка при инициализации таблиц")
        else:
            print("\n❌ Ошибка при создании базы данных")

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")


def check_psql():
    """Проверка наличия psql"""
    try:
        subprocess.run(['psql', '--version'],
                       capture_output=True, check=True)
        print("✅ PostgreSQL клиент найден")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("\n❌ PostgreSQL клиент не найден!")
        print("Установите PostgreSQL:")
        print("- Windows: https://www.postgresql.org/download/windows/")
        print("- Ubuntu/Debian: sudo apt install postgresql postgresql-contrib")
        print("- macOS: brew install postgresql")
        print("\nПосле установки убедитесь, что psql доступен в PATH")
        sys.exit(1)


def create_postgres_database(host, port, database, username, password):
    """Создание базы данных PostgreSQL"""
    print(f"\nСоздание базы данных '{database}'...")

    try:
        # Устанавливаем пароль в переменную окружения
        env = os.environ.copy()
        env['PGPASSWORD'] = password

        # Проверяем существование базы данных
        check_cmd = [
            'psql', '-h', host, '-p', port, '-U', username,
            '-d', 'postgres', '-t', '-c',
            f"SELECT 1 FROM pg_database WHERE datname='{database}'"
        ]

        result = subprocess.run(check_cmd, env=env,
                                capture_output=True, text=True)

        if result.returncode != 0:
            print(f"❌ Ошибка подключения к PostgreSQL: {result.stderr}")
            return False

        if '1' in result.stdout:
            print(f"✅ База данных '{database}' уже существует")
            return True
        else:
            # Создаем базу данных
            create_cmd = [
                'psql', '-h', host, '-p', port, '-U', username,
                '-d', 'postgres', '-c', f"CREATE DATABASE {database}"
            ]

            result = subprocess.run(create_cmd, env=env,
                                    capture_output=True, text=True)

            if result.returncode == 0:
                print(f"✅ База данных '{database}' создана")

                # Даем права пользователю
                grant_cmd = [
                    'psql', '-h', host, '-p', port, '-U', username,
                    '-d', database, '-c',
                    f"GRANT ALL PRIVILEGES ON DATABASE {database} TO {username}"
                ]

                subprocess.run(grant_cmd, env=env, capture_output=True)
                print("✅ Права предоставлены")
                return True
            else:
                print(f"❌ Ошибка создания базы данных: {result.stderr}")
                return False

    except Exception as e:
        print(f"❌ Исключение при создании базы данных: {e}")
        return False


async def initialize_database(database_url: str):
    """Инициализация таблиц в базе данных"""
    print("\nИнициализация таблиц...")

    try:
        from server.database.db_manager import DatabaseManager
        from server.models.user import User
        from sqlalchemy.ext.asyncio import AsyncSession
        from sqlalchemy import select

        db = DatabaseManager(database_url)

        await db.initialize()
        print("✅ Таблицы созданы")

        # Создаем тестового пользователя
        async with db.async_session() as session:
            async with session.begin():
                result = await session.execute(select(User))
                users = result.scalars().all()

                if not users:
                    test_user = User(
                        username="test",
                        email="test@example.com",
                        hashed_password="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # пароль: test
                        display_name="Тестовый пользователь",
                        country="Россия",
                        rating=1500
                    )
                    session.add(test_user)
                    await session.commit()
                    print("✅ Создан тестовый пользователь: test/test")

        await db.close()
        return True

    except Exception as e:
        print(f"❌ Ошибка при инициализации таблиц: {e}")
        import traceback
        traceback.print_exc()
        return False


def update_config_file(database_url: str):
    """Обновление конфигурационного файла"""
    config_path = project_root / "config.yaml"

    if config_path.exists():
        import yaml

        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f) or {}

        # Обновляем URL базы данных
        if 'database' not in config:
            config['database'] = {}
        config['database']['url'] = database_url

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        print(f"✅ Конфигурационный файл обновлен: {config_path}")
    else:
        print("❌ Конфигурационный файл не найден")
        print("Сначала запустите init_database.py для создания config.yaml")


def main():
    """Основная функция"""
    try:
        asyncio.run(setup_postgresql())
    except KeyboardInterrupt:
        print("\n\nНастройка прервана пользователем")
    except Exception as e:
        print(f"\n❌ Неожиданная ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()