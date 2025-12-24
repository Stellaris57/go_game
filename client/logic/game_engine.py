import numpy as np
from typing import List, Tuple, Optional, Dict, Set
from enum import Enum
import json
from dataclasses import dataclass, asdict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class StoneColor(Enum):
    EMPTY = 0
    BLACK = 1
    WHITE = 2


class GameRules(Enum):
    JAPANESE = "japanese"
    CHINESE = "chinese"


@dataclass
class Move:
    x: int
    y: int
    color: StoneColor
    timestamp: datetime
    captured_stones: List[Tuple[int, int]] = None

    def __post_init__(self):
        if self.captured_stones is None:
            self.captured_stones = []


class Board:
    """Класс игровой доски"""

    def __init__(self, size: int = 19):
        self.size = size
        self.grid = np.zeros((size, size), dtype=int)
        self.move_history: List[Move] = []
        self.prisoners = {StoneColor.BLACK: 0, StoneColor.WHITE: 0}
        self.ko_position = None

    def place_stone(self, x: int, y: int, color: StoneColor) -> bool:
        """Размещение камня на доске"""
        if not self.is_valid_move(x, y, color):
            return False

        # Сохраняем предыдущее состояние для возможного отката
        prev_grid = self.grid.copy()
        prev_prisoners = self.prisoners.copy()

        # Размещаем камень
        self.grid[x, y] = color.value

        # Захват камней противника
        captured = self.capture_stones(x, y, color)
        self.prisoners[color] += len(captured)

        # Проверка самоубийства
        if not self.has_liberties(x, y, color):
            # Откат
            self.grid = prev_grid
            self.prisoners = prev_prisoners
            return False

        # Проверка правила ко
        if self.ko_position and (x, y) == self.ko_position:
            if self.is_ko_violation(prev_grid):
                self.grid = prev_grid
                self.prisoners = prev_prisoners
                return False

        # Обновляем позицию ко
        self.update_ko_position(captured)

        # Сохраняем ход
        move = Move(x=x, y=y, color=color,
                    timestamp=datetime.now(),
                    captured_stones=captured)
        self.move_history.append(move)

        return True

    def is_valid_move(self, x: int, y: int, color: StoneColor) -> bool:
        """Проверка допустимости хода"""
        if not (0 <= x < self.size and 0 <= y < self.size):
            return False
        if self.grid[x, y] != StoneColor.EMPTY.value:
            return False
        return True

    def has_liberties(self, x: int, y: int, color: StoneColor) -> bool:
        """Проверка наличия дыханий у группы"""
        visited = set()
        stack = [(x, y)]

        while stack:
            cx, cy = stack.pop()
            if (cx, cy) in visited:
                continue
            visited.add((cx, cy))

            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nx, ny = cx + dx, cy + dy

                if 0 <= nx < self.size and 0 <= ny < self.size:
                    if self.grid[nx, ny] == StoneColor.EMPTY.value:
                        return True
                    elif self.grid[nx, ny] == color.value and (nx, ny) not in visited:
                        stack.append((nx, ny))

        return False

    def capture_stones(self, x: int, y: int, color: StoneColor) -> List[Tuple[int, int]]:
        """Захват камней противника"""
        captured = []
        opponent_color = StoneColor.WHITE if color == StoneColor.BLACK else StoneColor.BLACK

        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            nx, ny = x + dx, y + dy

            if 0 <= nx < self.size and 0 <= ny < self.size:
                if self.grid[nx, ny] == opponent_color.value:
                    if not self.has_liberties(nx, ny, opponent_color):
                        group = self.get_group(nx, ny)
                        for stone in group:
                            self.grid[stone[0], stone[1]] = StoneColor.EMPTY.value
                            captured.append(stone)

        return captured

    def get_group(self, x: int, y: int) -> Set[Tuple[int, int]]:
        """Получение группы камней"""
        color = self.grid[x, y]
        group = set()
        stack = [(x, y)]

        while stack:
            cx, cy = stack.pop()
            if (cx, cy) in group:
                continue
            group.add((cx, cy))

            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nx, ny = cx + dx, cy + dy

                if 0 <= nx < self.size and 0 <= ny < self.size:
                    if self.grid[nx, ny] == color and (nx, ny) not in group:
                        stack.append((nx, ny))

        return group

    def is_ko_violation(self, prev_grid: np.ndarray) -> bool:
        """Проверка нарушения правила ко"""
        return np.array_equal(self.grid, prev_grid)

    def update_ko_position(self, captured_stones: List[Tuple[int, int]]):
        """Обновление позиции ко"""
        if len(captured_stones) == 1:
            self.ko_position = captured_stones[0]
        else:
            self.ko_position = None

    def calculate_score(self, rules: GameRules) -> Dict[StoneColor, float]:
        """Подсчет очков"""
        if rules == GameRules.JAPANESE:
            return self._calculate_japanese_score()
        else:
            return self._calculate_chinese_score()

    def _calculate_japanese_score(self) -> Dict[StoneColor, float]:
        """Подсчет по японским правилам"""
        territory = self._find_territory()
        scores = {
            StoneColor.BLACK: self.prisoners[StoneColor.WHITE],
            StoneColor.WHITE: self.prisoners[StoneColor.BLACK] + 6.5  # коми
        }

        for owner, cells in territory.items():
            if owner != StoneColor.EMPTY:
                scores[owner] += len(cells)

        return scores

    def _calculate_chinese_score(self) -> Dict[StoneColor, float]:
        """Подсчет по китайским правилам"""
        scores = {
            StoneColor.BLACK: 0,
            StoneColor.WHITE: 7.5  # коми
        }

        # Подсчет камней на доске
        for x in range(self.size):
            for y in range(self.size):
                stone = StoneColor(self.grid[x, y])
                if stone != StoneColor.EMPTY:
                    scores[stone] += 1

        # Подсчет территории
        territory = self._find_territory()
        for owner, cells in territory.items():
            if owner != StoneColor.EMPTY:
                scores[owner] += len(cells)

        return scores

    def _find_territory(self) -> Dict[StoneColor, Set[Tuple[int, int]]]:
        """Нахождение территории"""
        territory = {StoneColor.BLACK: set(), StoneColor.WHITE: set()}
        visited = set()

        for x in range(self.size):
            for y in range(self.size):
                if self.grid[x, y] == StoneColor.EMPTY.value and (x, y) not in visited:
                    region, borders = self._find_region(x, y, visited)
                    if len(borders) == 1:
                        owner = next(iter(borders))
                        territory[owner].update(region)

        return territory

    def _find_region(self, x: int, y: int, visited: Set) -> Tuple[Set, Set]:
        """Нахождение региона пустых клеток"""
        region = set()
        borders = set()
        stack = [(x, y)]

        while stack:
            cx, cy = stack.pop()
            if (cx, cy) in visited:
                continue
            visited.add((cx, cy))
            region.add((cx, cy))

            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nx, ny = cx + dx, cy + dy

                if 0 <= nx < self.size and 0 <= ny < self.size:
                    if self.grid[nx, ny] == StoneColor.EMPTY.value:
                        if (nx, ny) not in visited:
                            stack.append((nx, ny))
                    else:
                        borders.add(StoneColor(self.grid[nx, ny]))

        return region, borders

    def to_sgf(self) -> str:
        """Экспорт в формат SGF"""
        sgf = f"(;GM[1]FF[4]SZ[{self.size}]"

        for i, move in enumerate(self.move_history):
            player = "B" if move.color == StoneColor.BLACK else "W"
            x_char = chr(ord('a') + move.x)
            y_char = chr(ord('a') + move.y)
            sgf += f";{player}[{x_char}{y_char}]"

        sgf += ")"
        return sgf

    def from_sgf(self, sgf_string: str):
        """Импорт из формата SGF"""
        # Парсинг SGF (упрощенный)
        pass