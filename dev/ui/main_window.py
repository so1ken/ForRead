import os
from typing import Tuple, Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
    QFrame, QLabel, QPushButton, QGridLayout, 
    QScrollArea, QStackedWidget, QProgressBar, QComboBox,
    QSizeGrip
)
from PyQt6.QtCore import Qt, QRectF, QSize
from PyQt6.QtGui import QColor, QPixmap, QPainter, QPainterPath, QIcon, QFont

from ui.widgets.book_card import BookCard
from ui.widgets.add_book_widget import AddBookWidget
from ui.widgets.reading_widget import ReadingWidget
from ui.widgets.settings_widget import SettingsWidget
from ui.widgets.edit_library_widget import EditLibraryWidget
from ui.widgets.edit_book_widget import EditBookWidget

from controllers.book_controller import BookController
from database.connection import get_connection
from utils.logger import get_logger
from main import get_resource_path
from models.book_status import BookStatus  # <-- ДОБАВЛЕНО

logger = get_logger(__name__)

# Константы
DEFAULT_WINDOW_SIZE = (1200, 750)
MIN_WINDOW_SIZE = (800, 600)
SIDEBAR_WIDTH = 70
SIDEBAR_MARGIN = 10
SIDEBAR_SPACING = 15
AVATAR_SIZE = 50
AVATAR_FONT_SIZE = 20
SETTINGS_BUTTON_SIZE = 50
SETTINGS_BUTTON_FONT = 24

PAGE_MARGIN_X = 40
PAGE_MARGIN_TOP = 30
PAGE_MARGIN_BOTTOM = 20
PAGE_SPACING = 20

TITLE_FONT_SIZE = 32
SCROLL_BAR_WIDTH = 8
SCROLL_HANDLE_MIN_HEIGHT = 30
GRID_SPACING = 25
MAX_GRID_COLS = 4

# Новые константы для верхних кнопок
ICON_BUTTON_SIZE = 42
ICON_BUTTON_FONT_SIZE = 22

TRACKER_MARGIN_X = 25
TRACKER_MARGIN_Y = 15
TRACKER_SPACING = 10
TRACKER_LABEL_FONT = 14
PROGRESS_BAR_HEIGHT = 14
PROGRESS_TEXT_FONT = 14
DEFAULT_DAILY_GOAL = 20
DEFAULT_USER_NAME = "Читатель"

