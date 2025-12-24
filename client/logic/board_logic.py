"""
Дополнительная логика для работы с игровой доской
"""

import numpy as np
from typing import List, Tuple, Optional, Set
from enum import Enum


class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


class BoardAnalyzer:
    """Анализатор игровой доски"""

    @staticmethod
    def find_groups(board_state: np.ndarray) -> List[Set[Tuple[int, int]]]:
        """Поиск всех групп камней на доске"""
        size = board_state.shape[0]
        visited = set()
        groups = []

        for i in range(size):
            for j in range(size):
                if board_state[i, j] != 0 and (i, j) not in visited:
                    group = BoardAnalyzer._find_group(board_state, i, j, visited)
                    if group:
                        groups.append(group)

        return groups

    @staticmethod
    def _find_group(board_state, x, y, visited) -> Set[Tuple[int, int]]:
        """Поиск конкретной группы камней"""
        color = board_state[x, y]
        group = set()
        stack = [(x, y)]

        while stack:
            cx, cy = stack.pop()
            if (cx, cy) in visited:
                continue

            visited.add((cx, cy))
            group.add((cx, cy))

            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nx, ny = cx + dx, cy + dy
                if (0 <= nx < board_state.shape[0] and
                        0 <= ny < board_state.shape[1] and
                        board_state[nx, ny] == color and
                        (nx, ny) not in visited):
                    stack.append((nx, ny))

        return group

    @staticmethod
    def count_liberties(board_state: np.ndarray, group: Set[Tuple[int, int]]) -> int:
        """Подсчет дыханий группы"""
        liberties = set()
        size = board_state.shape[0]

        for x, y in group:
            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nx, ny = x + dx, y + dy
                if (0 <= nx < size and 0 <= ny < size and
                        board_state[nx, ny] == 0):
                    liberties.add((nx, ny))

        return len(liberties)

    @staticmethod
    def find_eye_positions(board_state: np.ndarray, color: int) -> List[Tuple[int, int]]:
        """Поиск глаз (пустых пересечений, окруженных камнями одного цвета)"""
        size = board_state.shape[0]
        eyes = []

        for i in range(size):
            for j in range(size):
                if board_state[i, j] == 0 and BoardAnalyzer._is_eye(board_state, i, j, color):
                    eyes.append((i, j))

        return eyes

    @staticmethod
    def _is_eye(board_state, x, y, color) -> bool:
        """Проверка, является ли позиция глазом"""
        size = board_state.shape[0]

        # Проверяем диагональные точки (для настоящих глаз)
        diagonals = [(x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)]
        for dx, dy in diagonals:
            if (0 <= dx < size and 0 <= dy < size and
                    board_state[dx, dy] != color):
                return False

        # Проверяем соседние точки
        neighbors = [(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)]
        for nx, ny in neighbors:
            if not (0 <= nx < size and 0 <= ny < size):
                return False  # Глаз не может быть у края (кроме одноглазья)
            if board_state[nx, ny] != color:
                return False

        return True

    @staticmethod
    def calculate_influence(board_state: np.ndarray, color: int) -> np.ndarray:
        """Расчет влияния камней на доске"""
        size = board_state.shape[0]
        influence = np.zeros((size, size), dtype=float)

        # Начальное влияние от камней
        for i in range(size):
            for j in range(size):
                if board_state[i, j] == color:
                    influence[i, j] = 1.0
                elif board_state[i, j] != 0:
                    influence[i, j] = -1.0

        # Распространение влияния
        for _ in range(3):  # 3 итерации
            new_influence = influence.copy()
            for i in range(size):
                for j in range(size):
                    if board_state[i, j] == 0:
                        # Суммируем влияние соседей
                        total = 0.0
                        count = 0
                        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                            ni, nj = i + dx, j + dy
                            if 0 <= ni < size and 0 <= nj < size:
                                total += influence[ni, nj]
                                count += 1
                        if count > 0:
                            new_influence[i, j] = total / count
            influence = new_influence

        return influence

    @staticmethod
    def suggest_moves(board_state: np.ndarray, color: int,
                      num_suggestions: int = 5) -> List[Tuple[int, int, float]]:
        """Предложение лучших ходов"""
        size = board_state.shape[0]
        moves = []

        for i in range(size):
            for j in range(size):
                if board_state[i, j] == 0:
                    # Оценка хода
                    score = BoardAnalyzer._evaluate_move_score(board_state, i, j, color)
                    moves.append((i, j, score))

        # Сортировка по оценке
        moves.sort(key=lambda x: x[2], reverse=True)
        return moves[:num_suggestions]

    @staticmethod
    def _evaluate_move_score(board_state, x, y, color) -> float:
        """Оценка хода"""
        score = 0.0

        # 1. Расстояние до края (предпочтение центру)
        size = board_state.shape[0]
        center = size / 2
        distance_to_center = abs(x - center) + abs(y - center)
        score += (size - distance_to_center) / size

        # 2. Влияние на соседние камни
        opponent_color = 3 - color  # 1->2, 2->1

        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < size and 0 <= ny < size:
                if board_state[nx, ny] == opponent_color:
                    # Попытка захвата
                    group = BoardAnalyzer._find_group(board_state, nx, ny, set())
                    liberties = BoardAnalyzer.count_liberties(board_state, group)
                    if liberties == 1:
                        score += 10.0  # Очень хороший ход - захват
                elif board_state[nx, ny] == color:
                    # Укрепление своей группы
                    score += 1.0

        # 3. Создание глаз
        if BoardAnalyzer._would_create_eye(board_state, x, y, color):
            score += 5.0

        # 4. Избегание самоубийства
        if BoardAnalyzer._would_be_suicide(board_state, x, y, color):
            score -= 100.0

        return score

    @staticmethod
    def _would_create_eye(board_state, x, y, color) -> bool:
        """Проверка, создает ли ход глаз"""
        # Временная заглушка
        return False

    @staticmethod
    def _would_be_suicide(board_state, x, y, color) -> bool:
        """Проверка, является ли ход самоубийством"""
        # Временная заглушка - должна быть реальная логика
        return False


