from telegram import Update
from telegram.ext import ContextTypes
from bot.services import gemini_service
import logging

logger = logging.getLogger(__name__)

async def sentiment_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Analyzes the sentiment of a text."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        text = " ".join(context.args)
        if not text:
            await update.message.reply_text("Напиши текст для аналізу тональності:\n`/sentiment [текст]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Проаналізуй тональність цього тексту: "{text}".

        Твоя відповідь повинна бути у форматі:
        - **Оцінка:** (Позитивна, Нейтральна, Негативна)
        - **Впевненість:** (у відсотках)
        - **Ключові слова:** (слова, що найбільше вплинули на оцінку)
        - **Пояснення:** (коротке обґрунтування)
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /sentiment: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def compare_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Compares two options."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        text = " ".join(context.args)
        if "vs" not in text:
            await update.message.reply_text("Формат: `/compare [Варіант A] vs [Варіант B]`")
            return

        option_a, option_b = text.split("vs")

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Порівняй "{option_a.strip()}" та "{option_b.strip()}".

        Твоя відповідь повинна мати наступну структуру:
        - **Спільне:**
        - **Відмінне:**
        - **Переваги {option_a.strip()}:**
        - **Переваги {option_b.strip()}:**
        - **Висновок:** (кому або в якій ситуації краще підходить кожен з варіантів)
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /compare: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def forecast_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Provides a forecast for a given topic."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text("Напиши тему для прогнозу:\n`/forecast [тема]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Зроби прогноз розвитку ситуації по темі: "{topic}".

        Твоя відповідь повинна включати:
        - **Найбільш імовірний сценарій:** (опис)
        - **Оптимістичний сценарій:** (опис)
        - **Песимістичний сценарій:** (опис)
        - **Ключові фактори, що впливають на результат:**
        - **Рекомендації:** (що робити, щоб досягти кращого результату)
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /forecast: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def voters_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Creates a profile of a target audience segment."""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        segment = " ".join(context.args)
        if not segment:
            await update.message.reply_text("Опиши сегмент виборців:\n`/voters [сегмент]`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f"""Створи детальний профіль виборців для сегменту: "{segment}".

        Профіль повинен включати:
        - **Демографія:** (вік, стать, дохід, освіта)
        - **Інтереси та цінності:**
        - **Проблеми та "болі":**
        - **Канали комунікації:** (де вони отримують інформацію)
        - **Ключові повідомлення, які їм відгукнуться:**
        """

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /voters: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")
