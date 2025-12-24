"""
Конфигурация приложения
"""

import yaml
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, List
import logging

logger = logging.getLogger(__name__)


class Config:
    """Класс для работы с конфигурацией"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or self.get_default_config_path()
        self.config_data = self.load_config()

    def get_default_config_path(self) -> str:
        """Получение пути к конфигурационному файлу по умолчанию"""
        # Сначала пробуем в директории приложения
        app_dir = Path(__file__).parent.parent.parent
        config_file = app_dir / "config.yaml"

        if config_file.exists():
            return str(config_file)

        # Затем в домашней директории пользователя
        home_dir = Path.home()
        config_dir = home_dir / ".gogame"
        config_dir.mkdir(exist_ok=True)

        default_config = config_dir / "config.yaml"
        if not default_config.exists():
            self.create_default_config(default_config)

        return str(default_config)

    def create_default_config(self, config_path: Path):
        """Создание конфигурации по умолчанию"""
        default_config = {
            "application": {
                "name": "Go Game",
                "version": "1.0.0",
                "language": "ru"
            },
            "server": {
                "host": "localhost",
                "port": 8000,
                "use_ssl": False
            },
            "client": {
                "theme": "dark",
                "board_theme": "classic",
                "stone_texture": "glass",
                "enable_animations": True,
                "enable_sounds": True,
                "auto_save": True,
                "save_interval": 300,  # секунды
                "default_board_size": 19,
                "default_rules": "japanese"
            },
            "game": {
                "default_handicap": 0,
                "default_komi": 6.5,
                "default_main_time": 1800,  # секунды
                "default_byo_yomi": 5,
                "allow_undo": True,
                "show_move_numbers": True,
                "highlight_last_move": True
            },
            "ai": {
                "default_difficulty": "intermediate",
                "thinking_time": 10,  # секунды
                "use_gpu": True
            },
            "paths": {
                "games_dir": "games",
                "sgf_dir": "sgf",
                "logs_dir": "logs",
                "temp_dir": "temp"
            },
            "auth": {
                "remember_me": False,
                "auto_login": False,
                "last_username": ""
            }
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(default_config, f, default_flow_style=False, allow_unicode=True)

        logger.info(f"Created default config at {config_path}")

    def load_config(self) -> Dict:
        """Загрузка конфигурации"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            else:
                logger.warning(f"Config file not found: {self.config_path}")
                return {}
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return {}

    def save_config(self):
        """Сохранение конфигурации"""
        try:
            # Создаем директорию, если она не существует
            config_dir = Path(self.config_path).parent
            config_dir.mkdir(parents=True, exist_ok=True)

            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config_data, f, default_flow_style=False, allow_unicode=True)

            logger.info(f"Config saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Error saving config: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """Получение значения конфигурации"""
        keys = key.split('.')
        value = self.config_data

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any, save: bool = True):
        """Установка значения конфигурации"""
        keys = key.split('.')
        data = self.config_data

        # Проходим по вложенным словарям
        for i, k in enumerate(keys[:-1]):
            if k not in data or not isinstance(data[k], dict):
                data[k] = {}
            data = data[k]

        # Устанавливаем значение
        data[keys[-1]] = value

        if save:
            self.save_config()

    def delete(self, key: str, save: bool = True):
        """Удаление значения конфигурации"""
        keys = key.split('.')
        data = self.config_data

        for i, k in enumerate(keys[:-1]):
            if k not in data or not isinstance(data[k], dict):
                return
            data = data[k]

        if keys[-1] in data:
            del data[keys[-1]]

        if save:
            self.save_config()

    def get_absolute_path(self, relative_path: str) -> str:
        """Получение абсолютного пути относительно конфигурации"""
        # Если путь уже абсолютный
        if os.path.isabs(relative_path):
            return relative_path

        # Пробуем найти относительно директории конфигурации
        config_dir = Path(self.config_path).parent
        absolute_path = config_dir / relative_path

        # Создаем директорию, если она не существует
        absolute_path.parent.mkdir(parents=True, exist_ok=True)

        return str(absolute_path)

    def get_games_dir(self) -> str:
        """Получение директории для сохранения игр"""
        games_dir = self.get("paths.games_dir", "games")
        return self.get_absolute_path(games_dir)

    def get_sgf_dir(self) -> str:
        """Получение директории для SGF файлов"""
        sgf_dir = self.get("paths.sgf_dir", "sgf")
        return self.get_absolute_path(sgf_dir)

    def get_logs_dir(self) -> str:
        """Получение директории для логов"""
        logs_dir = self.get("paths.logs_dir", "logs")
        return self.get_absolute_path(logs_dir)

    def get_temp_dir(self) -> str:
        """Получение директории для временных файлов"""
        temp_dir = self.get("paths.temp_dir", "temp")
        return self.get_absolute_path(temp_dir)

    def get_server_url(self) -> str:
        """Получение URL сервера"""
        host = self.get("server.host", "localhost")
        port = self.get("server.port", 8000)
        use_ssl = self.get("server.use_ssl", False)

        protocol = "https" if use_ssl else "http"
        return f"{protocol}://{host}:{port}"

    def get_theme(self) -> str:
        """Получение текущей темы"""
        return self.get("client.theme", "dark")

    def set_theme(self, theme: str):
        """Установка темы"""
        self.set("client.theme", theme)

    def get_language(self) -> str:
        """Получение текущего языка"""
        return self.get("application.language", "ru")

    def set_language(self, language: str):
        """Установка языка"""
        self.set("application.language", language)

    def get_default_game_settings(self) -> Dict:
        """Получение настроек игры по умолчанию"""
        return {
            "board_size": self.get("client.default_board_size", 19),
            "rules": self.get("client.default_rules", "japanese"),
            "handicap": self.get("game.default_handicap", 0),
            "komi": self.get("game.default_komi", 6.5),
            "main_time": self.get("game.default_main_time", 1800),
            "byo_yomi_periods": self.get("game.default_byo_yomi", 5),
            "allow_undo": self.get("game.allow_undo", True)
        }


class UserPreferences:
    """Класс для работы с пользовательскими настройками"""

    def __init__(self, config: Config, username: str = None):
        self.config = config
        self.username = username

    def get_user_key(self, key: str) -> str:
        """Получение ключа с учетом имени пользователя"""
        if self.username:
            return f"users.{self.username}.{key}"
        return key

    def get(self, key: str, default: Any = None) -> Any:
        """Получение пользовательской настройки"""
        user_key = self.get_user_key(key)
        return self.config.get(user_key, default)

    def set(self, key: str, value: Any, save: bool = True):
        """Установка пользовательской настройки"""
        user_key = self.get_user_key(key)
        self.config.set(user_key, value, save)

    def get_game_history(self) -> List[Dict]:
        """Получение истории игр пользователя"""
        return self.get("game_history", [])

    def add_game_to_history(self, game_data: Dict):
        """Добавление игры в историю"""
        history = self.get_game_history()
        history.append(game_data)
        self.set("game_history", history)

    def get_favorites(self) -> List[str]:
        """Получение избранных игр/игроков"""
        return self.get("favorites", [])

    def add_favorite(self, item: str):
        """Добавление в избранное"""
        favorites = self.get_favorites()
        if item not in favorites:
            favorites.append(item)
            self.set("favorites", favorites)

    def remove_favorite(self, item: str):
        """Удаление из избранного"""
        favorites = self.get_favorites()
        if item in favorites:
            favorites.remove(item)
            self.set("favorites", favorites)

    def get_stats(self) -> Dict:
        """Получение статистики пользователя"""
        return self.get("stats", {
            "games_played": 0,
            "wins": 0,
            "losses": 0,
            "draws": 0,
            "rating": 1000,
            "streak": 0
        })

    def update_stats(self, won: bool = False, lost: bool = False,
                     drawn: bool = False, rating_change: int = 0):
        """Обновление статистики"""
        stats = self.get_stats()

        stats["games_played"] += 1

        if won:
            stats["wins"] += 1
            stats["streak"] = max(0, stats.get("streak", 0)) + 1
        elif lost:
            stats["losses"] += 1
            stats["streak"] = min(0, stats.get("streak", 0)) - 1
        elif drawn:
            stats["draws"] += 1
            stats["streak"] = 0

        stats["rating"] = stats.get("rating", 1000) + rating_change

        self.set("stats", stats)