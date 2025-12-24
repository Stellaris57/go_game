"""
Вспомогательные функции
"""

import os
import sys
import json
import hashlib
import random
import string
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
import logging
import asyncio
from PyQt5.QtCore import QTimer, QObject, pyqtSignal

logger = logging.getLogger(__name__)


class Singleton(type):
    """Мета-класс для реализации паттерна Singleton"""
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class AsyncHelper(QObject):
    """Помощник для работы с асинхронным кодом в PyQt"""

    finished = pyqtSignal(object)
    error = pyqtSignal(Exception)

    def __init__(self):
        super().__init__()

    async def run_async(self, coro):
        """Запуск асинхронной корутины"""
        try:
            result = await coro
            self.finished.emit(result)
        except Exception as e:
            logger.error(f"Async error: {e}")
            self.error.emit(e)


def run_async_in_qt(coro):
    """Запуск асинхронной функции в PyQt"""
    helper = AsyncHelper()

    def on_finished(result):
        """Обработка успешного завершения"""
        pass

    def on_error(error):
        """Обработка ошибки"""
        logger.error(f"Async task error: {error}")

    helper.finished.connect(on_finished)
    helper.error.connect(on_error)

    # Запускаем корутину в event loop
    asyncio.create_task(helper.run_async(coro))
    return helper


def resource_path(relative_path: str) -> str:
    """Получение абсолютного пути к ресурсу"""
    try:
        # PyInstaller создает временную папку и хранит путь в _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


def create_hash(data: str) -> str:
    """Создание хэша из строки"""
    return hashlib.sha256(data.encode()).hexdigest()


def generate_id(length: int = 8) -> str:
    """Генерация уникального ID"""
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))


def format_time(seconds: int) -> str:
    """Форматирование времени в формат MM:SS"""
    minutes = seconds // 60
    seconds = seconds % 60
    return f"{minutes:02d}:{seconds:02d}"


def format_game_time(total_seconds: int) -> str:
    """Форматирование времени игры"""
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes}:{seconds:02d}"


def calculate_elo_rating(rating_a: int, rating_b: int,
                         score_a: float, k_factor: int = 32) -> Tuple[int, int]:
    """Расчет рейтинга ELO"""
    # Ожидаемый результат для игрока A
    expected_a = 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

    # Новый рейтинг для игрока A
    new_rating_a = rating_a + k_factor * (score_a - expected_a)

    # Для игрока B
    expected_b = 1 - expected_a
    score_b = 1 - score_a
    new_rating_b = rating_b + k_factor * (score_b - expected_b)

    return round(new_rating_a), round(new_rating_b)


