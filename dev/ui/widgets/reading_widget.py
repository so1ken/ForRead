from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QSpinBox, QPushButton, QFrame, QProgressBar
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)

# Константы
PAGE_MARGIN_X = 40
PAGE_MARGIN_Y = 30
PAGE_SPACING = 20
HEADER_SPACING = 120
FORM_MARGIN = 30
FORM_SPACING = 20
COVER_WIDTH = 160
COVER_HEIGHT = 220
COVER_BORDER_RADIUS = 12
COVER_FONT_SIZE = 60
TITLE_FONT_SIZE = 20
AUTHOR_FONT_SIZE = 14
PROGRESS_FRAME_MARGIN_X = 20
PROGRESS_FRAME_MARGIN_Y = 15
PROGRESS_FRAME_SPACING = 12
PROGRESS_INFO_FONT_SIZE = 15
PROGRESS_BAR_HEIGHT = 10
INPUT_SPACING = 12
INPUT_LABEL_FONT_SIZE = 15
SPINBOX_WIDTH = 180
SPINBOX_HEIGHT = 45
SPINBOX_FONT_SIZE = 16
BUTTON_HEIGHT = 45
BUTTON_SPACING = 15
DEFAULT_PAGES_TO_ADD = 10


class ReadingWidget(QWidget):
    """
    Виджет для отметки прочитанных страниц книги.
    
    Signals:
        back_signal: Эмитируется при возврате назад
        progress_saved_signal: Эмитируется после сохранения прогресса
    """
    back_signal = pyqtSignal()
    progress_saved_signal = pyqtSignal(int)
    
    def __init__(self, book, controller):
        super().__init__()
        self.book = book
        self.controller = controller
        self.setStyleSheet("background-color: #1A1A1A;")
        self.setup_ui()
        logger.debug("ReadingWidget инициализирован для книги: %s", book.title)

    def setup_ui(self) -> None:
        """Настройка пользовательского интерфейса."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_MARGIN_X, PAGE_MARGIN_Y, PAGE_MARGIN_X, PAGE_MARGIN_Y)
        layout.setSpacing(PAGE_SPACING)

        header_layout = self._create_header()
        layout.addLayout(header_layout)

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
        
        title = QLabel(f"📖 {self.book.title}")
        title.setStyleSheet("""
            font-size: 22px; 
            font-weight: bold; 
            color: #FFFFFF;
            background-color: transparent;
        """)
        title.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        header_layout.addWidget(btn_back)
        header_layout.addStretch()
        header_layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        header_layout.addStretch()
        header_layout.addSpacing(HEADER_SPACING)
        
        return header_layout

    def _create_form(self) -> QFrame:
        """Создаёт основную форму."""
        form_container = QFrame()
        form_container.setObjectName("FormContainer")
        
        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(FORM_MARGIN, FORM_MARGIN, FORM_MARGIN, FORM_MARGIN)
        form_layout.setSpacing(FORM_SPACING)

        cover_label = self._create_cover_label()
        form_layout.addWidget(cover_label, alignment=Qt.AlignmentFlag.AlignCenter)

        title_lbl = self._create_title_label()
        form_layout.addWidget(title_lbl)

        author_lbl = self._create_author_label()
        form_layout.addWidget(author_lbl)

        progress_frame = self._create_progress_section()
        form_layout.addWidget(progress_frame)

        input_frame = self._create_input_section()
        form_layout.addWidget(input_frame)

        btn_layout = self._create_buttons_section()
        form_layout.addLayout(btn_layout)

        return form_container

    def _create_cover_label(self) -> QLabel:
        """Создаёт label с обложкой книги."""
        cover_label = QLabel()
        cover_label.setFixedSize(COVER_WIDTH, COVER_HEIGHT)
        cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cover_label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        if self.book.cover_path:
            pixmap = self._load_cover_pixmap()
            if pixmap:
                cover_label.setPixmap(pixmap)
            else:
                self._set_cover_placeholder(cover_label)
        else:
            self._set_cover_placeholder(cover_label)
        
        return cover_label

    def _load_cover_pixmap(self) -> Optional[QPixmap]:
        """Загружает и обрабатывает обложку с закруглёнными углами."""
        try:
            path = self.controller.get_absolute_path(self.book.cover_path)
            
            pixmap = QPixmap(path).scaled(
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

    def _set_cover_placeholder(self, label: QLabel) -> None:
        """Устанавливает placeholder для обложки."""
        label.setText("")
        label.setStyleSheet(f"""
            font-size: {COVER_FONT_SIZE}px; 
            background-color: #2A2A2A; 
            border-radius: {COVER_BORDER_RADIUS}px;
        """)

    def _create_title_label(self) -> QLabel:
        """Создаёт label с названием книги."""
        title_lbl = QLabel(self.book.title)
        title_lbl.setStyleSheet(f"""
            font-size: {TITLE_FONT_SIZE}px; 
            font-weight: bold; 
            color: #FFFFFF;
            background-color: transparent;
        """)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        return title_lbl

    def _create_author_label(self) -> QLabel:
        """Создаёт label с автором."""
        author_lbl = QLabel(self.book.author)
        author_lbl.setStyleSheet(f"""
            font-size: {AUTHOR_FONT_SIZE}px; 
            color: #AAAAAA;
            background-color: transparent;
        """)
        author_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        author_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        return author_lbl

    def _create_progress_section(self) -> QFrame:
        """Создаёт секцию с прогрессом чтения."""
        progress_frame = QFrame()
        progress_frame.setObjectName("TrackerFrame")
        
        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setContentsMargins(
            PROGRESS_FRAME_MARGIN_X, PROGRESS_FRAME_MARGIN_Y,
            PROGRESS_FRAME_MARGIN_X, PROGRESS_FRAME_MARGIN_Y
        )
        progress_layout.setSpacing(PROGRESS_FRAME_SPACING)
        
        self.progress_info = QLabel(
            f"Прочитано: {self.book.pages_read} / {self.book.pages_total} страниц"
        )
        self.progress_info.setStyleSheet(f"""
            font-size: {PROGRESS_INFO_FONT_SIZE}px; 
            color: #AAAAAA;
            background-color: transparent;
        """)
        self.progress_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_info.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, max(1, self.book.pages_total))
        self.progress_bar.setValue(self.book.pages_read)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(PROGRESS_BAR_HEIGHT)
        self.progress_bar.setObjectName("TrackerProgress")
        
        progress_layout.addWidget(self.progress_info)
        progress_layout.addWidget(self.progress_bar)
        
        return progress_frame

    def _create_input_section(self) -> QFrame:
        """Создаёт секцию с вводом количества прочитанных страниц."""
        input_frame = QFrame()
        input_frame.setStyleSheet("background-color: transparent;")
        
        input_layout = QVBoxLayout(input_frame)
        input_layout.setSpacing(INPUT_SPACING)
        
        input_label = QLabel("Сколько страниц прочитал сейчас?")
        input_label.setStyleSheet(f"""
            font-size: {INPUT_LABEL_FONT_SIZE}px; 
            color: #FFFFFF; 
            font-weight: bold;
            background-color: transparent;
        """)
        input_label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        self.pages_input = self._create_spinbox()
        
        input_layout.addWidget(input_label)
        input_layout.addWidget(self.pages_input, alignment=Qt.AlignmentFlag.AlignCenter)
        
        return input_frame

    def _create_spinbox(self) -> QSpinBox:
        """Создаёт spinbox для ввода страниц."""
        # Прямое вычисление вместо property
        pages_left = self.book.pages_total - self.book.pages_read
        max_pages = max(1, pages_left)
        
        spinbox = QSpinBox()
        spinbox.setRange(1, max_pages)
        spinbox.setValue(min(DEFAULT_PAGES_TO_ADD, max_pages))
        spinbox.setFixedWidth(SPINBOX_WIDTH)
        spinbox.setFixedHeight(SPINBOX_HEIGHT)
        spinbox.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spinbox.setStyleSheet("""
            QSpinBox {
                background-color: #2A2A2A;
                border: 2px solid #3A3A3A;
                border-radius: 10px;
                padding: 0 40px 0 15px;
                font-size: 16px;
                color: #FFFFFF;
            }
            QSpinBox:focus {
                border: 2px solid #4A9EFF;
                background-color: #2F2F2F;
            }
            QSpinBox::up-button {
                width: 25px;
                height: 21px;
                border: none;
                background-color: transparent;
                subcontrol-origin: border;
                subcontrol-position: top right;
                padding-right: 3px;
            }
            QSpinBox::up-button:hover {
                background-color: #3A3A3A;
                border-top-right-radius: 8px;
            }
            QSpinBox::up-arrow {
                width: 8px;
                height: 8px;
                image: none;
                background-color: #4A9EFF;
                border-radius: 2px;
            }
            QSpinBox::down-button {
                width: 25px;
                height: 21px;
                border: none;
                background-color: transparent;
                subcontrol-origin: border;
                subcontrol-position: bottom right;
                padding-right: 3px;
            }
            QSpinBox::down-button:hover {
                background-color: #3A3A3A;
                border-bottom-right-radius: 8px;
            }
            QSpinBox::down-arrow {
                width: 8px;
                height: 8px;
                image: none;
                background-color: #4A9EFF;
                border-radius: 2px;
            }
        """)
        
        return spinbox

    def _create_buttons_section(self) -> QHBoxLayout:
        """Создаёт секцию с кнопками."""
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(BUTTON_SPACING)
        
        btn_cancel = QPushButton("Отмена")
        btn_cancel.setObjectName("PrimaryButton")
        btn_cancel.setFixedHeight(BUTTON_HEIGHT)
        btn_cancel.clicked.connect(lambda: self.back_signal.emit())
        
        btn_save = QPushButton("Сохранить прогресс")
        btn_save.setObjectName("PrimaryButton")
        btn_save.setFixedHeight(BUTTON_HEIGHT)
        btn_save.clicked.connect(self.save_progress)
        
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        
        return btn_layout

    def save_progress(self) -> None:
        """Сохраняет прогресс чтения."""
        pages_to_add = self.pages_input.value()
        
        if pages_to_add <= 0:
            logger.warning("Попытка добавить 0 или отрицательное количество страниц")
            return
        
        # Прямое вычисление вместо property
        pages_left = self.book.pages_total - self.book.pages_read
        if pages_left <= 0:
            logger.warning("Книга уже прочитана полностью: %s", self.book.title)
            return
        
        new_pages_read = min(self.book.pages_read + pages_to_add, self.book.pages_total)
        
        logger.info(
            "Сохранение прогресса для '%s': +%d страниц (%d/%d)",
            self.book.title, pages_to_add, new_pages_read, self.book.pages_total
        )
        
        try:
            if self.controller.update_book_pages(self.book.id, new_pages_read):
                self.controller.add_to_today_progress(pages_to_add)
                
                self.book.pages_read = new_pages_read
                self._update_progress_ui()
                
                self.progress_saved_signal.emit(pages_to_add)
                logger.info("Прогресс успешно сохранён для '%s'", self.book.title)
            else:
                logger.error("Не удалось сохранить прогресс в БД для '%s'", self.book.title)
                
        except Exception as e:
            logger.error("Ошибка при сохранении прогресса для '%s': %s", self.book.title, e)

    def _update_progress_ui(self) -> None:
        """Обновляет отображение прогресса."""
        self.progress_bar.setValue(self.book.pages_read)
        self.progress_info.setText(
            f"Прочитано: {self.book.pages_read} / {self.book.pages_total} страниц"
        )
        
        # Если книга прочитана полностью - блокируем ввод
        pages_left = self.book.pages_total - self.book.pages_read
        if pages_left <= 0:
            self.pages_input.setEnabled(False)
            logger.info("Книга '%s' прочитана полностью!", self.book.title)