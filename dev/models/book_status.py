from enum import Enum

class BookStatus(Enum):
    """Статусы книги."""
    PLANNED = "planned"        # В планах
    READING = "reading"        # Читаю
    COMPLETED = "completed"    # Прочитано
    
    @classmethod
    def get_display_name(cls, status: str) -> str:
        """Возвращает отображаемое имя статуса."""
        names = {
            "planned": "В планах",
            "reading": "Читаю",
            "completed": "Прочитано"
        }
        return names.get(status, status)
    
    @classmethod
    def get_color(cls, status: str) -> str:
        """Возвращает цвет для статуса."""
        colors = {
            "planned": "#888888",      # Серый
            "reading": "#4A9EFF",      # Синий
            "completed": "#00C853"     # Зеленый
        }
        return colors.get(status, "#888888")