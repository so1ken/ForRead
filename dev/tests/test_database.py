import pytest
import os
import sys
import sqlite3

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import (
    get_connection, 
    create_tables, 
    get_db_info,
    _check_database_integrity
)


@pytest.fixture
def conn():
    """Создаёт соединение для тестов."""
    connection = get_connection()
    yield connection
    connection.close()


@pytest.fixture
def clean_db(conn):
    """Очищает все таблицы перед тестом."""
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books")
    cursor.execute("DELETE FROM user_profile")
    cursor.execute("DELETE FROM daily_progress")
    conn.commit()
    yield
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books")
    cursor.execute("DELETE FROM user_profile")
    cursor.execute("DELETE FROM daily_progress")
    conn.commit()


class TestDatabaseConnection:
    """Тесты для подключения к БД."""
    
    def test_get_connection(self, conn):
        """Тест получения соединения."""
        assert conn is not None
        assert isinstance(conn, sqlite3.Connection)
    
    def test_connection_row_factory(self, conn):
        """Тест что row_factory настроен."""
        assert conn.row_factory == sqlite3.Row
    
    def test_create_tables(self, clean_db):
        """Тест создания таблиц."""
        # create_tables должен работать без ошибок
        create_tables()
        
        # Проверяем что таблицы существуют
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        assert 'books' in tables
        assert 'user_profile' in tables
        assert 'daily_progress' in tables
    
    def test_database_integrity(self, conn):
        """Тест проверки целостности БД."""
        is_ok = _check_database_integrity(conn)
        assert is_ok == True
    
    def test_get_db_info(self):
        """Тест получения информации о БД."""
        info = get_db_info()
        
        assert 'path' in info
        assert 'exists' in info
        assert info['exists'] == True
        assert info['size_bytes'] >= 0


class TestDatabaseTables:
    """Тесты структуры таблиц."""
    
    def test_books_table_columns(self, conn, clean_db):
        """Тест что таблица books имеет нужные колонки."""
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(books)")
        columns = [row[1] for row in cursor.fetchall()]
        
        assert 'id' in columns
        assert 'title' in columns
        assert 'author' in columns
        assert 'pages_total' in columns
        assert 'pages_read' in columns
        assert 'review' in columns
        assert 'cover_path' in columns
    
    def test_user_profile_table_columns(self, conn, clean_db):
        """Тест что таблица user_profile имеет нужные колонки."""
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(user_profile)")
        columns = [row[1] for row in cursor.fetchall()]
        
        assert 'id' in columns
        assert 'name' in columns
        assert 'age' in columns
        assert 'daily_goal' in columns
    
    def test_daily_progress_table_columns(self, conn, clean_db):
        """Тест что таблица daily_progress имеет нужные колонки."""
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(daily_progress)")
        columns = [row[1] for row in cursor.fetchall()]
        
        assert 'id' in columns
        assert 'date' in columns
        assert 'pages_read' in columns
        
class TestDatabaseEdgeCases:
    """Тесты краевых случаев БД."""
    
    def test_multiple_connections(self):
        """Тест нескольких соединений."""
        conn1 = get_connection()
        conn2 = get_connection()
        
        assert conn1 is not None
        assert conn2 is not None
        assert conn1 != conn2
        
        conn1.close()
        conn2.close()
    
    def test_create_tables_idempotent(self):
        """Тест что create_tables можно вызывать многократно."""
        create_tables()
        create_tables()
        create_tables()
        
        # Если не упало - всё ок
        assert True
    
    def test_database_file_exists(self):
        """Тест что файл БД существует."""
        from database.connection import DB_PATH
        assert DB_PATH.exists()