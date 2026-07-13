from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QSpinBox, QPushButton, QFileDialog,
    QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF, QSize
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)

# Константы
COVER_WIDTH = 160
COVER_HEIGHT = 220
COVER_BORDER_RADIUS = 12
INPUT_HEIGHT = 50
BUTTON_HEIGHT = 45
SAVE_BUTTON_HEIGHT = 55
FORM_MARGIN = 40
FORM_SPACING = 20
PAGE_LAYOUT_MARGIN = 50
PAGE_LAYOUT_SPACING = 25
MAX_PAGES = 10000
DEFAULT_PAGES = 100


class AddBookWidget(QWidget):
    """
    Виджет для добавления новой книги.
    
    Signals:
        back_signal: Эмитируется при нажатии кнопки "Назад"
        book_added_signal: Эмитируется после успешного добавления книги
        error_occurred: Эмитируется при ошибке с сообщением
    """
    back_signal = pyqtSignal()
    book_added_signal = pyqtSignal()
    error_occurred = pyqtSignal(str)
    
    def __init__(self, controller):
        """
        Инициализация виджета.
        
        Args:
            controller: BookController для работы с данными
        """
        super().__init__()
        self.controller = controller
        self.cover_path: str = ""
        self._setup_ui()
        logger.debug("AddBookWidget инициализирован")

    def _setup_ui(self) -> None:
        """Настройка пользовательского интерфейса."""
        self.setStyleSheet("background-color: transparent;")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(
            PAGE_LAYOUT_MARGIN, PAGE_LAYOUT_MARGIN, 
            PAGE_LAYOUT_MARGIN, PAGE_LAYOUT_MARGIN
        )
        main_layout.setSpacing(PAGE_LAYOUT_SPACING)

        # Заголовок
        header_layout = self._create_header()
        main_layout.addLayout(header_layout)

        # Форма
        form_container = self._create_form()
        main_layout.addWidget(form_container)
        main_layout.addStretch()
        
        logger.debug("UI AddBookWidget настроен")

    def _create_header(self) -> QHBoxLayout:
        """
        Создаёт заголовок с кнопкой назад.
        
        Returns:
            QHBoxLayout с элементами заголовка
        """
        header_layout = QHBoxLayout()
        
        btn_back = QPushButton("← Назад")
        btn_back.setObjectName("BackButton")
        btn_back.setFixedWidth(120)
        btn_back.clicked.connect(lambda: self.back_signal.emit())
        
        title = QLabel("Добавить новую книгу")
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
        header_layout.addSpacing(120)
        
        return header_layout

    def _create_form(self) -> QFrame:
        """
        Создаёт форму для ввода данных книги.
        
        Returns:
            QFrame с формой
        """
        form_container = QFrame()
        form_container.setObjectName("FormContainer")
        
        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(FORM_MARGIN, FORM_MARGIN, FORM_MARGIN, FORM_MARGIN)
        form_layout.setSpacing(FORM_SPACING)

        # Поля ввода
        self.title_input = self._create_input_field("Название книги")
        form_layout.addWidget(self.title_input)

        self.author_input = self._create_input_field("Автор")
        form_layout.addWidget(self.author_input)

        # Количество страниц
        pages_layout = self._create_pages_layout()
        form_layout.addLayout(pages_layout)

        # Обложка
        cover_frame = self._create_cover_section()
        form_layout.addWidget(cover_frame)

        # Кнопка сохранения
        self.btn_save = QPushButton("Добавить книгу")
        self.btn_save.setObjectName("PrimaryButton")
        self.btn_save.setFixedHeight(SAVE_BUTTON_HEIGHT)
        self.btn_save.clicked.connect(self._save_book)
        form_layout.addWidget(self.btn_save)

        return form_container

    def _create_input_field(self, placeholder: str) -> QLineEdit:
        """
        Создаёт поле ввода с заданным placeholder.
        
        Args:
            placeholder: Текст-подсказка
            
        Returns:
            Настроенный QLineEdit
        """
        input_field = QLineEdit()
        input_field.setPlaceholderText(placeholder)
        input_field.setFixedHeight(INPUT_HEIGHT)
        input_field.setStyleSheet("""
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
                background-color: #2F2F2F;
            }
            QLineEdit::placeholder {
                color: #666666;
            }
            QLineEdit.error {
                background-color: #3A2A2A;
                border: 2px solid #FF5252;
            }
        """)
        return input_field

    def _create_pages_layout(self) -> QHBoxLayout:
        """
        Создаёт layout для ввода количества страниц.
        
        Returns:
            QHBoxLayout с label и spinbox
        """
        pages_layout = QHBoxLayout()
        
        pages_label = QLabel("Количество страниц:")
        pages_label.setStyleSheet("""
            font-size: 15px; 
            color: #AAAAAA;
            background-color: transparent;
            border: none;
        """)
        
        self.pages_input = QSpinBox()
        self.pages_input.setRange(1, MAX_PAGES)
        self.pages_input.setValue(DEFAULT_PAGES)
        self.pages_input.setFixedWidth(200)
        self.pages_input.setStyleSheet("""
            QSpinBox {
                background-color: #2A2A2A;
                border: 2px solid #3A3A3A;
                border-radius: 8px;
                padding: 12px 15px;
                font-size: 15px;
                color: #FFFFFF;
            }
            QSpinBox:focus {
                border: 2px solid #4A9EFF;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 30px;
                border: none;
                background: #3A3A3A;
            }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover {
                background: #4A9EFF;
            }
        """)
        
        pages_layout.addWidget(pages_label)
        pages_layout.addStretch()
        pages_layout.addWidget(self.pages_input)
        
        return pages_layout

    def _create_cover_section(self) -> QFrame:
        """
        Создаёт секцию для выбора обложки.
        
        Returns:
            QFrame с превью и кнопкой
        """
        cover_frame = QFrame()
        cover_frame.setStyleSheet("background-color: transparent;")
        
        cover_layout = QVBoxLayout(cover_frame)
        cover_layout.setSpacing(15)
        
        self.cover_preview = QLabel()
        self.cover_preview.setFixedSize(COVER_WIDTH, COVER_HEIGHT)
        self.cover_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.btn_cover = QPushButton("Выбрать обложку")
        self.btn_cover.setObjectName("PrimaryButton")
        self.btn_cover.setFixedHeight(BUTTON_HEIGHT)
        self.btn_cover.clicked.connect(self._select_cover)
        
        cover_layout.addWidget(self.cover_preview, alignment=Qt.AlignmentFlag.AlignCenter)
        cover_layout.addWidget(self.btn_cover, alignment=Qt.AlignmentFlag.AlignCenter)
        
        return cover_frame

    def _create_cover_pixmap(self, file_path: str) -> Optional[QPixmap]:
        """
        Создаёт pixmap обложки с закруглёнными углами.
        
        Args:
            file_path: Путь к файлу изображения
            
        Returns:
            QPixmap с обработанным изображением или None
        """
        try:
            pixmap = QPixmap(file_path).scaled(
                COVER_WIDTH, COVER_HEIGHT,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            
            rounded = QPixmap(COVER_WIDTH, COVER_HEIGHT)
            rounded.fill(Qt.GlobalColor.transparent)
            
            painter = QPainter(rounded)
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                path = QPainterPath()
                path.addRoundedRect(
                    QRectF(0, 0, COVER_WIDTH, COVER_HEIGHT), 
                    COVER_BORDER_RADIUS, COVER_BORDER_RADIUS
                )
                painter.setClipPath(path)
                painter.drawPixmap(0, 0, pixmap)
            finally:
                painter.end()
            
            logger.debug("Обложка загружена: %s", file_path)
            return rounded
            
        except Exception as e:
            logger.error("Ошибка при загрузке обложки %s: %s", file_path, e)
            return None

    def _select_cover(self) -> None:
        """Открывает диалог выбора файла обложки."""
        file_name, _ = QFileDialog.getOpenFileName(
            self, 
            "Выбрать обложку", 
            "", 
            "Images (*.png *.jpg *.jpeg *.webp)"
        )
        
        if file_name:
            self.cover_path = file_name
            pixmap = self._create_cover_pixmap(file_name)
            
            if pixmap:
                self.cover_preview.setPixmap(pixmap)
                self.btn_cover.setText("Обложка выбрана")
                logger.info("Обложка выбрана: %s", file_name)
            else:
                self.error_occurred.emit("Не удалось загрузить обложку")

    def _validate_inputs(self) -> bool:
        """
        Валидирует введённые данные.
        
        Returns:
            True если данные валидны, False иначе
        """
        title = self.title_input.text().strip()
        
        if not title:
            logger.warning("Попытка добавить книгу без названия")
            self.title_input.setProperty("class", "error")
            self.title_input.style().unpolish(self.title_input)
            self.title_input.style().polish(self.title_input)
            self.title_input.setFocus()
            return False
        
        # Сброс ошибки если была
        self.title_input.setProperty("class", "")
        self.title_input.style().unpolish(self.title_input)
        self.title_input.style().polish(self.title_input)
        
        return True

    def _save_book(self) -> None:
        """Сохраняет книгу через контроллер."""
        if not self._validate_inputs():
            return
        
        title = self.title_input.text().strip()
        author = self.author_input.text().strip()
        pages = self.pages_input.value()
        
        logger.info(
            "Попытка добавить книгу: title='%s', author='%s', pages=%d, cover='%s'",
            title, author, pages, self.cover_path
        )
        
        try:
            success = self.controller.add_book(title, author, pages, self.cover_path)
            
            if success:
                logger.info("Книга успешно добавлена: '%s'", title)
                self.book_added_signal.emit()
                self._clear_form()
            else:
                logger.error("Не удалось добавить книгу: '%s'", title)
                self.error_occurred.emit("Не удалось добавить книгу. Проверьте данные.")
                
        except Exception as e:
            logger.error("Исключение при добавлении книги '%s': %s", title, e)
            self.error_occurred.emit(f"Произошла ошибка: {str(e)}")

    def _clear_form(self) -> None:
        """Очищает форму после успешного добавления."""
        self.title_input.clear()
        self.author_input.clear()
        self.pages_input.setValue(DEFAULT_PAGES)
        self.cover_path = ""
        self.cover_preview.clear()
        self.btn_cover.setText("Выбрать обложку")
        
        # Сброс ошибки
        self.title_input.setProperty("class", "")
        self.title_input.style().unpolish(self.title_input)
        self.title_input.style().polish(self.title_input)
        
        logger.debug("Форма очищена")