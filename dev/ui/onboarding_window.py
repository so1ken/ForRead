from typing import Optional

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QLineEdit, 
    QSpinBox, QPushButton, QStackedWidget, 
    QWidget, QHBoxLayout, QProgressBar, QFrame
)
from PyQt6.QtCore import Qt, QPoint
from database.connection import get_connection
from utils.logger import get_logger

logger = get_logger(__name__)

# Константы окна
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 650
WINDOW_BORDER_RADIUS = 30
HEADER_HEIGHT = 50
HEADER_MARGIN_X = 25
DRAG_ZONE_HEIGHT = 50

# Константы контента
CONTENT_MARGIN_X = 60
CONTENT_MARGIN_TOP = 30
CONTENT_MARGIN_BOTTOM = 50
CONTENT_SPACING = 0

# Константы прогресс-бара
PROGRESS_BAR_HEIGHT = 6
PROGRESS_BAR_BORDER_RADIUS = 3
PROGRESS_SPACING = 40

# Константы слайдов
SLIDE_SPACING = 35
SLIDE_TITLE_FONT_SIZE = 34
SLIDE_TITLE_SPACING = 30
SLIDE_INPUT_SPACING = 50
BUTTON_WIDTH = 200
BUTTON_HEIGHT = 50
BUTTON_FONT_SIZE = 16
BUTTON_BORDER_RADIUS = 12

# Константы полей ввода
INPUT_HEIGHT = 55
INPUT_FONT_SIZE = 20
INPUT_BORDER_RADIUS = 15
INPUT_PADDING_X = 25
INPUT_PADDING_SPINBOX_LEFT = 20
INPUT_PADDING_SPINBOX_RIGHT = 50
SPINBOX_ARROW_WIDTH = 30
SPINBOX_ARROW_HEIGHT = 26
SPINBOX_ARROW_SIZE = 10
SPINBOX_ARROW_RADIUS = 2

# Константы валидации
NAME_MIN_LENGTH = 1
AGE_MIN = 5
AGE_MAX = 120
AGE_DEFAULT = 18
GOAL_MIN = 1
GOAL_MAX = 400
GOAL_DEFAULT = 20
TOTAL_STEPS = 3

# Стили
SPINBOX_STYLE = """
    QSpinBox {{
        background-color: #1E1E1E;
        border: 2px solid #2A2A2A;
        border-radius: {border_radius}px;
        padding: 0 {padding_right}px 0 {padding_left}px;
        font-size: {font_size}px;
        color: #FFFFFF;
        selection-background-color: #4A9EFF;
    }}
    QSpinBox:focus {{
        border: 2px solid #4A9EFF;
    }}
    QSpinBox::up-button {{
        width: {arrow_width}px;
        height: {arrow_height}px;
        border: none;
        background-color: transparent;
        border-radius: 0px;
        subcontrol-origin: border;
        subcontrol-position: top right;
        padding-right: 5px;
    }}
    QSpinBox::up-button:hover {{
        background-color: #2A2A2A;
        border-top-right-radius: {arrow_radius}px;
    }}
    QSpinBox::up-button:pressed {{
        background-color: #3A3A3A;
    }}
    QSpinBox::up-arrow {{
        width: {arrow_size}px;
        height: {arrow_size}px;
        image: none;
        background-color: #4A9EFF;
        border-radius: {arrow_border_radius}px;
    }}
    QSpinBox::down-button {{
        width: {arrow_width}px;
        height: {arrow_height}px;
        border: none;
        background-color: transparent;
        border-radius: 0px;
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        padding-right: 5px;
    }}
    QSpinBox::down-button:hover {{
        background-color: #2A2A2A;
        border-bottom-right-radius: {arrow_radius}px;
    }}
    QSpinBox::down-button:pressed {{
        background-color: #3A3A3A;
    }}
    QSpinBox::down-arrow {{
        width: {arrow_size}px;
        height: {arrow_size}px;
        image: none;
        background-color: #4A9EFF;
        border-radius: {arrow_border_radius}px;
    }}
"""


