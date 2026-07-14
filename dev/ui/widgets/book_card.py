from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QWidget
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath
from PyQt6.QtCore import Qt, QRectF, pyqtSignal
from typing import Optional

from utils.logger import get_logger
from models.book_status import BookStatus

logger = get_logger(__name__)

# Константы
CARD_WIDTH = 220
CARD_HEIGHT = 330
CARD_MARGIN = 15
COVER_WIDTH = 190
COVER_HEIGHT = 200  # УМЕНЬШИЛИ с 220, чтобы освободить место сверху
COVER_BORDER_RADIUS = 12
PROGRESS_BAR_HEIGHT = 4
STATUS_INDICATOR_SIZE = 16


class BookCard(QFrame):
    book_clicked = pyqtSignal(object)
    
    def __init__(self, book, controller):
        super().__init__()
        self.book = book
        self.controller = controller
        self.setObjectName("BookCard")
        self.setFixedSize(CARD_WIDTH, CARD_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.book_clicked.emit(self.book)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(CARD_MARGIN, CARD_MARGIN, CARD_MARGIN, CARD_MARGIN)
        layout.setSpacing(8)

        # === ВЕРХНЯЯ ЧАСТЬ: Индикатор статуса ===
        status_container = self._create_status_header()
        layout.addWidget(status_container)

        # === ОБЛОЖКА ===
        cover_container = QWidget()
        cover_container.setFixedSize(COVER_WIDTH, COVER_HEIGHT)
        cover_layout = QVBoxLayout(cover_container)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        
        self.cover_label = QLabel()
        self.cover_label.setObjectName("CoverLabel")
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover_label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        if self.book.cover_path:
            pixmap = self._load_cover_pixmap()
            if pixmap:
                self.cover_label.setPixmap(pixmap)
            else:
                self.cover_label.setText("Нет обложки")
        else:
            self.cover_label.setText("Нет обложки")
        
        cover_layout.addWidget(self.cover_label)
        layout.addWidget(cover_container, alignment=Qt.AlignmentFlag.AlignCenter)

        # === НАЗВАНИЕ ===
        max_title_length = 45
        title = self.book.title
        if len(title) > max_title_length:
            title = title[:max_title_length-3] + "..."
        
        title_lbl = QLabel(title)
        title_lbl.setWordWrap(True)
        title_lbl.setMaximumWidth(COVER_WIDTH)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setStyleSheet("""
            font-weight: bold; 
            font-size: 15px; 
            color: #FFFFFF;
            background-color: transparent;
        """)
        title_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        # === АВТОР ===
        author_lbl = QLabel(self.book.author)
        author_lbl.setWordWrap(True)
        author_lbl.setMaximumWidth(COVER_WIDTH)
        author_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        author_lbl.setStyleSheet("""
            color: #AAAAAA; 
            font-size: 13px;
            background-color: transparent;
        """)
        author_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        layout.addWidget(title_lbl)
        layout.addWidget(author_lbl)

        # === ПРОГРЕСС ===
        self.progress = QProgressBar()
        self.progress.setMaximum(self.book.pages_total)
        self.progress.setValue(self.book.pages_read)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(PROGRESS_BAR_HEIGHT)
        layout.addWidget(self.progress)
        layout.addStretch()

    def _create_status_header(self) -> QWidget:
        """Создаёт верхнюю панель со статусом (круг + текст слева)."""
        container = QWidget()
        container.setFixedHeight(25)
        container.setStyleSheet("background-color: transparent;")
        
        h_layout = QHBoxLayout(container)
        h_layout.setContentsMargins(0, 0, 0, 0)
        h_layout.setSpacing(6)
        h_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        # Круглый индикатор
        current_status = getattr(self.book, 'status', 'planned')
        status_color = BookStatus.get_color(current_status)
        
        indicator = QLabel()
        indicator.setFixedSize(STATUS_INDICATOR_SIZE, STATUS_INDICATOR_SIZE)
        indicator.setStyleSheet(f"""
            QLabel {{
                background-color: {status_color};
                border-radius: {STATUS_INDICATOR_SIZE // 2}px;
            }}
        """)
        indicator.setToolTip(BookStatus.get_display_name(current_status))
        
        # Текст статуса
        status_text = QLabel(BookStatus.get_display_name(current_status))
        status_text.setStyleSheet("""
            QLabel {
                color: #AAAAAA;
                font-size: 11px;
                font-weight: bold;
                background-color: transparent;
            }
        """)
        
        h_layout.addWidget(indicator)
        h_layout.addWidget(status_text)
        h_layout.addStretch()
        
        return container
        
    def _load_cover_pixmap(self) -> Optional[QPixmap]:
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
            logger.error("Ошибка загрузки обложки '%s': %s", self.book.title, e)
            return None