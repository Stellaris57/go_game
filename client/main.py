import sys
import os
import logging
import asyncio

# Добавляем корень проекта в sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer

try:
    from client.gui.main_window import MainWindow
    from client.utils.config import Config

    # Проверяем наличие network_client или создаем заглушку
    try:
        from client.logic.network_client import NetworkClient
    except ImportError:
        # Заглушка для NetworkClient
        class NetworkClient:
            def __init__(self, config):
                self.config = config
                self.connected = False
                self.user_id = None
                self._event_loop = None

            def _ensure_loop(self):
                """Создает event loop если его нет"""
                try:
                    self._event_loop = asyncio.get_event_loop()
                except RuntimeError:
                    self._event_loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(self._event_loop)

            async def connect_to_server(self):
                self._ensure_loop()
                self.connected = True
                return True

            async def login(self, username, password):
                self.user_id = 1
                return True

            async def register(self, username, password, email):
                return True

            async def make_move(self, game_id, x, y, color):
                await asyncio.sleep(0.1)
                return True

            async def send_chat_message(self, game_id, message):
                await asyncio.sleep(0.1)
                return True

            async def create_game(self, settings, game_type):
                await asyncio.sleep(0.1)
                return "test_game_id"

            async def join_game(self, game_id):
                await asyncio.sleep(0.1)
                return True

            async def disconnect(self):
                self.connected = False
                if self._event_loop:
                    self._event_loop = None

            async def get_game_info(self, game_id):
                await asyncio.sleep(0.1)
                return {
                    "game_id": game_id,
                    "settings": {"board_size": 19, "rules": "japanese"},
                    "black_player": "Test Player",
                    "white_player": "You"
                }

    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)


    def main():
        """Основная функция запуска клиента"""
        app = QApplication(sys.argv)

        # Установка шрифта по умолчанию
        font = QFont("Segoe UI", 10)
        app.setFont(font)

        # Загрузка конфигурации
        config = Config()

        # Создание сетевого клиента
        network_client = NetworkClient(config)

        # Создание главного окна
        main_window = MainWindow(config, network_client)
        main_window.show()

        # Сохраняем ссылку на приложение для смены темы
        main_window.app = app

        # Запускаем event loop для asyncio в главном потоке
        timer = QTimer()
        timer.timeout.connect(lambda: None)  # Пустой таймер для asyncio
        timer.start(100)

        sys.exit(app.exec_())


    if __name__ == "__main__":
        main()

except ImportError as e:
    print(f"Ошибка импорта: {e}")
    import traceback
    traceback.print_exc()
    input("\nНажмите Enter для выхода...")
    sys.exit(1)