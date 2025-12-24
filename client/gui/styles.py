"""
Стили для приложения Го
"""

STYLES = {
    "dark": """
    /* Основные цвета темной темы */
    QWidget {
        background-color: #2c3e50;
        color: #ecf0f1;
        font-family: 'Segoe UI', Arial, sans-serif;
    }

    QLabel {
        color: #ecf0f1;
    }

    QPushButton {
        background-color: #3498db;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
        font-weight: bold;
    }

    QPushButton:hover {
        background-color: #2980b9;
    }

    QPushButton:pressed {
        background-color: #1c6ea4;
    }

    QPushButton:disabled {
        background-color: #7f8c8d;
        color: #bdc3c7;
    }

    QLineEdit, QTextEdit, QPlainTextEdit {
        background-color: #34495e;
        border: 1px solid #7f8c8d;
        border-radius: 3px;
        padding: 5px;
        color: #ecf0f1;
    }

    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
        border: 2px solid #3498db;
    }

    QListWidget, QTreeWidget, QTableWidget {
        background-color: #34495e;
        border: 1px solid #7f8c8d;
        border-radius: 3px;
        color: #ecf0f1;
        alternate-background-color: #2c3e50;
    }

    QListWidget::item:selected, QTreeWidget::item:selected {
        background-color: #3498db;
        color: white;
    }

    QTabWidget::pane {
        border: 1px solid #7f8c8d;
        background-color: #34495e;
    }

    QTabBar::tab {
        background-color: #34495e;
        color: #ecf0f1;
        padding: 8px 16px;
        margin-right: 2px;
    }

    QTabBar::tab:selected {
        background-color: #3498db;
        color: white;
    }

    QGroupBox {
        border: 1px solid #7f8c8d;
        border-radius: 5px;
        margin-top: 10px;
        padding-top: 10px;
        color: #ecf0f1;
        font-weight: bold;
    }

    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px 0 5px;
    }

    QMenuBar {
        background-color: #34495e;
        color: #ecf0f1;
    }

    QMenuBar::item:selected {
        background-color: #3498db;
    }

    QMenu {
        background-color: #34495e;
        color: #ecf0f1;
        border: 1px solid #7f8c8d;
    }

    QMenu::item:selected {
        background-color: #3498db;
        color: white;
    }

    QStatusBar {
        background-color: #34495e;
        color: #ecf0f1;
    }

    QScrollBar:vertical {
        border: none;
        background-color: #34495e;
        width: 10px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical {
        background-color: #7f8c8d;
        border-radius: 5px;
        min-height: 20px;
    }

    QScrollBar::handle:vertical:hover {
        background-color: #3498db;
    }

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    QProgressBar {
        border: 1px solid #7f8c8d;
        border-radius: 3px;
        text-align: center;
    }

    QProgressBar::chunk {
        background-color: #3498db;
        border-radius: 3px;
    }

    QComboBox {
        background-color: #34495e;
        border: 1px solid #7f8c8d;
        border-radius: 3px;
        padding: 5px;
        color: #ecf0f1;
    }

    QComboBox::drop-down {
        border: none;
    }

    QComboBox::down-arrow {
        image: url(icons/down_arrow.png);
    }

    QComboBox QAbstractItemView {
        background-color: #34495e;
        color: #ecf0f1;
        selection-background-color: #3498db;
    }

    QCheckBox {
        color: #ecf0f1;
        spacing: 5px;
    }

    QCheckBox::indicator {
        width: 13px;
        height: 13px;
    }

    QCheckBox::indicator:unchecked {
        background-color: #34495e;
        border: 1px solid #7f8c8d;
        border-radius: 3px;
    }

    QCheckBox::indicator:checked {
        background-color: #3498db;
        border: 1px solid #2980b9;
        border-radius: 3px;
        image: url(icons/check.png);
    }

    QSpinBox, QDoubleSpinBox {
        background-color: #34495e;
        border: 1px solid #7f8c8d;
        border-radius: 3px;
        padding: 5px;
        color: #ecf0f1;
    }

    QSplitter::handle {
        background-color: #7f8c8d;
    }

    QSplitter::handle:hover {
        background-color: #3498db;
    }

    /* Специальные стили для игровой доски */
    .GoBoard {
        background-color: #deb887;
        border: 2px solid #8b4513;
    }

    /* Стили для чата */
    .ChatMessage {
        background-color: #34495e;
        border-radius: 5px;
        padding: 5px;
        margin: 2px;
    }

    .ChatMessageSelf {
        background-color: #2c5282;
    }

    .ChatMessageSystem {
        background-color: #4a5568;
        color: #a0aec0;
        font-style: italic;
    }
    """,

    "light": """
    /* Основные цвета светлой темы */
    QWidget {
        background-color: #f5f5f5;
        color: #333333;
        font-family: 'Segoe UI', Arial, sans-serif;
    }

    QLabel {
        color: #333333;
    }

    QPushButton {
        background-color: #3498db;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
        font-weight: bold;
    }

    QPushButton:hover {
        background-color: #2980b9;
    }

    QPushButton:pressed {
        background-color: #1c6ea4;
    }

    QPushButton:disabled {
        background-color: #bdc3c7;
        color: #7f8c8d;
    }

    QLineEdit, QTextEdit, QPlainTextEdit {
        background-color: white;
        border: 1px solid #bdc3c7;
        border-radius: 3px;
        padding: 5px;
        color: #333333;
    }

    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
        border: 2px solid #3498db;
    }

    QListWidget, QTreeWidget, QTableWidget {
        background-color: white;
        border: 1px solid #bdc3c7;
        border-radius: 3px;
        color: #333333;
        alternate-background-color: #f8f9fa;
    }

    QListWidget::item:selected, QTreeWidget::item:selected {
        background-color: #3498db;
        color: white;
    }

    QTabWidget::pane {
        border: 1px solid #bdc3c7;
        background-color: white;
    }

    QTabBar::tab {
        background-color: #ecf0f1;
        color: #333333;
        padding: 8px 16px;
        margin-right: 2px;
    }

    QTabBar::tab:selected {
        background-color: #3498db;
        color: white;
    }

    QGroupBox {
        border: 1px solid #bdc3c7;
        border-radius: 5px;
        margin-top: 10px;
        padding-top: 10px;
        color: #333333;
        font-weight: bold;
    }

    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px 0 5px;
    }

    QMenuBar {
        background-color: white;
        color: #333333;
    }

    QMenuBar::item:selected {
        background-color: #3498db;
        color: white;
    }

    QMenu {
        background-color: white;
        color: #333333;
        border: 1px solid #bdc3c7;
    }

    QMenu::item:selected {
        background-color: #3498db;
        color: white;
    }

    QStatusBar {
        background-color: white;
        color: #333333;
        border-top: 1px solid #bdc3c7;
    }

    QScrollBar:vertical {
        border: none;
        background-color: #ecf0f1;
        width: 10px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical {
        background-color: #bdc3c7;
        border-radius: 5px;
        min-height: 20px;
    }

    QScrollBar::handle:vertical:hover {
        background-color: #3498db;
    }

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }

    QProgressBar {
        border: 1px solid #bdc3c7;
        border-radius: 3px;
        text-align: center;
    }

    QProgressBar::chunk {
        background-color: #3498db;
        border-radius: 3px;
    }

    QComboBox {
        background-color: white;
        border: 1px solid #bdc3c7;
        border-radius: 3px;
        padding: 5px;
        color: #333333;
    }

    QComboBox::drop-down {
        border: none;
    }

    QComboBox::down-arrow {
        image: url(icons/down_arrow_light.png);
    }

    QComboBox QAbstractItemView {
        background-color: white;
        color: #333333;
        selection-background-color: #3498db;
    }

    QCheckBox {
        color: #333333;
        spacing: 5px;
    }

    QCheckBox::indicator {
        width: 13px;
        height: 13px;
    }

    QCheckBox::indicator:unchecked {
        background-color: white;
        border: 1px solid #bdc3c7;
        border-radius: 3px;
    }

    QCheckBox::indicator:checked {
        background-color: #3498db;
        border: 1px solid #2980b9;
        border-radius: 3px;
        image: url(icons/check_light.png);
    }

    QSpinBox, QDoubleSpinBox {
        background-color: white;
        border: 1px solid #bdc3c7;
        border-radius: 3px;
        padding: 5px;
        color: #333333;
    }

    QSplitter::handle {
        background-color: #bdc3c7;
    }

    QSplitter::handle:hover {
        background-color: #3498db;
    }

    /* Специальные стили для игровой доски */
    .GoBoard {
        background-color: #deb887;
        border: 2px solid #8b4513;
    }

    /* Стили для чата */
    .ChatMessage {
        background-color: white;
        border: 1px solid #bdc3c7;
        border-radius: 5px;
        padding: 5px;
        margin: 2px;
    }

    .ChatMessageSelf {
        background-color: #d4edda;
        border-color: #c3e6cb;
    }

    .ChatMessageSystem {
        background-color: #f8f9fa;
        color: #6c757d;
        font-style: italic;
    }
    """,

    "classic": """
    /* Классическая тема для Го */
    QMainWindow {
        background-color: #f0e6d2;
    }

    QWidget {
        background-color: #f0e6d2;
        color: #3d2b1f;
        font-family: 'Times New Roman', serif;
    }

    QPushButton {
        background-color: #8b4513;
        color: #f0e6d2;
        border: 2px solid #654321;
        border-radius: 3px;
        padding: 6px 12px;
        font-weight: bold;
    }

    QPushButton:hover {
        background-color: #a0522d;
    }

    QGroupBox {
        border: 2px solid #8b4513;
        border-radius: 5px;
        margin-top: 10px;
        font-weight: bold;
        color: #3d2b1f;
    }

    /* Стили для игровой доски */
    .GoBoard {
        background-color: #deb887;
        border: 4px solid #8b4513;
        border-radius: 5px;
    }
    """
}


def apply_theme(app, theme_name="dark"):
    """Применение темы к приложению"""
    if theme_name in STYLES:
        app.setStyleSheet(STYLES[theme_name])
    else:
        app.setStyleSheet(STYLES["dark"])


def get_theme_names():
    """Получение списка доступных тем"""
    return list(STYLES.keys())