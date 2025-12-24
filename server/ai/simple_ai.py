import random
import numpy as np
from typing import List, Tuple, Optional
from enum import Enum
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class Difficulty(Enum):
    BEGINNER = "15-20 kyu"
    INTERMEDIATE = "10-15 kyu"
    ADVANCED = "5-10 kyu"
    EXPERT = "1-5 kyu"
    MASTER = "1-9 dan"


@dataclass
class AIParameters:
    """Параметры ИИ"""
    difficulty: Difficulty
    search_depth: int
    randomness: float  # 0-1, где 0 - детерминированный, 1 - случайный
    positional_weight: float
    capture_weight: float
    territory_weight: float


class SimpleGoAI:
    """Простой ИИ для игры в Го на основе правил"""

    def __init__(self, difficulty: Difficulty = Difficulty.BEGINNER):
        self.difficulty = difficulty
        self.parameters = self._get_parameters_for_difficulty(difficulty)
        self.color = None
        self.board_size = 19

    def _get_parameters_for_difficulty(self, difficulty: Difficulty) -> AIParameters:
        """Получение параметров для уровня сложности"""
        params = {
            Difficulty.BEGINNER: AIParameters(
                difficulty=difficulty,
                search_depth=1,
                randomness=0.8,
                positional_weight=0.3,
                capture_weight=0.5,
                territory_weight=0.2
            ),
            Difficulty.INTERMEDIATE: AIParameters(
                difficulty=difficulty,
                search_depth=2,
                randomness=0.6,
                positional_weight=0.4,
                capture_weight=0.4,
                territory_weight=0.2
            ),
            Difficulty.ADVANCED: AIParameters(
                difficulty=difficulty,
                search_depth=3,
                randomness=0.4,
                positional_weight=0.5,
                capture_weight=0.3,
                territory_weight=0.2
            ),
            Difficulty.EXPERT: AIParameters(
                difficulty=difficulty,
                search_depth=4,
                randomness=0.2,
                positional_weight=0.6,
                capture_weight=0.2,
                territory_weight=0.2
            ),
            Difficulty.MASTER: AIParameters(
                difficulty=difficulty,
                search_depth=5,
                randomness=0.1,
                positional_weight=0.7,
                capture_weight=0.1,
                territory_weight=0.2
            )
        }
        return params[difficulty]

    def set_color(self, color: str):
        """Установка цвета камней ИИ"""
        self.color = color

    def set_board_size(self, size: int):
        """Установка размера доски"""
        self.board_size = size

    def get_move(self, board_state: np.ndarray, moves_history: List[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        """Получение хода от ИИ"""
        if self.color is None:
            raise ValueError("AI color not set")

        valid_moves = self._get_valid_moves(board_state)

        if not valid_moves:
            return None  # Пас

        # Оценка всех возможных ходов
        move_scores = []
        for move in valid_moves:
            score = self._evaluate_move(move, board_state, moves_history)
            move_scores.append((move, score))

        # Добавление случайности в соответствии с уровнем сложности
        if random.random() < self.parameters.randomness:
            # Случайный ход из лучших
            move_scores.sort(key=lambda x: x[1], reverse=True)
            top_moves = move_scores[:max(3, len(move_scores) // 4)]
            if top_moves:
                return random.choice(top_moves)[0]

        # Выбор лучшего хода
        best_move = max(move_scores, key=lambda x: x[1])[0]
        return best_move

    def _get_valid_moves(self, board_state: np.ndarray) -> List[Tuple[int, int]]:
        """Получение списка допустимых ходов"""
        valid_moves = []
        for i in range(self.board_size):
            for j in range(self.board_size):
                if board_state[i, j] == 0:  # Пустая клетка
                    valid_moves.append((i, j))
        return valid_moves

    def _evaluate_move(self, move: Tuple[int, int], board_state: np.ndarray,
                       moves_history: List[Tuple[int, int]]) -> float:
        """Оценка хода"""
        score = 0.0

        # Оценка позиции
        score += self._evaluate_position(move) * self.parameters.positional_weight

        # Оценка захвата
        capture_score = self._evaluate_capture_potential(move, board_state)
        score += capture_score * self.parameters.capture_weight

        # Оценка территории
        territory_score = self._evaluate_territory_potential(move, board_state)
        score += territory_score * self.parameters.territory_weight

        # Избегание повторения позиций
        if self._would_repeat_position(move, moves_history):
            score -= 100

        return score

    def _evaluate_position(self, move: Tuple[int, int]) -> float:
        """Оценка позиционной ценности хода"""
        x, y = move

        # Предпочтение центральным и угловым точкам на разных этапах игры
        center_distance = ((x - self.board_size / 2) ** 2 + (y - self.board_size / 2) ** 2) ** 0.5
        max_distance = ((self.board_size / 2) ** 2 * 2) ** 0.5

        # Нормализация расстояния
        normalized_distance = center_distance / max_distance

        # На ранних этапах предпочтительнее углы и стороны
        # На поздних - центр
        return 1.0 - normalized_distance

    def _evaluate_capture_potential(self, move: Tuple[int, int], board_state: np.ndarray) -> float:
        """Оценка потенциала захвата"""
        x, y = move

        # Проверка соседних камней противника
        opponent_color = 1 if self.color == 2 else 2
        capture_score = 0.0

        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.board_size and 0 <= ny < self.board_size:
                if board_state[nx, ny] == opponent_color:
                    # Проверка количества дыханий у группы противника
                    liberties = self._count_liberties(nx, ny, board_state)
                    if liberties == 1:
                        capture_score += 1.0

        return capture_score

    def _evaluate_territory_potential(self, move: Tuple[int, int], board_state: np.ndarray) -> float:
        """Оценка территориального потенциала"""
        # Упрощенная оценка территории
        # В реальности нужна более сложная логика
        return 0.5

    def _would_repeat_position(self, move: Tuple[int, int],
                               moves_history: List[Tuple[int, int]]) -> bool:
        """Проверка на повторение позиции (правило ко)"""
        if len(moves_history) < 2:
            return False

        # Проверяем, не повторяется ли текущая позиция с двумя ходами назад
        # Упрощенная проверка
        return False

    def _count_liberties(self, x: int, y: int, board_state: np.ndarray) -> int:
        """Подсчет дыханий у группы"""
        color = board_state[x, y]
        visited = set()
        stack = [(x, y)]
        liberties = set()

        while stack:
            cx, cy = stack.pop()
            if (cx, cy) in visited:
                continue
            visited.add((cx, cy))

            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < self.board_size and 0 <= ny < self.board_size:
                    if board_state[nx, ny] == 0:
                        liberties.add((nx, ny))
                    elif board_state[nx, ny] == color and (nx, ny) not in visited:
                        stack.append((nx, ny))

        return len(liberties)