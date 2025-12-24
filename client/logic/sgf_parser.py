"""
Парсер формата SGF (Smart Game Format) для игры Го
"""

import re
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class SGFNode:
    """Узел SGF дерева"""

    def __init__(self, properties=None):
        self.properties = properties or {}
        self.children = []
        self.parent = None

    def add_child(self, child):
        """Добавление дочернего узла"""
        child.parent = self
        self.children.append(child)

    def get_property(self, key, default=None):
        """Получение свойства"""
        return self.properties.get(key, default)

    def set_property(self, key, value):
        """Установка свойства"""
        self.properties[key] = value

    def to_dict(self):
        """Преобразование в словарь"""
        return {
            "properties": self.properties,
            "children": [child.to_dict() for child in self.children]
        }


class SGFParser:
    """Парсер SGF файлов"""

    @staticmethod
    def parse(sgf_string: str) -> SGFNode:
        """Парсинг SGF строки"""
        sgf_string = sgf_string.strip()

        if not sgf_string.startswith('(') or not sgf_string.endswith(')'):
            raise ValueError("Invalid SGF format")

        # Удаляем внешние скобки
        sgf_string = sgf_string[1:-1].strip()

        # Находим первый узел
        if sgf_string.startswith(';'):
            sgf_string = sgf_string[1:]

        root = SGFNode()
        current_node = root

        i = 0
        while i < len(sgf_string):
            if sgf_string[i] == ';':
                # Новый узел
                new_node = SGFNode()
                current_node.add_child(new_node)
                current_node = new_node
                i += 1

            elif sgf_string[i] == '(':
                # Начало вариации
                # Находим соответствующую закрывающую скобку
                depth = 1
                j = i + 1
                while j < len(sgf_string) and depth > 0:
                    if sgf_string[j] == '(':
                        depth += 1
                    elif sgf_string[j] == ')':
                        depth -= 1
                    j += 1

                variation_str = sgf_string[i:j]
                # Рекурсивно парсим вариацию
                variation_node = SGFParser.parse(variation_str)
                current_node.add_child(variation_node)

                i = j

            elif sgf_string[i] == ')':
                # Конец вариации
                i += 1

            elif sgf_string[i].isupper():
                # Начало свойства
                prop_end = i
                while prop_end < len(sgf_string) and sgf_string[prop_end].isupper():
                    prop_end += 1

                prop_name = sgf_string[i:prop_end]
                prop_values = []

                # Пропускаем '['
                if sgf_string[prop_end] == '[':
                    prop_end += 1

                # Считываем значения
                while prop_end < len(sgf_string) and sgf_string[prop_end] != ']':
                    if sgf_string[prop_end] == '[':
                        # Новое значение
                        pass
                    else:
                        # Читаем значение до следующего '[' или конца строки
                        value_start = prop_end
                        while (prop_end < len(sgf_string) and
                               sgf_string[prop_end] != '[' and
                               sgf_string[prop_end] != ']'):
                            prop_end += 1

                        prop_value = sgf_string[value_start:prop_end]
                        prop_values.append(prop_value)

                # Пропускаем ']'
                if prop_end < len(sgf_string) and sgf_string[prop_end] == ']':
                    prop_end += 1

                # Сохраняем свойство
                if len(prop_values) == 1:
                    current_node.set_property(prop_name, prop_values[0])
                else:
                    current_node.set_property(prop_name, prop_values)

                i = prop_end

            else:
                i += 1

        return root

    @staticmethod
    def parse_file(filename: str) -> SGFNode:
        """Парсинг SGF файла"""
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        return SGFParser.parse(content)

    @staticmethod
    def generate(node: SGFNode) -> str:
        """Генерация SGF строки из узла"""
        result = []

        def traverse(current_node, depth=0):
            result.append(';')

            for prop_name, prop_value in current_node.properties.items():
                result.append(prop_name)

                if isinstance(prop_value, list):
                    for value in prop_value:
                        result.append(f'[{value}]')
                else:
                    result.append(f'[{prop_value}]')

            for child in current_node.children:
                if len(current_node.children) > 1:
                    result.append('(')
                    traverse(child, depth + 1)
                    result.append(')')
                else:
                    traverse(child, depth + 1)

        result.append('(')
        traverse(node)
        result.append(')')

        return ''.join(result)

    @staticmethod
    def extract_game_info(node: SGFNode) -> Dict:
        """Извлечение информации об игре из SGF"""
        info = {
            "game_type": node.get_property("GM", "1"),  # 1 = Go
            "file_format": node.get_property("FF", "4"),
            "board_size": int(node.get_property("SZ", "19")),
            "rules": node.get_property("RU", "Japanese"),
            "komi": float(node.get_property("KM", "6.5")),
            "handicap": int(node.get_property("HA", "0")),
            "date": node.get_property("DT", ""),
            "black_player": node.get_property("PB", "Black"),
            "white_player": node.get_property("PW", "White"),
            "black_rank": node.get_property("BR", ""),
            "white_rank": node.get_property("WR", ""),
            "result": node.get_property("RE", "")
        }

        return info

    @staticmethod
    def extract_moves(node: SGFNode) -> List[Dict]:
        """Извлечение ходов из SGF"""
        moves = []
        current_node = node

        while current_node:
            move = {}

            # Ход черных
            black_move = current_node.get_property("B")
            if black_move:
                move["player"] = "black"
                move["coord"] = black_move
                moves.append(move)

            # Ход белых
            white_move = current_node.get_property("W")
            if white_move:
                move = {}
                move["player"] = "white"
                move["coord"] = white_move
                moves.append(move)

            # Переход к следующему узлу
            if current_node.children:
                current_node = current_node.children[0]
            else:
                break

        return moves

    @staticmethod
    def coord_to_index(coord: str, board_size: int = 19) -> Tuple[int, int]:
        """Преобразование SGF координат в индексы массива"""
        if not coord or coord == "tt":  # "tt" обычно означает пас
            return (-1, -1)

        if len(coord) != 2:
            raise ValueError(f"Invalid coordinate: {coord}")

        col_char = coord[0].lower()
        row_char = coord[1].lower()

        # SGF использует буквы a-s для координат
        # a = 0, s = 18 (для доски 19x19)
        x = ord(col_char) - ord('a')
        y = ord(row_char) - ord('a')

        # Проверка границ
        if not (0 <= x < board_size and 0 <= y < board_size):
            raise ValueError(f"Coordinate {coord} out of bounds for board size {board_size}")

        return (x, y)

    @staticmethod
    def index_to_coord(x: int, y: int, board_size: int = 19) -> str:
        """Преобразование индексов массива в SGF координаты"""
        if x == -1 and y == -1:
            return "tt"  # Пас

        if not (0 <= x < board_size and 0 <= y < board_size):
            raise ValueError(f"Index ({x}, {y}) out of bounds for board size {board_size}")

        col_char = chr(ord('a') + x)
        row_char = chr(ord('a') + y)

        return f"{col_char}{row_char}"

    @staticmethod
    def create_sgf(game_info: Dict, moves: List[Dict]) -> str:
        """Создание SGF строки из информации об игре и ходов"""
        root = SGFNode()

        # Установка свойств игры
        root.set_property("GM", "1")  # Го
        root.set_property("FF", "4")  # Формат 4
        root.set_property("SZ", str(game_info.get("board_size", 19)))
        root.set_property("RU", game_info.get("rules", "Japanese"))
        root.set_property("KM", str(game_info.get("komi", 6.5)))
        root.set_property("HA", str(game_info.get("handicap", 0)))

        if "date" in game_info:
            root.set_property("DT", game_info["date"])

        root.set_property("PB", game_info.get("black_player", "Black"))
        root.set_property("PW", game_info.get("white_player", "White"))

        if "black_rank" in game_info:
            root.set_property("BR", game_info["black_rank"])
        if "white_rank" in game_info:
            root.set_property("WR", game_info["white_rank"])
        if "result" in game_info:
            root.set_property("RE", game_info["result"])

        # Добавление ходов
        current_node = root
        for move in moves:
            new_node = SGFNode()
            current_node.add_child(new_node)
            current_node = new_node

            player = move["player"]
            coord = move["coord"]

            if player == "black":
                current_node.set_property("B", coord)
            else:
                current_node.set_property("W", coord)

        # Генерация SGF строки
        return SGFParser.generate(root)


