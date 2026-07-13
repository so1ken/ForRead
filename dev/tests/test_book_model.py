import pytest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.book import Book


class TestBookModel:
    """Тесты для модели Book."""
    
    def test_create_book_default(self):
        """Тест создания книги с значениями по умолчанию."""
        book = Book()
        
        assert book.id is None
        assert book.title == ""
        assert book.author == ""
        assert book.pages_total == 0
        assert book.pages_read == 0
        assert book.review == ""
        assert book.cover_path == ""
    
    def test_create_book_with_data(self):
        """Тест создания книги с данными."""
        book = Book(
            id=1,
            title="Тестовая книга",
            author="Тестовый автор",
            pages_total=100,
            pages_read=50
        )
        
        assert book.id == 1
        assert book.title == "Тестовая книга"
        assert book.author == "Тестовый автор"
        assert book.pages_total == 100
        assert book.pages_read == 50
    
    def test_book_progress_percentage(self):
        """Тест вычисления процента прогресса."""
        book = Book(pages_total=100, pages_read=50)
        assert book.progress_percentage == 50.0
        
        book.pages_read = 100
        assert book.progress_percentage == 100.0
        
        book.pages_read = 0
        assert book.progress_percentage == 0.0
    
    def test_book_progress_percentage_zero_pages(self):
        """Тест прогресса когда pages_total=0."""
        book = Book(pages_total=0, pages_read=0)
        assert book.progress_percentage == 0.0
    
    def test_book_pages_left(self):
        """Тест вычисления оставшихся страниц."""
        book = Book(pages_total=100, pages_read=30)
        assert book.pages_left == 70
        
        book.pages_read = 100
        assert book.pages_left == 0
    
    def test_book_is_finished(self):
        """Тест проверки что книга прочитана."""
        book = Book(pages_total=100, pages_read=100)
        assert book.is_finished == True
        
        book.pages_read = 99
        assert book.is_finished == False
        
        book.pages_total = 0
        assert book.is_finished == False
    
    def test_book_is_not_started(self):
        """Тест проверки что книга не начата."""
        book = Book(pages_total=100, pages_read=0)
        assert book.is_not_started == True
        
        book.pages_read = 1
        assert book.is_not_started == False
    
    def test_book_reading_status(self):
        """Тест статуса чтения."""
        book = Book(pages_total=100, pages_read=0)
        assert book.reading_status == "Не начата"
        
        book.pages_read = 50
        assert book.reading_status == "В процессе"
        
        book.pages_read = 100
        assert book.reading_status == "Прочитана"
    
    def test_book_update_progress(self):
        """Тест обновления прогресса."""
        book = Book(pages_total=100, pages_read=50)
        
        result = book.update_progress(10)
        assert result == True
        assert book.pages_read == 60
        
        # Превышение максимума
        result = book.update_progress(50)
        assert result == True
        assert book.pages_read == 100  # Не больше pages_total
    
    def test_book_update_progress_invalid(self):
        """Тест обновления прогресса с невалидными данными."""
        book = Book(pages_total=100, pages_read=50)
        
        result = book.update_progress(0)
        assert result == False
        
        result = book.update_progress(-10)
        assert result == False
    
    def test_book_reset_progress(self):
        """Тест сброса прогресса."""
        book = Book(pages_total=100, pages_read=50)
        book.reset_progress()
        assert book.pages_read == 0
    
    def test_book_to_dict(self):
        """Тест сериализации в словарь."""
        book = Book(
            id=1,
            title="Тест",
            author="Автор",
            pages_total=100,
            pages_read=50
        )
        
        data = book.to_dict()
        
        assert data['id'] == 1
        assert data['title'] == "Тест"
        assert data['progress_percentage'] == 50.0
        assert data['pages_left'] == 50
        assert data['is_finished'] == False
    
    def test_book_from_dict(self):
        """Тест десериализации из словаря."""
        data = {
            'id': 1,
            'title': 'Тест',
            'author': 'Автор',
            'pages_total': 100,
            'pages_read': 50,
            'review': '',
            'cover_path': ''
        }
        
        book = Book.from_dict(data)
        
        assert book.id == 1
        assert book.title == 'Тест'
        assert book.pages_total == 100
    
    def test_book_equality(self):
        """Тест сравнения книг."""
        book1 = Book(id=1, title="Книга 1")
        book2 = Book(id=1, title="Книга 2")
        book3 = Book(id=2, title="Книга 1")
        
        assert book1 == book2  # Одинаковый ID
        assert book1 != book3  # Разный ID
    
    def test_book_repr(self):
        """Тест строкового представления."""
        book = Book(id=1, title="Тест", pages_total=100, pages_read=50)
        repr_str = repr(book)
        
        assert "Тест" in repr_str
        assert "50/100" in repr_str
    
    def test_book_str(self):
        """Тест человекочитаемого представления."""
        book = Book(title="Тест", author="Автор", pages_total=100, pages_read=50)
        str_str = str(book)
        
        assert "Тест" in str_str
        assert "Автор" in str_str
        assert "50%" in str_str