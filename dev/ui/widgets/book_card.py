from PyQt6.QtWidgets import QFrame, QVBoxLayout, QLabel, QProgressBar
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath
from PyQt6.QtCore import Qt, QRectF, pyqtSignal
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)

# Константы
CARD_WIDTH = 220
CARD_HEIGHT = 330
CARD_MARGIN = 15
COVER_WIDTH = 190
COVER_HEIGHT = 220
COVER_BORDER_RADIUS = 12
PROGRESS_BAR_HEIGHT = 4


class BookCard(QFrame):
    """
    Карточка книги для отображения в библиотеке.
    
    Signals:
        book_clicked: Эмитируется при клике, передаёт объект Book
    """
    book_clicked = pyqtSignal(object)
    
    def __init__(self, book, controller):
        """
        Args:
            book: Объект Book с данными книги
            controller: BookController для получения путей к обложкам
        """
        super().__init__()
        self.book = book
        self.controller = controller
        self.setObjectName("BookCard")
        self.setFixedSize(CARD_WIDTH, CARD_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui()

    def mousePressEvent(self, event):
        """Обработчик клика по карточке."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.book_clicked.emit(self.book)

    def _setup_ui(self) -> None:
        """Настройка интерфейса карточки."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(CARD_MARGIN, CARD_MARGIN, CARD_MARGIN, CARD_MARGIN)

        # Обложка
        self.cover_label = QLabel()
        self.cover_label.setObjectName("CoverLabel")
        self.cover_label.setFixedSize(COVER_WIDTH, COVER_HEIGHT)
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
        
        layout.addWidget(self.cover_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Название 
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
            margin-top: 5px; 
            color: #FFFFFF;
            background-color: transparent;
        """)
        title_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        # Автор (ИСПРАВЛЕНО)
        author_lbl = QLabel(self.book.author)
        author_lbl.setWordWrap(True)
        author_lbl.setMaximumWidth(COVER_WIDTH)  # Ключевое исправление
        author_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        author_lbl.setStyleSheet("""
            color: #AAAAAA; 
            font-size: 13px;
            background-color: transparent;
        """)
        author_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        layout.addWidget(title_lbl)
        layout.addWidget(author_lbl)

        # Прогресс-бар
        self.progress = QProgressBar()
        self.progress.setMaximum(self.book.pages_total)
        self.progress.setValue(self.book.pages_read)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(PROGRESS_BAR_HEIGHT)
        layout.addWidget(self.progress)

    def _load_cover_pixmap(self) -> Optional[QPixmap]:
        """
        Загружает и обрезает обложку с закруглёнными углами.
        
        Returns:
            Обработанный QPixmap или None при ошибке
        """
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