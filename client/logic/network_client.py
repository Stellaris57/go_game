import socketio
import json
import asyncio
from typing import Optional, Dict, Any, Callable, List
from datetime import datetime
import logging
from enum import Enum
from dataclasses import dataclass, asdict
from ..utils.config import Config

logger = logging.getLogger(__name__)


class GameType(Enum):
    LOCAL = "local"
    VS_AI = "ai"
    VS_HUMAN = "human"
    TOURNAMENT = "tournament"


@dataclass
class GameSettings:
    board_size: int = 19
    rules: str = "japanese"
    handicap: int = 0
    main_time: int = 1800  # 30 минут в секундах
    byo_yomi_periods: int = 5
    byo_yomi_time: int = 30
    komi: float = 6.5


class NetworkClient:
    """Клиент для сетевого взаимодействия"""

    def __init__(self, config: Config):
        self.config = config
        self.sio = socketio.AsyncClient()
        self.connected = False
        self.user_id = None
        self.username = None
        self.session_token = None
        self.current_game_id = None

        # Обработчики событий
        self.event_handlers = {}

        self.setup_event_handlers()

    def setup_event_handlers(self):
        """Настройка обработчиков событий"""

        @self.sio.event
        async def connect():
            logger.info("Connected to server")
            self.connected = True

        @self.sio.event
        async def disconnect():
            logger.info("Disconnected from server")
            self.connected = False

        @self.sio.event
        async def game_start(data):
            logger.info(f"Game started: {data}")
            await self.handle_event('game_start', data)

        @self.sio.event
        async def game_move(data):
            logger.info(f"Game move: {data}")
            await self.handle_event('game_move', data)

        @self.sio.event
        async def chat_message(data):
            logger.info(f"Chat message: {data}")
            await self.handle_event('chat_message', data)

        @self.sio.event
        async def user_online(data):
            logger.info(f"User online: {data}")
            await self.handle_event('user_online', data)

    async def handle_event(self, event_name: str, data: Dict):
        """Обработка события"""
        if event_name in self.event_handlers:
            for handler in self.event_handlers[event_name]:
                try:
                    await handler(data)
                except Exception as e:
                    logger.error(f"Error in event handler: {e}")

    def register_handler(self, event_name: str, handler: Callable):
        """Регистрация обработчика события"""
        if event_name not in self.event_handlers:
            self.event_handlers[event_name] = []
        self.event_handlers[event_name].append(handler)

    async def connect_to_server(self):
        """Подключение к серверу"""
        server_url = self.config.get("server_url", "http://localhost:8000")
        try:
            await self.sio.connect(server_url)
            return True
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False

    async def disconnect(self):
        """Отключение от сервера"""
        if self.connected:
            await self.sio.disconnect()

    async def login(self, username: str, password: str) -> bool:
        """Авторизация"""
        try:
            response = await self.sio.call('login', {
                'username': username,
                'password': password
            })

            if response.get('success'):
                self.user_id = response['user_id']
                self.username = username
                self.session_token = response['token']
                return True
            return False
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False

    async def register(self, username: str, password: str, email: str) -> bool:
        """Регистрация"""
        try:
            response = await self.sio.call('register', {
                'username': username,
                'password': password,
                'email': email
            })
            return response.get('success', False)
        except Exception as e:
            logger.error(f"Registration error: {e}")
            return False

    async def create_game(self, settings: GameSettings,
                          game_type: GameType = GameType.VS_HUMAN,
                          opponent_id: Optional[str] = None) -> Optional[str]:
        """Создание игры"""
        try:
            response = await self.sio.call('create_game', {
                'settings': asdict(settings),
                'game_type': game_type.value,
                'opponent_id': opponent_id,
                'player_id': self.user_id
            })

            if response.get('success'):
                self.current_game_id = response['game_id']
                return response['game_id']
            return None
        except Exception as e:
            logger.error(f"Create game error: {e}")
            return None

    async def join_game(self, game_id: str) -> bool:
        """Присоединение к игре"""
        try:
            response = await self.sio.call('join_game', {
                'game_id': game_id,
                'player_id': self.user_id
            })

            if response.get('success'):
                self.current_game_id = game_id
                return True
            return False
        except Exception as e:
            logger.error(f"Join game error: {e}")
            return False

    async def make_move(self, game_id: str, x: int, y: int, color: str) -> bool:
        """Совершение хода"""
        try:
            response = await self.sio.call('make_move', {
                'game_id': game_id,
                'move': {
                    'x': x,
                    'y': y,
                    'color': color,
                    'timestamp': datetime.now().isoformat()
                }
            })
            return response.get('success', False)
        except Exception as e:
            logger.error(f"Make move error: {e}")
            return False

    async def send_chat_message(self, game_id: str, message: str) -> bool:
        """Отправка сообщения в чат"""
        try:
            response = await self.sio.call('chat_message', {
                'game_id': game_id,
                'message': message,
                'user_id': self.user_id,
                'username': self.username,
                'timestamp': datetime.now().isoformat()
            })
            return response.get('success', False)
        except Exception as e:
            logger.error(f"Chat message error: {e}")
            return False

    async def get_online_users(self) -> List[Dict]:
        """Получение списка онлайн пользователей"""
        try:
            response = await self.sio.call('get_online_users')
            return response.get('users', [])
        except Exception as e:
            logger.error(f"Get online users error: {e}")
            return []

    async def invite_to_game(self, user_id: str, game_settings: Dict) -> bool:
        """Приглашение на игру"""
        try:
            response = await self.sio.call('invite_to_game', {
                'inviter_id': self.user_id,
                'invitee_id': user_id,
                'settings': game_settings
            })
            return response.get('success', False)
        except Exception as e:
            logger.error(f"Invite error: {e}")
            return False