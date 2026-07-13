from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QFrame, QLineEdit, QSpinBox,
    QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from typing import Tuple

from database.connection import get_connection
from utils.logger import get_logger

logger = get_logger(__name__)

# Константы
PAGE_MARGIN_X = 50
PAGE_MARGIN_Y = 40
PAGE_SPACING = 25
HEADER_SPACING = 120
FORM_MARGIN = 40
FORM_SPACING = 20
INPUT_HEIGHT = 45
GOAL_INPUT_WIDTH = 150
GOAL_INPUT_MIN = 1
GOAL_INPUT_MAX = 400
BUTTON_HEIGHT = 50
LABEL_FONT_SIZE = 16
TITLE_FONT_SIZE = 28


class SettingsWidget(QWidget):
    """
    Виджет настроек пользователя.
    Позволяет изменить имя и дневную цель чтения.
    
    Signals:
        back_signal: Эмитируется при возврате назад
    """
    back_signal = pyqtSignal()
    
    def __init__(self, main_window):
        """
        Args:
            main_window: Ссылка на MainWindow для обновления данных
        """
        super().__init__()
        self.main_window = main_window
        self.setStyleSheet("background-color: transparent;")
        self.setup_ui()
        logger.debug("SettingsWidget инициализирован")

    def setup_ui(self) -> None:
        """Настройка пользовательского интерфейса."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(PAGE_MARGIN_X, PAGE_MARGIN_Y, PAGE_MARGIN_X, PAGE_MARGIN_Y)
        layout.setSpacing(PAGE_SPACING)

        # Заголовок
        header_layout = self._create_header()
        layout.addLayout(header_layout)

        # Форма настроек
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
        
        title = QLabel("⚙ Настройки")
        title.setStyleSheet(f"""
            font-size: {TITLE_FONT_SIZE}px; 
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
        """Создаёт форму настроек."""
        form_container = QFrame()
        form_container.setObjectName("FormContainer")
        
        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(FORM_MARGIN, FORM_MARGIN, FORM_MARGIN, FORM_MARGIN)
        form_layout.setSpacing(FORM_SPACING)

        # Получаем текущие данные пользователя
        user_name, daily_goal = self.main_window.get_user_data()

        # Имя
        name_layout = self._create_name_section(user_name)
        form_layout.addLayout(name_layout)

        # Дневная цель
        goal_layout = self._create_goal_section(daily_goal)
        form_layout.addLayout(goal_layout)

        # Кнопка сохранения
        btn_save = QPushButton("💾 Сохранить настройки")
        btn_save.setObjectName("PrimaryButton")
        btn_save.setFixedHeight(BUTTON_HEIGHT)
        btn_save.clicked.connect(self.save_settings)
        form_layout.addWidget(btn_save)

        return form_container

    def _create_name_section(self, user_name: str) -> QHBoxLayout:
        """
        Создаёт секцию с полем имени.
        
        Args:
            user_name: Текущее имя пользователя
            
        Returns:
            QHBoxLayout с полем имени
        """
        name_layout = QHBoxLayout()
        
        name_label = QLabel("👤 Имя:")
        name_label.setStyleSheet(f"""
            font-size: {LABEL_FONT_SIZE}px; 
            color: #AAAAAA;
            background-color: transparent;
            border: none;
        """)
        
        self.name_input = QLineEdit(user_name)
        self.name_input.setFixedHeight(INPUT_HEIGHT)
        self.name_input.setStyleSheet("""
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
        
        name_layout.addWidget(name_label)
        name_layout.addStretch()
        name_layout.addWidget(self.name_input)
        
        return name_layout

    def _create_goal_section(self, daily_goal: int) -> QHBoxLayout:
        """
        Создаёт секцию с полем дневной цели.
        
        Args:
            daily_goal: Текущая дневная цель в страницах
            
        Returns:
            QHBoxLayout с полем цели
        """
        goal_layout = QHBoxLayout()
        
        goal_label = QLabel("🎯 Дневная цель (страниц):")
        goal_label.setStyleSheet(f"""
            font-size: {LABEL_FONT_SIZE}px; 
            color: #AAAAAA;
            background-color: transparent;
            border: none;
        """)
        
        self.goal_input = QSpinBox()
        self.goal_input.setRange(GOAL_INPUT_MIN, GOAL_INPUT_MAX)
        self.goal_input.setValue(daily_goal)
        self.goal_input.setFixedWidth(GOAL_INPUT_WIDTH)
        self.goal_input.setFixedHeight(INPUT_HEIGHT)
        self.goal_input.setStyleSheet("""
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
        
        goal_layout.addWidget(goal_label)
        goal_layout.addStretch()
        goal_layout.addWidget(self.goal_input)
        
        return goal_layout

    def _validate_inputs(self) -> bool:
        """
        Валидирует введённые данные.
        
        Returns:
            True если данные валидны
        """
        name = self.name_input.text().strip()
        
        if not name:
            logger.warning("Попытка сохранить настройки с пустым именем")
            QMessageBox.warning(self, "Ошибка", "Имя не может быть пустым!")
            self.name_input.setFocus()
            return False
        
        goal = self.goal_input.value()
        if goal < GOAL_INPUT_MIN or goal > GOAL_INPUT_MAX:
            logger.warning("Некорректная дневная цель: %d", goal)
            QMessageBox.warning(self, "Ошибка", f"Цель должна быть от {GOAL_INPUT_MIN} до {GOAL_INPUT_MAX}!")
            return False
        
        return True

    def save_settings(self) -> None:
        """Сохраняет настройки пользователя в базу данных."""
        if not self._validate_inputs():
            return
        
        name = self.name_input.text().strip()
        goal = self.goal_input.value()
        
        logger.info("Сохранение настроек: name='%s', daily_goal=%d", name, goal)
        
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "UPDATE user_profile SET name = ?, daily_goal = ? WHERE rowid = 1",
                (name, goal)
            )
            conn.commit()
            
            # Проверяем что запись действительно обновилась
            if cursor.rowcount == 0:
                logger.warning("Профиль пользователя не найден (rowid=1)")
                QMessageBox.warning(self, "Внимание", "Профиль не найден. Настройки не сохранены.")
                return
            
            QMessageBox.information(self, "Успех", "Настройки сохранены!")
            
            # Обновляем daily_goal в main_window
            self.main_window.daily_goal = goal
            
            # Обновляем трекер прогресса
            self.main_window.update_tracker()
            
            logger.info("Настройки успешно сохранены")
            
            # Возвращаемся в библиотеку
            self.back_signal.emit()
            
        except Exception as e:
            logger.error("Ошибка при сохранении настроек: %s", e)
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить: {e}")
        finally:
            conn.close()