class SGFGame:
    """Класс для работы с SGF играми"""

    def __init__(self, sgf_string: str = None):
        self.root = None
        self.game_info = {}
        self.moves = []

        if sgf_string:
            self.load_from_string(sgf_string)

    def load_from_string(self, sgf_string: str):
        """Загрузка из строки"""
        self.root = SGFParser.parse(sgf_string)
        self.game_info = SGFParser.extract_game_info(self.root)
        self.moves = SGFParser.extract_moves(self.root)

    def load_from_file(self, filename: str):
        """Загрузка из файла"""
        with open(filename, 'r', encoding='utf-8') as f:
            sgf_string = f.read()
        self.load_from_string(sgf_string)

    def save_to_file(self, filename: str):
        """Сохранение в файл"""
        sgf_string = SGFParser.generate(self.root)
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(sgf_string)

    def get_board_state_at_move(self, move_number: int):
        """Получение состояния доски на определенном ходе"""
        # Здесь должна быть логика воспроизведения ходов
        pass

    def add_move(self, player: str, coord: str):
        """Добавление хода"""
        move = {"player": player, "coord": coord}
        self.moves.append(move)

        # Обновление SGF дерева
        if not self.root:
            self.root = SGFNode()

        # Находим последний узел
        last_node = self.root
        while last_node.children:
            last_node = last_node.children[0]

        # Создаем новый узел для хода
        new_node = SGFNode()
        if player == "black":
            new_node.set_property("B", coord)
        else:
            new_node.set_property("W", coord)

        last_node.add_child(new_node)

    def set_game_info(self, **kwargs):
        """Установка информации об игре"""
        self.game_info.update(kwargs)

        if self.root:
            for key, value in kwargs.items():
                # Преобразование ключей в SGF формат
                sgf_key = {
                    "board_size": "SZ",
                    "rules": "RU",
                    "komi": "KM",
                    "handicap": "HA",
                    "date": "DT",
                    "black_player": "PB",
                    "white_player": "PW",
                    "black_rank": "BR",
                    "white_rank": "WR",
                    "result": "RE"
                }.get(key, key.upper())

                self.root.set_property(sgf_key, str(value))