class TerritoryCalculator:
    """Калькулятор территории"""

    @staticmethod
    def calculate_territory(board_state: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Расчет территории для черных и белых"""
        size = board_state.shape[0]
        black_territory = np.zeros((size, size), dtype=bool)
        white_territory = np.zeros((size, size), dtype=bool)
        neutral = np.zeros((size, size), dtype=bool)

        visited = set()

        for i in range(size):
            for j in range(size):
                if board_state[i, j] == 0 and (i, j) not in visited:
                    region, borders = TerritoryCalculator._find_empty_region(
                        board_state, i, j, visited
                    )

                    if len(borders) == 1:
                        # Территория одного цвета
                        border_color = next(iter(borders))
                        if border_color == 1:
                            for x, y in region:
                                black_territory[x, y] = True
                        else:
                            for x, y in region:
                                white_territory[x, y] = True
                    else:
                        # Нейтральная территория
                        for x, y in region:
                            neutral[x, y] = True

        return black_territory, white_territory

    @staticmethod
    def _find_empty_region(board_state, x, y, visited):
        """Поиск региона пустых клеток"""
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
                if 0 <= nx < board_state.shape[0] and 0 <= ny < board_state.shape[1]:
                    if board_state[nx, ny] == 0 and (nx, ny) not in visited:
                        stack.append((nx, ny))
                    elif board_state[nx, ny] != 0:
                        borders.add(board_state[nx, ny])

        return region, borders


class PatternMatcher:
    """Сопоставление шаблонов на доске"""

    # Паттерны для цумэ-го (задачи на жизнь и смерть)
    PATTERNS = {
        "nakade": [
            [(0, 0), (1, 0), (0, 1)],  # Треугольник
            [(0, 0), (1, 0), (1, 1), (0, 1)],  # Квадрат 2x2
            [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1)],  # Более сложные формы
        ],
        "semeai": [
            # Паттерны для борьбы групп
        ],
        "tesuji": [
            # Тактические приемы
        ]
    }

    @staticmethod
    def find_patterns(board_state: np.ndarray, pattern_type: str) -> List[Tuple[int, int]]:
        """Поиск паттернов на доске"""
        patterns = PatternMatcher.PATTERNS.get(pattern_type, [])
        matches = []

        size = board_state.shape[0]
        for pattern in patterns:
            for i in range(size):
                for j in range(size):
                    if PatternMatcher._matches_pattern(board_state, pattern, i, j):
                        matches.append((i, j))

        return matches

    @staticmethod
    def _matches_pattern(board_state, pattern, start_x, start_y) -> bool:
        """Проверка совпадения паттерна"""
        size = board_state.shape[0]

        for dx, dy in pattern:
            x, y = start_x + dx, start_y + dy
            if not (0 <= x < size and 0 <= y < size):
                return False

            # Здесь должна быть логика проверки камней
            # Временная заглушка
            pass

        return True