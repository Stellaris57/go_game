"""
Окно авторизации и регистрации
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QCheckBox, QMessageBox,
    QFormLayout, QGroupBox, QTabWidget
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor
import re
import logging

from .async_worker import AsyncTaskWorker

logger = logging.getLogger(__name__)


class AuthWindow(QWidget):
    """Окно авторизации и регистрации"""

    login_successful = pyqtSignal(dict)  # Сигнал об успешном входе

    def __init__(self, config, network_client):
        super().__init__()
        self.config = config
        self.network_client = network_client
        self.workers = []  # Список активных воркеров
        self.init_ui()

        # Таймер для обновления статуса подключения
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_connection_status)
        self.status_timer.start(5000)  # Каждые 5 секунд

    def init_ui(self):
        """Инициализация интерфейса"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)

        # Заголовок
        title_label = QLabel("Го Игра")
        title_font = QFont("Segoe UI", 24, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50; margin: 20px;")
        main_layout.addWidget(title_label)

        # Виджет с вкладками
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                background: white;
            }
            QTabBar::tab {
                background: #ecf0f1;
                padding: 10px;
                margin-right: 2px;
                border-radius: 3px;
            }
            QTabBar::tab:selected {
                background: #3498db;
                color: white;
            }
        """)

        # Вкладка входа
        self.login_tab = QWidget()
        self.setup_login_tab()
        self.tabs.addTab(self.login_tab, "Вход")

        # Вкладка регистрации
        self.register_tab = QWidget()
        self.setup_register_tab()
        self.tabs.addTab(self.register_tab, "Регистрация")

        main_layout.addWidget(self.tabs)

        # Кнопка гостевого входа
        guest_button = QPushButton("Войти как гость")
        guest_button.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        guest_button.clicked.connect(self.guest_login)
        main_layout.addWidget(guest_button)

        # Статус подключения
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #7f8c8d;")
        main_layout.addWidget(self.status_label)

    def setup_login_tab(self):
        """Настройка вкладки входа"""
        layout = QVBoxLayout(self.login_tab)
        layout.setSpacing(15)

        form_group = QGroupBox("Вход в систему")
        form_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        form_layout = QFormLayout()

        # Поле логина/email
        self.login_username = QLineEdit()
        self.login_username.setPlaceholderText("Введите имя пользователя или email")
        self.login_username.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #bdc3c7;
                border-radius: 3px;
            }
            QLineEdit:focus {
                border: 2px solid #3498db;
            }
        """)
        form_layout.addRow("Логин/Email:", self.login_username)

        # Поле пароля
        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText("Введите пароль")
        self.login_password.setEchoMode(QLineEdit.Password)
        self.login_password.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #bdc3c7;
                border-radius: 3px;
            }
            QLineEdit:focus {
                border: 2px solid #3498db;
            }
        """)
        form_layout.addRow("Пароль:", self.login_password)

        form_group.setLayout(form_layout)
        layout.addWidget(form_group)

        # Чекбокс "Запомнить меня"
        self.remember_me = QCheckBox("Запомнить меня")
        layout.addWidget(self.remember_me)

        # Кнопка входа
        login_button = QPushButton("Войти")
        login_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 12px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        login_button.clicked.connect(self.login)
        layout.addWidget(login_button)

        # Ссылка "Забыли пароль?"
        forgot_password = QPushButton("Забыли пароль?")
        forgot_password.setStyleSheet("""
            QPushButton {
                border: none;
                color: #3498db;
                text-align: left;
                padding: 5px;
            }
            QPushButton:hover {
                color: #2980b9;
                text-decoration: underline;
            }
        """)
        forgot_password.clicked.connect(self.forgot_password)
        layout.addWidget(forgot_password)

        layout.addStretch()

    def setup_register_tab(self):
        """Настройка вкладки регистрации"""
        layout = QVBoxLayout(self.register_tab)
        layout.setSpacing(15)

        form_group = QGroupBox("Регистрация")
        form_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        form_layout = QFormLayout()

        # Поле имени пользователя
        self.register_username = QLineEdit()
        self.register_username.setPlaceholderText("Введите имя пользователя")
        self.register_username.textChanged.connect(self.validate_username)
        form_layout.addRow("Имя пользователя:", self.register_username)

        # Поле email
        self.register_email = QLineEdit()
        self.register_email.setPlaceholderText("example@email.com")
        self.register_email.textChanged.connect(self.validate_email)
        form_layout.addRow("Email:", self.register_email)

        # Поле пароля
        self.register_password = QLineEdit()
        self.register_password.setPlaceholderText("Не менее 8 символов")
        self.register_password.setEchoMode(QLineEdit.Password)
        self.register_password.textChanged.connect(self.validate_password)
        form_layout.addRow("Пароль:", self.register_password)

        # Подтверждение пароля
        self.register_confirm = QLineEdit()
        self.register_confirm.setPlaceholderText("Повторите пароль")
        self.register_confirm.setEchoMode(QLineEdit.Password)
        self.register_confirm.textChanged.connect(self.validate_password_match)
        form_layout.addRow("Подтверждение:", self.register_confirm)

        # Поле страны (необязательное)
        self.register_country = QLineEdit()
        self.register_country.setPlaceholderText("Россия")
        form_layout.addRow("Страна (опц.):", self.register_country)

        form_group.setLayout(form_layout)
        layout.addWidget(form_group)

        # Индикаторы валидации
        self.validation_label = QLabel("")
        self.validation_label.setStyleSheet("color: #e74c3c;")
        layout.addWidget(self.validation_label)

        # Кнопка регистрации
        register_button = QPushButton("Зарегистрироваться")
        register_button.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
                border: none;
                padding: 12px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #27ae60;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        register_button.clicked.connect(self.register)
        layout.addWidget(register_button)

        layout.addStretch()

    def validate_username(self):
        """Валидация имени пользователя"""
        username = self.register_username.text().strip()
        if len(username) < 3:
            self.show_validation_error("Имя пользователя должно быть не менее 3 символов")
            return False
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            self.show_validation_error("Имя пользователя может содержать только буквы, цифры и подчеркивание")
            return False
        self.clear_validation_error()
        return True

    def validate_email(self):
        """Валидация email"""
        email = self.register_email.text().strip()
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            self.show_validation_error("Введите корректный email адрес")
            return False
        self.clear_validation_error()
        return True

    def validate_password(self):
        """Валидация пароля"""
        password = self.register_password.text()
        if len(password) < 8:
            self.show_validation_error("Пароль должен быть не менее 8 символов")
            return False

        # Проверка сложности
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)

        if not (has_upper and has_lower and has_digit):
            self.show_validation_error("Пароль должен содержать заглавные, строчные буквы и цифры")
            return False

        self.clear_validation_error()
        return True

    def validate_password_match(self):
        """Проверка совпадения паролей"""
        password = self.register_password.text()
        confirm = self.register_confirm.text()

        if password and confirm and password != confirm:
            self.show_validation_error("Пароли не совпадают")
            return False

        self.clear_validation_error()
        return True

    def show_validation_error(self, message):
        """Показать ошибку валидации"""
        self.validation_label.setText(message)

    def clear_validation_error(self):
        """Очистить ошибки валидации"""
        self.validation_label.setText("")

    def login(self):
        """Вход в систему"""
        username = self.login_username.text().strip()
        password = self.login_password.text()

        if not username or not password:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля")
            return

        # Создаем worker для асинхронной задачи
        worker = AsyncTaskWorker(self._login_coroutine, username, password)
        self.workers.append(worker)
        worker.task_completed.connect(self._on_login_completed)
        worker.task_error.connect(self._on_login_error)
        worker.task_finished.connect(lambda: self._remove_worker(worker))
        worker.start()

        # Блокируем кнопку на время выполнения
        button = self.sender()
        button.setEnabled(False)
        worker.task_finished.connect(lambda: button.setEnabled(True))

    async def _login_coroutine(self, username, password):
        """Корутина для входа"""
        # Подключаемся к серверу
        if not self.network_client.connected:
            await self.network_client.connect_to_server()

        # Авторизация
        success = await self.network_client.login(username, password)
        return success, username

    def _on_login_completed(self, result):
        """Обработка успешного входа"""
        success, username = result
        if success:
            # Сохраняем данные, если нужно
            if self.remember_me.isChecked():
                self.config.set("auth", "remember", True)
                self.config.set("auth", "username", username)

            user_data = {
                "username": username,
                "user_id": self.network_client.user_id
            }
            self.login_successful.emit(user_data)
            QMessageBox.information(self, "Успех", "Вход выполнен успешно!")
        else:
            QMessageBox.warning(self, "Ошибка", "Неверные учетные данные")

    def _on_login_error(self, error_msg):
        """Обработка ошибки входа"""
        QMessageBox.critical(self, "Ошибка", f"Ошибка подключения: {error_msg}")

    def register(self):
        """Регистрация нового пользователя"""
        # Проверка всех полей
        if not all([
            self.validate_username(),
            self.validate_email(),
            self.validate_password(),
            self.validate_password_match()
        ]):
            return

        username = self.register_username.text().strip()
        email = self.register_email.text().strip()
        password = self.register_password.text()
        country = self.register_country.text().strip()

        # Создаем worker для асинхронной задачи
        worker = AsyncTaskWorker(self._register_coroutine, username, email, password)
        self.workers.append(worker)
        worker.task_completed.connect(self._on_register_completed)
        worker.task_error.connect(self._on_register_error)
        worker.task_finished.connect(lambda: self._remove_worker(worker))
        worker.start()

        # Блокируем кнопку на время выполнения
        button = self.sender()
        button.setEnabled(False)
        worker.task_finished.connect(lambda: button.setEnabled(True))

    async def _register_coroutine(self, username, email, password):
        """Корутина для регистрации"""
        # Подключаемся к серверу
        if not self.network_client.connected:
            await self.network_client.connect_to_server()

        # Регистрация
        success = await self.network_client.register(username, password, email)
        return success, username

    def _on_register_completed(self, result):
        """Обработка успешной регистрации"""
        success, username = result
        if success:
            QMessageBox.information(self, "Успех", "Регистрация выполнена успешно! Теперь вы можете войти.")
            # Переключаемся на вкладку входа
            self.tabs.setCurrentIndex(0)
            # Заполняем поля для входа
            self.login_username.setText(username)
        else:
            QMessageBox.warning(self, "Ошибка", "Ошибка регистрации. Возможно, пользователь уже существует.")

    def _on_register_error(self, error_msg):
        """Обработка ошибки регистрации"""
        QMessageBox.critical(self, "Ошибка", f"Ошибка подключения: {error_msg}")

    def _remove_worker(self, worker):
        """Удаление завершенного воркера из списка"""
        if worker in self.workers:
            self.workers.remove(worker)

    def guest_login(self):
        """Вход как гость"""
        guest_data = {
            "username": "Гость",
            "user_id": "guest_" + str(hash(str(self)))[-8:],
            "is_guest": True
        }
        self.login_successful.emit(guest_data)

    def forgot_password(self):
        """Восстановление пароля"""
        from PyQt5.QtWidgets import QInputDialog
        email, ok = QInputDialog.getText(self, "Восстановление пароля",
                                         "Введите ваш email для восстановления пароля:")
        if ok and email:
            QMessageBox.information(self, "Восстановление пароля",
                                    f"Инструкция отправлена на {email}")

    def showEvent(self, event):
        """При показе окна"""
        super().showEvent(event)
        # Проверяем сохраненные учетные данные
        if self.config.get("auth", {}).get("remember", False):
            username = self.config.get("auth", {}).get("username", "")
            if username:
                self.login_username.setText(username)
                self.remember_me.setChecked(True)

    def update_connection_status(self):
        """Обновление статуса подключения"""
        if hasattr(self.network_client, 'connected') and self.network_client.connected:
            self.status_label.setText("✓ Подключено к серверу")
            self.status_label.setStyleSheet("color: #27ae60;")
        else:
            self.status_label.setText("✗ Не подключено")
            self.status_label.setStyleSheet("color: #e74c3c;")

    def closeEvent(self, event):
        """Обработка закрытия окна"""
        self.status_timer.stop()

        # Останавливаем все активные воркеры
        for worker in self.workers:
            if hasattr(worker, 'stop'):
                try:
                    worker.stop()
                except:
                    pass

        super().closeEvent(event)