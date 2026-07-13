import pytest
import os
import sys
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controllers.book_controller import BookController
from database.connection import get_connection


@pytest.fixture
def controller():
    """Создаёт контроллер для тестов."""
    return BookController()


@pytest.fixture
def clean_db():
    """Очищает БД перед и после каждого теста."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books")
    cursor.execute("DELETE FROM daily_progress")
    conn.commit()
    conn.close()
    
    yield
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books")
    cursor.execute("DELETE FROM daily_progress")
    conn.commit()
    conn.close()


@pytest.fixture
def sample_cover():
    """Создаёт тестовый файл обложки."""
    cover_path = "test_cover.jpg"
    # Создаём простой файл
    with open(cover_path, "wb") as f:
        f.write(b"fake image data")
    
    yield cover_path
    
    # Удаляем после теста
    if os.path.exists(cover_path):
        os.remove(cover_path)


class TestBookControllerAdd:
    """Тесты добавления книг."""
    
    def test_add_book_success(self, controller, clean_db):
        """Тест успешного добавления книги."""
        result = controller.add_book("Тестовая книга", "Тестовый автор", 100)
        assert result == True
        
        books = controller.get_all_books()
        assert len(books) == 1
        assert books[0].title == "Тестовая книга"
        assert books[0].author == "Тестовый автор"
        assert books[0].pages_total == 100
    
    def test_add_book_empty_title(self, controller, clean_db):
        """Тест добавления книги с пустым названием."""
        result = controller.add_book("", "Автор", 100)
        assert result == False
    
    def test_add_book_whitespace_title(self, controller, clean_db):
        """Тест добавления книги с названием из пробелов."""
        result = controller.add_book("   ", "Автор", 100)
        assert result == False
    
    def test_add_book_zero_pages(self, controller, clean_db):
        """Тест добавления книги с 0 страниц."""
        result = controller.add_book("Книга", "Автор", 0)
        assert result == False
    
    def test_add_book_negative_pages(self, controller, clean_db):
        """Тест добавления книги с отрицательным количеством страниц."""
        result = controller.add_book("Книга", "Автор", -10)
        assert result == False
    
    def test_add_book_with_cover(self, controller, clean_db, sample_cover):
        """Тест добавления книги с обложкой."""
        result = controller.add_book("Книга с обложкой", "Автор", 100, sample_cover)
        assert result == True
        
        books = controller.get_all_books()
        assert len(books) == 1
        assert books[0].cover_path != ""
    
    def test_add_book_without_cover(self, controller, clean_db):
        """Тест добавления книги без обложки."""
        result = controller.add_book("Книга без обложки", "Автор", 100, "")
        assert result == True
        
        books = controller.get_all_books()
        assert books[0].cover_path == ""
    
    def test_add_book_with_nonexistent_cover(self, controller, clean_db):
        """Тест добавления книги с несуществующим путём к обложке."""
        result = controller.add_book("Книга", "Автор", 100, "nonexistent.jpg")
        assert result == True
        
        books = controller.get_all_books()
        assert books[0].cover_path == ""


class TestBookControllerUpdate:
    """Тесты обновления книг."""
    
    def test_update_book_success(self, controller, clean_db):
        """Тест успешного обновления книги."""
        controller.add_book("Старое название", "Старый автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.update_book(book_id, "Новое название", "Новый автор", 200)
        assert result == True
        
        book = controller.get_book_by_id(book_id)
        assert book.title == "Новое название"
        assert book.author == "Новый автор"
        assert book.pages_total == 200
    
    def test_update_book_nonexistent(self, controller, clean_db):
        """Тест обновления несуществующей книги."""
        result = controller.update_book(999, "Название", "Автор", 100)
        assert result == False
    
    def test_update_book_empty_title(self, controller, clean_db):
        """Тест обновления с пустым названием."""
        controller.add_book("Книга", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.update_book(book_id, "", "Автор", 100)
        assert result == False
    
    def test_update_book_negative_pages(self, controller, clean_db):
        """Тест обновления с отрицательными страницами."""
        controller.add_book("Книга", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.update_book(book_id, "Книга", "Автор", -10)
        assert result == False
    
    def test_update_book_review(self, controller, clean_db):
        """Тест обновления отзыва."""
        controller.add_book("Книга", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.update_book_review(book_id, "Отличный отзыв!")
        assert result == True
        
        book = controller.get_book_by_id(book_id)
        assert book.review == "Отличный отзыв!"
    
    def test_update_book_review_nonexistent(self, controller, clean_db):
        """Тест обновления отзыва несуществующей книги."""
        result = controller.update_book_review(999, "Отзыв")
        assert result == False
    
    def test_update_book_cover(self, controller, clean_db, sample_cover):
        """Тест обновления обложки."""
        controller.add_book("Книга", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.update_book_cover(book_id, sample_cover)
        assert result == True
        
        book = controller.get_book_by_id(book_id)
        assert book.cover_path != ""
    
    def test_update_book_cover_nonexistent_book(self, controller, clean_db, sample_cover):
        """Тест обновления обложки несуществующей книги."""
        result = controller.update_book_cover(999, sample_cover)
        assert result == False


class TestBookControllerDelete:
    """Тесты удаления книг."""
    
    def test_delete_book_success(self, controller, clean_db):
        """Тест успешного удаления книги."""
        controller.add_book("Книга для удаления", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.delete_book(book_id)
        assert result == True
        
        books = controller.get_all_books()
        assert len(books) == 0
    
    def test_delete_book_nonexistent(self, controller, clean_db):
        """Тест удаления несуществующей книги."""
        result = controller.delete_book(999)
        assert result == False
    
    def test_delete_book_with_cover(self, controller, clean_db, sample_cover):
        """Тест удаления книги с обложкой."""
        controller.add_book("Книга", "Автор", 100, sample_cover)
        books = controller.get_all_books()
        book_id = books[0].id
        old_cover_path = books[0].cover_path
        
        result = controller.delete_book(book_id)
        assert result == True
        
        # Проверяем что файл обложки удалён
        if old_cover_path:
            full_path = controller.get_absolute_path(old_cover_path)
            assert not os.path.exists(full_path)


class TestBookControllerGet:
    """Тесты получения книг."""
    
    def test_get_all_books_empty(self, controller, clean_db):
        """Тест получения списка книг когда их нет."""
        books = controller.get_all_books()
        assert len(books) == 0
    
    def test_get_all_books_multiple(self, controller, clean_db):
        """Тест получения нескольких книг."""
        controller.add_book("Книга 1", "Автор 1", 100)
        controller.add_book("Книга 2", "Автор 2", 200)
        controller.add_book("Книга 3", "Автор 3", 300)
        
        books = controller.get_all_books()
        assert len(books) == 3
    
    def test_get_book_by_id_success(self, controller, clean_db):
        """Тест получения книги по ID."""
        controller.add_book("Тестовая книга", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        book = controller.get_book_by_id(book_id)
        assert book is not None
        assert book.title == "Тестовая книга"
    
    def test_get_book_by_id_nonexistent(self, controller, clean_db):
        """Тест получения несуществующей книги."""
        book = controller.get_book_by_id(999)
        assert book is None
    
    def test_get_books_count(self, controller, clean_db):
        """Тест подсчёта книг."""
        assert controller.get_books_count() == 0
        
        controller.add_book("Книга 1", "Автор", 100)
        controller.add_book("Книга 2", "Автор", 200)
        
        assert controller.get_books_count() == 2
    
    def test_get_total_pages_read_empty(self, controller, clean_db):
        """Тест подсчёта страниц когда их нет."""
        assert controller.get_total_pages_read() == 0
    
    def test_get_total_pages_read_with_data(self, controller, clean_db):
        """Тест подсчёта прочитанных страниц."""
        controller.add_book("Книга 1", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        controller.update_book_pages(book_id, 50)
        
        assert controller.get_total_pages_read() == 50


class TestBookControllerProgress:
    """Тесты прогресса чтения."""
    
    def test_get_today_progress_empty(self, controller, clean_db):
        """Тест получения прогресса когда его нет."""
        progress = controller.get_today_progress()
        assert progress == 0
    
    def test_add_to_today_progress_success(self, controller, clean_db):
        """Тест добавления прогресса."""
        result = controller.add_to_today_progress(10)
        assert result == True
        
        progress = controller.get_today_progress()
        assert progress == 10
    
    def test_add_to_today_progress_multiple(self, controller, clean_db):
        """Тест добавления прогресса несколько раз."""
        controller.add_to_today_progress(10)
        controller.add_to_today_progress(5)
        
        progress = controller.get_today_progress()
        assert progress == 15
    
    def test_add_to_today_progress_zero(self, controller, clean_db):
        """Тест добавления 0 страниц."""
        result = controller.add_to_today_progress(0)
        assert result == False
    
    def test_add_to_today_progress_negative(self, controller, clean_db):
        """Тест добавления отрицательного количества."""
        result = controller.add_to_today_progress(-10)
        assert result == False
    
    def test_update_book_pages(self, controller, clean_db):
        """Тест обновления страниц книги."""
        controller.add_book("Книга", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.update_book_pages(book_id, 50)
        assert result == True
        
        book = controller.get_book_by_id(book_id)
        assert book.pages_read == 50
    
    def test_update_book_pages_exceed_total(self, controller, clean_db):
        """Тест обновления страниц больше чем всего."""
        controller.add_book("Книга", "Автор", 100)
        books = controller.get_all_books()
        book_id = books[0].id
        
        result = controller.update_book_pages(book_id, 150)
        assert result == True
        
        book = controller.get_book_by_id(book_id)
        assert book.pages_read == 100  # Не больше pages_total


class TestBookControllerCovers:
    """Тесты работы с обложками."""
    
    def test_save_cover_locally_empty_path(self, controller):
        """Тест сохранения обложки с пустым путём."""
        result = controller._save_cover_locally("")
        assert result == ""
    
    def test_save_cover_locally_nonexistent(self, controller):
        """Тест сохранения несуществующего файла."""
        result = controller._save_cover_locally("nonexistent.jpg")
        assert result == ""
    
    def test_delete_cover_empty_path(self, controller):
        """Тест удаления обложки с пустым путём."""
        result = controller._delete_cover("")
        assert result == True
    
    def test_delete_cover_nonexistent(self, controller):
        """Тест удаления несуществующего файла."""
        result = controller._delete_cover("data/covers/nonexistent.jpg")
        assert result == True
    
    def test_get_absolute_path_empty(self, controller):
        """Тест получения абсолютного пути для пустой строки."""
        path = controller.get_absolute_path("")
        assert path == ""
    
    def test_get_absolute_path_valid(self, controller):
        """Тест получения абсолютного пути."""
        path = controller.get_absolute_path("data/covers/test.jpg")
        # На Windows пути с обратными слэшами
        assert "test.jpg" in path
        assert os.path.isabs(path)