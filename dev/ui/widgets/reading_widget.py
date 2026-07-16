from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QSpinBox, QPushButton, QFrame, QProgressBar, QComboBox, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath
from typing import Optional

from utils.logger import get_logger
from models.book_status import BookStatus 

logger = get_logger(__name__)

# Константы
PAGE_MARGIN_X = 40
PAGE_MARGIN_Y = 30
PAGE_SPACING = 20
HEADER_SPACING = 120
FORM_MARGIN = 20
FORM_SPACING = 15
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
BUTTON_HEIGHT = 45
BUTTON_SPACING = 15
DEFAULT_PAGES_TO_ADD = 0  # <-- ТЕПЕРЬ ПО УМОЛЧАНИЮ 0

STATUS_SECTION_SPACING = 15
STATUS_LABEL_FONT_SIZE = 15
COMBOBOX_HEIGHT = 45
COMBOBOX_WIDTH = 200

MIN_WINDOW_WIDTH = 600
MIN_WINDOW_HEIGHT = 650


class ReadingWidget(QWidget):
    """Виджет для отметки прочитанных страниц книги."""
    back_signal = pyqtSignal()
    progress_saved_signal = pyqtSignal(int)
    
    def __init__(self, book, controller):
        super().__init__()
        self.book = book
        self.controller = controller
        self.setStyleSheet("background-color: #1A1A1A;")
        
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        
        try:
            self.setup_ui()
            logger.debug("ReadingWidget успешно инициализирован для: %s", book.title)
        except Exception as e:
            logger.critical("Критическая ошибка в ReadingWidget: %s", e, exc_info=True)
            raise

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_MARGIN_X, PAGE_MARGIN_Y, PAGE_MARGIN_X, PAGE_MARGIN_Y)
        layout.setSpacing(PAGE_SPACING)

        layout.addLayout(self._create_header())
        
        # === ИСПРАВЛЕНИЕ 1: Оборачиваем форму в QScrollArea ===
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame) # Убираем рамку, чтобы выглядело бесшовно
        scroll_area.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        form = self._create_form()
        scroll_area.setWidget(form)
        
        layout.addWidget(scroll_area)

    def _create_header(self) -> QHBoxLayout:
        header_layout = QHBoxLayout()
        
        btn_back = QPushButton("← Назад")
        btn_back.setObjectName("BackButton")
        btn_back.setFixedWidth(120)
        btn_back.clicked.connect(lambda: self.back_signal.emit())
        
        title = QLabel(f"📖 {self.book.title}")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #FFFFFF; background-color: transparent;")
        title.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        header_layout.addWidget(btn_back)
        header_layout.addStretch()
        header_layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        header_layout.addStretch()
        header_layout.addSpacing(HEADER_SPACING)
        
        return header_layout

    def _create_form(self) -> QFrame:
        form_container = QFrame()
        form_container.setObjectName("FormContainer")
        
        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setSpacing(15)

        # Обложка с фиксированным контейнером
        cover_container = QWidget()
        cover_container.setFixedSize(COVER_WIDTH, COVER_HEIGHT + 40)
        cover_layout = QVBoxLayout(cover_container)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        cover_layout.setSpacing(5)
        
        cover_label = self._create_cover_label()
        cover_layout.addWidget(cover_label, alignment=Qt.AlignmentFlag.AlignCenter)
        
        form_layout.addWidget(cover_container, alignment=Qt.AlignmentFlag.AlignCenter)
        
        form_layout.addWidget(self._create_title_label())
        form_layout.addWidget(self._create_author_label())
        form_layout.addWidget(self._create_progress_section())
        form_layout.addWidget(self._create_input_section())
        form_layout.addWidget(self._create_status_section())
        form_layout.addLayout(self._create_buttons_section())
        
        return form_container

    def _create_cover_label(self) -> QLabel:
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
                clip_path.addRoundedRect(QRectF(0, 0, COVER_WIDTH, COVER_HEIGHT), COVER_BORDER_RADIUS, COVER_BORDER_RADIUS)
                painter.setClipPath(clip_path)
                painter.drawPixmap(0, 0, pixmap)
            finally:
                painter.end()
            return rounded
        except Exception as e:
            logger.error("Ошибка загрузки обложки для '%s': %s", self.book.title, e)
            return None

    def _set_cover_placeholder(self, label: QLabel) -> None:
        label.setText("")
        label.setStyleSheet(f"font-size: {COVER_FONT_SIZE}px; background-color: #2A2A2A; border-radius: {COVER_BORDER_RADIUS}px;")

    def _create_title_label(self) -> QLabel:
        title_lbl = QLabel(self.book.title)
        title_lbl.setStyleSheet(f"font-size: {TITLE_FONT_SIZE}px; font-weight: bold; color: #FFFFFF; background-color: transparent;")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return title_lbl

    def _create_author_label(self) -> QLabel:
        author_lbl = QLabel(self.book.author)
        author_lbl.setStyleSheet(f"font-size: {AUTHOR_FONT_SIZE}px; color: #AAAAAA; background-color: transparent;")
        author_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return author_lbl

    def _create_progress_section(self) -> QFrame:
        progress_frame = QFrame()
        progress_frame.setObjectName("TrackerFrame")
        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setContentsMargins(PROGRESS_FRAME_MARGIN_X, PROGRESS_FRAME_MARGIN_Y, PROGRESS_FRAME_MARGIN_X, PROGRESS_FRAME_MARGIN_Y)
        progress_layout.setSpacing(PROGRESS_FRAME_SPACING)
        
        self.progress_info = QLabel(f"Прочитано: {self.book.pages_read} / {self.book.pages_total} страниц")
        self.progress_info.setStyleSheet(f"font-size: {PROGRESS_INFO_FONT_SIZE}px; color: #AAAAAA; background-color: transparent;")
        self.progress_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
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
        """Создаёт секцию с вводом страниц и стрелочками."""
        input_frame = QFrame()
        input_frame.setStyleSheet("background-color: transparent;")
        
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(0, 10, 0, 10)
        input_layout.setSpacing(10)
        
        input_label = QLabel("Сколько страниц прочитал сейчас?")
        input_label.setStyleSheet("font-size: 15px; color: #AAAAAA; font-weight: bold; background-color: transparent;")
        
        # Кнопка минус
        btn_minus = QPushButton("−")
        btn_minus.setFixedSize(35, 40)
        btn_minus.setStyleSheet("""
            QPushButton { 
                background-color: #2A2A2A; 
                border: 2px solid #3A3A3A; 
                border-radius: 8px; 
                font-size: 20px; 
                color: #4A9EFF;
                padding: 0;
            }
            QPushButton:hover { 
                border: 2px solid #4A9EFF; 
                background-color: #2F2F2F;
            }
            QPushButton:pressed { 
                background-color: #4A9EFF; 
                color: #FFFFFF;
            }
        """)
        btn_minus.clicked.connect(lambda: self.pages_input.setValue(max(0, self.pages_input.value() - 1)))
        
        # Само поле ввода
        self.pages_input = self._create_spinbox()
        self.pages_input.setFixedWidth(120)  # Уменьшили ширину
        
        # Кнопка плюс
        btn_plus = QPushButton("+")
        btn_plus.setFixedSize(35, 40)
        btn_plus.setStyleSheet("""
            QPushButton { 
                background-color: #2A2A2A; 
                border: 2px solid #3A3A3A; 
                border-radius: 8px; 
                font-size: 20px; 
                color: #4A9EFF;
                padding: 0;
            }
            QPushButton:hover { 
                border: 2px solid #4A9EFF; 
                background-color: #2F2F2F;
            }
            QPushButton:pressed { 
                background-color: #4A9EFF; 
                color: #FFFFFF;
            }
        """)
        btn_plus.clicked.connect(lambda: self.pages_input.setValue(min(self.pages_input.maximum(), self.pages_input.value() + 1)))
        
        input_layout.addWidget(input_label)
        input_layout.addWidget(btn_minus)
        input_layout.addWidget(self.pages_input)
        input_layout.addWidget(btn_plus)
        input_layout.addStretch()
        
        return input_frame

    def _create_status_section(self) -> QFrame:
        """Создаёт секцию со статусом."""
        status_frame = QFrame()
        status_frame.setStyleSheet("background-color: transparent;")
        
        status_layout = QHBoxLayout(status_frame)
        status_layout.setContentsMargins(0, 10, 0, 10)
        status_layout.setSpacing(10)
        
        status_label = QLabel("Статус:")
        status_label.setStyleSheet("font-size: 15px; color: #AAAAAA; font-weight: bold; background-color: transparent;")
        status_label.setFixedWidth(180)  # Фиксируем ширину label чтобы выровнять
        
        self.status_combo = self._create_status_combobox()
        
        status_layout.addWidget(status_label)
        status_layout.addWidget(self.status_combo)
        status_layout.addStretch()
        
        return status_frame

    def _create_status_combobox(self) -> QComboBox:
        combo = QComboBox()
        combo.addItems([
            BookStatus.get_display_name("planned"),
            BookStatus.get_display_name("reading"),
            BookStatus.get_display_name("completed")
        ])
        combo.setFixedWidth(180)  # Одинаковая ширина с label
        combo.setFixedHeight(40)
        combo.setStyleSheet("""
            QComboBox { 
                background-color: #2A2A2A; 
                border: 2px solid #3A3A3A; 
                border-radius: 8px; 
                padding: 0 15px; 
                font-size: 14px; 
                color: #FFFFFF;
            }
            QComboBox:focus { 
                border: 2px solid #4A9EFF; 
                background-color: #2F2F2F; 
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 8px solid #4A9EFF;
                margin-right: 8px;
            }
        """)
        
        current_status = getattr(self.book, 'status', 'planned')
        status_mapping = {"planned": 0, "reading": 1, "completed": 2}
        combo.setCurrentIndex(status_mapping.get(current_status, 0))
        
        return combo

    def _create_spinbox(self) -> QSpinBox:
        pages_left = self.book.pages_total - self.book.pages_read
        max_pages = max(0, pages_left)
        
        spinbox = QSpinBox()
        spinbox.setRange(0, max_pages)
        spinbox.setValue(DEFAULT_PAGES_TO_ADD)
        spinbox.setFixedWidth(120)  # Уменьшили ширину
        spinbox.setFixedHeight(40)
        spinbox.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spinbox.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)  # Убираем стандартные кнопки
        spinbox.setStyleSheet("""
            QSpinBox { 
                background-color: #2A2A2A; 
                border: 2px solid #3A3A3A; 
                border-radius: 8px; 
                padding: 0; 
                font-size: 16px; 
                color: #FFFFFF;
            }
            QSpinBox:focus { 
                border: 2px solid #4A9EFF; 
                background-color: #2F2F2F; 
            }
        """)
        return spinbox

    def _create_buttons_section(self) -> QHBoxLayout:
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(BUTTON_SPACING)
        
        btn_cancel = QPushButton("Отмена")
        btn_cancel.setObjectName("PrimaryButton")
        btn_cancel.setFixedHeight(BUTTON_HEIGHT)
        btn_cancel.clicked.connect(lambda: self.back_signal.emit())
        
        btn_save = QPushButton("Сохранить")
        btn_save.setObjectName("PrimaryButton")
        btn_save.setFixedHeight(BUTTON_HEIGHT)
        btn_save.clicked.connect(self.save_progress)
        
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        return btn_layout

    def save_progress(self) -> None:
        pages_to_add = self.pages_input.value()
        
        # 1. ВСЕГДА обновляем статус (даже если страниц 0)
        status_mapping = {0: "planned", 1: "reading", 2: "completed"}
        selected_index = self.status_combo.currentIndex()
        new_status = status_mapping[selected_index]
        
        self.controller.update_book_status(self.book.id, new_status)
        self.book.status = new_status
        
        # 2. "УМНОЕ" обновление страниц (только если > 0)
        if pages_to_add > 0:
            pages_left = self.book.pages_total - self.book.pages_read
            if pages_left <= 0:
                logger.warning("Книга уже прочитана полностью: %s", self.book.title)
                self.back_signal.emit()
                return
            
            new_pages_read = min(self.book.pages_read + pages_to_add, self.book.pages_total)
            logger.info("Сохранение прогресса для '%s': +%d страниц", self.book.title, pages_to_add)
            
            if self.controller.update_book_pages(self.book.id, new_pages_read):
                self.controller.add_to_today_progress(pages_to_add)
                self.book.pages_read = new_pages_read
                self._update_progress_ui()
                self.progress_saved_signal.emit(pages_to_add)
                logger.info("Прогресс и статус успешно сохранены для '%s'", self.book.title)
            else:
                logger.error("Не удалось сохранить прогресс в БД для '%s'", self.book.title)
        else:
            logger.info("Статус книги '%s' обновлен на '%s' (без изменения страниц)", self.book.title, new_status)
        
        # Возвращаемся в библиотеку в любом случае
        self.back_signal.emit()

    def _update_progress_ui(self) -> None:
        self.progress_bar.setValue(self.book.pages_read)
        self.progress_info.setText(f"Прочитано: {self.book.pages_read} / {self.book.pages_total} страниц")
        if self.book.pages_total - self.book.pages_read <= 0:
            self.pages_input.setEnabled(False)