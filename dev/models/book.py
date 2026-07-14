from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Book:
    id: Optional[int] = None
    title: str = ""
    author: str = ""
    pages_total: int = 0
    pages_read: int = 0
    status: str = "planned"
    review: str = ""
    cover_path: str = ""
    
    def __post_init__(self):
        """Валидация данных после инициализации."""
        # Валидация типов
        if not isinstance(self.title, str):
            raise TypeError(f"title должен быть str, получен {type(self.title).__name__}")
        
        if not isinstance(self.author, str):
            raise TypeError(f"author должен быть str, получен {type(self.author).__name__}")
        
        if not isinstance(self.pages_total, int):
            raise TypeError(f"pages_total должен быть int, получен {type(self.pages_total).__name__}")
        
        if not isinstance(self.pages_read, int):
            raise TypeError(f"pages_read должен быть int, получен {type(self.pages_read).__name__}")
        
        # Валидация значений
        if self.pages_total < 0:
            raise ValueError(f"pages_total не может быть отрицательным: {self.pages_total}")
        
        if self.pages_read < 0:
            raise ValueError(f"pages_read не может быть отрицательным: {self.pages_read}")
        
        if self.pages_read > self.pages_total:
            # Автоматически корректируем
            self.pages_read = self.pages_total
        
        # Очистка строк
        self.title = self.title.strip() if self.title else ""
        self.author = self.author.strip() if self.author else ""
        self.review = self.review.strip() if self.review else ""
    
    @property
    def progress_percentage(self) -> float:
        if self.pages_total <= 0:
            return 0.0
        return min(100.0, (self.pages_read / self.pages_total) * 100)
    
    @property
    def pages_left(self) -> int:
        return max(0, self.pages_total - self.pages_read)
    
    @property
    def is_finished(self) -> bool:
        return self.pages_read >= self.pages_total and self.pages_total > 0
    
    @property
    def is_not_started(self) -> bool:
        return self.pages_read == 0
    
    @property
    def reading_status(self) -> str:
        if self.is_finished:
            return "Прочитана"
        elif self.is_not_started:
            return "Не начата"
        else:
            return "В процессе"
    
    def update_progress(self, pages_to_add: int) -> bool:
        if pages_to_add <= 0:
            return False
        
        new_pages_read = self.pages_read + pages_to_add
        
        if new_pages_read > self.pages_total:
            new_pages_read = self.pages_total
        
        self.pages_read = new_pages_read
        return True
    
    def reset_progress(self) -> None:
        """Сбрасывает прогресс чтения."""
        self.pages_read = 0
    
    def to_dict(self) -> dict:

        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "pages_total": self.pages_total,
            "pages_read": self.pages_read,
            "status": self.status,
            "review": self.review,
            "cover_path": self.cover_path,
            "progress_percentage": self.progress_percentage,
            "pages_left": self.pages_left,
            "is_finished": self.is_finished,
            "reading_status": self.reading_status
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Book":
        """
        Создаёт книгу из словаря.
        
        Args:
            data: Словарь с данными книги
            
        Returns:
            Объект Book
        """
        return cls(
            id=data.get("id"),
            title=data.get("title", ""),
            author=data.get("author", ""),
            pages_total=data.get("pages_total", 0),
            pages_read=data.get("pages_read", 0),
            status=data.get("status", "planned"),
            review=data.get("review", ""),
            cover_path=data.get("cover_path", "")
        )
    
    def __repr__(self) -> str:
        """Строковое представление для отладки."""
        return (
            f"Book(id={self.id}, title='{self.title}', author='{self.author}', "
            f"pages={self.pages_read}/{self.pages_total} "
            f"({self.progress_percentage:.1f}%), status='{self.reading_status}')"
        )
    
    def __str__(self) -> str:
        """Человекочитаемое представление."""
        return f"{self.title} — {self.author} ({self.progress_percentage:.0f}%)"
    
    def __eq__(self, other) -> bool:
        """Сравнение книг по ID."""
        if not isinstance(other, Book):
            return False
        if self.id is None or other.id is None:
            return False
        return self.id == other.id
    
    def __hash__(self) -> int:
        """Хеш для использования в множествах и словарях."""
        return hash(self.id) if self.id is not None else hash(id(self))