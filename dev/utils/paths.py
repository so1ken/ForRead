import sys
import os
from pathlib import Path

def get_resource_path(relative_path: str) -> str:
    """
    Путь к встроенным ресурсам (стили, иконки).
    Эти файлы упакованы ВНУТРЬ exe.
    """
    if getattr(sys, 'frozen', False):
        # В exe ресурсы распакованы во временную папку PyInstaller
        base_path = sys._MEIPASS
    else:
        # В режиме разработки ресурсы лежат в папке dev/
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    return os.path.join(base_path, relative_path)


def get_user_data_path(relative_path: str) -> Path:
    """
    Путь к пользовательским данным (БД, обложки, логи).
    Эти файлы создаются ВНЕ exe и должны сохраняться между запусками.
    """
    if getattr(sys, 'frozen', False):
        # В exe используем AppData
        app_data = Path(os.environ.get('APPDATA', '')) / 'ForRead'
    else:
        # В режиме разработки используем папку dev/
        app_data = Path(__file__).resolve().parent.parent
    
    # Формируем полный путь и СОЗДАЁМ ВСЮ СТРУКТУРУ папок
    full_path = app_data / relative_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    
    if not full_path.suffix:  # Если нет расширения файла
        full_path.mkdir(parents=True, exist_ok=True)
    
    return full_path