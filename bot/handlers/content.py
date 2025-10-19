from telegram import Update
from telegram.ext import ContextTypes
from bot.services import gemini_service
import logging

logger = logging.getLogger(__name__)

async def post_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generates a social media post."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text("Напиши тему для поста:\n`/post [тема]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Напиши пост для соцмереж на тему: "{topic}".

        Структура посту:
        - **Заголовок:** (яскравий та чіпкий)
        - **Текст:** (кілька абзаців, з емодзі)
        - **Хештеги:** (кілька релевантних)
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /post: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def slogan_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generates slogans for a given topic."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text("Напиши тему для слогану:\n`/slogan [тема]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Згенеруй 5 яскравих та лаконічних слоганів на тему: "{topic}"."""

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /slogan: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def faq_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generates a FAQ for a given topic."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text("Напиши тему для FAQ:\n`/faq [тема]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Створи список поширених запитань та відповідей (FAQ) на тему: "{topic}".

        Формат:
        **Q1: [Питання]**
        A1: [Відповідь]

        **Q2: [Питання]**
        A2: [Відповідь]
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /faq: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")
