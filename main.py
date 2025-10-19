import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from bot import config, jobs
from bot.handlers import knowledge_base, tasks, creative, strategy, media, analytical, content, organizational
from bot.router import route_message
from bot.services import gemini_service
from datetime import datetime

# --- Налаштування логування ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# --- ГОЛОВНА ФУНКЦІЯ ---
def main() -> None:
    """Запускає бота."""
    logger.info("Запуск системи 'Прометей'...")
    logger.info("🤖 Ініціалізація AI-помічника...")
    logger.info(f"📡 Статус моделі: {'✅ Підключено' if gemini_service.MODEL_OK else '❌ Недоступна'}")

    if not config.TELEGRAM_TOKEN:
        logger.error("Не знайдено TELEGRAM_TOKEN! Перевірте змінні середовища.")
        return

    application = Application.builder().token(config.TELEGRAM_TOKEN).read_timeout(100).get_updates_read_timeout(100).build()

    # --- Реєстрація базових обробників команд ---
    application.add_handler(CommandHandler("start", knowledge_base.start_command))
    application.add_handler(CommandHandler("help", knowledge_base.help_command))
    application.add_handler(CommandHandler("new_mission", knowledge_base.new_mission_command))

    # --- Реєстрація головного обробника ---
    # Цей обробник використовує router для визначення, яку функцію викликати
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, route_message))

    # --- Реєстрація обробника медіа ---
    # Окремий обробник для файлів, фото, тощо.
    media_filters = filters.PHOTO | filters.VOICE | filters.AUDIO | filters.VIDEO | filters.Document.ALL
    application.add_handler(MessageHandler(media_filters, media.handle_media_and_text))

    # --- Планувальник завдань ---
    job_queue = application.job_queue
    job_queue.run_daily(jobs.check_deadlines, time=datetime.strptime('09:00', '%H:%M').time(), job_kwargs={'misfire_grace_time': 60})

    logger.info("✅ Система онлайн. Планувальник завдань активовано.")
    logger.info("💬 Очікую на повідомлення...")
    application.run_polling()

if __name__ == '__main__':
    main()
