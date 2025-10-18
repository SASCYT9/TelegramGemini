from telegram import Update
from telegram.ext import ContextTypes
from ..services import gemini_service
import logging

logger = logging.getLogger(__name__)

async def analyze_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Глибокий аналіз ситуації"""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text(
                "Напиши що аналізувати:\n"
                "`/analyze політична ситуація в регіоні`\n"
                "`/analyze наша позиція щодо реформи освіти`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f\"\"\"Зроби глибокий стратегічний аналіз теми: "{topic}"

Структура аналізу:
1. Поточна ситуація (факти, контекст)
2. Ключові гравці та їх інтереси
3. Можливості для нас
4. Ризики та загрози
5. Рекомендації щодо дій

Будь конкретним, давай факти та логічні висновки.\"\"\"

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /analyze: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def research_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Дослідження з пошуком в інтернеті"""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        question = " ".join(context.args)
        if not question:
            await update.message.reply_text(
                "Напиши що дослідити:\n"
                "`/research статистика явки на виборах 2020`\n"
                "`/research досвід партій в Європі`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        await update.message.reply_text("🔍 Шукаю інформацію в інтернеті...")

        # Використовуємо /search команду внутрішньо
        context.args = [question]
        await search_command(update, context)
    except Exception as e:
        logger.error(f"Помилка в /research: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def strategy_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Розробка стратегії"""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        goal = " ".join(context.args)
        if not goal:
            await update.message.reply_text(
                "Напиши для якої цілі треба стратегію:\n"
                "`/strategy збільшити підтримку в молодіжному сегменті`\n"
                "`/strategy виграти вибори в окрузі №5`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f\"\"\"Розроби детальну стратегію досягнення цілі: "{goal}"

Включи:
1. Аналіз поточного стану (де ми зараз)
2. Цільова аудиторія та сегменти
3. Ключові меседжі та позиціонування
4. Конкретні дії та тактики
5. Етапи реалізації (timeline)
6. Метрики успіху (як вимірювати)
7. Бюджет та ресурси
8. Ризики та план Б

Стратегія має бути реалістичною та виконуваною.\"\"\"

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /strategy: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def speech_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Написати промову/виступ"""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        topic = " ".join(context.args)
        if not topic:
            await update.message.reply_text(
                "Напиши тему виступу:\n"
                "`/speech відкриття офісу партії`\n"
                "`/speech дебати про економіку`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f\"\"\"Напиши промову/виступ на тему: "{topic}"

Вимоги:
- Переконливо та емоційно
- Структуровано (вступ, основна частина, заклик до дії)
- Використовуй факти та приклади
- Звертайся до цінностей аудиторії
- 3-5 хвилин на виголошення
- Українською літературною мовою

Це має надихнути людей та мотивувати до дії.\"\"\"

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /speech: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def press_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Прес-реліз"""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        event = " ".join(context.args)
        if not event:
            await update.message.reply_text(
                "Напиши про яку подію:\n"
                "`/press ми відкриваємо 10 нових офісів`\n"
                "`/press наша позиція щодо закону`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f\"\"\"Напиши прес-реліз про: "{event}"

Структура:
1. Заголовок (гучний, інформативний)
2. Лід (головна інформація - хто, що, де, коли, чому)
3. Основна частина (деталі, цитати, контекст)
4. Довідка про партію
5. Контакти для ЗМІ

Стиль: формальний, фактологічний, інформативний.
Мова: українська літературна.\"\"\"

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /press: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def response_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відповідь на критику"""
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI недоступна')
            return

        criticism = " ".join(context.args)
        if not criticism:
            await update.message.reply_text(
                "Напиши яку критику треба спростувати:\n"
                "`/response нас звинувачують в популізмі`\n"
                "`/response кажуть що наша програма нереалістична`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        prompt = f\"\"\"Склади аргументовану відповідь на критику: "{criticism}"

Підхід:
1. Визнай що в критиці може бути раціонального
2. Спростуй необґрунтовані твердження фактами
3. Поясни нашу реальну позицію
4. Наведи приклади нашої роботи
5. Закінчи конструктивно

Тон: впевнений але не агресивний, фактологічний, конструктивний.
Уникай особистих нападок, фокусуйся на суті.\"\"\"

        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /response: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not gemini_service.MODEL_OK:
            await update.message.reply_text('AI-модель наразі недоступна. Пошук недоступний.')
            return
        query = " ".join(context.args)
        if not query:
            await update.message.reply_text("Введіть пошуковий запит. Приклад: `/search останні новини про ШІ`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        search_tool = genai.protos.Tool(google_search_retriever=genai.protos.GoogleSearchRetriever())
        response = gemini_service.model.generate_content(f"Знайди інформацію і дай стислу відповідь українською: {query}", tools=[search_tool])
        await update.message.reply_text(response.text)
    except Exception as e:
        logger.error(f"Помилка в /search: {e}")
        await update.message.reply_text(f"Пошук не вдався. Спробуйте пізніше. Помилка: {e}")
