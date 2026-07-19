import sys
import os
from typing import Optional

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

# Импортируем модули
import ui.main_window as ui_main
import ui.onboarding_window as ui_onboarding

# Импортируем логику бэкенда
from database.connection import create_tables, get_connection
from utils.logger import get_logger
from utils.version import get_version
from utils.paths import get_resource_path # <-- ДОБАВИЛИ ЭТО

logger = get_logger(__name__)

# Константы
APP_NAME = "ForRead"
APP_VERSION = get_version()

# Пути к встроенным ресурсам (теперь они работают и в dev, и в exe!)
DEFAULT_STYLE_PATH = get_resource_path("ui/styles.qss")
ICON_PATH = get_resource_path("ui/assets/icon.png")


def check_is_first_run() -> bool:
    """
    Проверяет, является ли это первым запуском приложения.
    
    Returns:
        True если профиль пользователя не найден (первый запуск)
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM user_profile")
        count = cursor.fetchone()[0]
        conn.close()
        
        is_first_run = count == 0
        logger.info("Проверка первого запуска: %s (профилей: %d)", 
                   "ДА" if is_first_run else "НЕТ", count)
        return is_first_run
        
    except Exception as e:
        logger.error("Ошибка при проверке первого запуска: %s", e)
        return True  # В случае ошибки считаем что это первый запуск


def load_application_styles(app: QApplication) -> None:
    """
    Загружает стили приложения из QSS файла.
    
    Args:
        app: Объект QApplication
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    style_path = os.path.join(base_dir, DEFAULT_STYLE_PATH)

    try:
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
        logger.info("Стили загружены: %s", style_path)
    except FileNotFoundError:
        logger.warning("Файл стилей не найден: %s", style_path)
    except Exception as e:
        logger.error("Ошибка при загрузке стилей: %s", e)


def set_application_icon(app: QApplication) -> None:
    """
    Устанавливает иконку приложения.
    
    Args:
        app: Объект QApplication
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    icon_path = os.path.join(base_dir, ICON_PATH)

    if os.path.exists(icon_path):
        icon = QIcon(icon_path)
        if icon.isNull():
            logger.error("Иконка загрузилась как null: %s", icon_path)
        else:
            app.setWindowIcon(icon)
            logger.info("Иконка приложения установлена: %s", icon_path)
    else:
        logger.warning("Файл иконки не найден: %s", icon_path)


def run_onboarding() -> bool:
    """
    Запускает окно онбординга для первичной настройки.
    
    Returns:
        True если онбординг пройден успешно, False если отменён
    """
    logger.info("Запуск онбординга...")
    
    onboarding = ui_onboarding.OnboardingWindow()
    result = onboarding.exec()
    
    if result == 0:
        logger.warning("Онбординг отменён пользователем")
        return False
    
    logger.info("Онбординг пройден успешно")
    return True


def initialize_database() -> None:
    """Инициализирует базу данных и создаёт таблицы."""
    try:
        create_tables()
        logger.info("База данных инициализирована")
    except Exception as e:
        logger.critical("Ошибка при инициализации БД: %s", e)
        QMessageBox.critical(
            None,
            "Критическая ошибка",
            f"Не удалось инициализировать базу данных:\n{str(e)}\n\nПриложение будет закрыто."
        )
        sys.exit(1)


def main() -> None:
    """Главная функция приложения."""
    # Настройка кодировки консоли
    if sys.stdout is not None:
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except AttributeError:
            pass  # В старых версиях Python нет reconfigure
    
    if sys.stderr is not None:
        try:
            sys.stderr.reconfigure(encoding='utf-8')
        except AttributeError:
            pass
    
    logger.info("=== Запуск приложения %s v%s ===", APP_NAME, APP_VERSION)

    # Инициализация базы данных
    initialize_database()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    # Установка иконки приложения
    if os.path.exists(ICON_PATH):
        app.setWindowIcon(QIcon(ICON_PATH))
        logger.info("Иконка приложения установлена: %s", ICON_PATH)
    else:
        logger.warning("Файл иконки не найден: %s", ICON_PATH)

    # Загрузка стилей
    try:
        with open(DEFAULT_STYLE_PATH, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
        logger.info("Стили загружены: %s", DEFAULT_STYLE_PATH)
    except FileNotFoundError:
        logger.warning("Файл стилей не найден: %s", DEFAULT_STYLE_PATH)
    except Exception as e:
        logger.error("Ошибка при загрузке стилей: %s", e)

    # Проверка первого запуска
    if check_is_first_run():
        if not run_onboarding():
            logger.info("Приложение закрыто после отмены онбординга")
            sys.exit(0)

    # Запуск основного окна
    logger.info("Запуск главного окна...")
    window = ui_main.MainWindow()
    window.show()
    
    logger.info("Приложение запущено")
    sys.exit(app.exec())


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()