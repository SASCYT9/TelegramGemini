from telegram import Update
from telegram.ext import ContextTypes
from bot.services import gemini_service
import logging
import google.generativeai as genai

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
        prompt = f"""Ти - експерт-аналітик. Проведи глибокий та всебічний аналіз теми: "{topic}".

Твоя відповідь повинна мати професійну структуру:
1.  **Executive Summary:** Дуже короткий висновок (2-3 речення).
2.  **Вступ:** Контекст та актуальність проблеми.
3.  **Аналіз поточного стану:** Ключові факти, цифри, тренди.
4.  **SWOT-аналіз:** Сильні сторони, слабкі сторони, можливості, загрози.
5.  **Ключові гравці:** Хто є хто, їхні інтереси та вплив.
6.  **Сценарії розвитку:** Оптимістичний, песимістичний та найбільш імовірний сценарії.
7.  **Стратегічні рекомендації:** Чіткі та обґрунтовані поради щодо дій.

Використовуй Markdown для форматування. Відповідь має бути експертною, але зрозумілою. За необхідності використовуй пошук в інтернеті."""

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
        await update.message.reply_text(f"🔍 Добре, проводжу дослідження на тему: \"{question}\". Це може зайняти хвилину...")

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
        prompt = f"""Ти - досвідчений стратег. Розроби комплексну, реалістичну та покрокову стратегію для досягнення цілі: "{goal}".

Стратегія повинна включати такі розділи:
1.  **Візія та кінцева мета:** Чого саме ми хочемо досягти?
2.  **Аналіз ресурсів та обмежень:** Що ми маємо, а чого нам не вистачає?
3.  **Цільова аудиторія:** На кого спрямовані наші дії? Детальний портрет.
4.  **Ключові повідомлення (Key Messages):** Що ми говоримо?
5.  **Канали комунікації:** Де ми це говоримо?
6.  **Дорожня карта (Roadmap):** Детальний покроковий план дій з етапами та орієнтовними термінами (наприклад, Фаза 1: Підготовка, Фаза 2: Активні дії, Фаза 3: Масштабування).
7.  **KPI та метрики успіху:** Як ми вимірюємо прогрес та успіх?
8.  **Бюджет:** Орієнтовна оцінка необхідних ресурсів.
9.  **Аналіз ризиків та план "Б":** Що може піти не так і що ми будемо з цим робити?

Форматуй відповідь за допомогою Markdown. Будь максимально конкретним та практичним."""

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
        prompt = f"""Напиши текст для публічного виступу на тему: "{topic}".

Дотримуйся класичної структури:
1.  **Захоплення уваги (Hook):** Почни з цікавого факту, риторичного питання або короткої історії.
2.  **Представлення проблеми:** Чому ця тема важлива саме зараз? Які "болі" аудиторії вона зачіпає?
3.  **Пропозиція рішення:** Як ми пропонуємо вирішити цю проблему? У чому наша унікальність?
4.  **Аргументація:** Наведи 2-3 ключові аргументи, підкріплені фактами, прикладами або логікою.
5.  **Заклик до дії (Call to Action):** Що конкретно має зробити аудиторія після твого виступу?
6.  **Надихаючий висновок:** Заверши на потужній, емоційній ноті, яка запам'ятається.

Стиль: енергійний, переконливий, впевнений. Тривалість: приблизно 3-5 хвилин читання."""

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
        prompt = f"""Напиши професійний прес-реліз про подію: "{event}".

Дотримуйся стандартної структури:
- **FOR IMMEDIATE RELEASE**
- **Заголовок:** Гучний, інформативний, до 12 слів.
- **Підзаголовок:** Одне речення, що розширює заголовок.
- **Лід-абзац (Dateline):** Місто, дата. Перший абзац з відповідями на питання: Хто? Що? Де? Коли? Чому?
- **Основна частина:** 2-3 абзаци з деталями, статистикою, цитатами ключових осіб.
- **Цитата:** Пряма мова лідера або експерта (1-2 речення).
- **Про компанію/партію (Boilerplate):** Стандартний короткий опис організації.
- **Контактна інформація:** Ім'я, посада, email, телефон.
- **###** (Три решітки в кінці)

Стиль: офіційний, фактологічний, без емоційних оцінок."""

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
        prompt = f"""Ти - PR-фахівець. Підготуй виважену та аргументовану відповідь на критику: "{criticism}".

Дотримуйся стратегії "Визнати - Переадресувати - Спростувати":
1.  **Визнання (Acknowledge):** Коротко визнай почуття або стурбованість, що стоять за критикою (наприклад, "Ми розуміємо, чому це питання викликає занепокоєння..."). Не визнавай провину.
2.  **Переадресація (Bridge):** Переведи розмову на ширший контекст або на ваші справжні цілі (наприклад, "Однак, важливо подивитися на загальну картину...").
3.  **Спростування (Rebuttal):** Наведи 2-3 чіткі, фактичні контраргументи. Використовуй дані, приклади, статистику.
4.  **Заключний меседж:** Повтори свою ключову позицію та заверши на конструктивній ноті.

Тон: спокійний, впевнений, професійний. Уникай агресії та виправдовувань."""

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

        # Використовуємо вбудований інструмент пошуку Gemini
        search_tool = genai.protos.Tool(
            google_search_retriever=genai.protos.GoogleSearchRetriever()
        )

        # Створюємо модель, яка вміє використовувати інструменти
        tool_model = genai.GenerativeModel(
            'gemini-pro',
            tools=[search_tool]
        )

        # Генеруємо відповідь
        prompt = f"Використовуючи пошук в інтернеті, надай детальну, структуровану відповідь українською мовою на запит: \"{query}\". Включи ключові факти, дати та джерела, якщо це можливо."
        response = tool_model.generate_content(prompt)

        await update.message.reply_text(response.text, parse_mode='Markdown')

    except Exception as e:
        logger.error(f"Помилка в /search: {e}")
        await update.message.reply_text(f"Пошук не вдався. Спробуйте пізніше.")
