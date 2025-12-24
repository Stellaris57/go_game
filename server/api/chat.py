"""
API endpoints для чата
"""

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime
import json
import logging
import sys
import os

# Добавляем путь к корню проекта для импортов
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Теперь импортируем напрямую
from database.db_manager import DatabaseManager

router = APIRouter()
logger = logging.getLogger(__name__)

# Активные подключения чата
chat_connections: Dict[str, List[WebSocket]] = {
    "global": [],
    "game": {}
}


class ConnectionManager:
    """Менеджер WebSocket соединений для чата"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()


class ChatMessage(BaseModel):
    """Модель сообщения чата"""
    user_id: str
    username: str
    message: str
    channel: str = "global"
    game_id: Optional[str] = None
    is_system: bool = False


# Определяем функцию get_db прямо здесь
async def get_db() -> DatabaseManager:
    """Зависимость для получения экземпляра DatabaseManager"""
    db = DatabaseManager()
    try:
        yield db
    finally:
        await db.close()


@router.post("/send")
async def send_message(
        message: ChatMessage,
        db: DatabaseManager = Depends(get_db)
):
    """Отправка сообщения в чат"""
    try:
        # Сохранение сообщения в БД
        chat_message = await db.add_chat_message(
            game_id=message.game_id,
            user_id=int(message.user_id),
            message=message.message,
            is_system=message.is_system
        )

        # Подготовка данных для рассылки
        broadcast_data = {
            "type": "chat_message",
            "user_id": message.user_id,
            "username": message.username,
            "message": message.message,
            "timestamp": datetime.utcnow().isoformat(),
            "channel": message.channel,
            "game_id": message.game_id,
            "is_system": message.is_system
        }

        # Рассылка сообщения
        if message.channel == "global":
            await broadcast_to_channel("global", broadcast_data)
        elif message.channel == "game" and message.game_id:
            await broadcast_to_game_chat(message.game_id, broadcast_data)

        return JSONResponse({
            "success": True,
            "message": "Message sent",
            "message_id": chat_message.id
        })

    except Exception as e:
        logger.error(f"Error sending chat message: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/history/{game_id}")
async def get_chat_history(
        game_id: str,
        limit: int = 100,
        db: DatabaseManager = Depends(get_db)
):
    """Получение истории чата игры"""
    try:
        messages = await db.get_game_chat_messages(game_id, limit)

        formatted_messages = []
        for msg in messages:
            formatted_messages.append({
                "id": msg.id,
                "user_id": msg.user_id,
                "message": msg.message,
                "timestamp": msg.timestamp.isoformat(),
                "is_system": msg.is_system
            })

        return JSONResponse({
            "success": True,
            "messages": formatted_messages
        })

    except Exception as e:
        logger.error(f"Error getting chat history: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/global/history")
async def get_global_chat_history(
        limit: int = 100,
        db: DatabaseManager = Depends(get_db)
):
    """Получение истории глобального чата"""
    try:
        # Здесь должна быть логика получения глобального чата
        # Временная заглушка
        return JSONResponse({
            "success": True,
            "messages": []
        })

    except Exception as e:
        logger.error(f"Error getting global chat history: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.websocket("/ws/global")
async def global_chat_websocket(websocket: WebSocket):
    """WebSocket для глобального чата"""
    await manager.connect(websocket)

    try:
        # Отправка приветственного сообщения
        welcome_message = {
            "type": "system",
            "message": "Добро пожаловать в глобальный чат!",
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.send_personal_message(
            json.dumps(welcome_message),
            websocket
        )

        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            # Обработка сообщений
            if message.get("type") == "chat_message":
                broadcast_message = {
                    "type": "chat_message",
                    "user_id": message.get("user_id"),
                    "username": message.get("username"),
                    "message": message.get("message"),
                    "timestamp": datetime.utcnow().isoformat()
                }
                await manager.broadcast(json.dumps(broadcast_message))

            elif message.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"Global chat WebSocket error: {e}")
        manager.disconnect(websocket)


@router.websocket("/ws/game/{game_id}")
async def game_chat_websocket(websocket: WebSocket, game_id: str):
    """WebSocket для чата игры"""
    await websocket.accept()

    # Добавление в список подключений
    if game_id not in chat_connections["game"]:
        chat_connections["game"][game_id] = []

    chat_connections["game"][game_id].append(websocket)

    try:
        # Отправка истории чата
        welcome_message = {
            "type": "system",
            "message": f"Вы присоединились к чату игры {game_id}",
            "timestamp": datetime.utcnow().isoformat()
        }
        await websocket.send_text(json.dumps(welcome_message))

        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            # Обработка сообщений
            if message.get("type") == "chat_message":
                broadcast_message = {
                    "type": "chat_message",
                    "user_id": message.get("user_id"),
                    "username": message.get("username"),
                    "message": message.get("message"),
                    "timestamp": datetime.utcnow().isoformat(),
                    "game_id": game_id
                }

                # Рассылка всем участникам чата игры
                await broadcast_to_game_chat(game_id, broadcast_message)

            elif message.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))

    except WebSocketDisconnect:
        # Удаление отключившегося клиента
        if game_id in chat_connections["game"]:
            if websocket in chat_connections["game"][game_id]:
                chat_connections["game"][game_id].remove(websocket)
    except Exception as e:
        logger.error(f"Game chat WebSocket error: {e}")
        if game_id in chat_connections["game"]:
            if websocket in chat_connections["game"][game_id]:
                chat_connections["game"][game_id].remove(websocket)


async def broadcast_to_channel(channel: str, message: Dict):
    """Рассылка сообщения в канал"""
    if channel == "global":
        await manager.broadcast(json.dumps(message))


async def broadcast_to_game_chat(game_id: str, message: Dict):
    """Рассылка сообщения в чат игры"""
    if game_id in chat_connections["game"]:
        for websocket in chat_connections["game"][game_id]:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to game chat: {e}")


@router.post("/system")
async def send_system_message(
        message: ChatMessage,
        db: DatabaseManager = Depends(get_db)
):
    """Отправка системного сообщения"""
    try:
        message.is_system = True

        # Сохранение в БД
        chat_message = await db.add_chat_message(
            game_id=message.game_id,
            user_id=0,  # Системный пользователь
            message=message.message,
            is_system=True
        )

        # Рассылка
        broadcast_data = {
            "type": "system_message",
            "message": message.message,
            "timestamp": datetime.utcnow().isoformat(),
            "channel": message.channel,
            "game_id": message.game_id
        }

        if message.channel == "global":
            await broadcast_to_channel("global", broadcast_data)
        elif message.channel == "game" and message.game_id:
            await broadcast_to_game_chat(message.game_id, broadcast_data)

        return JSONResponse({
            "success": True,
            "message": "System message sent"
        })

    except Exception as e:
        logger.error(f"Error sending system message: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/users/online")
async def get_online_users():
    """Получение списка онлайн пользователей"""
    try:
        # Здесь должна быть логика получения онлайн пользователей
        # Временная заглушка
        online_users = []

        return JSONResponse({
            "success": True,
            "users": online_users
        })

    except Exception as e:
        logger.error(f"Error getting online users: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/private")
async def send_private_message(
        recipient_id: str,
        message: ChatMessage,
        db: DatabaseManager = Depends(get_db)
):
    """Отправка приватного сообщения"""
    try:
        # Здесь должна быть логика отправки приватных сообщений
        # Временная заглушка

        return JSONResponse({
            "success": True,
            "message": "Private message sent"
        })

    except Exception as e:
        logger.error(f"Error sending private message: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")