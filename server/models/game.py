"""
Модель игры
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, JSON, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from typing import Optional, List, Dict, Any

Base = declarative_base()


class Game(Base):
    """Модель игры в Го"""

    __tablename__ = "games"

    # Основная информация
    id = Column(String(50), primary_key=True, index=True)
    title = Column(String(100), nullable=True)

    # Настройки игры
    board_size = Column(Integer, default=19)
    rules = Column(String(20), default="japanese")  # japanese, chinese, aga
    handicap = Column(Integer, default=0)
    komi = Column(Float, default=6.5)

    # Таймеры
    main_time = Column(Integer, default=1800)  # в секундах
    byo_yomi_periods = Column(Integer, default=5)
    byo_yomi_time = Column(Integer, default=30)

    # Игроки
    black_player_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    white_player_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Цвета могут быть заданы по-разному для турниров
    black_display_name = Column(String(50), nullable=True)
    white_display_name = Column(String(50), nullable=True)

    # Отношения
    black_player = relationship("User", foreign_keys=[black_player_id], back_populates="games_as_black")
    white_player = relationship("User", foreign_keys=[white_player_id], back_populates="games_as_white")

    # Ходы
    moves = Column(JSON, default=[])  # Список ходов в формате JSON
    current_move_number = Column(Integer, default=0)
    current_turn = Column(String(10), default="black")  # black, white

    # Пленные камни
    prisoners_black = Column(Integer, default=0)
    prisoners_white = Column(Integer, default=0)

    # Состояние игры
    game_state = Column(String(20), default="waiting")  # waiting, active, paused, finished, aborted
    game_type = Column(String(20), default="ranked")  # ranked, friendly, tournament, teaching

    # Результат
    result = Column(String(50), nullable=True)  # Например: "B+3.5", "W+Resign", "Draw"
    score_black = Column(Float, nullable=True)
    score_white = Column(Float, nullable=True)
    winner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    winner_color = Column(String(10), nullable=True)  # black, white

    # Анализ
    sgf_data = Column(Text, nullable=True)
    analysis_data = Column(JSON, nullable=True)  # Данные анализа (оценка позиций и т.д.)
    game_phase = Column(String(20), nullable=True)  # opening, middle, endgame

    # Метаданные
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    last_move_at = Column(DateTime, nullable=True)

    # Видимость
    is_public = Column(Boolean, default=True)
    is_rated = Column(Boolean, default=True)
    password = Column(String(100), nullable=True)  # Для приватных игр

    # Наблюдатели
    spectator_count = Column(Integer, default=0)
    max_spectators = Column(Integer, default=10)

    # Флаги
    allow_undo = Column(Boolean, default=True)
    allow_analysis = Column(Boolean, default=True)
    allow_chat = Column(Boolean, default=True)
    auto_save = Column(Boolean, default=True)

    # Турнирные настройки
    tournament_id = Column(Integer, ForeignKey("tournaments.id"), nullable=True)
    round_number = Column(Integer, nullable=True)

    # Системные
    version = Column(Integer, default=1)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self, include_moves: bool = False, include_sgf: bool = False) -> dict:
        """Преобразование в словарь"""
        data = {
            "id": self.id,
            "title": self.title,

            # Настройки
            "board_size": self.board_size,
            "rules": self.rules,
            "handicap": self.handicap,
            "komi": self.komi,

            # Таймеры
            "main_time": self.main_time,
            "byo_yomi_periods": self.byo_yomi_periods,
            "byo_yomi_time": self.byo_yomi_time,

            # Игроки
            "black_player_id": self.black_player_id,
            "white_player_id": self.white_player_id,
            "black_display_name": self.black_display_name,
            "white_display_name": self.white_display_name,

            # Состояние игры
            "current_move_number": self.current_move_number,
            "current_turn": self.current_turn,
            "prisoners_black": self.prisoners_black,
            "prisoners_white": self.prisoners_white,
            "game_state": self.game_state,
            "game_type": self.game_type,

            # Результат
            "result": self.result,
            "score_black": self.score_black,
            "score_white": self.score_white,
            "winner_id": self.winner_id,
            "winner_color": self.winner_color,

            # Анализ
            "game_phase": self.game_phase,

            # Метаданные
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "last_move_at": self.last_move_at.isoformat() if self.last_move_at else None,

            # Видимость
            "is_public": self.is_public,
            "is_rated": self.is_rated,

            # Наблюдатели
            "spectator_count": self.spectator_count,
            "max_spectators": self.max_spectators,

            # Флаги
            "allow_undo": self.allow_undo,
            "allow_analysis": self.allow_analysis,
            "allow_chat": self.allow_chat,
            "auto_save": self.auto_save,

            # Турнирные
            "tournament_id": self.tournament_id,
            "round_number": self.round_number,

            # Системные
            "version": self.version,
            "updated_at": self.updated_at.isoformat()
        }

        if include_moves:
            data["moves"] = self.moves

        if include_sgf:
            data["sgf_data"] = self.sgf_data

        # Информация об игроках (если есть отношения)
        if hasattr(self, 'black_player') and self.black_player:
            data["black_player"] = self.black_player.to_dict()

        if hasattr(self, 'white_player') and self.white_player:
            data["white_player"] = self.white_player.to_dict()

        return data

    def add_move(self, move_data: Dict[str, Any]):
        """Добавление хода в игру"""
        if not self.moves:
            self.moves = []

        move_data["number"] = len(self.moves) + 1
        move_data["timestamp"] = datetime.utcnow().isoformat()

        self.moves.append(move_data)
        self.current_move_number = len(self.moves)
        self.last_move_at = datetime.utcnow()

        # Переключение хода
        self.current_turn = "white" if self.current_turn == "black" else "black"

        # Обновление пленных камней
        if "captured" in move_data:
            if move_data["color"] == "black":
                self.prisoners_black += len(move_data["captured"])
            else:
                self.prisoners_white += len(move_data["captured"])

        # Обновление версии
        self.version += 1

    def undo_last_move(self) -> Optional[Dict[str, Any]]:
        """Отмена последнего хода"""
        if not self.moves or len(self.moves) == 0:
            return None

        last_move = self.moves.pop()
        self.current_move_number = len(self.moves)

        # Возврат хода
        self.current_turn = last_move["color"]

        # Возврат пленных камней
        if "captured" in last_move:
            if last_move["color"] == "black":
                self.prisoners_black -= len(last_move["captured"])
            else:
                self.prisoners_white -= len(last_move["captured"])

        # Обновление версии
        self.version += 1

        return last_move

    def get_current_board_state(self) -> Dict[str, Any]:
        """Получение текущего состояния доски"""
        # Здесь должна быть логика восстановления состояния доски из ходов
        # Временная заглушка
        return {
            "board_size": self.board_size,
            "moves": self.moves,
            "current_turn": self.current_turn,
            "prisoners": {
                "black": self.prisoners_black,
                "white": self.prisoners_white
            }
        }

    def calculate_score(self) -> Dict[str, Any]:
        """Подсчет очков"""
        # Здесь должна быть логика подсчета очков
        # Временная заглушка
        return {
            "black": self.score_black or 0,
            "white": self.score_white or 0,
            "result": self.result
        }

    def set_result(self, result: str, scores: Dict[str, float],
                   winner_id: Optional[int] = None):
        """Установка результата игры"""
        self.result = result
        self.score_black = scores.get("black", 0)
        self.score_white = scores.get("white", 0)
        self.ended_at = datetime.utcnow()
        self.game_state = "finished"

        if winner_id:
            self.winner_id = winner_id
            self.winner_color = "black" if winner_id == self.black_player_id else "white"

        # Генерация SGF
        self.generate_sgf()

    def generate_sgf(self):
        """Генерация SGF данных игры"""
        # Здесь должна быть логика генерации SGF
        # Временная заглушка
        self.sgf_data = f"(;GM[1]FF[4]SZ[{self.board_size}]KM[{self.komi}]HA[{self.handicap}]RE[{self.result}])"

    def get_time_control(self) -> Dict[str, Any]:
        """Получение настроек контроля времени"""
        return {
            "main_time": self.main_time,
            "byo_yomi_periods": self.byo_yomi_periods,
            "byo_yomi_time": self.byo_yomi_time
        }

    def can_undo(self, user_id: int) -> bool:
        """Может ли пользователь отменить ход"""
        if not self.allow_undo:
            return False

        # Только игроки могут отменять свои ходы
        if user_id not in [self.black_player_id, self.white_player_id]:
            return False

        # Нельзя отменить первый ход
        if len(self.moves) <= 1:
            return False

        return True

    def is_player(self, user_id: int) -> bool:
        """Является ли пользователь игроком"""
        return user_id in [self.black_player_id, self.white_player_id]

    def get_player_color(self, user_id: int) -> Optional[str]:
        """Получение цвета игрока"""
        if user_id == self.black_player_id:
            return "black"
        elif user_id == self.white_player_id:
            return "white"
        return None

    def get_opponent_id(self, user_id: int) -> Optional[int]:
        """Получение ID противника"""
        if user_id == self.black_player_id:
            return self.white_player_id
        elif user_id == self.white_player_id:
            return self.black_player_id
        return None

    def get_game_duration(self) -> Optional[int]:
        """Получение продолжительности игры в секундах"""
        if self.started_at and self.ended_at:
            return int((self.ended_at - self.started_at).total_seconds())
        return None