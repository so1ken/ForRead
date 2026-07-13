from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QSpinBox, QPushButton, QFileDialog,
    QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath, QIcon
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)

# Константы
COVER_WIDTH = 160
COVER_HEIGHT = 220
COVER_BORDER_RADIUS = 12
PAGE_MARGIN_X = 50
PAGE_MARGIN_Y = 40
PAGE_SPACING = 25
FORM_MARGIN = 40
FORM_SPACING = 20
COVER_SECTION_SPACING = 15
INPUT_HEIGHT = 45
BUTTON_COVER_HEIGHT = 45
BUTTON_DELETE_HEIGHT = 50
BUTTON_SAVE_HEIGHT = 50
BUTTON_SPACING = 15
HEADER_SPACING = 120
MAX_PAGES = 5000


class EditBookWidget(QWidget):
    """
    Виджет для редактирования существующей книги.
    
    Signals:
        back_signal: Эмитируется при возврате назад
        book_edited_signal: Эмитируется после успешного сохранения
    """
    back_signal = pyqtSignal()
    book_edited_signal = pyqtSignal()
    
    def __init__(self, book, controller):
        """
        Args:
            book: Объект Book для редактирования
            controller: BookController для работы с данными
        """
        super().__init__()
        self.book = book
        self.controller = controller
        self.cover_path: str = book.cover_path if book.cover_path else ""
        self.setStyleSheet("background-color: transparent;")
        self._setup_ui()
        logger.debug("EditBookWidget инициализирован для книги: %s", book.title)

    def _setup_ui(self) -> None:
        """Настройка пользовательского интерфейса."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_MARGIN_X, PAGE_MARGIN_Y, PAGE_MARGIN_X, PAGE_MARGIN_Y)
        layout.setSpacing(PAGE_SPACING)

        # Заголовок
        header_layout = self._create_header()
        layout.addLayout(header_layout)

        # Форма
        form_container = self._create_form()
        layout.addWidget(form_container)
        layout.addStretch()

    def _create_header(self) -> QHBoxLayout:
        """Создаёт заголовок с кнопкой назад."""
        header_layout = QHBoxLayout()
        
        btn_back = QPushButton("← Назад")
        btn_back.setObjectName("BackButton")
        btn_back.setFixedWidth(120)
        btn_back.clicked.connect(lambda: self.back_signal.emit())
        
        title = QLabel("Редактировать книгу")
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

    def _create_form(self) -> QFrame:
        """Создаёт форму редактирования."""
        form_container = QFrame()
        form_container.setObjectName("FormContainer")
        
        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(FORM_MARGIN, FORM_MARGIN, FORM_MARGIN, FORM_MARGIN)
        form_layout.setSpacing(FORM_SPACING)

        # Секция обложки
        cover_frame = self._create_cover_section()
        form_layout.addWidget(cover_frame)

        # Название
        title_layout = self._create_title_section()
        form_layout.addLayout(title_layout)

        # Автор
        author_layout = self._create_author_section()
        form_layout.addLayout(author_layout)

        # Страницы
        pages_layout = self._create_pages_section()
        form_layout.addLayout(pages_layout)

        # Кнопки
        btn_layout = self._create_buttons_section()
        form_layout.addLayout(btn_layout)

        return form_container

    def _create_cover_section(self) -> QFrame:
        """Создаёт секцию с превью обложки."""
        cover_frame = QFrame()
        cover_frame.setStyleSheet("background-color: transparent;")
        
        cover_layout = QVBoxLayout(cover_frame)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        cover_layout.setSpacing(15)  # Гарантированный отступ между картинкой и кнопкой
        cover_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)  # Центрируем всё содержимое
        
        self.cover_preview = QLabel()
        self.cover_preview.setFixedSize(COVER_WIDTH, COVER_HEIGHT)
        self.cover_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # ДОБАВЛЕНО: Сплошной фон и скругление, чтобы блок был "твердым" и не просвечивал
        self.cover_preview.setStyleSheet(f"""
            QLabel {{
                background-color: #2A2A2A;
                border-radius: {COVER_BORDER_RADIUS}px;
            }}
        """)
        
        if self.cover_path:
            self._load_cover_preview(self.cover_path)
        else:
            # Если обложки нет, показываем аккуратную заглушку
            self.cover_preview.setText("Нет обложки")
            self.cover_preview.setStyleSheet(f"""
                QLabel {{
                    background-color: #2A2A2A;
                    color: #666666;
                    font-size: 14px;
                    border-radius: {COVER_BORDER_RADIUS}px;
                }}
            """)
        
        btn_cover = QPushButton("Изменить обложку")
        btn_cover.setObjectName("PrimaryButton")
        btn_cover.setFixedHeight(BUTTON_COVER_HEIGHT)
        btn_cover.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cover.clicked.connect(self._select_cover)
        
        # Убираем alignment из addWidget, так как мы уже выровняли весь layout
        cover_layout.addWidget(self.cover_preview)
        cover_layout.addWidget(btn_cover)
        
        return cover_frame

    def _create_title_section(self) -> QHBoxLayout:
        """Создаёт секцию с полем названия."""
        title_layout = QHBoxLayout()
        
        title_label = QLabel("Название:")
        title_label.setStyleSheet("""
            font-size: 16px; 
            color: #AAAAAA;
            background-color: transparent;
            border: none;
        """)
        
        self.title_input = QLineEdit(self.book.title)
        self.title_input.setFixedHeight(INPUT_HEIGHT)
        self.title_input.setStyleSheet("""
            QLineEdit {
                background-color: #2A2A2A;
                border: 2px solid #3A3A3A;
                border-radius: 10px;
                padding: 0 20px;
                font-size: 15px;
                color: #FFFFFF;
            }
            QLineEdit:focus {
                border: 2px solid #4A9EFF;
            }
        """)
        
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        title_layout.addWidget(self.title_input)
        
        return title_layout

    def _create_author_section(self) -> QHBoxLayout:
        """Создаёт секцию с полем автора."""
        author_layout = QHBoxLayout()
        
        author_label = QLabel("Автор:")
        author_label.setStyleSheet("""
            font-size: 16px; 
            color: #AAAAAA;
            background-color: transparent;
            border: none;
        """)
        
        self.author_input = QLineEdit(self.book.author)
        self.author_input.setFixedHeight(INPUT_HEIGHT)
        self.author_input.setStyleSheet("""
            QLineEdit {
                background-color: #2A2A2A;
                border: 2px solid #3A3A3A;
                border-radius: 10px;
                padding: 0 20px;
                font-size: 15px;
                color: #FFFFFF;
            }
            QLineEdit:focus {
                border: 2px solid #4A9EFF;
            }
        """)
        
        author_layout.addWidget(author_label)
        author_layout.addStretch()
        author_layout.addWidget(self.author_input)
        
        return author_layout

    def _create_pages_section(self) -> QHBoxLayout:
        """Создаёт секцию с полем количества страниц."""
        pages_layout = QHBoxLayout()
        
        pages_label = QLabel("Страниц:")
        pages_label.setStyleSheet("""
            font-size: 16px; 
            color: #AAAAAA;
            background-color: transparent;
            border: none;
        """)
        
        self.pages_input = QSpinBox()
        self.pages_input.setRange(1, MAX_PAGES)
        self.pages_input.setValue(self.book.pages_total)
        self.pages_input.setFixedWidth(150)
        self.pages_input.setFixedHeight(INPUT_HEIGHT)
        self.pages_input.setStyleSheet("""
            QSpinBox {
                background-color: #2A2A2A;
                border: 2px solid #3A3A3A;
                border-radius: 10px;
                padding: 0 15px;
                font-size: 15px;
                color: #FFFFFF;
            }
            QSpinBox:focus {
                border: 2px solid #4A9EFF;
            }
        """)
        
        pages_layout.addWidget(pages_label)
        pages_layout.addStretch()
        pages_layout.addWidget(self.pages_input)
        
        return pages_layout

    def _create_buttons_section(self) -> QHBoxLayout:
        """Создаёт секцию с кнопками удаления и сохранения."""
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(BUTTON_SPACING)
        
        btn_delete = QPushButton("Удалить книгу")
        btn_delete.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF4444, stop:1 #FF6B6B);
                border: none;
                border-radius: 12px;
                font-size: 16px;
                font-weight: bold;
                color: #FFFFFF;
                padding: 0 20px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF5555, stop:1 #FF7B7B);
            }
        """)
        btn_delete.setFixedHeight(BUTTON_DELETE_HEIGHT)
        btn_delete.clicked.connect(self._delete_book)
        
        btn_save = QPushButton("Сохранить")
        btn_save.setObjectName("PrimaryButton")
        btn_save.setFixedHeight(BUTTON_SAVE_HEIGHT)
        btn_save.clicked.connect(self._save_book)
        
        btn_layout.addWidget(btn_delete)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        
        return btn_layout

    def _load_cover_preview(self, path: str) -> None:
        """
        Загружает и отображает превью обложки.
        
        Args:
            path: Путь к файлу обложки (абсолютный или относительный)
        """
        try:
            absolute_path = self.controller.get_absolute_path(path)
            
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
                path_obj = QPainterPath()
                path_obj.addRoundedRect(
                    QRectF(0, 0, COVER_WIDTH, COVER_HEIGHT),
                    COVER_BORDER_RADIUS, COVER_BORDER_RADIUS
                )
                painter.setClipPath(path_obj)
                painter.drawPixmap(0, 0, pixmap)
            finally:
                painter.end()
            
            self.cover_preview.setPixmap(rounded)
            logger.debug("Превью обложки загружено: %s", path)
            
        except Exception as e:
            logger.error("Ошибка загрузки превью обложки '%s': %s", path, e)

    def _select_cover(self) -> None:
        """Открывает диалог выбора файла обложки."""
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Выбрать обложку", "", 
            "Images (*.png *.jpg *.jpeg *.webp)"
        )
        
        if file_name:
            self.cover_path = file_name
            self._load_cover_preview(file_name)
            logger.info("Выбрана новая обложка: %s", file_name)

    def _validate_inputs(self) -> bool:
        """
        Валидирует введённые данные.
        
        Returns:
            True если данные валидны
        """
        title = self.title_input.text().strip()
        
        if not title:
            logger.warning("Попытка сохранить книгу без названия")
            QMessageBox.warning(self, "Ошибка", "Название не может быть пустым!")
            self.title_input.setFocus()
            return False
        
        return True

    def _save_book(self) -> None:
        """Сохраняет изменения книги."""
        if not self._validate_inputs():
            return
        
        title = self.title_input.text().strip()
        author = self.author_input.text().strip()
        pages = self.pages_input.value()
        
        logger.info(
            "Сохранение изменений книги ID=%d: title='%s', pages=%d",
            self.book.id, title, pages
        )
        
        try:
            success = self.controller.update_book(self.book.id, title, author, pages)
            
            # Обновляем обложку если она изменилась
            if self.cover_path and self.cover_path != self.book.cover_path:
                logger.info("Обновление обложки для книги ID=%d", self.book.id)
                cover_success = self.controller.update_book_cover(self.book.id, self.cover_path)
                if not cover_success:
                    logger.error("Не удалось обновить обложку")
            
            if success:
                QMessageBox.information(self, "Успех", "Книга обновлена!")
                self.book_edited_signal.emit()
                self.back_signal.emit()
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось сохранить изменения!")
                
        except Exception as e:
            logger.error("Исключение при сохранении книги ID=%d: %s", self.book.id, e)
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")

    def _delete_book(self) -> None:
        """Удаляет книгу с подтверждением."""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Вы уверены что хотите удалить книгу \"{self.book.title}\"?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            logger.info("Удаление книги ID=%d: %s", self.book.id, self.book.title)
            
            try:
                if self.controller.delete_book(self.book.id):
                    QMessageBox.information(self, "Успех", "Книга удалена!")
                    self.book_edited_signal.emit()
                    self.back_signal.emit()
                else:
                    QMessageBox.critical(self, "Ошибка", "Не удалось удалить книгу!")
            except Exception as e:
                logger.error("Исключение при удалении книги ID=%d: %s", self.book.id, e)
                QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")