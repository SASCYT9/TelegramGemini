from telegram import Update
from telegram.ext import ContextTypes
from bot.services import gemini_service
import logging

logger = logging.getLogger(__name__)

async def meeting_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generates a meeting agenda."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text("Напиши тему для зустрічі:\n`/meeting [тема]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Створи порядок денний для зустрічі на тему: "{topic}".

        Порядок денний повинен включати:
        - **Тема:**
        - **Мета:**
        - **Учасники:**
        - **Питання для обговорення:** (з орієнтовним часом на кожне)
        - **Очікувані результати:**
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /meeting: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generates a structured report."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        data = " ".join(context.args)
        if not data:
            await update.message.reply_text("Напиши дані для звіту:\n`/report [дані]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Створи структурований звіт на основі цих даних: "{data}".

        Звіт повинен мати:
        - **Заголовок:**
        - **Ключові висновки:** (списком)
        - **Детальний аналіз:**
        - **Рекомендації:**
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /report: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")
