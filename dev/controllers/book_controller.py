import sqlite3
import os
import shutil
import uuid
from pathlib import Path
from datetime import date
from typing import Optional
from contextlib import contextmanager

from models.book import Book
from database.connection import get_connection
from utils.logger import get_logger
from utils.paths import get_user_data_path

logger = get_logger(__name__)


class BookController:
    """Контроллер для управления книгами и их обложками."""
    
    def __init__(self):
        # get_user_data_path автоматически создаст папку data/covers 
        # в AppData (для exe) или в dev/ (для разработки)
        self.covers_dir = get_user_data_path("data/covers")
        logger.debug("BookController инициализирован. Папка обложек: %s", self.covers_dir)

    @contextmanager
    def _get_db_connection(self):
        """Контекстный менеджер для безопасной работы с БД."""
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
            logger.debug("Транзакция успешно завершена")
        except Exception as e:
            conn.rollback()
            logger.error("Откат транзакции из-за ошибки: %s", e)
            raise
        finally:
            conn.close()
            logger.debug("Соединение с БД закрыто")

    def _save_cover_locally(self, original_path: str) -> str:
        """
        Копирует файл обложки в data/covers и возвращает относительный путь.
        
        Args:
            original_path: Путь к исходному файлу
            
        Returns:
            Относительный путь к сохранённой обложке или пустую строку
        """
        if not original_path:
            logger.warning("Путь к обложке пустой")
            return ""
        
        if not os.path.exists(original_path):
            logger.error("Файл обложки не найден: %s", original_path)
            return ""
        
        try:
            # Проверка расширения файла
            allowed_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'}
            ext = Path(original_path).suffix.lower()
            
            if ext not in allowed_extensions:
                logger.warning("Неподдерживаемый формат обложки %s: %s", original_path, ext)
                return ""
            
            # Генерируем уникальное имя файла
            new_filename = f"{uuid.uuid4()}{ext}"
            target_path = self.covers_dir / new_filename
            
            # Копируем файл
            shutil.copy2(original_path, target_path)
            
            # Формируем относительный путь для сохранения в БД (всегда начинается с data/covers/)
            relative_path = f"data/covers/{new_filename}".replace("\\", "/")
            logger.info("Обложка сохранена: %s -> %s", original_path, relative_path)
            return relative_path
            
        except Exception as e:
            logger.error("Ошибка при сохранении обложки %s: %s", original_path, e)
            return ""

    def _delete_cover(self, relative_path: str) -> bool:
        """
        Удаляет файл обложки, если он существует.
        
        Args:
            relative_path: Относительный путь к файлу
            
        Returns:
            True если файл удалён или не существовал, False если ошибка
        """
        if not relative_path:
            return True
        
        try:
            # Получаем правильный абсолютный путь через нашу утилиту
            full_path = get_user_data_path(relative_path)
            
            # Безопасность: проверяем что файл действительно внутри папки covers
            try:
                full_path.resolve().relative_to(self.covers_dir.resolve())
            except ValueError:
                logger.error("Попытка удаления файла вне папки covers: %s", relative_path)
                return False
            
            if full_path.exists():
                full_path.unlink()
                logger.info("Обложка удалена: %s", relative_path)
            
            return True
            
        except Exception as e:
            logger.error("Ошибка при удалении обложки %s: %s", relative_path, e)
            return False

    def get_absolute_path(self, relative_path: str) -> str:
        """
        Возвращает абсолютный путь к файлу обложки.
        
        Args:
            relative_path: Относительный путь к файлу
            
        Returns:
            Абсолютный путь к файлу
        """
        if not relative_path:
            return ""
        
        # Используем get_user_data_path для получения правильного абсолютного пути
        full_path = get_user_data_path(relative_path)
        
        if not full_path.exists():
            logger.warning("Файл обложки не найден: %s", full_path)
        
        return str(full_path)

    def _validate_book_data(self, title: str, pages_total: int) -> tuple[bool, str]:
        """
        Валидирует данные книги.
        
        Returns:
            (is_valid, error_message)
        """
        if not title or not title.strip():
            return False, "Название книги не может быть пустым"
        
        if len(title.strip()) > 500:
            return False, "Название слишком длинное (макс. 500 символов)"
        
        if pages_total <= 0:
            return False, "Количество страниц должно быть положительным"
        
        if pages_total > 100000:
            return False, "Не реалистичное количество страниц"
        
        return True, ""

    def add_book(self, title: str, author: str, pages_total: int, cover_path: str = "") -> bool:
        """
        Добавляет новую книгу в базу данных.
        
        Args:
            title: Название книги
            author: Автор
            pages_total: Общее количество страниц
            cover_path: Путь к файлу обложки
            
        Returns:
            True если книга добавлена успешно
        """
        # Валидация
        is_valid, error_msg = self._validate_book_data(title, pages_total)
        if not is_valid:
            logger.error("Валидация не пройдена: %s", error_msg)
            return False
        
        title = title.strip()
        author = author.strip() if author else ""
        
        try:
            # Сохраняем обложку
            local_cover_path = self._save_cover_locally(cover_path)
            
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO books (title, author, pages_total, cover_path) VALUES (?, ?, ?, ?)",
                    (title, author, pages_total, local_cover_path)
                )
                book_id = cursor.lastrowid
            
            logger.info("Книга добавлена: ID=%d, title='%s', pages=%d", book_id, title, pages_total)
            return True
            
        except Exception as e:
            logger.error("Ошибка при добавлении книги '%s': %s", title, e)
            # Если обложка сохранилась, но БД упала — удаляем обложку
            if local_cover_path:
                self._delete_cover(local_cover_path)
            return False

    def update_book_cover(self, book_id: int, new_cover_path: str) -> bool:
        """
        Обновляет обложку книги.
        
        Args:
            book_id: ID книги
            new_cover_path: Путь к новой обложке
            
        Returns:
            True если обложка обновлена успешно
        """
        if book_id <= 0:
            logger.error("Некорректный ID книги: %d", book_id)
            return False
        
        try:
            # Получаем старую обложку
            book = self.get_book_by_id(book_id)
            if not book:
                logger.error("Книга не найдена: ID=%d", book_id)
                return False
            
            old_path = book.cover_path
            
            # Сохраняем новую обложку
            new_local_path = self._save_cover_locally(new_cover_path)
            if not new_local_path:
                logger.error("Не удалось сохранить новую обложку")
                return False
            
            # Обновляем в БД
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE books SET cover_path = ? WHERE id = ?",
                    (new_local_path, book_id)
                )
            
            # Удаляем старую обложку
            if old_path:
                self._delete_cover(old_path)
            
            logger.info("Обложка книги ID=%d обновлена: %s -> %s", book_id, old_path, new_local_path)
            return True
            
        except Exception as e:
            logger.error("Ошибка при обновлении обложки книги ID=%d: %s", book_id, e)
            return False

    def get_all_books(self) -> list[Book]:
        """Возвращает список всех книг."""
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                # ВАЖНО: status добавлен в SELECT
                cursor.execute(
                    'SELECT id, title, author, pages_total, pages_read, status, review, cover_path FROM books'
                )
                rows = cursor.fetchall()
            
            books = [
                Book(
                    row['id'], row['title'], row['author'],
                    row['pages_total'], row['pages_read'],
                    row['status'], row['review'], row['cover_path'] # ВАЖНО: правильный порядок
                )
                for row in rows
            ]
            
            logger.debug("Загружено %d книг", len(books))
            return books
            
        except Exception as e:
            logger.error("Ошибка при получении списка книг: %s", e)
            return []

    def delete_book(self, book_id: int) -> bool:
        """
        Удаляет книгу и её обложку.
        
        Args:
            book_id: ID книги для удаления
            
        Returns:
            True если книга удалена успешно
        """
        if book_id <= 0:
            logger.error("Некорректный ID книги для удаления: %d", book_id)
            return False
        
        try:
            book = self.get_book_by_id(book_id)
            if not book:
                logger.warning("Попытка удалить несуществующую книгу: ID=%d", book_id)
                return False
            
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
                deleted_rows = cursor.rowcount
            
            if deleted_rows == 0:
                logger.warning("Книга не была удалена (возможно уже удалена): ID=%d", book_id)
                return False
            
            # Удаляем обложку
            if book.cover_path:
                self._delete_cover(book.cover_path)
            
            logger.info("Книга удалена: ID=%d, title='%s'", book_id, book.title)
            return True
            
        except Exception as e:
            logger.error("Ошибка при удалении книги ID=%d: %s", book_id, e)
            return False

    def get_book_by_id(self, book_id: int) -> Optional[Book]:
        """Возвращает книгу по ID или None если не найдена."""
        if book_id <= 0:
            logger.error("Некорректный ID книги: %d", book_id)
            return None
        
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT id, title, author, pages_total, pages_read, status, review, cover_path '
                    'FROM books WHERE id = ?',
                    (book_id,)
                )
                row = cursor.fetchone()
            
            if row:
                book = Book(
                    row['id'], row['title'], row['author'],
                    row['pages_total'], row['pages_read'],
                    row['status'], row['review'], row['cover_path'] # ВАЖНО: правильный порядок
                )
                logger.debug("Книга найдена: ID=%d, title='%s'", book_id, book.title)
                return book
            
            logger.debug("Книга не найдена: ID=%d", book_id)
            return None
            
        except Exception as e:
            logger.error("Ошибка при получении книги ID=%d: %s", book_id, e)
            return None

    def update_book(self, book_id: int, title: str, author: str, pages_total: int) -> bool:
        """
        Обновляет информацию о книге.
        
        Returns:
            True если книга обновлена успешно
        """
        if book_id <= 0:
            logger.error("Некорректный ID книги: %d", book_id)
            return False
        
        is_valid, error_msg = self._validate_book_data(title, pages_total)
        if not is_valid:
            logger.error("Валидация не пройдена: %s", error_msg)
            return False
        
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE books SET title = ?, author = ?, pages_total = ? WHERE id = ?",
                    (title.strip(), author.strip(), pages_total, book_id)
                )
                updated_rows = cursor.rowcount
            
            if updated_rows == 0:
                logger.warning("Книга не найдена для обновления: ID=%d", book_id)
                return False
            
            logger.info("Книга обновлена: ID=%d, title='%s'", book_id, title)
            return True
            
        except Exception as e:
            logger.error("Ошибка при обновлении книги ID=%d: %s", book_id, e)
            return False

    def update_book_review(self, book_id: int, review: str) -> bool:
        """Обновляет отзыв о книге."""
        if book_id <= 0:
            logger.error("Некорректный ID книги: %d", book_id)
            return False
        
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE books SET review = ? WHERE id = ?",
                    (review, book_id)
                )
                updated_rows = cursor.rowcount
            
            if updated_rows == 0:
                logger.warning("Книга не найдена для обновления отзыва: ID=%d", book_id)
                return False
            
            logger.info("Отзыв обновлён для книги ID=%d", book_id)
            return True
            
        except Exception as e:
            logger.error("Ошибка при обновлении отзыва книги ID=%d: %s", book_id, e)
            return False

    def update_book_status(self, book_id: int, new_status: str) -> bool:
        """Обновляет статус чтения книги."""
        if book_id <= 0:
            logger.error("Некорректный ID книги: %d", book_id)
            return False
        
        valid_statuses = {"planned", "reading", "completed"}
        if new_status not in valid_statuses:
            logger.error("Некорректный статус: %s", new_status)
            return False
        
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE books SET status = ? WHERE id = ?",
                    (new_status, book_id)
                )
                updated_rows = cursor.rowcount
            
            if updated_rows == 0:
                logger.warning("Книга не найдена для обновления статуса: ID=%d", book_id)
                return False
            
            logger.info("Статус книги ID=%d обновлён на: %s", book_id, new_status)
            return True
            
        except Exception as e:
            logger.error("Ошибка при обновлении статуса книги ID=%d: %s", book_id, e)
            return False

    def get_books_count(self) -> int:
        """Возвращает общее количество книг."""
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM books")
                count = cursor.fetchone()[0]
            
            logger.debug("Общее количество книг: %d", count)
            return count
            
        except Exception as e:
            logger.error("Ошибка при подсчёте книг: %s", e)
            return 0

    def get_total_pages_read(self) -> int:
        """Возвращает общее количество прочитанных страниц."""
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT SUM(pages_read) FROM books")
                result = cursor.fetchone()[0]
            
            total = result if result else 0
            logger.debug("Всего прочитано страниц: %d", total)
            return total
            
        except Exception as e:
            logger.error("Ошибка при подсчёте страниц: %s", e)
            return 0

    def get_today_progress(self) -> int:
        """Возвращает количество страниц, прочитанных сегодня."""
        today = date.today().isoformat()
        
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT pages_read FROM daily_progress WHERE date = ?",
                    (today,)
                )
                row = cursor.fetchone()
            
            progress = row[0] if row else 0
            logger.debug("Прогресс за %s: %d страниц", today, progress)
            return progress
            
        except Exception as e:
            logger.error("Ошибка при получении прогресса за %s: %s", today, e)
            return 0

    def update_book_pages(self, book_id: int, pages_read: int) -> bool:
        """Обновляет количество прочитанных страниц в базе данных для конкретной книги."""
        if book_id <= 0:
            logger.error("Некорректный ID книги для обновления страниц: %d", book_id)
            return False
        
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE books SET pages_read = ? WHERE id = ?",
                    (pages_read, book_id)
                )
            logger.info("Прогресс страниц в БД успешно обновлен для книги ID=%d: %d стр.", book_id, pages_read)
            return True
        except Exception as e:
            logger.error("Ошибка при обновлении страниц в БД для книги ID=%d: %s", book_id, e)
            return False

    def add_to_today_progress(self, pages: int) -> bool:
        """
        Добавляет страницы к сегодняшнему прогрессу.
        
        Args:
            pages: Количество прочитанных страниц (должно быть > 0)
            
        Returns:
            True если прогресс обновлён успешно
        """
        if pages <= 0:
            logger.warning("Попытка добавить неположительное количество страниц: %d", pages)
            return False
        
        today = date.today().isoformat()
        
        try:
            with self._get_db_connection() as conn:
                cursor = conn.cursor()
                
                # Проверяем существующий прогресс
                cursor.execute(
                    "SELECT pages_read FROM daily_progress WHERE date = ?",
                    (today,)
                )
                row = cursor.fetchone()
                
                if row:
                    # Обновляем существующую запись
                    new_total = row[0] + pages
                    cursor.execute(
                        "UPDATE daily_progress SET pages_read = ? WHERE date = ?",
                        (new_total, today)
                    )
                    logger.info("Прогресс обновлён: %s: +%d страниц (всего: %d)", today, pages, new_total)
                else:
                    # Создаём новую запись
                    cursor.execute(
                        "INSERT INTO daily_progress (date, pages_read) VALUES (?, ?)",
                        (today, pages)
                    )
                    logger.info("Создан прогресс за %s: %d страниц", today, pages)
            
            return True
            
        except Exception as e:
            logger.error("Ошибка при обновлении прогресса за %s: %s", today, e)
            return False