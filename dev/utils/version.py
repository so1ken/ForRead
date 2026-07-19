import subprocess
import sys
from pathlib import Path
from utils.logger import get_logger

logger = get_logger(__name__)

def get_version() -> str:
    """
    Возвращает версию приложения из git tags.
    В собранном exe возвращает захардкоженную версию.
    """
    # Если приложение собрано в exe — не вызываем git
    if getattr(sys, 'frozen', False):
        return "0.2.3"  # Актуальная версия
    
    try:
        repo_root = Path(__file__).parent.parent.parent
        
        # ВАЖНО: creationflags=subprocess.CREATE_NO_WINDOW скрывает консоль
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        
        result = subprocess.run(
            ["git", "describe", "--tags", "--always", "--dirty"],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=repo_root,
            startupinfo=startupinfo,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        
        if result.returncode == 0:
            version = result.stdout.strip()
            logger.debug("Версия из git: %s", version)
            return version
        else:
            logger.warning("Git вернул код %d", result.returncode)
            return "0.2.3-dev"
            
    except FileNotFoundError:
        logger.warning("Git не найден в системе")
        return "0.2.3-dev"
    except subprocess.TimeoutExpired:
        logger.warning("Превышено время ожидания git")
        return "0.2.3-dev"
    except Exception as e:
        logger.error("Ошибка получения версии: %s", e)
        return "0.2.3-dev"