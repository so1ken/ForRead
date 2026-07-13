import os
from typing import Tuple, Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
    QFrame, QLabel, QPushButton, QGridLayout, 
    QScrollArea, QStackedWidget, QProgressBar,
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

BUTTON_HEIGHT = 50
ADD_BUTTON_WIDTH = 220
EDIT_BUTTON_WIDTH = 200
BUTTON_FONT_SIZE = 16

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
    """
    Главное окно приложения ForRead.
    Управляет навигацией между страницами и отображением библиотеки.
    """
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ForRead")
        self.default_size = QSize(*DEFAULT_WINDOW_SIZE)
        self.resize(self.default_size)
        self.setMinimumSize(*MIN_WINDOW_SIZE)
        
        self.controller = BookController()
        self.daily_goal: int = DEFAULT_DAILY_GOAL
        
        # Виджеты, которые могут пересоздаваться
        self.reading_widget: Optional[ReadingWidget] = None
        self.edit_library_widget: Optional[EditLibraryWidget] = None
        self.edit_book_widget: Optional[EditBookWidget] = None

        # Кнопка профиля (для обновления аватара)
        self.profile_btn: Optional[QPushButton] = None
        self.user_name: str = DEFAULT_USER_NAME

        self._setup_window_icon()
        self.setup_ui()
        self.load_books()
        
        logger.info("MainWindow инициализирован")

    def _setup_window_icon(self) -> None:
        """Устанавливает иконку окна приложения."""
        from utils.paths import get_resource_path
        
        icon_path = get_resource_path("ui/assets/icon.png")

        if os.path.exists(icon_path):
            icon = QIcon(icon_path)
            if icon.isNull():
                logger.error("Иконка загрузилась как null: %s", icon_path)
            else:
                self.setWindowIcon(icon)
                logger.info("Иконка окна установлена: %s", icon_path)
        else:
            logger.warning("Файл иконки не найден: %s", icon_path)

    def setup_ui(self) -> None:
        """Настраивает основной интерфейс окна."""
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Основная часть (Сайдбар + Контент)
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

        # Нативный инструмент изменения размера (в правом нижнем углу)
        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(SIZE_GRIP_SIZE, SIZE_GRIP_SIZE)
        self.size_grip.setStyleSheet("background-color: transparent;")

    def resizeEvent(self, event) -> None:
        """Перемещает SizeGrip в правый нижний угол при ресайзе."""
        super().resizeEvent(event)
        self.size_grip.move(
            self.width() - SIZE_GRIP_SIZE, 
            self.height() - SIZE_GRIP_SIZE
        )

    def _create_sidebar(self) -> QFrame:
        """Создаёт боковую панель с аватаром и настройками."""
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(
            SIDEBAR_MARGIN, SIDEBAR_MARGIN, 
            SIDEBAR_MARGIN, SIDEBAR_MARGIN
        )
        sidebar_layout.setSpacing(SIDEBAR_SPACING)

        # Загружаем данные пользователя
        user_name, daily_goal = self.get_user_data()
        self.daily_goal = daily_goal

        # Кнопка профиля с аватаром
        profile_btn = self._create_profile_button(user_name)
        sidebar_layout.addWidget(profile_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        
        sidebar_layout.addStretch()

        # Кнопка настроек
        btn_settings = self._create_settings_button()
        sidebar_layout.addWidget(btn_settings, alignment=Qt.AlignmentFlag.AlignCenter)
        
        return sidebar

    def _create_profile_button(self, user_name: str) -> QPushButton:
        """Создаёт кнопку профиля с аватаром (первая буква имени)."""
        self.user_name = user_name
        first_letter = user_name[0].upper() if user_name else "?"
        
        profile_btn = QPushButton()
        profile_btn.setFixedSize(AVATAR_SIZE, AVATAR_SIZE)
        profile_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Рисуем круглый аватар
        avatar = self._draw_avatar(first_letter)
        
        profile_btn.setStyleSheet("""
            QPushButton { border: none; border-radius: 25px; }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.1); }
        """)
        profile_btn.setIcon(QIcon(avatar))
        profile_btn.setIconSize(QSize(AVATAR_SIZE, AVATAR_SIZE))
        
        # Сохраняем ссылку для последующего обновления
        self.profile_btn = profile_btn
        return profile_btn

    def _draw_avatar(self, letter: str) -> QPixmap:
        """
        Рисует круглый аватар с буквой.
        
        Args:
            letter: Буква для отображения
            
        Returns:
            QPixmap с нарисованным аватаром
        """
        avatar = QPixmap(AVATAR_SIZE, AVATAR_SIZE)
        avatar.fill(Qt.GlobalColor.transparent)
        
        # Фон
        painter = QPainter(avatar)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        path = QPainterPath()
        path.addEllipse(QRectF(0, 0, AVATAR_SIZE, AVATAR_SIZE))
        painter.setClipPath(path)
        painter.fillRect(0, 0, AVATAR_SIZE, AVATAR_SIZE, QColor("#4A9EFF"))
        painter.end()
        
        # Буква
        painter = QPainter(avatar)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#FFFFFF"))
        font = QFont("Segoe UI", AVATAR_FONT_SIZE, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(avatar.rect(), Qt.AlignmentFlag.AlignCenter, letter)
        painter.end()
        
        return avatar

    def _create_settings_button(self) -> QPushButton:
        """Создаёт кнопку настроек."""
        btn_settings = QPushButton()
        btn_settings.setFixedSize(SETTINGS_BUTTON_SIZE, SETTINGS_BUTTON_SIZE)
        btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_settings.setStyleSheet("""
            QPushButton { border: none; border-radius: 25px; font-size: 24px; }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.1); }
        """)
        btn_settings.setText("⚙")
        btn_settings.clicked.connect(self.go_to_settings)
        
        return btn_settings

    def _create_library_page(self) -> QWidget:
        """Создаёт страницу библиотеки с книгами."""
        page = QWidget()
        page.setObjectName("LibraryPage")
        
        layout = QVBoxLayout(page)
        layout.setContentsMargins(
            PAGE_MARGIN_X, PAGE_MARGIN_TOP, 
            PAGE_MARGIN_X, PAGE_MARGIN_BOTTOM
        )
        layout.setSpacing(PAGE_SPACING)

        # Заголовок
        title_lbl = self._create_page_title("Мои книги")
        layout.addWidget(title_lbl)

        # Скролл с книгами
        scroll = self._create_book_scroll()
        layout.addWidget(scroll)

        # Нижняя панель с кнопками и трекером
        bottom_panel = self._create_bottom_panel()
        layout.addWidget(bottom_panel)
        
        return page

    def _create_page_title(self, text: str) -> QLabel:
        """Создаёт заголовок страницы."""
        title_lbl = QLabel(text)
        title_lbl.setStyleSheet(f"""
            font-size: {TITLE_FONT_SIZE}px; 
            font-weight: bold; 
            color: #FFFFFF;
            background-color: transparent; 
            border: none;
        """)
        return title_lbl

    def _create_book_scroll(self) -> QScrollArea:
        """Создаёт область прокрутки с сеткой книг."""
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
        self.grid_layout.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )
        
        scroll.setWidget(scroll_content)
        
        return scroll

    def _create_bottom_panel(self) -> QWidget:
        """Создаёт нижнюю панель с кнопками и трекером прогресса."""
        bottom_panel = QWidget()
        bottom_panel.setStyleSheet("background-color: transparent;")
        
        bottom_layout = QHBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(0, 15, 0, 15)
        bottom_layout.setSpacing(20)

        # Кнопка добавления книги
        btn_add = self._create_action_button(
            "+ Добавить книгу", 
            "#4A9EFF", "#00D4FF",
            "#5AAAFF", "#10E4FF"
        )
        btn_add.setFixedWidth(ADD_BUTTON_WIDTH)
        btn_add.clicked.connect(self.go_to_add_book)
        bottom_layout.addWidget(btn_add)

        # Кнопка редактирования
        btn_edit = self._create_action_button(
            "Редактировать",
            "#9C27B0", "#BA68C8",
            "#AB47BC", "#CA88D8"
        )
        btn_edit.setFixedWidth(EDIT_BUTTON_WIDTH)
        btn_edit.clicked.connect(self.go_to_edit_library)
        bottom_layout.addWidget(btn_edit)

        # Трекер прогресса
        tracker_frame = self._create_tracker_frame()
        bottom_layout.addWidget(tracker_frame)
        
        bottom_layout.addStretch()
        
        return bottom_panel

    def _create_action_button(
        self, text: str, 
        color1_start: str, color1_end: str,
        color2_start: str, color2_end: str
    ) -> QPushButton:
        """
        Создаёт кнопку действия с градиентом.
        
        Args:
            text: Текст кнопки
            color1_start, color1_end: Цвета градиента в обычном состоянии
            color2_start, color2_end: Цвета градиента при наведении
            
        Returns:
            Настроенный QPushButton
        """
        btn = QPushButton(text)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 {color1_start}, stop:1 {color1_end});
                border: none; 
                border-radius: 25px; 
                font-size: {BUTTON_FONT_SIZE}px; 
                font-weight: bold; 
                color: #FFFFFF; 
                padding: 0 30px;
            }}
            QPushButton:hover {{ 
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 {color2_start}, stop:1 {color2_end}); 
            }}
        """)
        btn.setFixedHeight(BUTTON_HEIGHT)
        return btn

    def _create_tracker_frame(self) -> QFrame:
        """Создаёт фрейм с трекером дневного прогресса."""
        tracker_frame = QFrame()
        tracker_frame.setObjectName("TrackerFrame")
        
        tracker_layout = QVBoxLayout(tracker_frame)
        tracker_layout.setContentsMargins(
            TRACKER_MARGIN_X, TRACKER_MARGIN_Y,
            TRACKER_MARGIN_X, TRACKER_MARGIN_Y
        )
        tracker_layout.setSpacing(TRACKER_SPACING)
        
        tracker_label = QLabel("Сегодняшний прогресс")
        tracker_label.setStyleSheet(
            f"font-size: {TRACKER_LABEL_FONT}px; "
            f"font-weight: bold; "
            f"color: #AAAAAA; "
            f"border: none;"
        )
        tracker_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(PROGRESS_BAR_HEIGHT)
        
        self.progress_text = QLabel("0 / 0 страниц (0%)")
        self.progress_text.setStyleSheet(
            f"font-size: {PROGRESS_TEXT_FONT}px; "
            f"color: #4A9EFF; "
            f"font-weight: bold; "
            f"border: none;"
        )
        self.progress_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        tracker_layout.addWidget(tracker_label)
        tracker_layout.addWidget(self.progress_bar)
        tracker_layout.addWidget(self.progress_text)
        
        return tracker_frame

    # --- НАВИГАЦИЯ ---
    
    def go_to_add_book(self) -> None:
        """Переход на страницу добавления книги."""
        logger.debug("Переход на страницу добавления книги")
        self.main_stack.setCurrentIndex(1)

    def go_to_library(self) -> None:
        """Переход на главную страницу библиотеки."""
        logger.debug("Переход на страницу библиотеки")
        self.main_stack.setCurrentIndex(0)
        self.load_books()
        self.update_profile_button()

    def go_to_settings(self) -> None:
        """Переход на страницу настроек."""
        logger.debug("Переход на страницу настроек")
        self.main_stack.setCurrentIndex(2)

    def update_profile_button(self) -> None:
        """Обновляет аватар профиля при изменении имени пользователя."""
        if self.profile_btn is None:
            logger.debug("profile_btn не инициализирован, пропускаем обновление")
            return
        
        try:
            # Получаем актуальные данные из БД
            user_name, daily_goal = self.get_user_data()
            
            # Проверяем, изменилось ли имя
            if user_name == self.user_name:
                logger.debug("Имя не изменилось, обновление не требуется")
                return
            
            logger.info("Обновление аватара: %s -> %s", self.user_name, user_name)
            self.user_name = user_name
            self.daily_goal = daily_goal
            
            # Перерисовываем аватар
            first_letter = user_name[0].upper() if user_name else "?"
            avatar = self._draw_avatar(first_letter)
            
            # Очищаем старую иконку перед установкой новой (важно для памяти!)
            self.profile_btn.setIcon(QIcon())
            self.profile_btn.setIconSize(QSize(0, 0))
            
            # Устанавливаем новую иконку
            self.profile_btn.setIcon(QIcon(avatar))
            self.profile_btn.setIconSize(QSize(AVATAR_SIZE, AVATAR_SIZE))
            
            logger.info("Аватар профиля обновлён для: %s", user_name)
            
        except Exception as e:
            logger.error("Ошибка при обновлении аватара: %s", e)
            # Не даем приложению упасть из-за аватара

    def go_to_reading(self, book) -> None:
        """
        Переход на страницу чтения книги.
        
        Args:
            book: Объект Book для чтения
        """
        logger.info("Переход к чтению книги: %s", book.title)
        
        # Удаляем старый виджет чтения если есть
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
        """Переход на страницу редактирования библиотеки."""
        logger.debug("Переход на страницу редактирования библиотеки")
        
        # Удаляем старый виджет если есть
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
        """
        Открывает виджет редактирования конкретной книги.
        
        Args:
            book: Объект Book для редактирования
        """
        logger.info("Открытие редактирования книги: %s", book.title)
        
        # Удаляем старый виджет если есть
        if self.edit_book_widget is not None:
            self.main_stack.removeWidget(self.edit_book_widget)
            self.edit_book_widget.deleteLater()
            self.edit_book_widget = None
            
        self.edit_book_widget = EditBookWidget(book, self.controller)
        
        def on_back_from_edit():
            """Возврат к списку редактирования с обновлением."""
            if self.edit_library_widget is not None:
                self.edit_library_widget.load_books()
            self.main_stack.setCurrentWidget(self.edit_library_widget)
            
        self.edit_book_widget.back_signal.connect(on_back_from_edit)
        self.edit_book_widget.book_edited_signal.connect(self.on_book_edited)
        
        self.main_stack.addWidget(self.edit_book_widget)
        self.main_stack.setCurrentWidget(self.edit_book_widget)

    # --- ОБРАБОТЧИКИ СИГНАЛОВ ---
    
    def on_book_added(self) -> None:
        """Вызывается после добавления новой книги."""
        logger.info("Книга добавлена, обновление списка")
        self.load_books()
        self.go_to_library()

    def on_book_deleted(self) -> None:
        """Вызывается после удаления книги."""
        logger.info("Книга удалена, обновление списка")
        self.load_books()

    def on_book_edited(self) -> None:
        """Вызывается после редактирования книги."""
        logger.info("Книга отредактирована, обновление списка")
        self.load_books()

    def on_progress_saved(self, pages_read: int) -> None:
        """
        Вызывается после сохранения прогресса чтения.
        
        Args:
            pages_read: Количество прочитанных страниц
        """
        logger.debug("Прогресс сохранён: +%d страниц", pages_read)
        self.update_tracker()

    # --- ДАННЫЕ ---
    
    def get_user_data(self) -> Tuple[str, int]:
        """
        Получает данные профиля пользователя из БД.
        
        Returns:
            Кортеж (имя, дневная_цель). 
            Возвращает значения по умолчанию если профиль не найден.
        """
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
        """Обновляет отображение дневного прогресса чтения."""
        pages_read_today = self.controller.get_today_progress()
        
        # Защита от деления на ноль
        if self.daily_goal <= 0:
            logger.warning("daily_goal=%d, используется значение по умолчанию", self.daily_goal)
            self.daily_goal = DEFAULT_DAILY_GOAL
        
        percentage = min(int((pages_read_today / self.daily_goal) * 100), 100)
        
        self.progress_bar.setValue(percentage)
        self.progress_text.setText(
            f"{pages_read_today} / {self.daily_goal} страниц ({percentage}%)"
        )
        
        # Меняем цвет прогресс-бара в зависимости от выполнения цели
        if percentage >= 100:
            self.progress_bar.setStyleSheet("""
                QProgressBar { background-color: #2A2A2A; border-radius: 7px; }
                QProgressBar::chunk { 
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                        stop:0 #00C853, stop:1 #69F0AE); 
                    border-radius: 7px; 
                }
            """)
        else:
            self.progress_bar.setStyleSheet("""
                QProgressBar { background-color: #2A2A2A; border-radius: 7px; }
                QProgressBar::chunk { 
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                        stop:0 #4A9EFF, stop:1 #00D4FF); 
                    border-radius: 7px; 
                }
            """)

    def load_books(self) -> None:
        """Загружает и отображает список книг в сетке."""
        logger.debug("Загрузка списка книг")
        
        # Очищаем текущую сетку
        if not hasattr(self, 'grid_layout') or self.grid_layout is None:
            logger.warning("grid_layout не инициализирован")
            return
            
        for i in reversed(range(self.grid_layout.count())):
            widget = self.grid_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        books = self.controller.get_all_books()
        logger.info("Загружено %d книг", len(books))
        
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