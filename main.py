import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from bot import config, jobs
from bot.handlers import general, tasks, creative, strategy, media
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

    # --- Реєстрація обробників команд ---
    command_handlers = {
        # General
        "start": general.start_command,
        "help": general.help_command,
        "new_mission": general.new_mission_command,
        "random": general.random_command,
        "flip": general.flip_command,
        "dice": general.dice_command,
        "choose": general.choose_command,
        "timer": general.timer_command,
        "remind": general.remind_command,
        "poll": general.poll_command,
        "save": general.save_kb_command,
        "get": general.get_kb_command,
        "forget": general.forget_kb_command,
        "listkb": general.list_kb_command,
        # Tasks
        "task": tasks.task_command,
        "tasks": tasks.tasks_list_command,
        "mytasks": tasks.mytasks_command,
        "done": tasks.done_command,
        "delete": tasks.delete_task_command,
        "edit": tasks.edit_task_command,
        # Creative
        "plan": creative.plan_command,
        "visualize": creative.visualize_command,
        "brainstorm": creative.brainstorm_command,
        "riskmap": creative.riskmap_command,
        "swot": creative.swot_command,
        "pitch": creative.pitch_command,
        # Strategy
        "analyze": strategy.analyze_command,
        "research": strategy.research_command,
        "strategy": strategy.strategy_command,
        "speech": strategy.speech_command,
        "press": strategy.press_command,
        "response": strategy.response_command,
        # Media
        "imagine": media.imagine_command,
        "video": media.video_command,
        "voice": media.voice_native_command,
        "tts": general.tts_command, # tts залишаємо в general
        "cryptochart": general.crypto_chart_command,
        "currency": general.currency_chart_command,
    }

    for command, handler in command_handlers.items():
        application.add_handler(CommandHandler(command, handler))

    # --- Реєстрація обробника медіа та тексту ---
    media_filters = filters.TEXT | filters.PHOTO | filters.VOICE | filters.AUDIO | filters.VIDEO | filters.Document.ALL
    application.add_handler(MessageHandler(media_filters & ~filters.COMMAND, media.handle_media_and_text))

    # --- Планувальник завдань ---
    job_queue = application.job_queue
    job_queue.run_daily(jobs.check_deadlines, time=datetime.strptime('09:00', '%H:%M').time(), job_kwargs={'misfire_grace_time': 60})

    logger.info("✅ Система онлайн. Планувальник завдань активовано.")
    logger.info("💬 Очікую на повідомлення...")
    application.run_polling()

if __name__ == '__main__':
    main()
