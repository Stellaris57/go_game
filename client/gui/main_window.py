"""
Главное окно приложения Го
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QStackedWidget, QStatusBar,
    QMenuBar, QMenu, QAction, QMessageBox, QTabWidget
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QPalette, QColor
import logging
import time

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Главное окно приложения"""

    def __init__(self, config, network_client):
        super().__init__()

        # Получаем параметры
        self.config = config
        self.network_client = network_client

        # Импортируем локально (чтобы избежать циклических импортов)
        from client.gui.auth_window import AuthWindow
        from client.gui.game_window import GameWindow
        from client.gui.lobby_window import LobbyWindow

        # Сохраняем ссылки на классы
        self.AuthWindow = AuthWindow
        self.GameWindow = GameWindow
        self.LobbyWindow = LobbyWindow

        # Инициализация переменных
        self.current_user = None
        self.current_game = None
        self.app = None  # Будет установлено позже

        self.init_ui()
        self.setup_menu()
        self.setup_connections()

    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle("Го Игра")
        self.setGeometry(100, 100, 1400, 900)

        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Основной layout
        main_layout = QVBoxLayout(central_widget)

        # Stacked widget для переключения между экранами
        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget)

        # Создание экранов
        self.auth_window = self.AuthWindow(self.config, self.network_client)
        self.game_window = self.GameWindow(self.config, self.network_client)
        self.lobby_window = self.LobbyWindow(self.config, self.network_client)

        # Добавление экранов
        self.stacked_widget.addWidget(self.auth_window)
        self.stacked_widget.addWidget(self.lobby_window)
        self.stacked_widget.addWidget(self.game_window)

        # Статус бар
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Готово")

        # Изначально показываем окно авторизации
        self.stacked_widget.setCurrentWidget(self.auth_window)

    def setup_menu(self):
        """Настройка меню"""
        menubar = self.menuBar()

        # Меню Файл
        file_menu = menubar.addMenu("&Файл")

        new_game_action = QAction("&Новая игра", self)
        new_game_action.triggered.connect(self.new_game)
        file_menu.addAction(new_game_action)

        file_menu.addSeparator()

        exit_action = QAction("&Выход", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Меню Игра
        game_menu = menubar.addMenu("&Игра")

        surrender_action = QAction("&Сдаться", self)
        surrender_action.triggered.connect(self.surrender)
        game_menu.addAction(surrender_action)

        pass_action = QAction("&Пас", self)
        pass_action.triggered.connect(self.pass_turn)
        game_menu.addAction(pass_action)

        # Меню Настройки
        settings_menu = menubar.addMenu("&Настройки")

        theme_action = QAction("&Тема", self)
        theme_action.triggered.connect(self.change_theme)
        settings_menu.addAction(theme_action)

        # Меню Помощь
        help_menu = menubar.addMenu("&Помощь")

        rules_action = QAction("&Правила игры", self)
        rules_action.triggered.connect(self.show_rules)
        help_menu.addAction(rules_action)

        about_action = QAction("&О программе", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def setup_connections(self):
        """Настройка соединений между окнами"""
        self.auth_window.login_successful.connect(self.on_login_successful)
        self.lobby_window.game_started.connect(self.on_game_started)
        self.game_window.game_ended.connect(self.on_game_ended)

    def on_login_successful(self, user_data):
        """Обработка успешного входа"""
        self.current_user = user_data
        self.stacked_widget.setCurrentWidget(self.lobby_window)
        self.status_bar.showMessage(f"Вошли как: {user_data.get('username')}")

    def on_game_started(self, game_data):
        """Обработка начала игры"""
        self.current_game = game_data
        self.game_window.start_game(game_data)
        self.stacked_widget.setCurrentWidget(self.game_window)

    def on_game_ended(self):
        """Обработка окончания игры"""
        self.stacked_widget.setCurrentWidget(self.lobby_window)
        self.current_game = None

    def new_game(self):
        """Создание новой игры"""
        if self.stacked_widget.currentWidget() == self.lobby_window:
            self.lobby_window.create_game()

    def surrender(self):
        """Сдача в текущей игре"""
        if self.stacked_widget.currentWidget() == self.game_window:
            self.game_window.surrender()

    def pass_turn(self):
        """Пас в текущей игре"""
        if self.stacked_widget.currentWidget() == self.game_window:
            self.game_window.pass_turn()

    def change_theme(self):
        """Смена темы"""
        if self.app is None:
            return

        current_theme = self.config.get("theme", "light")
        new_theme = "dark" if current_theme == "light" else "light"
        self.config.set("theme", new_theme)

        # Применяем новую тему
        if new_theme == "dark":
            try:
                import qdarkstyle
                self.app.setStyleSheet(qdarkstyle.load_stylesheet_pyqt5())
            except ImportError:
                print("qdarkstyle не установлен")
        else:
            self.app.setStyleSheet("")

    def show_rules(self):
        """Показ правил игры"""
        rules_text = """
        Правила игры Го:

        1. Играют два игрока: черные и белые.
        2. Цель - окружить больше территории.
        3. Камни ставятся на пересечения линий.
        4. Камни без свободных соседних точек (дыханий) снимаются.
        5. Запрещено повторение позиции (правило ко).
        """
        QMessageBox.information(self, "Правила игры", rules_text)

    def show_about(self):
        """О программе"""
        about_text = """
        Го Игра v1.0

        Десктопное приложение для игры в Го.
        Поддерживает сетевую игру, игру с ИИ, анализ партий.

        Разработчики:
        - Баскаков Иван
        - Михалев Владимир
        """
        QMessageBox.about(self, "О программе", about_text)

    def closeEvent(self, event):
        """Обработка закрытия окна"""
        # Прерываем все активные таймеры в дочерних окнах
        if hasattr(self.auth_window, 'status_timer'):
            self.auth_window.status_timer.stop()

        if hasattr(self.lobby_window, 'update_timer'):
            self.lobby_window.update_timer.stop()

        if hasattr(self.game_window, 'timer'):
            self.game_window.timer.stop()

        # Останавливаем все активные воркеры в дочерних окнах
        windows = [self.auth_window, self.lobby_window, self.game_window]
        for window in windows:
            if hasattr(window, 'workers'):
                for worker in window.workers:
                    if hasattr(worker, 'stop'):
                        try:
                            worker.stop()
                        except:
                            pass

        # Ждем завершения всех активных воркеров
        start_time = time.time()
        while (time.time() - start_time) < 2:
            # Проверяем, есть ли еще активные воркеры
            active_workers = []
            for window in windows:
                if hasattr(window, 'workers'):
                    active_workers.extend(window.workers)

            if not active_workers:
                break

            # Обрабатываем события для корректного завершения
            from PyQt5.QtWidgets import QApplication
            QApplication.processEvents()
            time.sleep(0.1)

        reply = QMessageBox.question(
            self, "Подтверждение",
            "Вы уверены, что хотите выйти?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # Отключаемся от сервера
            if hasattr(self.network_client, 'connected') and self.network_client.connected:
                try:
                    # Создаем временный event loop для отключения
                    import asyncio
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    if hasattr(self.network_client, 'disconnect'):
                        loop.run_until_complete(self.network_client.disconnect())
                    loop.close()
                except:
                    pass
            event.accept()
        else:
            event.ignore()