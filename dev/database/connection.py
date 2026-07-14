import sqlite3
import os
import sys
from pathlib import Path
from contextlib import contextmanager
from typing import Optional

from utils.logger import get_logger
from utils.paths import get_user_data_path

logger = get_logger(__name__)

DB_PATH = get_user_data_path("database/books.db")
BASE_DIR = DB_PATH.parent


def _check_database_integrity(conn: sqlite3.Connection) -> bool:
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check")
        result = cursor.fetchone()[0]
        
        if result == "ok":
            logger.debug("Проверка целостности БД: OK")
            return True
        else:
            logger.critical("База данных повреждена: %s", result)
            return False
            
    except Exception as e:
        logger.error("Ошибка при проверке целостности БД: %s", e)
        return False


def _configure_connection(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    
    # Включаем поддержку foreign keys
    cursor.execute("PRAGMA foreign_keys = ON")
    
    # WAL режим для лучшей производительности
    cursor.execute("PRAGMA journal_mode = WAL")
    
    # Включаем кеш
    cursor.execute("PRAGMA cache_size = -64000")  # 64MB
    
    # Синхронизация при коммите
    cursor.execute("PRAGMA synchronous = NORMAL")
    
    logger.debug("Настройки SQLite применены: foreign_keys=ON, journal_mode=WAL")


def get_connection() -> sqlite3.Connection:
    try:
        # Проверяем что папка существует
        if not BASE_DIR.exists():
            logger.error("Папка базы данных не существует: %s", BASE_DIR)
            raise FileNotFoundError(f"Папка не найдена: {BASE_DIR}")
        
        # Подключаемся к БД
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row  # Доступ по именам колонок
        
        # Настраиваем соединение
        _configure_connection(conn)
        
        # Проверяем целостность
        if not _check_database_integrity(conn):
            logger.critical("База данных повреждена! Создайте резервную копию.")
        
        logger.debug("Соединение с БД установлено: %s", DB_PATH)
        return conn
        
    except sqlite3.Error as e:
        logger.error("Ошибка подключения к БД: %s", e)
        raise
    except Exception as e:
        logger.error("Неожиданная ошибка при подключении к БД: %s", e)
        raise


@contextmanager
def get_db_connection():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
        logger.debug("Транзакция успешно завершена")
    except Exception as e:
        conn.rollback()
        logger.error("Транзакция отменена из-за ошибки: %s", e)
        raise
    finally:
        conn.close()
        logger.debug("Соединение с БД закрыто")


def create_tables() -> None:
    logger.info("Начало создания таблиц...")
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Таблица книг
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT,
                    pages_total INTEGER NOT NULL,
                    pages_read INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'planned',
                    review TEXT DEFAULT '',
                    cover_path TEXT DEFAULT ''
                )
            ''')
            logger.debug("Таблица 'books' создана/проверена")
            
            # Таблица профиля пользователя
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_profile (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    age INTEGER,
                    daily_goal INTEGER DEFAULT 20,
                    theme TEXT DEFAULT 'dark'
                )
            ''')
            logger.debug("Таблица 'user_profile' создана/проверена")
            
            # Таблица ежедневного прогресса
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_progress (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    pages_read INTEGER DEFAULT 0
                )
            ''')
            logger.debug("Таблица 'daily_progress' создана/проверена")
            
            logger.info("Все таблицы успешно созданы/проверены")

            # Миграция добавление status 
            try:
                cursor.execute("ALTER TABLE books ADD COLUMN status TEXT DEFAULT 'planned'")
                conn.commit()
                logger.info("Добавлено поле status в таблицу books")
            except sqlite3.OperationalError as e:
                if "duplicate column name" not in str(e):
                    raise
                logger.debug("Поле status уже существует")
            
    except sqlite3.Error as e:
        logger.error("Ошибка при создании таблиц: %s", e)
        raise
    except Exception as e:
        logger.error("Неожиданная ошибка при создании таблиц: %s", e)
        raise



def get_db_info() -> dict:
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Размер файла БД
            db_size = DB_PATH.stat().st_size if DB_PATH.exists() else 0
            
            # Количество таблиц
            cursor.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
            )
            table_count = cursor.fetchone()[0]
            
            info = {
                "path": str(DB_PATH),
                "size_bytes": db_size,
                "size_mb": round(db_size / (1024 * 1024), 2),
                "table_count": table_count,
                "exists": DB_PATH.exists()
            }
            
            logger.debug("Информация о БД: %s", info)
            return info
            
    except Exception as e:
        logger.error("Ошибка при получении информации о БД: %s", e)
        return {
            "path": str(DB_PATH),
            "error": str(e)
        }


def backup_database(backup_path: Optional[str] = None) -> bool:
    try:
        if backup_path is None:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = str(BASE_DIR / f"books_backup_{timestamp}.db")
        
        # Используем SQLite backup API
        source = get_connection()
        backup = sqlite3.connect(backup_path)
        
        source.backup(backup)
        
        backup.close()
        source.close()
        
        logger.info("Резервная копия создана: %s", backup_path)
        return True
        
    except Exception as e:
        logger.error("Ошибка при создании резервной копии: %s", e)
        return False