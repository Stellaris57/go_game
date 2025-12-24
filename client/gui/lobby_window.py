"""
Окно лобби (список игр и создание игры)
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem, QFrame,
    QGroupBox, QFormLayout, QLineEdit, QComboBox,
    QSpinBox, QDoubleSpinBox, QCheckBox, QTabWidget,
    QSplitter, QTreeWidget, QTreeWidgetItem, QHeaderView,
    QMessageBox, QInputDialog, QDialog, QDialogButtonBox
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QBrush, QIcon
import json
import logging
from datetime import datetime

from .async_worker import AsyncTaskWorker

logger = logging.getLogger(__name__)


class LobbyWindow(QWidget):
    """Окно лобби (список игр и создание игры)"""

    game_started = pyqtSignal(dict)  # Сигнал о начале игры

    def __init__(self, config, network_client):
        super().__init__()
        self.config = config
        self.network_client = network_client
        self.games_list = []
        self.users_list = []
        self.friends_list = []
        self.workers = []  # Список активных воркеров
        self.update_timer = QTimer()

        self.init_ui()
        self.setup_timers()

    def init_ui(self):
        """Инициализация интерфейса"""
        main_layout = QVBoxLayout(self)

        # Заголовок
        title_layout = QHBoxLayout()
        title_label = QLabel("Лобби")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        title_layout.addWidget(title_label)

        # Кнопка обновления
        refresh_button = QPushButton("Обновить")
        refresh_button.clicked.connect(self.refresh_lobby)
        title_layout.addWidget(refresh_button)

        title_layout.addStretch()
        main_layout.addLayout(title_layout)

        # Основной splitter
        splitter = QSplitter(Qt.Horizontal)

        # Левая панель - списки
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        # Вкладки
        tabs = QTabWidget()

        # Вкладка игр
        games_tab = QWidget()
        games_layout = QVBoxLayout(games_tab)

        # Список игр
        self.games_list_widget = QTreeWidget()
        self.games_list_widget.setHeaderLabels(["Игра", "Игроки", "Размер", "Статус"])
        self.games_list_widget.setAlternatingRowColors(True)
        self.games_list_widget.itemDoubleClicked.connect(self.join_selected_game)
        games_layout.addWidget(self.games_list_widget)

        tabs.addTab(games_tab, "Игры")

        # Вкладка игроков
        players_tab = QWidget()
        players_layout = QVBoxLayout(players_tab)

        # Список игроков
        self.players_list_widget = QTreeWidget()
        self.players_list_widget.setHeaderLabels(["Игрок", "Рейтинг", "Статус"])
        self.players_list_widget.setAlternatingRowColors(True)
        self.players_list_widget.itemDoubleClicked.connect(self.invite_player)
        players_layout.addWidget(self.players_list_widget)

        tabs.addTab(players_tab, "Игроки")

        # Вкладка друзей
        friends_tab = QWidget()
        friends_layout = QVBoxLayout(friends_tab)

        # Список друзей
        self.friends_list_widget = QListWidget()
        friends_layout.addWidget(self.friends_list_widget)

        tabs.addTab(friends_tab, "Друзья")

        left_layout.addWidget(tabs)
        splitter.addWidget(left_widget)

        # Правая панель - создание игры
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        # Форма создания игры
        create_group = QGroupBox("Создать игру")
        create_layout = QFormLayout()

        # Название игры
        self.game_name = QLineEdit()
        self.game_name.setPlaceholderText("Моя игра")
        create_layout.addRow("Название:", self.game_name)

        # Тип игры
        self.game_type = QComboBox()
        self.game_type.addItems(["С ИИ", "С игроком", "Турнир"])
        create_layout.addRow("Тип:", self.game_type)

        # Размер доски
        self.board_size = QComboBox()
        self.board_size.addItems(["9x9", "13x13", "19x19"])
        self.board_size.setCurrentIndex(2)
        create_layout.addRow("Доска:", self.board_size)

        # Правила
        self.rules = QComboBox()
        self.rules.addItems(["Японские", "Китайские"])
        create_layout.addRow("Правила:", self.rules)

        # Хандикап
        self.handicap = QSpinBox()
        self.handicap.setRange(0, 9)
        self.handicap.setValue(0)
        create_layout.addRow("Хандикап:", self.handicap)

        # Коми
        self.komi = QDoubleSpinBox()
        self.komi.setRange(0, 20)
        self.komi.setValue(6.5)
        self.komi.setSingleStep(0.5)
        create_layout.addRow("Коми:", self.komi)

        # Основное время
        self.main_time = QSpinBox()
        self.main_time.setRange(1, 60)
        self.main_time.setValue(30)
        self.main_time.setSuffix(" мин")
        create_layout.addRow("Основное время:", self.main_time)

        # Бай-йоми
        self.byo_yomi = QSpinBox()
        self.byo_yomi.setRange(0, 10)
        self.byo_yomi.setValue(5)
        create_layout.addRow("Периодов бай-йоми:", self.byo_yomi)

        # Дополнительные опции
        self.is_public = QCheckBox("Публичная игра")
        self.is_public.setChecked(True)
        create_layout.addRow("", self.is_public)

        self.allow_undo = QCheckBox("Разрешить отмену хода")
        self.allow_undo.setChecked(True)
        create_layout.addRow("", self.allow_undo)

        create_group.setLayout(create_layout)
        right_layout.addWidget(create_group)

        # Кнопка создания
        create_button = QPushButton("Создать игру")
        create_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 12px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        create_button.clicked.connect(self.create_game)
        right_layout.addWidget(create_button)

        # Быстрые настройки
        quick_group = QGroupBox("Быстрый старт")
        quick_layout = QVBoxLayout()

        # Кнопки быстрого старта
        quick_ai_button = QPushButton("Быстрая игра с ИИ")
        quick_ai_button.clicked.connect(self.quick_ai_game)
        quick_layout.addWidget(quick_ai_button)

        quick_join_button = QPushButton("Присоединиться к случайной игре")
        quick_join_button.clicked.connect(self.quick_join_game)
        quick_layout.addWidget(quick_join_button)

        quick_group.setLayout(quick_layout)
        right_layout.addWidget(quick_group)

        # Статистика
        stats_group = QGroupBox("Ваша статистика")
        stats_layout = QVBoxLayout()

        self.stats_label = QLabel("Загрузка...")
        stats_layout.addWidget(self.stats_label)

        stats_group.setLayout(stats_layout)
        right_layout.addWidget(stats_group)

        right_layout.addStretch()
        splitter.addWidget(right_widget)

        splitter.setSizes([500, 300])
        main_layout.addWidget(splitter)

        # Кнопка выхода
        exit_button = QPushButton("Выйти")
        exit_button.clicked.connect(self.logout)
        exit_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 8px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        main_layout.addWidget(exit_button)

    def setup_timers(self):
        """Настройка таймеров"""
        self.update_timer.timeout.connect(self._on_update_timer)
        self.update_timer.start(5000)  # Обновление каждые 5 секунд

    def _on_update_timer(self):
        """Обработчик таймера обновления"""
        worker = AsyncTaskWorker(self.update_lobby)
        self.workers.append(worker)
        worker.task_completed.connect(self._on_update_completed)
        worker.task_error.connect(self._on_update_error)
        worker.task_finished.connect(lambda: self._remove_worker(worker))
        worker.start()

    async def update_lobby(self):
        """Обновление лобби"""
        try:
            # Получение списка игр с сервера
            await self.refresh_games_list()
            await self.refresh_players_list()
            await self.update_stats()
            return True
        except Exception as e:
            logger.error(f"Error updating lobby: {e}")
            raise

    def _on_update_completed(self, result):
        """Обработка завершения обновления"""
        pass

    def _on_update_error(self, error_msg):
        """Обработка ошибки обновления"""
        logger.error(f"Error in lobby update: {error_msg}")

    async def refresh_games_list(self):
        """Обновление списка игр"""
        # Здесь должен быть запрос к серверу
        # Временные данные для демонстрации
        sample_games = [
            {"id": "1", "name": "Игра 1", "players": ["Игрок1", ""],
             "board_size": 19, "status": "Ожидание"},
            {"id": "2", "name": "Игра 2", "players": ["Игрок2", "Игрок3"],
             "board_size": 13, "status": "В процессе"},
            {"id": "3", "name": "Турнирная", "players": ["Мастер", ""],
             "board_size": 9, "status": "Ожидание"}
        ]

        self.games_list_widget.clear()
        for game in sample_games:
            item = QTreeWidgetItem(self.games_list_widget)
            item.setText(0, game["name"])
            item.setText(1, f"{game['players'][0]} vs {game['players'][1] if game['players'][1] else '...'}")
            item.setText(2, f"{game['board_size']}x{game['board_size']}")
            item.setText(3, game["status"])
            item.setData(0, Qt.UserRole, game["id"])

            # Разные цвета для разных статусов
            if game["status"] == "Ожидание":
                item.setForeground(3, QBrush(QColor(46, 204, 113)))  # Зеленый
            else:
                item.setForeground(3, QBrush(QColor(230, 126, 34)))  # Оранжевый

    async def refresh_players_list(self):
        """Обновление списка игроков"""
        # Здесь должен быть запрос к серверу
        # Временные данные для демонстрации
        sample_players = [
            {"name": "Игрок1", "rating": 1500, "status": "В сети"},
            {"name": "Игрок2", "rating": 1800, "status": "В игре"},
            {"name": "Новичок", "rating": 1000, "status": "В сети"},
            {"name": "Мастер", "rating": 2500, "status": "Оффлайн"}
        ]

        self.players_list_widget.clear()
        for player in sample_players:
            item = QTreeWidgetItem(self.players_list_widget)
            item.setText(0, player["name"])
            item.setText(1, str(player["rating"]))
            item.setText(2, player["status"])
            item.setData(0, Qt.UserRole, player["name"])

            # Разные цвета для статусов
            if player["status"] == "В игре":
                item.setForeground(2, QBrush(QColor(230, 126, 34)))
            elif player["status"] == "Оффлайн":
                item.setForeground(2, QBrush(QColor(149, 165, 166)))
            else:
                item.setForeground(2, QBrush(QColor(46, 204, 113)))

    async def update_stats(self):
        """Обновление статистики"""
        # Здесь должен быть запрос к серверу
        stats_text = """
        Рейтинг: 1500
        Игр сыграно: 42
        Побед: 24 (57%)
        Поражений: 18 (43%)
        Текущая серия: 3 победы
        """
        self.stats_label.setText(stats_text)

    def create_game(self):
        """Создание новой игры"""
        game_settings = {
            "name": self.game_name.text() or "Без названия",
            "type": self.game_type.currentText(),
            "board_size": int(self.board_size.currentText().split('x')[0]),
            "rules": "japanese" if self.rules.currentText() == "Японские" else "chinese",
            "handicap": self.handicap.value(),
            "komi": self.komi.value(),
            "main_time": self.main_time.value() * 60,  # в секундах
            "byo_yomi_periods": self.byo_yomi.value(),
            "is_public": self.is_public.isChecked(),
            "allow_undo": self.allow_undo.isChecked()
        }

        # Создаем worker для асинхронной задачи
        worker = AsyncTaskWorker(self._create_game_coroutine, game_settings)
        self.workers.append(worker)
        worker.task_completed.connect(self._on_create_game_completed)
        worker.task_error.connect(self._on_create_game_error)
        worker.task_finished.connect(lambda: self._remove_worker(worker))
        worker.start()

        # Блокируем кнопку на время выполнения
        button = self.sender()
        button.setEnabled(False)
        worker.task_finished.connect(lambda: button.setEnabled(True))

    async def _create_game_coroutine(self, game_settings):
        """Корутина для создания игры"""
        try:
            if game_settings["type"] == "С ИИ":
                # Локальная игра с ИИ
                game_data = {
                    "game_id": "local_ai_" + str(hash(str(game_settings)))[-8:],
                    "settings": game_settings,
                    "black_player": "Вы",
                    "white_player": "ИИ",
                    "opponent_type": "ai",
                    "my_color": "black"
                }
                return game_data

            else:
                # Сетевая игра
                from ..logic.network_client import GameSettings, GameType

                settings = GameSettings(
                    board_size=game_settings["board_size"],
                    rules=game_settings["rules"],
                    handicap=game_settings["handicap"],
                    main_time=game_settings["main_time"],
                    byo_yomi_periods=game_settings["byo_yomi_periods"],
                    komi=game_settings["komi"]
                )

                game_type = GameType.VS_HUMAN
                if game_settings["type"] == "Турнир":
                    game_type = GameType.TOURNAMENT

                game_id = await self.network_client.create_game(settings, game_type)

                if game_id:
                    game_data = {
                        "game_id": game_id,
                        "settings": game_settings,
                        "black_player": "Вы",
                        "white_player": "Ожидание...",
                        "opponent_type": "human",
                        "my_color": "black"
                    }
                    return game_data
                else:
                    raise Exception("Не удалось создать игру")

        except Exception as e:
            logger.error(f"Error creating game: {e}")
            raise

    def _on_create_game_completed(self, game_data):
        """Обработка успешного создания игры"""
        self.game_started.emit(game_data)

    def _on_create_game_error(self, error_msg):
        """Обработка ошибки создания игры"""
        QMessageBox.critical(self, "Ошибка", f"Ошибка создания игры: {error_msg}")

    def quick_ai_game(self):
        """Быстрая игра с ИИ"""
        game_settings = {
            "name": "Быстрая игра с ИИ",
            "type": "С ИИ",
            "board_size": 19,
            "rules": "japanese",
            "handicap": 0,
            "komi": 6.5,
            "main_time": 600,  # 10 минут
            "byo_yomi_periods": 5,
            "is_public": False,
            "allow_undo": True,
            "ai_difficulty": "intermediate"
        }

        game_data = {
            "game_id": "local_ai_quick",
            "settings": game_settings,
            "black_player": "Вы",
            "white_player": "ИИ (Средний)",
            "opponent_type": "ai",
            "my_color": "black"
        }

        self.game_started.emit(game_data)

    def quick_join_game(self):
        """Присоединение к случайной игре"""
        # Поиск публичной игры в ожидании
        if self.games_list_widget.topLevelItemCount() > 0:
            for i in range(self.games_list_widget.topLevelItemCount()):
                item = self.games_list_widget.topLevelItem(i)
                if item.text(3) == "Ожидание":
                    game_id = item.data(0, Qt.UserRole)
                    self.join_game(game_id)
                    return

        QMessageBox.information(self, "Информация", "Нет доступных игр для присоединения")

    def join_game(self, game_id):
        """Присоединение к игре"""
        worker = AsyncTaskWorker(self._join_game_coroutine, game_id)
        self.workers.append(worker)
        worker.task_completed.connect(self._on_join_game_completed)
        worker.task_error.connect(self._on_join_game_error)
        worker.task_finished.connect(lambda: self._remove_worker(worker))
        worker.start()

    async def _join_game_coroutine(self, game_id):
        """Корутина для присоединения к игре"""
        try:
            success = await self.network_client.join_game(game_id)
            if success:
                # Получение информации об игре
                game_info = await self.get_game_info(game_id)
                if game_info:
                    game_info["my_color"] = "white"  # Присоединившийся игрок играет белыми
                    return game_info
                else:
                    raise Exception("Не удалось получить информацию об игре")
            else:
                raise Exception("Не удалось присоединиться к игре")
        except Exception as e:
            logger.error(f"Error joining game: {e}")
            raise

    def _on_join_game_completed(self, game_info):
        """Обработка успешного присоединения к игре"""
        self.game_started.emit(game_info)

    def _on_join_game_error(self, error_msg):
        """Обработка ошибки присоединения к игре"""
        QMessageBox.critical(self, "Ошибка", f"Ошибка присоединения: {error_msg}")

    async def get_game_info(self, game_id):
        """Получение информации об игре"""
        # Здесь должен быть запрос к серверу
        return {
            "game_id": game_id,
            "settings": {
                "board_size": 19,
                "rules": "japanese"
            },
            "black_player": "Хост",
            "white_player": "Вы",
            "opponent_type": "human",
            "my_color": "white"
        }

    def join_selected_game(self, item, column):
        """Присоединение к выбранной игре"""
        game_id = item.data(0, Qt.UserRole)
        if game_id:
            reply = QMessageBox.question(
                self, "Подтверждение",
                f"Присоединиться к игре '{item.text(0)}'?",
                QMessageBox.Yes | QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                self.join_game(game_id)

    def invite_player(self, item, column):
        """Приглашение игрока"""
        player_name = item.data(0, Qt.UserRole)

        # Диалог выбора настроек игры
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Пригласить {player_name}")

        layout = QVBoxLayout(dialog)

        # Выбор размера доски
        size_label = QLabel("Размер доски:")
        size_combo = QComboBox()
        size_combo.addItems(["9x9", "13x13", "19x19"])

        layout.addWidget(size_label)
        layout.addWidget(size_combo)

        # Кнопки
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec_() == QDialog.Accepted:
            board_size = int(size_combo.currentText().split('x')[0])

            # Создание игры с приглашением
            game_settings = {
                "board_size": board_size,
                "rules": "japanese",
                "handicap": 0,
                "komi": 6.5
            }

            # Создаем worker для отправки приглашения
            worker = AsyncTaskWorker(self._send_invitation_coroutine, player_name, game_settings)
            self.workers.append(worker)
            worker.task_completed.connect(self._on_invitation_sent)
            worker.task_error.connect(self._on_invitation_error)
            worker.task_finished.connect(lambda: self._remove_worker(worker))
            worker.start()

    async def _send_invitation_coroutine(self, player_name, game_settings):
        """Корутина для отправки приглашения"""
        # Здесь должен быть запрос к серверу для поиска ID игрока
        # Временная заглушка
        return player_name, game_settings

    def _on_invitation_sent(self, result):
        """Обработка успешной отправки приглашения"""
        player_name, game_settings = result
        QMessageBox.information(self, "Приглашение",
                                f"Приглашение отправлено игроку {player_name}")

    def _on_invitation_error(self, error_msg):
        """Обработка ошибки отправки приглашения"""
        logger.error(f"Error sending invitation: {error_msg}")

    def refresh_lobby(self):
        """Ручное обновление лобби"""
        worker = AsyncTaskWorker(self.update_lobby)
        self.workers.append(worker)
        worker.task_completed.connect(self._on_update_completed)
        worker.task_error.connect(self._on_update_error)
        worker.task_finished.connect(lambda: self._remove_worker(worker))
        worker.start()

    def logout(self):
        """Выход из аккаунта"""
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Вы уверены, что хотите выйти?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # Здесь должна быть логика выхода
            main_window = self.parent().parent()
            if hasattr(main_window, 'current_user'):
                main_window.current_user = None
            if hasattr(main_window, 'stacked_widget'):
                main_window.stacked_widget.setCurrentIndex(0)

    def _remove_worker(self, worker):
        """Удаление завершенного воркера из списка"""
        if worker in self.workers:
            self.workers.remove(worker)

    def closeEvent(self, event):
        """Обработка закрытия окна"""
        # Останавливаем таймер
        self.update_timer.stop()

        # Останавливаем все активные воркеры
        for worker in self.workers:
            if hasattr(worker, 'stop'):
                try:
                    worker.stop()
                except:
                    pass

        super().closeEvent(event)