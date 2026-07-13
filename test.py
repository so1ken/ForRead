from dev.utils.logger import get_logger

logger = get_logger(__name__)

logger.info("Тест логирования запущен")
logger.debug("Это DEBUG сообщение (видно только в файле)")
logger.warning("Это WARNING")
logger.error("Это ERROR")

print("✅ Проверь файл dev/logs/app.log")