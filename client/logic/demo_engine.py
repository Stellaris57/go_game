"""
Демонстрационный игровой движок для Го
"""

import numpy as np
from enum import Enum
import random


class StoneColor(Enum):
    BLACK = 1
    WHITE = 2


class DemoBoard:
    """Демонстрационная доска для Го"""

    def __init__(self, size=19):
        self.size = size
        self.grid = np.zeros((size, size), dtype=int)  # 0-пусто, 1-черный, 2-белый
        self.last_move = None
        self.move_history = []
        self.current_player = StoneColor.BLACK

    def reset(self):
        """Сброс доски"""
        self.grid = np.zeros((self.size, self.size), dtype=int)
        self.last_move = None
        self.move_history = []
        self.current_player = StoneColor.BLACK

    def place_stone(self, x, y, color):
        """Размещение камня на доске"""
        if not (0 <= x < self.size and 0 <= y < self.size):
            return False

        if self.grid[x, y] != 0:
            return False

        self.grid[x, y] = color.value
        self.last_move = (x, y)
        self.move_history.append((x, y, color))

        # Переключаем игрока
        self.current_player = StoneColor.WHITE if color == StoneColor.BLACK else StoneColor.BLACK
        return True

    def get_ai_move(self):
        """Получение хода от ИИ (случайный ход)"""
        empty_cells = []
        for i in range(self.size):
            for j in range(self.size):
                if self.grid[i, j] == 0:
                    empty_cells.append((i, j))

        if not empty_cells:
            return None  # Пас

        # Простой ИИ: предпочитает центр и края
        center = self.size // 2

        # В начале игры предпочитаем центр
        if len(self.move_history) < 10:
            # Ищем клетки ближе к центру
            center_cells = []
            for cell in empty_cells:
                x, y = cell
                if abs(x - center) <= 3 and abs(y - center) <= 3:
                    center_cells.append(cell)

            if center_cells:
                return random.choice(center_cells)

        # Иначе случайный ход
        return random.choice(empty_cells)

    def make_ai_move(self):
        """Сделать ход ИИ"""
        move = self.get_ai_move()
        if move is None:
            return False

        x, y = move
        return self.place_stone(x, y, self.current_player)

    def get_board_state(self):
        """Получить текущее состояние доски"""
        return self.grid.copy()

    def get_stone_at(self, x, y):
        """Получить камень в позиции"""
        if 0 <= x < self.size and 0 <= y < self.size:
            return self.grid[x, y]
        return 0