def save_json(data: Any, filename: str, indent: int = 2):
    """Сохранение данных в JSON файл"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
        return True
    except Exception as e:
        logger.error(f"Error saving JSON to {filename}: {e}")
        return False


def load_json(filename: str, default: Any = None) -> Any:
    """Загрузка данных из JSON файла"""
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Error loading JSON from {filename}: {e}")

    return default


def get_file_size_mb(filename: str) -> float:
    """Получение размера файла в мегабайтах"""
    try:
        size_bytes = os.path.getsize(filename)
        return size_bytes / (1024 * 1024)
    except Exception:
        return 0


def ensure_directory(directory: str):
    """Создание директории, если она не существует"""
    Path(directory).mkdir(parents=True, exist_ok=True)


def clean_old_files(directory: str, days: int = 30):
    """Удаление старых файлов из директории"""
    try:
        now = datetime.now()
        cutoff = now - timedelta(days=days)

        for file_path in Path(directory).glob("*"):
            if file_path.is_file():
                mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                if mtime < cutoff:
                    file_path.unlink()
                    logger.info(f"Deleted old file: {file_path}")
    except Exception as e:
        logger.error(f"Error cleaning old files: {e}")


class RateLimiter:
    """Ограничитель частоты запросов"""

    def __init__(self, calls_per_second: float = 1.0):
        self.calls_per_second = calls_per_second
        self.min_interval = 1.0 / calls_per_second
        self.last_call_time = 0

    async def wait(self):
        """Ожидание следующего возможного вызова"""
        current_time = asyncio.get_event_loop().time()
        elapsed = current_time - self.last_call_time

        if elapsed < self.min_interval:
            await asyncio.sleep(self.min_interval - elapsed)

        self.last_call_time = asyncio.get_event_loop().time()


class Cache:
    """Простой кэш в памяти"""

    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        self.max_size = max_size
        self.ttl = ttl  # Time to live в секундах
        self.cache = {}
        self.access_times = {}

    def get(self, key: str) -> Any:
        """Получение значения из кэша"""
        if key in self.cache:
            # Проверка срока годности
            if datetime.now().timestamp() - self.access_times[key] < self.ttl:
                self.access_times[key] = datetime.now().timestamp()
                return self.cache[key]
            else:
                # Удаление просроченного элемента
                del self.cache[key]
                del self.access_times[key]
        return None

    def set(self, key: str, value: Any):
        """Установка значения в кэш"""
        # Удаление самого старого элемента, если кэш переполнен
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.access_times, key=self.access_times.get)
            del self.cache[oldest_key]
            del self.access_times[oldest_key]

        self.cache[key] = value
        self.access_times[key] = datetime.now().timestamp()

    def delete(self, key: str):
        """Удаление значения из кэша"""
        if key in self.cache:
            del self.cache[key]
            del self.access_times[key]

    def clear(self):
        """Очистка кэша"""
        self.cache.clear()
        self.access_times.clear()


def validate_email(email: str) -> bool:
    """Валидация email адреса"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_password(password: str) -> Tuple[bool, str]:
    """Валидация пароля"""
    if len(password) < 8:
        return False, "Пароль должен быть не менее 8 символов"

    if not any(c.isupper() for c in password):
        return False, "Пароль должен содержать заглавные буквы"

    if not any(c.islower() for c in password):
        return False, "Пароль должен содержать строчные буквы"

    if not any(c.isdigit() for c in password):
        return False, "Пароль должен содержать цифры"

    return True, "Пароль подходит"


def get_system_info() -> Dict[str, Any]:
    """Получение информации о системе"""
    import platform
    import psutil

    info = {
        "platform": platform.system(),
        "platform_version": platform.version(),
        "processor": platform.processor(),
        "python_version": platform.python_version(),
        "cpu_count": psutil.cpu_count(),
        "total_memory": psutil.virtual_memory().total // (1024 ** 3),  # в GB
        "available_memory": psutil.virtual_memory().available // (1024 ** 3),
        "disk_usage": psutil.disk_usage('/').percent
    }

    return info


def format_bytes(bytes_count: int) -> str:
    """Форматирование байтов в читаемый вид"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_count < 1024.0:
            return f"{bytes_count:.2f} {unit}"
        bytes_count /= 1024.0
    return f"{bytes_count:.2f} PB"


class ProgressTracker:
    """Трекер прогресса"""

    def __init__(self, total: int):
        self.total = total
        self.current = 0
        self.start_time = datetime.now()

    def update(self, increment: int = 1):
        """Обновление прогресса"""
        self.current += increment

    def get_progress(self) -> float:
        """Получение прогресса в процентах"""
        if self.total == 0:
            return 100.0
        return (self.current / self.total) * 100

    def get_eta(self) -> Optional[timedelta]:
        """Получение оценочного времени завершения"""
        if self.current == 0:
            return None

        elapsed = datetime.now() - self.start_time
        time_per_item = elapsed.total_seconds() / self.current
        remaining_items = self.total - self.current
        remaining_seconds = time_per_item * remaining_items

        return timedelta(seconds=remaining_seconds)

    def get_elapsed(self) -> timedelta:
        """Получение прошедшего времени"""
        return datetime.now() - self.start_time


def retry(max_attempts: int = 3, delay: float = 1.0,
          backoff: float = 2.0, exceptions: tuple = (Exception,)):
    """Декоратор для повторных попыток"""

    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay

            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {current_delay}s...")
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff

            raise last_exception

        def sync_wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {current_delay}s...")
                        import time
                        time.sleep(current_delay)
                        current_delay *= backoff

            raise last_exception

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator