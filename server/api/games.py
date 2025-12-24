"""
API endpoints для управления играми
"""

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import JSONResponse
from typing import List, Dict, Optional
from datetime import datetime
import uuid
import json
import logging
import sys
import os
from pydantic import BaseModel, validator

# Добавляем путь к корню проекта для импортов
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Теперь импортируем напрямую
from database.db_manager import DatabaseManager

router = APIRouter()
logger = logging.getLogger(__name__)


class GameCreateRequest(BaseModel):
    """Модель запроса на создание игры"""
    board_size: int = 19
    rules: str = "japanese"
    handicap: int = 0
    komi: float = 6.5
    main_time: int = 1800
    byo_yomi_periods: int = 5
    byo_yomi_time: int = 30
    is_public: bool = True
    game_type: str = "vs_human"
    opponent_id: Optional[str] = None

    @validator('board_size')
    def validate_board_size(cls, v):
        if v not in [9, 13, 19]:
            raise ValueError('Board size must be 9, 13 or 19')
        return v

    @validator('rules')
    def validate_rules(cls, v):
        if v not in ['japanese', 'chinese']:
            raise ValueError('Rules must be "japanese" or "chinese"')
        return v

    @validator('handicap')
    def validate_handicap(cls, v):
        if not 0 <= v <= 9:
            raise ValueError('Handicap must be between 0 and 9')
        return v


class GameMoveRequest(BaseModel):
    """Модель запроса на выполнение хода"""
    x: int
    y: int
    color: str
    timestamp: str

    @validator('color')
    def validate_color(cls, v):
        if v not in ['black', 'white']:
            raise ValueError('Color must be "black" or "white"')
        return v


class GameResultRequest(BaseModel):
    """Модель запроса на сохранение результата"""
    result: str
    score_black: float
    score_white: float
    winner_id: Optional[int] = None


# Активные игровые комнаты
active_games: Dict[str, Dict] = {}
game_connections: Dict[str, List[WebSocket]] = {}


# Определяем функцию get_db прямо здесь
async def get_db() -> DatabaseManager:
    """Зависимость для получения экземпляра DatabaseManager"""
    db = DatabaseManager()
    try:
        yield db
    finally:
        await db.close()


@router.post("/create")
async def create_game(
        request: GameCreateRequest,
        player_id: int,
        db: DatabaseManager = Depends(get_db)
):
    """Создание новой игры"""
    try:
        game_id = str(uuid.uuid4())

        game_data = {
            "id": game_id,
            "board_size": request.board_size,
            "rules": request.rules,
            "handicap": request.handicap,
            "komi": request.komi,
            "main_time": request.main_time,
            "byo_yomi_periods": request.byo_yomi_periods,
            "byo_yomi_time": request.byo_yomi_time,
            "black_player_id": player_id,
            "white_player_id": None,
            "current_turn": "black",
            "moves": [],
            "game_state": "waiting",
            "is_public": request.is_public,
            "created_at": datetime.utcnow()
        }

        # Создание игры в БД
        game = await db.create_game(game_data)

        # Добавление в активные игры
        active_games[game_id] = {
            **game_data,
            "players": {
                "black": player_id,
                "white": None
            },
            "spectators": [],
            "chat_messages": [],
            "last_activity": datetime.utcnow()
        }

        game_connections[game_id] = []

        logger.info(f"Game {game_id} created by player {player_id}")

        return JSONResponse({
            "success": True,
            "game_id": game_id,
            "message": "Game created successfully"
        })

    except Exception as e:
        logger.error(f"Error creating game: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{game_id}/join")
