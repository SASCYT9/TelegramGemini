from telegram import Update
from telegram.ext import ContextTypes
import base64
import urllib.parse
import asyncio
import io
from bot.services import gemini_service
import logging
from bot import utils
from PIL import Image
import pypdf
import docx
import google.generativeai as genai
from gtts import gTTS

logger = logging.getLogger(__name__)

async def plan_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI зараз недоступна, попробуй пізніше')
            return
        idea = " ".join(context.args)
        if not idea:
            await update.message.reply_text("Напиши що треба спланувати, наприклад: `/plan запустити подкаст`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = (
            f"Створи простий план для: '{idea}'. "
            "Має бути: мета, основні етапи, що треба зробити. "
            "Пиши коротко і по суті."
        )
        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /plan: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def visualize_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI зараз не працює, попробуй пізніше')
            return
        text_to_visualize = " ".join(context.args)
        if not text_to_visualize:
            await update.message.reply_text("Напиши що візуалізувати, наприклад: `/visualize процес розробки`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
        prompt = (
            f"Створи Mermaid.js діаграму для: '{text_to_visualize}'. "
            "Вибери кращий формат (flowchart/mindmap/sequence). "
            "Надай тільки чистий код без markdown-блоків та пояснень."
        )
        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        mermaid_code = response_text.strip().replace("`", "").replace("mermaid", "")
        graph_bytes = base64.b64encode(mermaid_code.encode("utf8"))
        url = "https://mermaid.ink/img/" + urllib.parse.quote(graph_bytes)
        await update.message.reply_photo(photo=url, caption="📊 Ось твоя діаграма!")
    except Exception as e:
        logger.error(f"Помилка в /visualize: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def brainstorm_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI-модель наразі недоступна. Спробуйте пізніше.')
            return
        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text("Приклад: `/brainstorm Нові формати освітнього контенту`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = (
            "Згенеруй 10 нестандартних ідей за темою: '" + topic + "'. "
            "Для кожної вкажи короткий опис, потенційну цінність і перший крок. Форматуй Markdown-списком."
        )
        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /brainstorm: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def riskmap_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI-модель наразі недоступна. Спробуйте пізніше.')
            return
        scenario = " ".join(context.args)
        if not scenario:
            await update.message.reply_text("Приклад: `/riskmap Запуск hardware-продукту в ЄС`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = (
            "Побудуй матрицю ризиків для: '" + scenario + "'. "
            "Створи таблицю Markdown з колонками: Ризик, Причина, Ймовірність (Low/Medium/High), "
            "Вплив (Low/Medium/High), План реагування. Додай короткі рекомендації після таблиці."
        )
        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /riskmap: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def swot_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI-модель наразі недоступна. Спробуйте пізніше.')
            return
        focus = " ".join(context.args)
        if not focus:
            await update.message.reply_text("Приклад: `/swot Наш стартап із зеленою енергетикою`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = (
            "Створи структурований SWOT-аналіз для: '" + focus + "'. "
            "Використай таблицю 2x2 у Markdown та додай ключові висновки наприкінці."
        )
        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /swot: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def pitch_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI-модель наразі недоступна. Спробуйте пізніше.')
            return
        product = " ".join(context.args)
        if not product:
            await update.message.reply_text("Приклад: `/pitch AI-помічник для логістики`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = (
            "Склади elevator-pitch (до 120 слів) для: '" + product + "'. "
            "Структура: Hook, Проблема, Рішення, Переваги, Call-to-action. Стиль енергійний."
        )
        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text)
    except Exception as e:
        logger.error(f"Помилка в /pitch: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")