SIZE_GRIP_SIZE = 15


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ForRead")
        self.default_size = QSize(*DEFAULT_WINDOW_SIZE)
        self.resize(self.default_size)
        self.setMinimumSize(*MIN_WINDOW_SIZE)
        
        self.controller = BookController()
        self.daily_goal: int = DEFAULT_DAILY_GOAL
        self.current_filter_status: str = "all"  # <-- ДОБАВЛЕНО: текущий фильтр
        
        self.reading_widget: Optional[ReadingWidget] = None
        self.edit_library_widget: Optional[EditLibraryWidget] = None
        self.edit_book_widget: Optional[EditBookWidget] = None

        self.profile_btn: Optional[QPushButton] = None
        self.user_name: str = DEFAULT_USER_NAME

        self._setup_window_icon()
        self.setup_ui()
        self.load_books()
        
        logger.info("MainWindow инициализирован")

    def _setup_window_icon(self) -> None:
        icon_path = get_resource_path("ui/assets/icon.png")
        if os.path.exists(icon_path):
            icon = QIcon(icon_path)
            if not icon.isNull():
                self.setWindowIcon(icon)
                logger.info("Иконка окна установлена: %s", icon_path)
        else:
            logger.warning("Файл иконки не найден: %s", icon_path)

    def setup_ui(self) -> None:
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        content_widget = QWidget()
        content_widget.setObjectName("ContentWidget")
        content_layout = QHBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        sidebar = self._create_sidebar()
        content_layout.addWidget(sidebar)

        self.main_stack = QStackedWidget()
        self.main_stack.setObjectName("MainStack")
        
        library_page = self._create_library_page()
        self.main_stack.addWidget(library_page)
        
        self.add_book_widget = AddBookWidget(self.controller)
        self.add_book_widget.back_signal.connect(self.go_to_library)
        self.add_book_widget.book_added_signal.connect(self.on_book_added)
        self.main_stack.addWidget(self.add_book_widget)

        self.settings_widget = SettingsWidget(self)
        self.settings_widget.back_signal.connect(self.go_to_library)
        self.main_stack.addWidget(self.settings_widget)
        
        content_layout.addWidget(self.main_stack, 1)
        main_layout.addWidget(content_widget, 1)

        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(SIZE_GRIP_SIZE, SIZE_GRIP_SIZE)
        self.size_grip.setStyleSheet("background-color: transparent;")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.size_grip.move(self.width() - SIZE_GRIP_SIZE, self.height() - SIZE_GRIP_SIZE)

    def _create_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(SIDEBAR_MARGIN, SIDEBAR_MARGIN, SIDEBAR_MARGIN, SIDEBAR_MARGIN)
        sidebar_layout.setSpacing(SIDEBAR_SPACING)

        user_name, daily_goal = self.get_user_data()
        self.daily_goal = daily_goal

        profile_btn = self._create_profile_button(user_name)
        sidebar_layout.addWidget(profile_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addStretch()

        btn_settings = self._create_settings_button()
        sidebar_layout.addWidget(btn_settings, alignment=Qt.AlignmentFlag.AlignCenter)
        
        return sidebar

    def _create_profile_button(self, user_name: str) -> QPushButton:
        self.user_name = user_name
        first_letter = user_name[0].upper() if user_name else "?"
        
        profile_btn = QPushButton()
        profile_btn.setFixedSize(AVATAR_SIZE, AVATAR_SIZE)
        profile_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        avatar = self._draw_avatar(first_letter)
        
        profile_btn.setStyleSheet("""
            QPushButton { border: none; border-radius: 25px; }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.1); }
        """)
        profile_btn.setIcon(QIcon(avatar))
        profile_btn.setIconSize(QSize(AVATAR_SIZE, AVATAR_SIZE))
        
        self.profile_btn = profile_btn
        return profile_btn

    def _draw_avatar(self, letter: str) -> QPixmap:
        avatar = QPixmap(AVATAR_SIZE, AVATAR_SIZE)
        avatar.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(avatar)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addEllipse(QRectF(0, 0, AVATAR_SIZE, AVATAR_SIZE))
        painter.setClipPath(path)
        painter.fillRect(0, 0, AVATAR_SIZE, AVATAR_SIZE, QColor("#4A9EFF"))
        painter.end()
        
        painter = QPainter(avatar)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#FFFFFF"))
        font = QFont("Segoe UI", AVATAR_FONT_SIZE, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(avatar.rect(), Qt.AlignmentFlag.AlignCenter, letter)
        painter.end()
        
        return avatar

    def _create_settings_button(self) -> QPushButton:
        """Создаёт квадратную кнопку настроек с иконкой шестерёнки."""
        btn_settings = QPushButton("⚙")
        btn_settings.setFixedSize(ICON_BUTTON_SIZE, ICON_BUTTON_SIZE)
        btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_settings.setToolTip("Настройки")
        btn_settings.setStyleSheet(f"""
            QPushButton {{
                background-color: #3A3A3A;
                border: none;
                border-radius: 8px;
                color: #AAAAAA;
                font-size: {ICON_BUTTON_FONT_SIZE}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #5AAAFF;
                color: #FFFFFF;
            }}
            QPushButton:pressed {{
                background-color: #4A9EFF;
            }}
        """)
        btn_settings.clicked.connect(self.go_to_settings)
        return btn_settings

    def _create_library_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("LibraryPage")
        
        layout = QVBoxLayout(page)
        layout.setContentsMargins(PAGE_MARGIN_X, PAGE_MARGIN_TOP, PAGE_MARGIN_X, PAGE_MARGIN_BOTTOM)
        layout.setSpacing(PAGE_SPACING)

        # 1. Верхняя панель: Заголовок + Кнопки + Фильтр
        top_header = self._create_top_header()
        layout.addWidget(top_header)

        # 2. Скролл с книгами
        scroll = self._create_book_scroll()
        layout.addWidget(scroll)

        # 3. Нижняя панель: Только трекер
        bottom_panel = self._create_bottom_panel()
        layout.addWidget(bottom_panel)
        
        return page

    def _create_top_header(self) -> QWidget:
        """Создаёт верхнюю панель с заголовком, кнопками действий и фильтром."""
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: transparent;")
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(0, 0, 0, 10)
        header_layout.setSpacing(15)

        # Заголовок
        title_lbl = QLabel("Мои книги")
        title_lbl.setStyleSheet(f"""
            font-size: {TITLE_FONT_SIZE}px; 
            font-weight: bold; 
            color: #FFFFFF;
            background-color: transparent; 
            border: none;
        """)
        header_layout.addWidget(title_lbl)

        # Кнопка добавить (+)
        btn_add = self._create_icon_button("＋", self.go_to_add_book, "Добавить книгу")
        header_layout.addWidget(btn_add)

        # Кнопка редактировать (✎)
        btn_edit = self._create_icon_button("✎", self.go_to_edit_library, "Редактировать библиотеку")
        header_layout.addWidget(btn_edit)

        header_layout.addStretch()

        # Фильтр
        filter_label = QLabel("Сортировать:")
        filter_label.setStyleSheet("color: #AAAAAA; font-size: 14px; font-weight: bold; background-color: transparent;")
        header_layout.addWidget(filter_label)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Все", "Читаю", "Прочитано", "В планах"])
        self.filter_combo.setFixedWidth(160)
        self.filter_combo.setFixedHeight(38)
        self.filter_combo.setStyleSheet("""
            QComboBox { 
                background-color: #2A2A2A; 
                border: 2px solid #3A3A3A; 
                border-radius: 8px; 
                padding: 2 15px; 
                font-size: 14px; 
                color: #FFFFFF;
            }
            QComboBox:focus { 
                border: 2px solid #4A9EFF; 
                background-color: #2F2F2F; 
            }
            QComboBox:hover {
                border: 2px solid #4A4A4A;
            }
            QComboBox::drop-down {
                border: none;
                width: 35px;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }
            QComboBox::down-arrow {
                image: none;
                width: 8px;
                height: 8px;
                margin-right: 12px;
                background-color: #888888;
                border-radius: 4px;
            }
            QComboBox::down-arrow:hover {
                background-color: #888888;
            }
            QComboBox QAbstractItemView {
                background-color: #2A2A2A;
                border: 2px solid #3A3A3A;
                border-radius: 8px;
                selection-background-color: #4A9EFF;
                color: #FFFFFF;
                outline: none;
                padding: 5px 0;
            }
            QComboBox QAbstractItemView::item {
                padding: 8px 15px;
                margin: 0 5px;
                border-radius: 4px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #3A3A3A;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #4A9EFF;
                color: #FFFFFF;
            }
        """)
        self.filter_combo.currentIndexChanged.connect(self.on_filter_changed)
        header_layout.addWidget(self.filter_combo)

        return header_widget

    def _create_icon_button(self, text: str, callback, tooltip: str) -> QPushButton:
        """Создаёт серую кнопку-иконку с нежно-синим ховером."""
        btn = QPushButton(text)
        btn.setFixedSize(ICON_BUTTON_SIZE, ICON_BUTTON_SIZE)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #3A3A3A;
                border: none;
                border-radius: 8px;
                color: #AAAAAA;
                font-size: {ICON_BUTTON_FONT_SIZE}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: #5AAAFF;
                color: #FFFFFF;
            }}
            QPushButton:pressed {{
                background-color: #4A9EFF;
            }}
        """)
        btn.clicked.connect(callback)
        return btn

    def _create_book_scroll(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea {{ border: none; background-color: transparent; }}
            QScrollBar:vertical {{ 
                background: #2A2A2A; 
                width: {SCROLL_BAR_WIDTH}px; 
                border-radius: 4px; 
            }}
            QScrollBar::handle:vertical {{ 
                background: #4A4A4A; 
                border-radius: 4px; 
                min-height: {SCROLL_HANDLE_MIN_HEIGHT}px; 
            }}
        """)
        
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background-color: transparent;")
        
        self.grid_layout = QGridLayout(scroll_content)
        self.grid_layout.setSpacing(GRID_SPACING)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        scroll.setWidget(scroll_content)
        return scroll

    def _create_bottom_panel(self) -> QWidget:
        """Создаёт нижнюю панель с дневным прогрессом (слева)."""
        bottom_panel = QWidget()
        bottom_panel.setStyleSheet("background-color: transparent;")
        
        bottom_layout = QHBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(40, 15, 40, 15)
        bottom_layout.setSpacing(0)
        
        # Трекер прогресса слева
        tracker_frame = self._create_tracker_frame()
        tracker_frame.setFixedWidth(280)
        bottom_layout.addWidget(tracker_frame)
        
        bottom_layout.addStretch()  # Всё остальное пространство пустое
        
        return bottom_panel

    def _create_tracker_frame(self) -> QFrame:
        """Создаёт компактный фрейм с дневным прогрессом."""
        tracker_frame = QFrame()
        tracker_frame.setStyleSheet("background-color: transparent;")
        
        tracker_layout = QHBoxLayout(tracker_frame)
        tracker_layout.setContentsMargins(0, 0, 0, 0)
        tracker_layout.setSpacing(15)
        
        # Текст слева
        text_layout = QVBoxLayout()
        text_layout.setSpacing(3)
        
        label = QLabel("Сегодня:")
        label.setStyleSheet("""
            font-size: 13px;
            color: #888888;
            font-weight: bold;
        """)
        
        self.progress_text = QLabel("0 / 20 страниц")
        self.progress_text.setStyleSheet("""
            font-size: 15px;
            color: #4A9EFF;
            font-weight: bold;
        """)
        
        text_layout.addWidget(label)
        text_layout.addWidget(self.progress_text)
        
        # Прогресс-бар
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedWidth(150)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #3A3A3A;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4A9EFF, stop:1 #00D4FF);
                border-radius: 3px;
            }
        """)
        
        tracker_layout.addLayout(text_layout)
        tracker_layout.addWidget(self.progress_bar)
        
        return tracker_frame

    # --- НАВИГАЦИЯ И ФИЛЬТРАЦИЯ ---
    
    def on_filter_changed(self, index: int) -> None:
        """Обрабатывает изменение фильтра в выпадающем списке."""
        status_map = {
            0: "all",
            1: "reading",
            2: "completed",
            3: "planned"
        }
        self.current_filter_status = status_map.get(index, "all")
        logger.debug("Фильтр изменён на: %s", self.current_filter_status)
        self.load_books()

    def go_to_add_book(self) -> None:
        self.main_stack.setCurrentIndex(1)

    def go_to_library(self) -> None:
        self.main_stack.setCurrentIndex(0)
        self.load_books()
        self.update_profile_button()

    def go_to_settings(self) -> None:
        self.main_stack.setCurrentIndex(2)

    def update_profile_button(self) -> None:
        if self.profile_btn is None:
            return
        try:
            user_name, daily_goal = self.get_user_data()
            if user_name == self.user_name:
                return
            
            self.user_name = user_name
            self.daily_goal = daily_goal
            
            first_letter = user_name[0].upper() if user_name else "?"
            avatar = self._draw_avatar(first_letter)
            
            self.profile_btn.setIcon(QIcon())
            self.profile_btn.setIconSize(QSize(0, 0))
            self.profile_btn.setIcon(QIcon(avatar))
            self.profile_btn.setIconSize(QSize(AVATAR_SIZE, AVATAR_SIZE))
            
            logger.info("Аватар профиля обновлён для: %s", user_name)
        except Exception as e:
            logger.error("Ошибка при обновлении аватара: %s", e)

    def go_to_reading(self, book) -> None:
        logger.info("Переход к чтению книги: %s", book.title)
        if self.reading_widget is not None:
            self.main_stack.removeWidget(self.reading_widget)
            self.reading_widget.deleteLater()
            self.reading_widget = None

        self.reading_widget = ReadingWidget(book, self.controller)
        self.reading_widget.back_signal.connect(self.go_to_library)
        self.reading_widget.progress_saved_signal.connect(self.on_progress_saved)
        self.main_stack.addWidget(self.reading_widget)
        self.main_stack.setCurrentWidget(self.reading_widget)

    def go_to_edit_library(self) -> None:
        logger.debug("Переход на страницу редактирования библиотеки")
        if self.edit_library_widget is not None:
            self.main_stack.removeWidget(self.edit_library_widget)
            self.edit_library_widget.deleteLater()
            self.edit_library_widget = None

        self.edit_library_widget = EditLibraryWidget(self.controller)
        self.edit_library_widget.back_signal.connect(self.go_to_library)
        self.edit_library_widget.book_deleted_signal.connect(self.on_book_deleted)
        self.edit_library_widget.edit_book_signal.connect(self.open_edit_book_widget)
        
        self.main_stack.addWidget(self.edit_library_widget)
        self.main_stack.setCurrentWidget(self.edit_library_widget)

    def open_edit_book_widget(self, book) -> None:
        logger.info("Открытие редактирования книги: %s", book.title)
        if self.edit_book_widget is not None:
            self.main_stack.removeWidget(self.edit_book_widget)
            self.edit_book_widget.deleteLater()
            self.edit_book_widget = None
            
        self.edit_book_widget = EditBookWidget(book, self.controller)
        
        def on_back_from_edit():
            if self.edit_library_widget is not None:
                self.edit_library_widget.load_books()
            self.main_stack.setCurrentWidget(self.edit_library_widget)
            
        self.edit_book_widget.back_signal.connect(on_back_from_edit)
        self.edit_book_widget.book_edited_signal.connect(self.on_book_edited)
        
        self.main_stack.addWidget(self.edit_book_widget)
        self.main_stack.setCurrentWidget(self.edit_book_widget)

    # --- ОБРАБОТЧИКИ СИГНАЛОВ ---
    
    def on_book_added(self) -> None:
        logger.info("Книга добавлена, обновление списка")
        self.load_books()
        self.go_to_library()

    def on_book_deleted(self) -> None:
        logger.info("Книга удалена, обновление списка")
        self.load_books()

    def on_book_edited(self) -> None:
        logger.info("Книга отредактирована, обновление списка")
        self.load_books()

    def on_progress_saved(self, pages_read: int) -> None:
        logger.debug("Прогресс сохранён: +%d страниц", pages_read)
        self.update_tracker()

    # --- ДАННЫЕ ---
    
    def get_user_data(self) -> Tuple[str, int]:
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT name, daily_goal FROM user_profile LIMIT 1")
            row = cursor.fetchone()
        except Exception as e:
            logger.error("Ошибка при получении данных пользователя: %s", e)
            row = None
        finally:
            conn.close()
            
        if row:
            return row[0], row[1]
        
        logger.warning("Профиль пользователя не найден, используются значения по умолчанию")
        return DEFAULT_USER_NAME, DEFAULT_DAILY_GOAL
    
    def update_tracker(self) -> None:
        """Обновляет отображение дневного прогресса."""
        pages_read_today = self.controller.get_today_progress()
        
        if self.daily_goal <= 0:
            self.daily_goal = DEFAULT_DAILY_GOAL
        
        percentage = min(int((pages_read_today / self.daily_goal) * 100), 100)
        
        self.progress_bar.setValue(percentage)
        self.progress_text.setText(f"{pages_read_today} / {self.daily_goal} страниц")
        
        # Цвет прогресса
        if percentage >= 100:
            self.progress_bar.setStyleSheet("""
                QProgressBar { background-color: #3A3A3A; border-radius: 3px; }
                QProgressBar::chunk {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #00C853, stop:1 #69F0AE);
                    border-radius: 3px;
                }
            """)
            self.progress_text.setStyleSheet("""
                font-size: 15px;
                color: #00C853;
                font-weight: bold;
            """)
        else:
            self.progress_bar.setStyleSheet("""
                QProgressBar { background-color: #3A3A3A; border-radius: 3px; }
                QProgressBar::chunk {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #4A9EFF, stop:1 #00D4FF);
                    border-radius: 3px;
                }
            """)
            self.progress_text.setStyleSheet("""
                font-size: 15px;
                color: #4A9EFF;
                font-weight: bold;
            """)

    def load_books(self) -> None:
        """Загружает и отображает список книг с учётом фильтра."""
        logger.debug("Загрузка списка книг (фильтр: %s)", self.current_filter_status)
        
        if not hasattr(self, 'grid_layout') or self.grid_layout is None:
            logger.warning("grid_layout не инициализирован")
            return
            
        for i in reversed(range(self.grid_layout.count())):
            widget = self.grid_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        books = self.controller.get_all_books()
        
        # <-- ПРИМЕНЕНИЕ ФИЛЬТРА -->
        if self.current_filter_status != "all":
            books = [b for b in books if getattr(b, 'status', 'planned') == self.current_filter_status]
            
        logger.info("Отображено %d книг после фильтрации", len(books))
        
        row, col = 0, 0
        for book in books:
            card = BookCard(book, self.controller)
            card.book_clicked.connect(self.go_to_reading)
            self.grid_layout.addWidget(card, row, col)
            col += 1
            if col >= MAX_GRID_COLS:
                col = 0
                row += 1
        
        self.grid_layout.setRowStretch(row + 1, 1)
        self.update_tracker()