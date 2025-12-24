"""
Основное игровое окно
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSplitter, QTabWidget,
    QTextEdit, QLineEdit, QGroupBox, QGridLayout,
    QMessageBox, QToolBar, QStatusBar, QAction,
    QMenu, QToolButton, QProgressBar, QFileDialog
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QPoint
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPixmap, QIcon, QLinearGradient
import numpy as np
from datetime import datetime, timedelta
import logging
import random

from .async_worker import AsyncTaskWorker

logger = logging.getLogger(__name__)


class GoBoardWidget(QFrame):
    """Виджет игровой доски"""

    stone_placed = pyqtSignal(int, int)  # Сигнал о размещении камня

    def __init__(self, board_size=19, parent=None):
        super().__init__(parent)
        self.board_size = board_size
        self.cell_size = 30
        self.margin = 40
        self.board_state = np.zeros((board_size, board_size), dtype=int)
        self.last_move = None
        self.hover_pos = None
        self.show_numbers = False
        self.selected_stone = None

        self.setMouseTracking(True)
        self.setMinimumSize(400, 400)

        # Цвета
        self.board_color = QColor(220, 179, 92)  # Цвет дерева
        self.line_color = QColor(0, 0, 0)
        self.black_stone_color = QColor(0, 0, 0)
        self.white_stone_color = QColor(255, 255, 255)
        self.last_move_color = QColor(255, 0, 0)
        self.hover_color = QColor(100, 100, 255, 100)

    def paintEvent(self, event):
        """Отрисовка доски"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Очистка фона
        painter.fillRect(self.rect(), QColor(240, 240, 240))

        # Размеры
        width = self.width()
        height = self.height()
        board_size_px = min(width, height) - 2 * self.margin
        self.cell_size = board_size_px // (self.board_size - 1)
        board_size_px = self.cell_size * (self.board_size - 1)

        # Центрирование
        start_x = (width - board_size_px) // 2
        start_y = (height - board_size_px) // 2

        # Рисование доски
        painter.fillRect(start_x - 10, start_y - 10,
                         board_size_px + 20, board_size_px + 20,
                         self.board_color)

        # Рисование линий
        pen = QPen(self.line_color)
        pen.setWidth(1)
        painter.setPen(pen)

        for i in range(self.board_size):
            # Горизонтальные линии
            y = start_y + i * self.cell_size
            painter.drawLine(start_x, y, start_x + board_size_px, y)

            # Вертикальные линии
            x = start_x + i * self.cell_size
            painter.drawLine(x, start_y, x, start_y + board_size_px)

        # Рисование звездных точек
        if self.board_size == 19:
            star_points = [(3, 3), (9, 3), (15, 3),
                           (3, 9), (9, 9), (15, 9),
                           (3, 15), (9, 15), (15, 15)]
        elif self.board_size == 13:
            star_points = [(3, 3), (9, 3),
                           (3, 9), (9, 9)]
        elif self.board_size == 9:
            star_points = [(2, 2), (6, 2),
                           (2, 6), (6, 6)]
        else:
            star_points = []

        painter.setBrush(QBrush(QColor(0, 0, 0)))
        for x, y in star_points:
            center_x = start_x + x * self.cell_size
            center_y = start_y + y * self.cell_size
            painter.drawEllipse(center_x - 2, center_y - 2, 4, 4)

        # Рисование камней
        stone_count = 0
        for i in range(self.board_size):
            for j in range(self.board_size):
                stone = self.board_state[i, j]
                if stone != 0:
                    stone_count += 1
                    self.draw_stone(painter, i, j, stone, start_x, start_y)

        print(f"DEBUG: Drawing {stone_count} stones")

        # Подсветка последнего хода
        if self.last_move:
            x, y = self.last_move
            self.highlight_stone(painter, x, y, self.last_move_color, start_x, start_y)

        # Подсветка выбранного камня
        if self.selected_stone:
            x, y = self.selected_stone
            self.highlight_stone(painter, x, y, QColor(0, 255, 0, 100), start_x, start_y)

        # Подсветка позиции при наведении
        if self.hover_pos and self.is_valid_move(*self.hover_pos):
            x, y = self.hover_pos
            self.highlight_stone(painter, x, y, self.hover_color, start_x, start_y)

        # Номера ходов
        if self.show_numbers:
            self.draw_move_numbers(painter, start_x, start_y)

    def draw_stone(self, painter, x, y, stone_type, start_x, start_y):
        """Рисование камня"""
        center_x = start_x + x * self.cell_size
        center_y = start_y + y * self.cell_size
        radius = self.cell_size // 2 - 2

        if stone_type == 1:  # Черный
            gradient = QLinearGradient(center_x - radius, center_y - radius,
                                       center_x + radius, center_y + radius)
            gradient.setColorAt(0, QColor(50, 50, 50))
            gradient.setColorAt(1, QColor(0, 0, 0))
            painter.setBrush(QBrush(gradient))
        else:  # Белый
            gradient = QLinearGradient(center_x - radius, center_y - radius,
                                       center_x + radius, center_y + radius)
            gradient.setColorAt(0, QColor(255, 255, 255))
            gradient.setColorAt(1, QColor(200, 200, 200))
            painter.setBrush(QBrush(gradient))

        pen = QPen(QColor(100, 100, 100))
        pen.setWidth(1)
        painter.setPen(pen)

        painter.drawEllipse(center_x - radius, center_y - radius,
                            radius * 2, radius * 2)

    def highlight_stone(self, painter, x, y, color, start_x, start_y):
        """Подсветка камня"""
        center_x = start_x + x * self.cell_size
        center_y = start_y + y * self.cell_size
        radius = self.cell_size // 2

        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center_x - radius, center_y - radius,
                            radius * 2, radius * 2)

    def draw_move_numbers(self, painter, start_x, start_y):
        """Рисование номеров ходов"""
        font = QFont("Arial", 8)
        painter.setFont(font)
        painter.setPen(QPen(QColor(255, 255, 255)))

        # Здесь должна быть логика отображения номеров ходов
        pass

    def mouseMoveEvent(self, event):
        """Обработка движения мыши"""
        pos = event.pos()
        board_pos = self.pixel_to_board(pos.x(), pos.y())

        if board_pos and 0 <= board_pos[0] < self.board_size and 0 <= board_pos[1] < self.board_size:
            self.hover_pos = board_pos
            self.update()
        else:
            self.hover_pos = None
            self.update()

    def mousePressEvent(self, event):
        """Обработка клика мыши"""
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            board_pos = self.pixel_to_board(pos.x(), pos.y())

            if board_pos:
                x, y = board_pos
                if self.is_valid_move(x, y):
                    self.stone_placed.emit(x, y)

        elif event.button() == Qt.RightButton:
            # Выбор камня для анализа
            pos = event.pos()
            board_pos = self.pixel_to_board(pos.x(), pos.y())
            if board_pos:
                x, y = board_pos
                if self.board_state[x, y] != 0:
                    self.selected_stone = (x, y)
                    self.update()

    def pixel_to_board(self, pixel_x, pixel_y):
        """Преобразование пикселей в координаты доски"""
        width = self.width()
        height = self.height()
        board_size_px = self.cell_size * (self.board_size - 1)

        start_x = (width - board_size_px) // 2
        start_y = (height - board_size_px) // 2

        if (start_x <= pixel_x <= start_x + board_size_px and
                start_y <= pixel_y <= start_y + board_size_px):
            x = round((pixel_x - start_x) / self.cell_size)
            y = round((pixel_y - start_y) / self.cell_size)
            return (x, y)

        return None

    def is_valid_move(self, x, y):
        """Проверка допустимости хода"""
        return (0 <= x < self.board_size and
                0 <= y < self.board_size and
                self.board_state[x, y] == 0)

    def update_board_state(self, board_state, last_move=None):
        """Обновление состояния доски"""
        print(f"DEBUG: Updating board with {np.sum(board_state != 0)} stones")
        self.board_state = board_state.copy()
        self.last_move = last_move
        self.update()

    def set_board_size(self, size):
        """Установка размера доски"""
        self.board_size = size
        self.board_state = np.zeros((size, size), dtype=int)
        self.update()

    def clear_board(self):
        """Очистка доски"""
        self.board_state = np.zeros((self.board_size, self.board_size), dtype=int)
        self.last_move = None
        self.selected_stone = None
        self.update()


