#!/usr/bin/env python3
"""
Скрипт для инициализации базы данных Go Game
"""

import asyncio
import sys
import os
from pathlib import Path

# Добавляем путь к проекту
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


async def init_sqlite():
    """Инициализация SQLite базы данных"""
    from server.database.db_manager import DatabaseManager, test_database

    print("=== Инициализация базы данных SQLite ===")

    # Определяем путь к базе данных
    db_path = project_root / "data" / "gogame.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)

    database_url = f"sqlite+aiosqlite:///{db_path}"

    print(f"Путь к базе данных: {db_path}")
    print(f"URL подключения: {database_url}")

    # Инициализируем базу данных
    db = DatabaseManager(database_url)

    try:
        await db.initialize()
        print("✅ База данных инициализирована")

        # Создаем тестового пользователя
        from server.models.user import User
        from sqlalchemy.ext.asyncio import AsyncSession
        from sqlalchemy import select

        async with db.async_session() as session:
            async with session.begin():
                # Проверяем, есть ли уже пользователи
                result = await session.execute(select(User))
                users = result.scalars().all()

                if not users:
                    # Создаем тестового пользователя
                    test_user = User(
                        username="test",
                        email="test@example.com",
                        hashed_password="$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # пароль: test
                        display_name="Тестовый пользователь",
                        country="Россия",
                        rating=1500,
                        games_played=0,
                        games_won=0,
                        games_lost=0
                    )
                    session.add(test_user)
                    await session.commit()
                    print("✅ Создан тестовый пользователь: test/test")

        # Запускаем тесты
        print("\n=== Запуск тестов базы данных ===")
        await test_database()

        # Обновляем конфигурационный файл
        update_config_file(database_url)

    except Exception as e:
        print(f"❌ Ошибка при инициализации базы данных: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await db.close()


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

        # Добавляем другие настройки, если их нет
        if 'server' not in config:
            config['server'] = {
                'host': '0.0.0.0',
                'port': 8000,
                'debug': True
            }

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        print(f"✅ Конфигурационный файл обновлен: {config_path}")
    else:
        # Создаем новый конфигурационный файл
        config_content = f"""# Конфигурация Go Game

database:
  url: "{database_url}"
  pool_size: 20
  max_overflow: 40

server:
  host: "0.0.0.0"
  port: 8000
  debug: true
  workers: 4

client:
  server_url: "http://localhost:8000"
  theme: "dark"
  language: "ru"
  board_theme: "classic"
  stone_texture: "glass"
  enable_animations: true
  enable_sounds: true

game:
  default_board_size: 19
  default_rules: "japanese"
  default_komi: 6.5
  default_handicap: 0
  time_controls:
    blitz:
      main_time: 300
      byo_yomi: "5x30"
    standard:
      main_time: 1800
      byo_yomi: "5x60"
    long:
      main_time: 3600
      byo_yomi: "10x60"

ai:
  default_difficulty: "intermediate"
  thinking_time: 10

security:
  secret_key: "change_this_in_production"
  token_expire_minutes: 30

logging:
  level: "INFO"
  file: "logs/app.log"
  max_size_mb: 100
  backup_count: 5

paths:
  data_dir: "data/"
  games_dir: "data/games/"
  sgf_dir: "data/sgf/"
  logs_dir: "logs/"
  temp_dir: "tmp/"
"""
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(config_content)

        print(f"✅ Создан конфигурационный файл: {config_path}")


def main():
    """Основная функция"""
    print("=" * 60)
    print("Инициализация базы данных Go Game")
    print("=" * 60)

    print("\nВыберите тип базы данных:")
    print("1. SQLite (рекомендуется для начала)")
    print("2. PostgreSQL (для продакшена)")
    print("3. Выход")

    choice = input("\nВаш выбор (1-3): ").strip()

    if choice == '1':
        asyncio.run(init_sqlite())
    elif choice == '2':
        print("\nДля настройки PostgreSQL следуйте инструкциям ниже.")
        print("Используйте команду: python setup_postgres.py")
    elif choice == '3':
        print("Выход")
        return
    else:
        print("Неверный выбор")
        return

    print("\n" + "=" * 60)
    print("Настройка завершена!")
    print("=" * 60)

    print("\nДля запуска сервера выполните:")
    print("cd server && python main.py")

    print("\nДля запуска клиента выполните:")
    print("cd client && python main.py")


if __name__ == "__main__":
    main()