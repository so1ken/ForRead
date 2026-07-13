import subprocess
import os
from typing import Optional

# Запасная версия, если Git вдруг недоступен
FALLBACK_VERSION = "0.2.0-alpha"

def get_git_version() -> Optional[str]:
    """
    Получает версию из Git тегов.
    
    Returns:
        Строку версии (например "0.2.0-alpha") или None если не удалось
    """
    try:
        # Определяем корневую папку проекта (на 2 уровня выше utils)
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        # Запрашиваем последний тег у Git
        result = subprocess.run(
            ["git", "describe", "--tags", "--always", "--dirty"],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=repo_root
        )
        
        if result.returncode == 0:
            version = result.stdout.strip()
            # Убираем префикс "v", если он есть (превращаем "v0.2.0-alpha" в "0.2.0-alpha")
            if version.startswith("v"):
                version = version[1:]
            return version
            
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
        # Если Git не установлен или это не репозиторий
        pass
    
    return None


def get_version() -> str:
    """
    Возвращает текущую версию приложения.
    Пытается получить из Git, иначе использует запасную.
    """
    git_version = get_git_version()
    return git_version if git_version else FALLBACK_VERSION


# Глобальная переменная для удобного импорта
__version__ = get_version()