class GameWindow(QWidget):
    """Основное игровое окно"""

    game_ended = pyqtSignal()  # Сигнал об окончании игры

    def __init__(self, config, network_client):
        super().__init__()
        self.config = config
        self.network_client = network_client
        self.game_engine = None
        self.demo_engine = None  # Демо движок
        self.current_game_id = None
        self.game_settings = {}
        self.is_my_turn = False
        self.timer = QTimer()
        self.time_remaining = {"black": 1800, "white": 1800}  # 30 минут в секундах
        self.byo_yomi = {"black": 5, "white": 5}  # Количество периодов
        self.move_history = []
        self.workers = []  # Список активных воркеров

        self.init_ui()
        self.setup_timers()

    def init_ui(self):
        """Инициализация интерфейса"""
        main_layout = QVBoxLayout(self)

        # Панель инструментов
        toolbar = QToolBar()

        # Кнопки управления
        back_action = QAction("Назад", self)
        back_action.triggered.connect(self.go_back)
        toolbar.addAction(back_action)

        toolbar.addSeparator()

        save_action = QAction("Сохранить", self)
        save_action.triggered.connect(self.save_game)
        toolbar.addAction(save_action)

        load_action = QAction("Загрузить", self)
        load_action.triggered.connect(self.load_game)
        toolbar.addAction(load_action)

        toolbar.addSeparator()

        analyze_action = QAction("Анализ", self)
        analyze_action.triggered.connect(self.toggle_analysis)
        toolbar.addAction(analyze_action)

        main_layout.addWidget(toolbar)

        # Основной splitter
        splitter = QSplitter(Qt.Horizontal)

        # Левая панель - игровая доска
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        # Заголовок игры
        self.game_title = QLabel("Новая игра")
        self.game_title.setAlignment(Qt.AlignCenter)
        self.game_title.setStyleSheet("font-size: 16px; font-weight: bold; padding: 10px;")
        left_layout.addWidget(self.game_title)

        # Игровая доска
        self.board_widget = GoBoardWidget()
        self.board_widget.stone_placed.connect(self.on_stone_placed)
        left_layout.addWidget(self.board_widget, 1)

        splitter.addWidget(left_widget)

        # Правая панель - информация и управление
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        # Панель информации об игроках
        players_group = QGroupBox("Игроки")
        players_layout = QVBoxLayout()

        # Игрок 1 (черные)
        self.player1_info = QLabel("Черные: Гость")
        self.player1_info.setStyleSheet("font-weight: bold; padding: 5px;")
        players_layout.addWidget(self.player1_info)

        self.player1_timer = QProgressBar()
        self.player1_timer.setRange(0, 1800)
        self.player1_timer.setValue(1800)
        self.player1_timer.setTextVisible(False)
        self.player1_timer.setStyleSheet("""
            QProgressBar {
                border: 1px solid #333;
                border-radius: 3px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #2c3e50;
            }
        """)
        players_layout.addWidget(self.player1_timer)

        self.player1_time_label = QLabel("30:00")
        self.player1_time_label.setAlignment(Qt.AlignCenter)
        players_layout.addWidget(self.player1_time_label)

        # Игрок 2 (белые)
        self.player2_info = QLabel("Белые: Гость")
        self.player2_info.setStyleSheet("font-weight: bold; padding: 5px;")
        players_layout.addWidget(self.player2_info)

        self.player2_timer = QProgressBar()
        self.player2_timer.setRange(0, 1800)
        self.player2_timer.setValue(1800)
        self.player2_timer.setTextVisible(False)
        self.player2_timer.setStyleSheet("""
            QProgressBar {
                border: 1px solid #333;
                border-radius: 3px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #ecf0f1;
            }
        """)
        players_layout.addWidget(self.player2_timer)

        self.player2_time_label = QLabel("30:00")
        self.player2_time_label.setAlignment(Qt.AlignCenter)
        players_layout.addWidget(self.player2_time_label)

        players_group.setLayout(players_layout)
        right_layout.addWidget(players_group)

        # Панель управления
        control_group = QGroupBox("Управление")
        control_layout = QGridLayout()

        # Кнопки управления игрой
        self.pass_button = QPushButton("Пас")
        self.pass_button.clicked.connect(self.pass_turn)
        control_layout.addWidget(self.pass_button, 0, 0)

        self.surrender_button = QPushButton("Сдаться")
        self.surrender_button.clicked.connect(self.surrender)
        control_layout.addWidget(self.surrender_button, 0, 1)

        self.undo_button = QPushButton("Отменить ход")
        self.undo_button.clicked.connect(self.undo_move)
        control_layout.addWidget(self.undo_button, 1, 0)

        self.score_button = QPushButton("Подсчет")
        self.score_button.clicked.connect(self.count_score)
        control_layout.addWidget(self.score_button, 1, 1)

        self.draw_button = QPushButton("Предложить ничью")
        self.draw_button.clicked.connect(self.offer_draw)
        control_layout.addWidget(self.draw_button, 2, 0, 1, 2)

        control_group.setLayout(control_layout)
        right_layout.addWidget(control_group)

        # Панель чата
        chat_group = QGroupBox("Чат")
        chat_layout = QVBoxLayout()

        # Вкладки чата
        self.chat_tabs = QTabWidget()

        # Игровой чат
        self.game_chat = QTextEdit()
        self.game_chat.setReadOnly(True)
        self.chat_tabs.addTab(self.game_chat, "Игра")

        # Общий чат
        self.global_chat = QTextEdit()
        self.global_chat.setReadOnly(True)
        self.chat_tabs.addTab(self.global_chat, "Общий")

        chat_layout.addWidget(self.chat_tabs)

        # Поле ввода сообщения
        input_layout = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Введите сообщение...")
        self.chat_input.returnPressed.connect(self.send_chat_message)
        input_layout.addWidget(self.chat_input)

        send_button = QPushButton("Отпр.")
        send_button.clicked.connect(self.send_chat_message)
        input_layout.addWidget(send_button)

        chat_layout.addLayout(input_layout)
        chat_group.setLayout(chat_layout)
        right_layout.addWidget(chat_group)

        # Быстрые сообщения
        quick_messages = ["Хороший ход!", "Спасибо за игру!", "Мне нужно подумать..."]
        quick_layout = QHBoxLayout()
        for msg in quick_messages:
            btn = QPushButton(msg)
            btn.clicked.connect(lambda checked, m=msg: self.send_quick_message(m))
            btn.setMaximumWidth(100)
            quick_layout.addWidget(btn)
        right_layout.addLayout(quick_layout)

        right_layout.addStretch()
        splitter.addWidget(right_widget)

        splitter.setSizes([600, 400])
        main_layout.addWidget(splitter)

        # Статус бар
        self.status_bar = QStatusBar()
        self.status_label = QLabel("Готов к игре")
        self.status_bar.addWidget(self.status_label)
        main_layout.addWidget(self.status_bar)

    def setup_timers(self):
        """Настройка таймеров"""
        self.timer.timeout.connect(self.update_timers)
        self.timer.start(1000)  # Обновление каждую секунду

    def start_game(self, game_data):
        """Начало новой игры"""
        self.current_game_id = game_data.get("game_id")
        self.game_settings = game_data.get("settings", {})

        # ВАЖНО: Убедимся, что opponent_type установлен
        if not self.game_settings.get("opponent_type"):
            self.game_settings["opponent_type"] = game_data.get("opponent_type", "human")

        print(f"DEBUG: Starting game with settings: {self.game_settings}")
        print(f"DEBUG: Opponent type: {self.game_settings.get('opponent_type')}")

        try:
            # Инициализация игрового движка (демо или реальный)
            from ..logic.demo_engine import DemoBoard, StoneColor
            board_size = self.game_settings.get("board_size", 19)

            # Создаем демо движок
            self.demo_engine = DemoBoard(board_size)
            self.board_widget.set_board_size(board_size)

            # Обновляем состояние доски
            self.board_widget.update_board_state(self.demo_engine.grid)

            # Настройка таймеров
            main_time = self.game_settings.get("main_time", 1800)
            self.time_remaining = {"black": main_time, "white": main_time}
            self.byo_yomi = {
                "black": self.game_settings.get("byo_yomi_periods", 5),
                "white": self.game_settings.get("byo_yomi_periods", 5)
            }

            # Обновление информации об игроках
            black_player = game_data.get("black_player", "Игрок 1")
            white_player = game_data.get("white_player", "Игрок 2")

            self.player1_info.setText(f"Черные: {black_player}")
            self.player2_info.setText(f"Белые: {white_player}")

            # Обновление заголовка
            if self.current_game_id:
                self.game_title.setText(f"Игра #{self.current_game_id[:8]}")
            else:
                self.game_title.setText("Новая игра")

            # Сброс истории
            self.move_history = []

            # Установка начального хода
            self.is_my_turn = game_data.get("my_color") == "black"
            self.update_status()

            print(f"DEBUG: Demo engine initialized, my turn: {self.is_my_turn}")
            print(f"DEBUG: Board has {np.sum(self.demo_engine.grid != 0)} stones")

            # Если игра с ИИ и не наш ход - ИИ ходит первым
            if self.game_settings.get("opponent_type") == "ai" and not self.is_my_turn:
                print("DEBUG: AI moves first in demo mode")
                QTimer.singleShot(1000, self.make_ai_move)

        except Exception as e:
            print(f"DEBUG: Error initializing game: {e}")
            QMessageBox.warning(self, "Предупреждение",
                                f"Ошибка инициализации игры: {str(e)}")

    def on_stone_placed(self, x, y):
        """Обработка размещения камня"""
        print(f"DEBUG: Stone placed at ({x}, {y}), is_my_turn: {self.is_my_turn}")

        if not self.is_my_turn:
            QMessageBox.information(self, "Информация", "Сейчас не ваш ход")
            return

        if not self.demo_engine:
            print("DEBUG: No game engine!")
            return

        # Определяем цвет текущего игрока
        from ..logic.demo_engine import StoneColor
        color = StoneColor.BLACK if len(self.move_history) % 2 == 0 else StoneColor.WHITE

        print(f"DEBUG: Placing {color} stone at ({x}, {y})")

        # Размещение камня
        success = self.demo_engine.place_stone(x, y, color)

        if success:
            # Добавление хода в историю
            self.move_history.append((x, y, color))

            # Обновление доски (ПЕРЕДАЕМ ВСЕ СОСТОЯНИЕ, а не только последний ход)
            self.board_widget.update_board_state(self.demo_engine.grid, (x, y))

            # Переключение хода
            self.is_my_turn = False
            self.update_status()

            # Отправка хода на сервер (если сетевая игра)
            if self.current_game_id and not self.current_game_id.startswith("local"):
                worker = AsyncTaskWorker(self._send_move_to_server, x, y, color)
                self.workers.append(worker)
                worker.task_error.connect(self._on_move_send_error)
                worker.task_finished.connect(lambda: self._remove_worker(worker))
                worker.start()

            # Если игра с ИИ - сделать ход ИИ
            if self.game_settings.get("opponent_type") == "ai":
                print("DEBUG: Calling AI move")
                QTimer.singleShot(1000, self.make_ai_move)
        else:
            QMessageBox.warning(self, "Неверный ход", "Эта клетка уже занята")

    async def _send_move_to_server(self, x, y, color):
        """Корутина для отправки хода на сервер"""
        color_str = "black" if color.value == 1 else "white"
        success = await self.network_client.make_move(
            self.current_game_id, x, y, color_str
        )
        return success

    def _on_move_send_error(self, error_msg):
        """Обработка ошибки отправки хода"""
        logger.error(f"Error sending move: {error_msg}")

    def make_ai_move(self):
        """Ход искусственного интеллекта"""
        print("DEBUG: make_ai_move called")
        if not self.demo_engine:
            print("DEBUG: No demo engine for AI")
            return

        # В демо-режиме проверяем, что сейчас ход ИИ
        if self.is_my_turn:
            print("DEBUG: Not AI's turn, skipping")
            return

        # Используем ИИ из демо движка
        success = self.demo_engine.make_ai_move()

        if success:
            # Получаем последний ход
            last_move = self.demo_engine.last_move
            if last_move:
                x, y = last_move

                # Определяем цвет ИИ
                from ..logic.demo_engine import StoneColor
                color = self.demo_engine.current_player

                # Добавляем в историю
                self.move_history.append((x, y, color))

                # ОБНОВЛЯЕМ ВСЮ ДОСКУ, а не только последний ход
                self.board_widget.update_board_state(self.demo_engine.grid, (x, y))

                # Сообщение в чат
                letters = "ABCDEFGHJKLMNOPQRST"
                if x < len(letters):
                    coord = f"{letters[x]}{y + 1}"
                else:
                    coord = f"{x + 1},{y + 1}"
                self.add_chat_message("ИИ", f"Ход: {coord}")

                # Переключаем ход на игрока
                self.is_my_turn = True
                self.update_status()

                print(f"DEBUG: AI moved to ({x}, {y})")
                print(f"DEBUG: Board now has {np.sum(self.demo_engine.grid != 0)} stones")
        else:
            # ИИ хочет сделать пас
            self.add_chat_message("ИИ", "Пас")
            self.is_my_turn = True
            self.update_status()

    def update_timers(self):
        """Обновление таймеров"""
        if not self.is_my_turn or not self.game_settings.get("use_timer", True):
            return

        current_color = "black" if len(self.move_history) % 2 == 0 else "white"

        if self.time_remaining[current_color] > 0:
            self.time_remaining[current_color] -= 1

        # Обновление отображения
        self.update_timer_display()

    def update_timer_display(self):
        """Обновление отображения таймеров"""
        for color in ["black", "white"]:
            time_sec = self.time_remaining[color]
            minutes = time_sec // 60
            seconds = time_sec % 60

            time_str = f"{minutes:02d}:{seconds:02d}"

            if color == "black":
                self.player1_time_label.setText(time_str)
                self.player1_timer.setValue(time_sec)
            else:
                self.player2_time_label.setText(time_str)
                self.player2_timer.setValue(time_sec)

    def update_status(self):
        """Обновление статуса"""
        if self.is_my_turn:
            self.status_label.setText("Ваш ход")
            self.status_label.setStyleSheet("color: #27ae60; font-weight: bold;")
        else:
            self.status_label.setText("Ход противника")
            self.status_label.setStyleSheet("color: #e74c3c;")

    def pass_turn(self):
        """Пас"""
        if not self.demo_engine and not self.move_history:
            return

        # Проверка на два паса подряд (конец игры)
        if len(self.move_history) > 0 and self.move_history[-1] == "pass":
            self.end_game()
            return

        self.move_history.append("pass")
        self.is_my_turn = not self.is_my_turn
        self.add_chat_message("Система", "Игрок сделал пас")
        self.update_status()

    def surrender(self):
        """Сдача"""
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Вы уверены, что хотите сдаться?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.end_game(winner="opponent")

    def undo_move(self):
        """Отмена последнего хода"""
        if not self.move_history:
            return

        if not self.demo_engine:
            return

        # Удаление последнего хода из истории
        last_move = self.move_history.pop()

        # Если это был камень, удаляем его с доски
        if isinstance(last_move, tuple) and len(last_move) >= 2:
            x, y = last_move[:2]
            # Сбрасываем движок и восстанавливаем все ходы кроме последнего
            board_size = self.demo_engine.size
            self.demo_engine = DemoBoard(board_size)

            # Восстанавливаем все ходы кроме последнего
            for move in self.move_history:
                if isinstance(move, tuple) and len(move) >= 3:
                    mx, my, mcolor = move
                    self.demo_engine.place_stone(mx, my, mcolor)

            # Обновляем доску
            self.board_widget.update_board_state(self.demo_engine.grid)

        self.add_chat_message("Система", "Ход отменен")
        self.is_my_turn = True
        self.update_status()

    def count_score(self):
        """Подсчет очков"""
        if not self.demo_engine:
            QMessageBox.information(self, "Подсчет очков",
                                    "В демонстрационном режиме подсчет очков недоступен.")
            return

        try:
            # Простой подсчет очков
            black_score = np.sum(self.demo_engine.grid == 1)
            white_score = np.sum(self.demo_engine.grid == 2) + 6.5  # Коми

            msg = f"Предварительный подсчет:\nЧерные: {black_score}\nБелые: {white_score}"
            QMessageBox.information(self, "Подсчет очков", msg)
        except Exception as e:
            print(f"Error counting score: {e}")
            QMessageBox.warning(self, "Ошибка", "Не удалось подсчитать очки")

    def offer_draw(self):
        """Предложение ничьей"""
        self.add_chat_message("Система", "Предложена ничья")

    def send_chat_message(self):
        """Отправка сообщения в чат"""
        message = self.chat_input.text().strip()
        if not message:
            return

        self.add_chat_message("Вы", message)
        self.chat_input.clear()

        # Отправка на сервер
        if self.current_game_id and not self.current_game_id.startswith("local"):
            worker = AsyncTaskWorker(self._send_chat_message, message)
            self.workers.append(worker)
            worker.task_finished.connect(lambda: self._remove_worker(worker))
            worker.start()

    async def _send_chat_message(self, message):
        """Корутина для отправки сообщения в чат"""
        await self.network_client.send_chat_message(self.current_game_id, message)

    def send_quick_message(self, message):
        """Отправка быстрого сообщения"""
        self.add_chat_message("Вы", message)

        if self.current_game_id and not self.current_game_id.startswith("local"):
            worker = AsyncTaskWorker(self._send_chat_message, message)
            self.workers.append(worker)
            worker.task_finished.connect(lambda: self._remove_worker(worker))
            worker.start()

    def add_chat_message(self, sender, message):
        """Добавление сообщения в чат"""
        timestamp = datetime.now().strftime("%H:%M")
        formatted = f"[{timestamp}] {sender}: {message}"

        # Определяем, в какой чат добавить
        chat_widget = self.game_chat if self.current_game_id else self.global_chat
        chat_widget.append(formatted)

        # Автопрокрутка вниз
        scrollbar = chat_widget.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def end_game(self, winner=None):
        """Завершение игры"""
        self.timer.stop()

        if winner == "opponent":
            msg = "Вы сдались. Поражение."
        else:
            msg = "Игра завершена."

        QMessageBox.information(self, "Игра завершена", msg)
        self.game_ended.emit()

    def save_game(self):
        """Сохранение игры"""
        if not self.move_history:
            QMessageBox.warning(self, "Предупреждение", "Нет ходов для сохранения")
            return

        filename, _ = QFileDialog.getSaveFileName(
            self, "Сохранить игру", "", "SGF Files (*.sgf)"
        )

        if filename:
            try:
                # Простое сохранение в текстовом формате
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Игра сохранена: {datetime.now()}\n")
                    f.write(f"Ходы: {len(self.move_history)}\n")
                    for i, move in enumerate(self.move_history):
                        f.write(f"{i + 1}: {move}\n")
                self.add_chat_message("Система", f"Игра сохранена в {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить: {str(e)}")

    def load_game(self):
        """Загрузка игры"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Загрузить игру", "", "SGF Files (*.sgf);;Text Files (*.txt)"
        )

        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.add_chat_message("Система", f"Игра загружена из {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить: {str(e)}")

    def toggle_analysis(self):
        """Включение/выключение режима анализа"""
        self.board_widget.show_numbers = not self.board_widget.show_numbers
        self.board_widget.update()

    def go_back(self):
        """Возврат в лобби"""
        if self.current_game_id:
            reply = QMessageBox.question(
                self, "Подтверждение",
                "Вы уверены, что хотите покинуть игру?",
                QMessageBox.Yes | QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                self.game_ended.emit()

    def _remove_worker(self, worker):
        """Удаление завершенного воркера из списка"""
        if worker in self.workers:
            self.workers.remove(worker)

    def closeEvent(self, event):
        """Обработка закрытия окна"""
        # Останавливаем таймер
        self.timer.stop()

        # Останавливаем все активные воркеры
        for worker in self.workers:
            if hasattr(worker, 'stop'):
                try:
                    worker.stop()
                except:
                    pass

        super().closeEvent(event)