async def join_game(
        game_id: str,
        player_id: int,
        db: DatabaseManager = Depends(get_db)
):
    """Присоединение к игре"""
    try:
        if game_id not in active_games:
            raise HTTPException(status_code=404, detail="Game not found")

        game = active_games[game_id]

        if game["white_player_id"] is not None:
            raise HTTPException(status_code=400, detail="Game is full")

        # Обновление игры в БД
        await db.update_game_state(
            game_id,
            "active",
            current_turn="black"
        )

        # Обновление в активных играх
        game["white_player_id"] = player_id
        game["players"]["white"] = player_id
        game["game_state"] = "active"
        game["started_at"] = datetime.utcnow()

        logger.info(f"Player {player_id} joined game {game_id}")

        # Уведомление всех подключенных клиентов
        await broadcast_game_update(game_id, {
            "type": "player_joined",
            "player_id": player_id,
            "game_state": "active"
        })

        return JSONResponse({
            "success": True,
            "message": "Joined game successfully"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error joining game: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{game_id}/move")
async def make_move(
        game_id: str,
        move: GameMoveRequest,
        player_id: int,
        db: DatabaseManager = Depends(get_db)
):
    """Выполнение хода в игре"""
    try:
        if game_id not in active_games:
            raise HTTPException(status_code=404, detail="Game not found")

        game = active_games[game_id]

        # Проверка, что игра активна
        if game["game_state"] != "active":
            raise HTTPException(status_code=400, detail="Game is not active")

        # Проверка правильности хода
        current_color = game["current_turn"]
        if current_color != move.color:
            raise HTTPException(status_code=400, detail="Not your turn")

        # Проверка, что игрок имеет право ходить этим цветом
        if (move.color == "black" and game["black_player_id"] != player_id or
                move.color == "white" and game["white_player_id"] != player_id):
            raise HTTPException(status_code=403, detail="Wrong color")

        # Добавление хода
        move_data = {
            "x": move.x,
            "y": move.y,
            "color": move.color,
            "timestamp": move.timestamp,
            "player_id": player_id
        }

        game["moves"].append(move_data)

        # Обновление текущего хода
        next_color = "white" if move.color == "black" else "black"
        game["current_turn"] = next_color
        game["last_activity"] = datetime.utcnow()

        # Обновление в БД
        await db.update_game_moves(game_id, game["moves"])
        await db.update_game_state(game_id, "active", next_color)

        logger.info(f"Move made in game {game_id}: {move.color} at ({move.x}, {move.y})")

        # Рассылка хода всем подключенным клиентам
        await broadcast_game_update(game_id, {
            "type": "move_made",
            "move": move_data,
            "current_turn": next_color
        })

        return JSONResponse({
            "success": True,
            "message": "Move accepted"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error making move: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{game_id}/resign")
async def resign_game(
        game_id: str,
        player_id: int,
        db: DatabaseManager = Depends(get_db)
):
    """Сдача в игре"""
    try:
        if game_id not in active_games:
            raise HTTPException(status_code=404, detail="Game not found")

        game = active_games[game_id]

        # Определение победителя
        winner_id = None
        if player_id == game["black_player_id"]:
            winner_id = game["white_player_id"]
        else:
            winner_id = game["black_player_id"]

        # Сохранение результата
        result_data = {
            "result": "resignation",
            "winner_id": winner_id,
            "score_black": 0,
            "score_white": 0
        }

        await db.save_game_result(game_id, **result_data)

        # Обновление состояния игры
        game["game_state"] = "finished"
        game["ended_at"] = datetime.utcnow()
        game["result"] = "resignation"
        game["winner_id"] = winner_id

        logger.info(f"Game {game_id} resigned by player {player_id}")

        # Рассылка уведомления
        await broadcast_game_update(game_id, {
            "type": "game_ended",
            "result": "resignation",
            "winner_id": winner_id,
            "message": f"Player {player_id} resigned"
        })

        return JSONResponse({
            "success": True,
            "message": "Game resigned"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resigning game: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/active")
async def get_active_games():
    """Получение списка активных игр"""
    try:
        games = []
        for game_id, game in active_games.items():
            if game["game_state"] == "waiting" and game["is_public"]:
                games.append({
                    "id": game_id,
                    "board_size": game["board_size"],
                    "rules": game["rules"],
                    "handicap": game["handicap"],
                    "black_player": game["black_player_id"],
                    "created_at": game["created_at"].isoformat()
                })

        return JSONResponse({
            "success": True,
            "games": games
        })

    except Exception as e:
        logger.error(f"Error getting active games: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{game_id}/state")
async def get_game_state(game_id: str):
    """Получение состояния игры"""
    try:
        if game_id not in active_games:
            raise HTTPException(status_code=404, detail="Game not found")

        game = active_games[game_id]

        return JSONResponse({
            "success": True,
            "game": {
                "id": game_id,
                "board_size": game["board_size"],
                "rules": game["rules"],
                "handicap": game["handicap"],
                "komi": game["komi"],
                "black_player": game["black_player_id"],
                "white_player": game["white_player_id"],
                "current_turn": game["current_turn"],
                "moves": game["moves"],
                "game_state": game["game_state"],
                "created_at": game["created_at"].isoformat(),
                "started_at": game.get("started_at", ""),
                "ended_at": game.get("ended_at", "")
            }
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting game state: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.websocket("/ws/{game_id}")
async def game_websocket(websocket: WebSocket, game_id: str):
    """WebSocket для обновлений игры в реальном времени"""
    await websocket.accept()

    if game_id not in game_connections:
        game_connections[game_id] = []

    game_connections[game_id].append(websocket)

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            # Обработка различных типов сообщений
            message_type = message.get("type")

            if message_type == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))

            elif message_type == "chat_message":
                # Добавление сообщения в чат
                if game_id in active_games:
                    active_games[game_id]["chat_messages"].append({
                        "player_id": message.get("player_id"),
                        "message": message.get("message"),
                        "timestamp": datetime.utcnow().isoformat()
                    })

                    # Рассылка сообщения
                    await broadcast_to_game(game_id, {
                        "type": "chat_message",
                        "player_id": message.get("player_id"),
                        "message": message.get("message"),
                        "timestamp": datetime.utcnow().isoformat()
                    })

    except WebSocketDisconnect:
        # Удаление отключившегося клиента
        if game_id in game_connections:
            if websocket in game_connections[game_id]:
                game_connections[game_id].remove(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


async def broadcast_game_update(game_id: str, message: Dict):
    """Рассылка обновления игры всем подключенным клиентам"""
    if game_id in game_connections:
        for websocket in game_connections[game_id]:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")


async def broadcast_to_game(game_id: str, message: Dict):
    """Псевдоним для совместимости"""
    await broadcast_game_update(game_id, message)


@router.post("/{game_id}/pass")
async def pass_turn(
        game_id: str,
        player_id: int,
        db: DatabaseManager = Depends(get_db)
):
    """Пас в игре"""
    try:
        if game_id not in active_games:
            raise HTTPException(status_code=404, detail="Game not found")

        game = active_games[game_id]

        # Проверка, что игрок имеет право ходить
        current_color = game["current_turn"]
        if (current_color == "black" and game["black_player_id"] != player_id or
                current_color == "white" and game["white_player_id"] != player_id):
            raise HTTPException(status_code=403, detail="Not your turn")

        # Добавление паса как хода
        move_data = {
            "x": -1,
            "y": -1,
            "color": current_color,
            "timestamp": datetime.utcnow().isoformat(),
            "player_id": player_id,
            "is_pass": True
        }

        game["moves"].append(move_data)

        # Проверка на два паса подряд (конец игры)
        if len(game["moves"]) >= 2:
            last_moves = game["moves"][-2:]
            if all(move.get("is_pass", False) for move in last_moves):
                # Оба игрока сделали пас - конец игры
                game["game_state"] = "finished"
                game["ended_at"] = datetime.utcnow()

                # Здесь должен быть подсчет очков
                # Временная заглушка
                game["result"] = "both_passed"

                await db.update_game_state(game_id, "finished")
                await db.save_game_result(game_id, result="both_passed")

                await broadcast_game_update(game_id, {
                    "type": "game_ended",
                    "result": "both_passed",
                    "message": "Both players passed"
                })

                return JSONResponse({
                    "success": True,
                    "message": "Game ended (both players passed)"
                })

        # Обновление текущего хода
        next_color = "white" if current_color == "black" else "black"
        game["current_turn"] = next_color
        game["last_activity"] = datetime.utcnow()

        await db.update_game_moves(game_id, game["moves"])
        await db.update_game_state(game_id, "active", next_color)

        await broadcast_game_update(game_id, {
            "type": "player_passed",
            "player_id": player_id,
            "current_turn": next_color
        })

        return JSONResponse({
            "success": True,
            "message": "Pass accepted"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error passing: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{game_id}/score")
async def submit_score(
        game_id: str,
        result: GameResultRequest,
        player_id: int,
        db: DatabaseManager = Depends(get_db)
):
    """Отправка результата подсчета очков"""
    try:
        if game_id not in active_games:
            raise HTTPException(status_code=404, detail="Game not found")

        game = active_games[game_id]

        # Проверка, что игрок участвует в игре
        if (player_id != game["black_player_id"] and
                player_id != game["white_player_id"]):
            raise HTTPException(status_code=403, detail="Not a player")

        # Сохранение результата
        await db.save_game_result(game_id, **result.dict())

        # Обновление состояния игры
        game["game_state"] = "finished"
        game["ended_at"] = datetime.utcnow()
        game["result"] = result.result
        game["score_black"] = result.score_black
        game["score_white"] = result.score_white
        game["winner_id"] = result.winner_id

        # Рассылка уведомления
        await broadcast_game_update(game_id, {
            "type": "score_submitted",
            "result": result.result,
            "score_black": result.score_black,
            "score_white": result.score_white,
            "winner_id": result.winner_id
        })

        return JSONResponse({
            "success": True,
            "message": "Score submitted"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting score: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")