class OnboardingWindow(QDialog):
    """
    Окно онбординга для первичной настройки пользователя.
    Собирает имя, возраст и дневную цель чтения.
    """
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ForRead")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setFixedSize(WINDOW_WIDTH, WINDOW_HEIGHT)
        
        self.current_step: int = 0
        self.total_steps: int = TOTAL_STEPS
        self._drag_pos: Optional[QPoint] = None
        
        # Поля ввода (инициализируются в setup_ui)
        self.name_input: Optional[QLineEdit] = None
        self.age_input: Optional[QSpinBox] = None
        self.goal_input: Optional[QSpinBox] = None
        self.onboarding_progress: Optional[QProgressBar] = None
        self.stacked_widget: Optional[QStackedWidget] = None
        
        self.setup_ui()
        logger.info("OnboardingWindow инициализирован")

    # --- ПЕРЕТАСКИВАНИЕ ОКНА ---
    
    def mousePressEvent(self, event) -> None:
        """Начало перетаскивания окна за заголовок."""
        if event.button() == Qt.MouseButton.LeftButton:
            if event.position().y() <= DRAG_ZONE_HEIGHT:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()

    def mouseMoveEvent(self, event) -> None:
        """Перемещение окна."""
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        """Конец перетаскивания окна."""
        self._drag_pos = None

    # --- НАСТРОЙКА UI ---
    
    def setup_ui(self) -> None:
        """Настраивает интерфейс онбординга."""
        self.setStyleSheet(f"""
            QDialog {{
                background-color: #121212;
                border-radius: {WINDOW_BORDER_RADIUS}px;
            }}
        """)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Кастомный заголовок
        header = self._create_header()
        main_layout.addWidget(header)

        # Основной контент
        content_widget = self._create_content()
        main_layout.addWidget(content_widget)

        # Создаём слайды
        self._create_slides()
        
        # Обновляем прогресс
        self.update_progress()

    def _create_header(self) -> QFrame:
        """Создаёт кастомный заголовок окна."""
        header = QFrame()
        header.setStyleSheet(f"""
            background-color: transparent;
            border-top-left-radius: {WINDOW_BORDER_RADIUS}px;
            border-top-right-radius: {WINDOW_BORDER_RADIUS}px;
        """)
        header.setFixedHeight(HEADER_HEIGHT)
        
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(HEADER_MARGIN_X, 0, HEADER_MARGIN_X, 0)
        
        title_lbl = QLabel("ForRead")
        title_lbl.setStyleSheet("""
            font-size: 16px; 
            font-weight: bold; 
            color: #4A9EFF;
            background-color: transparent;
        """)
        title_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        header_layout.addWidget(title_lbl)
        
        header_layout.addStretch()
        
        dev_lbl = QLabel("by so1ken")
        dev_lbl.setStyleSheet("""
            font-size: 13px;
            color: #666666;
            background-color: transparent;
        """)
        dev_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        header_layout.addWidget(dev_lbl)
        
        return header

    def _create_content(self) -> QWidget:
        """Создаёт основной контент с прогресс-баром и стеком слайдов."""
        content_widget = QWidget()
        content_widget.setStyleSheet("background-color: transparent;")
        
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(
            CONTENT_MARGIN_X, CONTENT_MARGIN_TOP, 
            CONTENT_MARGIN_X, CONTENT_MARGIN_BOTTOM
        )
        content_layout.setSpacing(CONTENT_SPACING)

        # Прогресс-бар онбординга
        self.onboarding_progress = self._create_progress_bar()
        content_layout.addWidget(self.onboarding_progress)
        content_layout.addSpacing(PROGRESS_SPACING)

        # Стек слайдов
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setStyleSheet("background-color: transparent;")
        content_layout.addWidget(self.stacked_widget)
        
        return content_widget

    def _create_progress_bar(self) -> QProgressBar:
        """Создаёт прогресс-бар онбординга."""
        progress_bar = QProgressBar()
        progress_bar.setRange(0, 100)
        progress_bar.setValue(0)
        progress_bar.setTextVisible(False)
        progress_bar.setFixedHeight(PROGRESS_BAR_HEIGHT)
        progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: #2A2A2A;
                border-radius: {PROGRESS_BAR_BORDER_RADIUS}px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4A9EFF, stop:1 #00D4FF);
                border-radius: {PROGRESS_BAR_BORDER_RADIUS}px;
            }}
        """)
        return progress_bar

    def _create_slides(self) -> None:
        """Создаёт все слайды онбординга."""
        # Слайд 1: Имя
        page1 = self._create_slide(
            "Как к тебе обращаться?",
            self._create_name_input(),
            "Далее",
            lambda: self._next_slide(0)
        )
        self.stacked_widget.addWidget(page1)

        # Слайд 2: Возраст
        page2 = self._create_slide(
            "Сколько тебе лет?",
            self._create_age_input(),
            "Далее",
            lambda: self._next_slide(1)
        )
        self.stacked_widget.addWidget(page2)

        # Слайд 3: Цель
        page3 = self._create_slide(
            "Сколько страниц хочешь читать в день?",
            self._create_goal_input(),
            "Начать",
            self._save_profile
        )
        self.stacked_widget.addWidget(page3)

    def _create_slide(
        self, 
        title: str, 
        input_widget: QWidget, 
        btn_text: str, 
        btn_callback
    ) -> QWidget:
        """
        Создаёт слайд онбординга.
        
        Args:
            title: Заголовок слайда
            input_widget: Виджет ввода (QLineEdit или QSpinBox)
            btn_text: Текст кнопки
            btn_callback: Функция для вызова при клике на кнопку
            
        Returns:
            QWidget с настроенным слайдом
        """
        page = QWidget()
        page.setStyleSheet("background-color: transparent;")
        
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(SLIDE_SPACING)

        # Заголовок
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"""
            font-size: {SLIDE_TITLE_FONT_SIZE}px;
            font-weight: bold;
            color: #FFFFFF;
            background-color: transparent;
        """)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setWordWrap(True)
        title_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        
        # Кнопка
        btn_next = QPushButton(btn_text)
        btn_next.setFixedWidth(BUTTON_WIDTH)
        btn_next.setFixedHeight(BUTTON_HEIGHT)
        btn_next.setObjectName("PrimaryButton")
        btn_next.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4A9EFF, stop:1 #00D4FF);
                border: none;
                border-radius: {BUTTON_BORDER_RADIUS}px;
                font-size: {BUTTON_FONT_SIZE}px;
                font-weight: bold;
                color: #FFFFFF;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #5AAAFF, stop:1 #10E4FF);
            }}
            QPushButton:pressed {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #3A8EEF, stop:1 #00C4EF);
            }}
        """)
        btn_next.clicked.connect(btn_callback)
        
        layout.addWidget(title_lbl)
        layout.addSpacing(SLIDE_TITLE_SPACING)
        layout.addWidget(input_widget, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(SLIDE_INPUT_SPACING)
        layout.addWidget(btn_next, alignment=Qt.AlignmentFlag.AlignCenter)
        
        return page

    # --- ПОЛЯ ВВОДА ---
    
    def _create_name_input(self) -> QLineEdit:
        """Создаёт поле ввода имени."""
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Введи имя...")
        self.name_input.setFixedWidth(400)
        self.name_input.setFixedHeight(INPUT_HEIGHT)
        self.name_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: #1E1E1E;
                border: 2px solid #2A2A2A;
                border-radius: {INPUT_BORDER_RADIUS}px;
                padding: 0 {INPUT_PADDING_X}px;
                font-size: {INPUT_FONT_SIZE}px;
                color: #FFFFFF;
            }}
            QLineEdit:focus {{
                border: 2px solid #4A9EFF;
            }}
            QLineEdit::placeholder {{
                color: #555555;
            }}
        """)
        return self.name_input

    def _create_age_input(self) -> QSpinBox:
        """Создаёт поле ввода возраста."""
        self.age_input = QSpinBox()
        self.age_input.setRange(AGE_MIN, AGE_MAX)
        self.age_input.setValue(AGE_DEFAULT)
        self.age_input.setFixedWidth(250)
        self.age_input.setFixedHeight(INPUT_HEIGHT)
        self.age_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.age_input.setStyleSheet(SPINBOX_STYLE.format(
            border_radius=INPUT_BORDER_RADIUS,
            padding_left=INPUT_PADDING_SPINBOX_LEFT,
            padding_right=INPUT_PADDING_SPINBOX_RIGHT,
            font_size=INPUT_FONT_SIZE,
            arrow_width=SPINBOX_ARROW_WIDTH,
            arrow_height=SPINBOX_ARROW_HEIGHT,
            arrow_size=SPINBOX_ARROW_SIZE,
            arrow_radius=SPINBOX_ARROW_RADIUS,
            arrow_border_radius=SPINBOX_ARROW_RADIUS
        ))
        return self.age_input

    def _create_goal_input(self) -> QSpinBox:
        """Создаёт поле ввода дневной цели."""
        self.goal_input = QSpinBox()
        self.goal_input.setSuffix(" страниц")
        self.goal_input.setRange(GOAL_MIN, GOAL_MAX)
        self.goal_input.setValue(GOAL_DEFAULT)
        self.goal_input.setFixedWidth(320)
        self.goal_input.setFixedHeight(INPUT_HEIGHT)
        self.goal_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.goal_input.setStyleSheet(SPINBOX_STYLE.format(
            border_radius=INPUT_BORDER_RADIUS,
            padding_left=INPUT_PADDING_SPINBOX_LEFT,
            padding_right=INPUT_PADDING_SPINBOX_RIGHT,
            font_size=INPUT_FONT_SIZE,
            arrow_width=SPINBOX_ARROW_WIDTH,
            arrow_height=SPINBOX_ARROW_HEIGHT,
            arrow_size=SPINBOX_ARROW_SIZE,
            arrow_radius=SPINBOX_ARROW_RADIUS,
            arrow_border_radius=SPINBOX_ARROW_RADIUS
        ))
        return self.goal_input

    # --- ЛОГИКА ---
    
    def _next_slide(self, current_index: int) -> None:
        """
        Переходит к следующему слайду.
        
        Args:
            current_index: Индекс текущего слайда
        """
        # Валидация имени на первом шаге
        if current_index == 0:
            if not self._validate_name():
                return
        
        self.current_step += 1
        self.stacked_widget.setCurrentIndex(self.current_step)
        self.update_progress()
        
        logger.debug("Переход к шагу %d из %d", self.current_step + 1, self.total_steps)

    def _validate_name(self) -> bool:
        """
        Валидирует введённое имя.
        
        Returns:
            True если имя валидно, False иначе
        """
        name = self.name_input.text().strip()
        
        if not name:
            logger.warning("Попытка продолжить без имени")
            self.name_input.setStyleSheet(f"""
                QLineEdit {{
                    background-color: #3A2A2A;
                    border: 2px solid #FF5252;
                    border-radius: {INPUT_BORDER_RADIUS}px;
                    padding: 0 {INPUT_PADDING_X}px;
                    font-size: {INPUT_FONT_SIZE}px;
                    color: #FFFFFF;
                }}
            """)
            self.name_input.setFocus()
            return False
        
        return True

    def update_progress(self) -> None:
        """Обновляет прогресс-бар онбординга."""
        progress = int((self.current_step / (self.total_steps - 1)) * 100)
        self.onboarding_progress.setValue(progress)

    def _save_profile(self) -> None:
        """Сохраняет профиль пользователя в базу данных."""
        name = self.name_input.text().strip()
        age = self.age_input.value()
        goal = self.goal_input.value()
        
        logger.info("Сохранение профиля: name='%s', age=%d, daily_goal=%d", name, age, goal)
        
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO user_profile (name, age, daily_goal) VALUES (?, ?, ?)",
                (name, age, goal)
            )
            conn.commit()
            
            logger.info("Профиль успешно сохранён")
            self.accept()
            
        except Exception as e:
            logger.error("Ошибка при сохранении профиля: %s", e)
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(
                self, 
                "Ошибка", 
                f"Не удалось сохранить профиль: {str(e)}"
            )
        finally:
            conn.close()