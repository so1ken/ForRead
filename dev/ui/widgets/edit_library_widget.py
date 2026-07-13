from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QFrame, QGridLayout, QScrollArea,
    QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)

# Константы для EditBookCard
CARD_WIDTH = 280
CARD_HEIGHT = 120
CARD_MARGIN_X = 15
CARD_MARGIN_Y = 10
CARD_SPACING = 15
COVER_WIDTH = 80
COVER_HEIGHT = 100
COVER_BORDER_RADIUS = 8
COVER_FONT_SIZE = 30
INFO_SPACING = 5
TITLE_FONT_SIZE = 16
AUTHOR_FONT_SIZE = 13
BUTTON_SPACING = 8
BUTTON_HEIGHT = 35
BUTTON_PADDING_X = 15
BUTTON_PADDING_Y = 8
BUTTON_FONT_SIZE = 13

# Константы для EditLibraryWidget
PAGE_MARGIN_X = 40
PAGE_MARGIN_Y = 30
PAGE_SPACING = 20
HEADER_SPACING = 120
GRID_SPACING = 15
MAX_COLS = 2
NO_BOOKS_FONT_SIZE = 20


class EditBookCard(QFrame):
    """
    Карточка книги для режима редактирования библиотеки.
    
    Signals:
        edit_clicked: Эмитируется при клике "Изменить"
        delete_clicked: Эмитируется при клике "Удалить"
    """
    edit_clicked = pyqtSignal(object)
    delete_clicked = pyqtSignal(object)
    
    def __init__(self, book, controller):
        super().__init__()
        self.book = book
        self.controller = controller
        self.setObjectName("BookCard")
        self.setFixedSize(CARD_WIDTH, CARD_HEIGHT)
        self.setup_ui()
        logger.debug("EditBookCard создан для книги: %s", book.title)

    def setup_ui(self) -> None:
        """Настройка интерфейса карточки."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(CARD_MARGIN_X, CARD_MARGIN_Y, CARD_MARGIN_X, CARD_MARGIN_Y)
        layout.setSpacing(CARD_SPACING)

        # Мини обложка
        cover_label = self._create_cover_label()
        layout.addWidget(cover_label)

        # Информация о книге
        info_layout = self._create_info_section()
        layout.addLayout(info_layout, 1)

        # Кнопки действий
        btn_layout = self._create_buttons_section()
        layout.addLayout(btn_layout)

    def _create_cover_label(self) -> QLabel:
        """Создаёт label с мини-обложкой."""
        cover_label = QLabel()
        cover_label.setFixedSize(COVER_WIDTH, COVER_HEIGHT)
        cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        if self.book.cover_path:
            pixmap = self._load_cover_pixmap()
            if pixmap:
                cover_label.setPixmap(pixmap)
            else:
                self._set_placeholder(cover_label)
        else:
            self._set_placeholder(cover_label)
        
        return cover_label

    def _load_cover_pixmap(self) -> Optional[QPixmap]:
        """Загружает и обрабатывает мини-обложку."""
        try:
            absolute_path = self.controller.get_absolute_path(self.book.cover_path)
            
            pixmap = QPixmap(absolute_path).scaled(
                COVER_WIDTH, COVER_HEIGHT,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            
            rounded = QPixmap(COVER_WIDTH, COVER_HEIGHT)
            rounded.fill(Qt.GlobalColor.transparent)
            
            painter = QPainter(rounded)
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                clip_path = QPainterPath()
                clip_path.addRoundedRect(
                    QRectF(0, 0, COVER_WIDTH, COVER_HEIGHT),
                    COVER_BORDER_RADIUS, COVER_BORDER_RADIUS
                )
                painter.setClipPath(clip_path)
                painter.drawPixmap(0, 0, pixmap)
            finally:
                painter.end()
            
            return rounded
            
        except Exception as e:
            logger.error("Ошибка загрузки обложки для '%s': %s", self.book.title, e)
            return None

    def _set_placeholder(self, label: QLabel) -> None:
        """Устанавливает placeholder для карточки без обложки."""
        label.setText("")
        label.setStyleSheet(f"""
            font-size: {COVER_FONT_SIZE}px;
            background-color: #2A2A2A;
            border-radius: {COVER_BORDER_RADIUS}px;
        """)

    def _create_info_section(self) -> QVBoxLayout:
        """Создаёт секцию с информацией о книге."""
        info_layout = QVBoxLayout()
        info_layout.setSpacing(INFO_SPACING)
        
        title_lbl = QLabel(self.book.title)
        title_lbl.setStyleSheet(f"""
            font-weight: bold;
            font-size: {TITLE_FONT_SIZE}px;
            color: #FFFFFF;
            background-color: transparent;
            border: none;
        """)
        title_lbl.setWordWrap(True)
        
        author_lbl = QLabel(self.book.author)
        author_lbl.setStyleSheet(f"""
            color: #AAAAAA;
            font-size: {AUTHOR_FONT_SIZE}px;
            background-color: transparent;
            border: none;
        """)
        
        info_layout.addWidget(title_lbl)
        info_layout.addWidget(author_lbl)
        info_layout.addStretch()
        
        return info_layout

    def _create_buttons_section(self) -> QVBoxLayout:
        """Создаёт секцию с кнопками действий."""
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(BUTTON_SPACING)
        
        btn_edit = QPushButton("Изменить")
        btn_edit.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4A9EFF, stop:1 #00D4FF);
                border: none;
                border-radius: 8px;
                font-size: {BUTTON_FONT_SIZE}px;
                font-weight: bold;
                color: #FFFFFF;
                padding: {BUTTON_PADDING_Y}px {BUTTON_PADDING_X}px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #5AAAFF, stop:1 #10E4FF);
            }}
        """)
        btn_edit.setFixedHeight(BUTTON_HEIGHT)
        btn_edit.clicked.connect(lambda: self.edit_clicked.emit(self.book))
        
        btn_delete = QPushButton("Удалить")
        btn_delete.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF4444, stop:1 #FF6B6B);
                border: none;
                border-radius: 8px;
                font-size: {BUTTON_FONT_SIZE}px;
                font-weight: bold;
                color: #FFFFFF;
                padding: {BUTTON_PADDING_Y}px {BUTTON_PADDING_X}px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF5555, stop:1 #FF7B7B);
            }}
        """)
        btn_delete.setFixedHeight(BUTTON_HEIGHT)
        btn_delete.clicked.connect(lambda: self.delete_clicked.emit(self.book))
        
        btn_layout.addWidget(btn_edit)
        btn_layout.addWidget(btn_delete)
        
        return btn_layout


class EditLibraryWidget(QWidget):
    """
    Виджет для редактирования библиотеки книг.
    
    Signals:
        back_signal: Эмитируется при возврате назад
        edit_book_signal: Эмитируется при выборе книги для редактирования
        book_deleted_signal: Эмитируется после удаления книги
    """
    back_signal = pyqtSignal()
    edit_book_signal = pyqtSignal(object)
    book_deleted_signal = pyqtSignal()
    
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setStyleSheet("background-color: transparent;")
        self.setup_ui()
        logger.debug("EditLibraryWidget инициализирован")

    def setup_ui(self) -> None:
        """Настройка пользовательского интерфейса."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_MARGIN_X, PAGE_MARGIN_Y, PAGE_MARGIN_X, PAGE_MARGIN_Y)
        layout.setSpacing(PAGE_SPACING)

        # Заголовок
        header_layout = self._create_header()
        layout.addLayout(header_layout)

        # Скролл с книгами
        scroll = self._create_scroll_area()
        layout.addWidget(scroll)

        # Загружаем книги
        self.load_books()

    def _create_header(self) -> QHBoxLayout:
        """Создаёт заголовок с кнопкой назад."""
        header_layout = QHBoxLayout()
        
        btn_back = QPushButton("← Назад")
        btn_back.setObjectName("BackButton")
        btn_back.setFixedWidth(120)
        btn_back.clicked.connect(lambda: self.back_signal.emit())
        
        title = QLabel("Редактировать библиотеку")
        title.setStyleSheet("""
            font-size: 28px; 
            font-weight: bold; 
            color: #FFFFFF;
            background-color: transparent;
            border: none;
        """)
        
        header_layout.addWidget(btn_back)
        header_layout.addStretch()
        header_layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        header_layout.addStretch()
        header_layout.addSpacing(HEADER_SPACING)
        
        return header_layout

    def _create_scroll_area(self) -> QScrollArea:
        """Создаёт область прокрутки с сеткой книг."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical {
                background: #2A2A2A;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #4A4A4A;
                border-radius: 4px;
                min-height: 30px;
            }
        """)
        
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        
        self.grid_layout = QGridLayout(scroll_content)
        self.grid_layout.setSpacing(GRID_SPACING)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        scroll.setWidget(scroll_content)
        
        return scroll

    def load_books(self) -> None:
        """Загружает и отображает список книг."""
        logger.debug("Загрузка списка книг для редактирования")
        
        # Очистка текущих виджетов
        self._clear_grid()

        books = self.controller.get_all_books()
        
        if not books:
            logger.info("Библиотека пуста")
            self._show_empty_state()
            return

        logger.info("Загружено %d книг для редактирования", len(books))
        
        row, col = 0, 0
        
        for book in books:
            card = EditBookCard(book, self.controller)
            card.edit_clicked.connect(self.on_edit_book)
            card.delete_clicked.connect(self.on_delete_book)
            self.grid_layout.addWidget(card, row, col)
            col += 1
            if col >= MAX_COLS:
                col = 0
                row += 1

    def _clear_grid(self) -> None:
        """Очищает сетку от всех виджетов."""
        for i in reversed(range(self.grid_layout.count())):
            widget = self.grid_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

    def _show_empty_state(self) -> None:
        """Отображает сообщение о пустой библиотеке."""
        no_books_lbl = QLabel("Библиотека пуста")
        no_books_lbl.setStyleSheet(f"""
            font-size: {NO_BOOKS_FONT_SIZE}px;
            color: #AAAAAA;
            background-color: transparent;
            border: none;
        """)
        no_books_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.grid_layout.addWidget(no_books_lbl, 0, 0)

    def on_edit_book(self, book) -> None:
        """Обработчик клика по кнопке 'Изменить'."""
        logger.info("Выбрана книга для редактирования: %s", book.title)
        self.edit_book_signal.emit(book)

    def on_delete_book(self, book) -> None:
        """Обработчик клика по кнопке 'Удалить' с подтверждением."""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить книгу \"{book.title}\"?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            logger.info("Подтверждено удаление книги: %s", book.title)
            
            try:
                if self.controller.delete_book(book.id):
                    QMessageBox.information(self, "Успех", "Книга удалена!")
                    self.book_deleted_signal.emit()
                    self.load_books()
                else:
                    QMessageBox.critical(self, "Ошибка", "Не удалось удалить книгу!")
            except Exception as e:
                logger.error("Ошибка при удалении книги '%s': %s", book.title, e)
                QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")