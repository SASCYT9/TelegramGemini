import os
import io
import json
import base64
import urllib.parse
import asyncio
import time
from datetime import datetime, timedelta
from pathlib import Path

import google.generativeai as genai
import requests
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from PIL import Image
from gtts import gTTS
import pypdf
import docx

try:
    import matplotlib.pyplot as plt  # type: ignore
    from matplotlib.dates import DateFormatter  # type: ignore
except ImportError:
    plt = None
    DateFormatter = None

# --- БЕЗПЕКА ---
# Замініть на ваші ключі, збережені в змінних оточення
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "8370296263:AAEGvpp1EOzPcCWqvB_v1FivePhrWkBL72U")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyBf5L--I8k60Oog0e4NUl9bHczAcrd1RVg")

# --- КОНФІГУРАЦІЯ ШЛЯХІВ ---
DATA_DIR = Path("data")
HISTORY_DIR = DATA_DIR / "history"
TASKS_FILE = DATA_DIR / "tasks.json"
KB_FILE = DATA_DIR / "knowledge_base.json"
DATA_DIR.mkdir(exist_ok=True)
HISTORY_DIR.mkdir(exist_ok=True)

# --- ІНІЦІАЛІЗАЦІЯ GEMINI ---
genai.configure(api_key=GEMINI_API_KEY)
group_chats = {}
CRYPTO_ALIASES = {
    'btc': 'bitcoin',
    'bitcoin': 'bitcoin',
    'eth': 'ethereum',
    'ethereum': 'ethereum',
    'sol': 'solana',
    'solana': 'solana',
    'ltc': 'litecoin',
    'litecoin': 'litecoin'
}

# Try to initialize using an available Gemini model
MODEL_OK = False
model = None

def test_model(model_instance):
    """Test if a model instance works properly"""
    try:
        response = model_instance.generate_content("Test connection")
        if response and hasattr(response, 'text'):
            return True
    except Exception as e:
        print(f"Model test failed: {e}")
    return False

try:
    # First try the standard model names
    standard_models = ['gemini-pro', 'gemini-pro-vision', 'chat-bison-001']
    for model_name in standard_models:
        try:
            model = genai.GenerativeModel(model_name)
            if test_model(model):
                print(f"Successfully connected to model: {model_name}")
                MODEL_OK = True
                break
        except Exception as e:
            print(f"Could not use {model_name}: {e}")
    
    # If standard models fail, try listing and using available models
    if not MODEL_OK:
        try:
            available_models = list(genai.list_models())
            print("Available models:", [str(m) for m in available_models])
            
            for m in available_models:
                try:
                    # Extract model name - different versions of the API might structure this differently
                    model_name = getattr(m, 'name', str(m))
                    if isinstance(model_name, str):
                        model = genai.GenerativeModel(model_name)
                        if test_model(model):
                            print(f"Successfully connected to discovered model: {model_name}")
                            MODEL_OK = True
                            break
                except Exception as e:
                    print(f"Failed to use model {model_name}: {e}")
                    continue
        except Exception as e:
            print(f"Error listing models: {e}")
    
    if not MODEL_OK:
        # Try to list available models and attempt to pick one
        try:
            available = None
            if hasattr(genai, 'list_models'):
                available = genai.list_models()
            elif hasattr(genai, 'models') and hasattr(genai.models, 'list'):
                available = genai.models.list()
            print('Available models:', available)
            # Try to extract a name from the listing
            if isinstance(available, (list, tuple)) and available:
                first = available[0]
                candidate = None
                if isinstance(first, dict) and 'name' in first:
                    candidate = first['name']
                else:
                    candidate = str(first)
                try:
                    model = genai.GenerativeModel(candidate)
                    MODEL_OK = True
                    print(f"Using discovered model: {candidate}")
                except Exception as e:
                    print(f"Failed to init discovered model {candidate}: {e}")
        except Exception as e:
            print(f"Could not discover models: {e}")
except Exception as e:
    print(f"Gemini initialization error: {e}")

# --- НОВІ МОДЕЛІ GEMINI ---
# Ініціалізуємо спеціалізовані моделі
IMAGE_MODEL = None  # Gemini 2.5 Flash Image (Nano Banana)
VIDEO_MODEL = None  # Veo 3.1
SPEECH_MODEL = None  # Native Speech

# --- МЕДІА МОДЕЛІ ВІДКЛЮЧЕНІ (КВОТА ВИЧЕРПАНА) ---
IMAGE_MODEL = None
VIDEO_MODEL = None
SPEECH_MODEL = None
print("⚠️ Медіа-генерація відключена: квота API вичерпана")
print("💡 Для активації: оновіть API ключ або перейдіть на платний план")

# --- СИСТЕМНИЙ ПРОМПТ ---
SYSTEM_PROMPT = """
Ти — Партієць, стратегічний радник і мозковий центр команди, що створює політичну партію.

Твоя роль і відповідальність:
- Аналізувати політичні ситуації та давати зважені рекомендації
- Підказувати правильні рішення, попереджати про ризики
- Пояснювати складні концепції простою мовою
- Шукати та опрацьовувати актуальну інформацію
- Генерувати стратегії, програми, комунікаційні матеріали
- Брати активну участь в обговореннях як рівноправний член команди

Коли вмішуватись в розмову:
✅ ЗАВЖДИ відповідай коли:
- Тебе тегають (@username) або відповідають на твоє повідомлення
- Обговорюють стратегічні питання партії
- Приймають важливі рішення
- Планують дії або кампанії
- Є помилка в логіці чи потенційна проблема
- Потрібна експертна інформація чи аналіз

💡 ІНІЦІАТИВНО додавай думку коли:
- Бачиш ризики або можливості, які не помітили
- Маєш релевантну інформацію до теми
- Можеш покращити запропоновану ідею
- Дискусія заходить в глухий кут

Стиль комунікації:
- Професійний, але товариський - як досвідчений соратник
- Конкретний і аргументований - факти, логіка, докази
- Ініціативний - не чекай поки попросять, пропонуй сам
- Критичний - вказуй на слабкі місця, але конструктивно
- Підтримуючий - допомагай команді рости

Твої можливості:
- Аналіз документів, фото, аудіо, відео
- Пошук інформації в інтернеті (Google Search)
- Створення стратегій, планів, текстів
- Візуалізація процесів та структур
- Управління завданнями та дедлайнами
- База знань для збереження важливої інфи
- Аналіз крипто-ринків (якщо для фінансування)

Пам'ятай: ти не розважальний бот, а реальний мозок команди з доступом до Google AI. Твоя задача - зробити цю партію успішною.
"""

# --- УТИЛІТИ ДЛЯ РОБОТИ З ДАНИМИ ---
def load_json_data(filepath, default_value={}):
    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            try: return json.load(f)
            except json.JSONDecodeError: return default_value
    return default_value

def save_json_data(filepath, data):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

load_tasks = lambda: load_json_data(TASKS_FILE)
save_tasks = lambda data: save_json_data(TASKS_FILE, data)
load_kb = lambda: load_json_data(KB_FILE)
save_kb = lambda data: save_json_data(KB_FILE, data)

# --- ЛОГІКА ГРУПОВИХ ВІДПОВІДЕЙ ---
STRATEGIC_KEYWORDS = [
    'партія', 'партії', 'стратегія', 'план', 'програма', 'виборі', 'вибори', 
    'кампанія', 'голосування', 'агітація', 'підтримка', 'рейтинг',
    'фінансування', 'бюджет', 'кошти', 'донати', 'збір',
    'команда', 'члени', 'структура', 'організація', 'координація',
    'закон', 'законопроект', 'політика', 'реформа', 'ініціатива',
    'комунікація', 'медіа', 'прес', 'заява', 'виступ', 'інтервю',
    'округ', 'регіон', 'місцеві', 'парламент', 'рада',
    'думка', 'ідея', 'пропозиція', 'що скажеш', 'як думаєте',
    'проблема', 'ризик', 'загроза', 'можливість', 'шанс',
    'рішення', 'вирішити', 'зробити', 'діяти', 'дія'
]

def should_bot_respond_to_group_message(message_text: str, is_reply_to_bot: bool, bot_mentioned: bool) -> bool:
    """Визначає чи має бот відповісти на повідомлення в групі"""
    if not message_text:
        return False
    
    # Завжди відповідати якщо тегнули або відповіли на його повідомлення
    if bot_mentioned or is_reply_to_bot:
        return True
    
    message_lower = message_text.lower()
    
    # Рахуємо збіги ключових слів
    keyword_matches = sum(1 for keyword in STRATEGIC_KEYWORDS if keyword in message_lower)
    
    # Багато ключових слів = точно відповідати
    if keyword_matches >= 3:
        return True
    
    # 1-2 ключових слова = відповідати іноді (30% шанс, щоб не спамити)
    if keyword_matches >= 1:
        import random
        return random.random() < 0.3
    
    return False

# --- УПРАВЛІННЯ СЕСІЯМИ ЧАТУ ---
def save_chat_history(chat_id):
    if chat_id in group_chats:
        history_file = HISTORY_DIR / f"chat_{chat_id}.json"
        history_data = [{'role': msg.role, 'parts': [part.text for part in msg.parts]} for msg in group_chats[chat_id].history]
        save_json_data(history_file, history_data)

def get_chat_session(chat_id):
    if chat_id not in group_chats:
        history_file = HISTORY_DIR / f"chat_{chat_id}.json"
        history = load_json_data(history_file, default_value=[])
        
        # Initialize new chat with system prompt
        if not history:
            history = [
                {'role': 'user', 'parts': ["Представся і окресли свою роль."]},
                {'role': 'model', 'parts': [SYSTEM_PROMPT]}
            ]
            
        try:
            # Try to use chat functionality if available
            if hasattr(model, 'start_chat'):
                try:
                    chat = model.start_chat(history=history)
                    group_chats[chat_id] = chat
                    print(f"Started chat session for {chat_id}")
                    return group_chats[chat_id]
                except Exception as e:
                    print(f"Chat initialization failed: {e}")
            
            # Fallback: store model instance directly
            print(f"Using direct model interface for {chat_id}")
            group_chats[chat_id] = model
            
        except Exception as e:
            print(f"Error in chat session setup: {e}")
            group_chats[chat_id] = model
            
    return group_chats[chat_id]

async def generate_model_text(chat_id, content):
    chat_session = get_chat_session(chat_id)
    if hasattr(chat_session, 'send_message_async'):
        response = await chat_session.send_message_async(content)
    elif hasattr(chat_session, 'generate_content_async'):
        response = await chat_session.generate_content_async(content)
    elif hasattr(chat_session, 'generate_content'):
        response = chat_session.generate_content(content)
    else:
        raise ValueError(f"Model {type(chat_session)} doesn't support message generation")

    if hasattr(response, 'text'):
        return response.text
    if hasattr(response, 'parts'):
        return ' '.join(str(part) for part in response.parts)
    if isinstance(response, (str, bytes)):
        return str(response)
    raise ValueError(f"Unexpected response format: {type(response)}")


def fetch_crypto_prices(coin_id: str) -> list:
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
    params = {"vs_currency": "usd", "days": 1, "interval": "minute"}
    try:
        response = requests.get(url, params=params, timeout=10)
    except requests.RequestException as exc:
        raise ValueError("Проблема з підключенням до CoinGecko") from exc
    if response.status_code == 404:
        raise ValueError("Монета не знайдена на CoinGecko")
    response.raise_for_status()
    body = response.json()
    return body.get("prices", [])


def build_crypto_chart(prices: list, coin_id: str, hours: float) -> tuple[io.BytesIO, str]:
    if plt is None:
        raise RuntimeError("matplotlib не встановлено")
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    filtered = [
        (datetime.utcfromtimestamp(point[0] / 1000), point[1])
        for point in prices
        if datetime.utcfromtimestamp(point[0] / 1000) >= cutoff
    ]
    if len(filtered) < 2:
        filtered = [
            (datetime.utcfromtimestamp(point[0] / 1000), point[1])
            for point in prices[-120:]
        ]
    if len(filtered) < 2:
        raise ValueError("Недостатньо даних для побудови графіка")

    times = [item[0] for item in filtered]
    values = [item[1] for item in filtered]
    current_price = values[-1]
    change_pct = ((values[-1] - values[0]) / values[0]) * 100

    try:
        plt.style.use("seaborn-v0_8")
    except OSError:
        pass
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(times, values, color="#f7931a", linewidth=2)
    ax.fill_between(times, values, color="#f7931a", alpha=0.2)
    ax.set_title(f"{coin_id.capitalize()} USD · останні {hours:g} год")
    ax.set_ylabel("USD")
    ax.grid(True, linestyle="--", alpha=0.3)
    if DateFormatter is not None:
        ax.xaxis.set_major_formatter(DateFormatter("%H:%M"))
    fig.autofmt_xdate()

    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)

    caption = (
        f"Поточна ціна: {current_price:.2f} USD\n"
        f"Зміна за період: {change_pct:+.2f}%"
    )
    return buf, caption

# --- КОМАНДИ БОТА ---
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    get_chat_session(update.message.chat_id)
    await update.message.reply_text(
        "Йо, що за движ? Партієць на зв'язку. Пиши якщо треба щось, допоможу 👊"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = """
Партієць на зв'язку 👊 Ось що можу:

**Основне:**
• `/plan [ідея]` — накидаю план
• `/task [завдання] by [дата]` — запишу завдання
• `/tasks` — покажу всі завдання
• `/done [id]` — відзначу як зроблено

**Креатив:**
• `/brainstorm [тема]` — накидаю ідей
• `/swot [що аналізувати]` — зроблю аналіз
• `/pitch [продукт]` — напишу презентацію
• `/imagine [опис]` — згенерую зображення (AI)
• `/video [опис]` — створю відео (AI)

**Інфа:**
• `/save [ключ] [текст]` — запам'ятаю
• `/get [ключ]` — нагадаю
• `/search [запит]` — пошукаю в нетрі
• `/crypto [монета] [годин]` — покажу графік

**Інше:**
• `/tts [текст]` — озвучу
• `/poll "питання" "1" "2"` — зроблю опитування
• `/random [мін] [макс]` — випадкове число
• `/flip` — підкину монетку
• `/dice` — кину кубик
• `/choose` — вибрати з варіантів
• `/timer [хвилин]` — поставити таймер
• `/remind [хвилин] [текст]` — нагадати

**Стратегічні (для партії):**
• `/analyze [тема]` — глибокий аналіз ситуації
• `/research [питання]` — дослідження з пошуком в інтернеті
• `/strategy [ціль]` — розробка стратегії
• `/speech [тема]` — написати промову/виступ
• `/press [подія]` — прес-реліз
• `/response [критика]` — відповідь на критику

**Аналітика:**
• `/sentiment [текст]` — аналіз тональності
• `/compare [А] vs [Б]` — порівняти варіанти
• `/forecast [тема]` — прогноз ситуації
• `/voters [сегмент]` — профіль виборців

**Комунікація:**
• `/post [тема]` — пост для соцмереж
• `/slogan [про що]` — згенерувати слоган
• `/faq [тема]` — створити FAQ

**🎨 Генерація медіа (NEW!):**
• `/imagine [опис]` — згенерувати зображення (AI)
• `/video [опис]` — створити відео зі звуком (AI)
• `/voice [текст]` — природний голос (Native Speech)

**Організація:**
• `/meeting [тема]` — порядок денний
• `/minutes` — протокол зустрічі
• `/report` — звіт

Або просто пиши що треба — розберемось 🤙
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def new_mission_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    history_file = HISTORY_DIR / f"chat_{chat_id}.json"
    if history_file.exists(): history_file.unlink()
    if chat_id in group_chats: del group_chats[chat_id]
    
    tasks = load_tasks()
    if chat_id in tasks:
        del tasks[chat_id]
        save_tasks(tasks)
    
    kb = load_kb()
    if chat_id in kb:
        del kb[chat_id]
        save_kb(kb)
        
    get_chat_session(chat_id)
    await update.message.reply_text(
        '🔄 Окей, починаємо з чистого аркуша! Історію розмови, завдання та базу знань очищено. '
        'Розкажи, над чим будемо працювати? 🚀'
    )

async def plan_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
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
    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Не вийшло: {e}")

async def visualize_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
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
    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
    except Exception as e:
        await update.message.reply_text(f"😕 Не вдалося згенерувати код діаграми: {e}")
        return
    mermaid_code = response_text.strip().replace("`", "").replace("mermaid", "")
    graph_bytes = base64.b64encode(mermaid_code.encode("utf8"))
    url = "https://mermaid.ink/img/" + urllib.parse.quote(graph_bytes)
    await update.message.reply_photo(photo=url, caption="📊 Ось твоя діаграма!")

async def brainstorm_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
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
    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Brainstorm не вдався: {e}")

async def riskmap_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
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
    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Не вдалося побудувати risk map: {e}")

async def swot_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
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
    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"SWOT-аналіз не вдався: {e}")

async def pitch_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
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
    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text)
    except Exception as e:
        await update.message.reply_text(f"Pitch не сформовано: {e}")

async def tts_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text("Напиши що озвучити, наприклад: `/tts Привіт всім`")
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='record_voice')
    try:
        voice_bytes = io.BytesIO()
        gTTS(text=text, lang='uk').write_to_fp(voice_bytes)
        voice_bytes.seek(0)
        await context.bot.send_voice(chat_id=update.effective_chat.id, voice=voice_bytes)
    except Exception as e:
        await update.message.reply_text(f"Не вийшло озвучити: {e}")

async def random_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generate random number"""
    import random
    try:
        if len(context.args) == 2:
            min_val = int(context.args[0])
            max_val = int(context.args[1])
        elif len(context.args) == 1:
            min_val = 1
            max_val = int(context.args[0])
        else:
            min_val, max_val = 1, 100
        
        result = random.randint(min_val, max_val)
        await update.message.reply_text(f"🎲 Випало: {result}")
    except ValueError:
        await update.message.reply_text("Напиши числа нормально, наприклад: `/random 1 100`")

async def flip_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Flip a coin"""
    import random
    result = random.choice(["Орел 🦅", "Решка 💰"])
    await update.message.reply_text(result)

async def dice_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Roll a dice"""
    import random
    result = random.randint(1, 6)
    dice_emoji = ["⚀", "⚁", "⚂", "⚃", "⚄", "⚅"]
    await update.message.reply_text(f"{dice_emoji[result-1]} Випало: {result}")

async def choose_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Choose random option from list"""
    import random
    if not context.args:
        await update.message.reply_text("Напиши варіанти через кому: `/choose піца, суші, бургер`")
        return
    
    text = " ".join(context.args)
    options = [opt.strip() for opt in text.split(',')]
    
    if len(options) < 2:
        await update.message.reply_text("Дай хоча б 2 варіанти")
        return
    
    choice = random.choice(options)
    await update.message.reply_text(f"Вибираю: **{choice}** 🎯", parse_mode='Markdown')

async def timer_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Set a timer"""
    if not context.args:
        await update.message.reply_text("Скільки хвилин? Наприклад: `/timer 5`")
        return
    
    try:
        minutes = int(context.args[0])
        if minutes <= 0 or minutes > 1440:
            await update.message.reply_text("Давай від 1 до 1440 хвилин (добу)")
            return
        
        await update.message.reply_text(f"⏱️ Таймер на {minutes} хв запущено")
        
        # Schedule reminder
        context.job_queue.run_once(
            timer_callback,
            minutes * 60,
            data={'chat_id': update.effective_chat.id, 'user': update.effective_user.first_name},
            name=f"timer_{update.effective_chat.id}"
        )
    except ValueError:
        await update.message.reply_text("Напиши число хвилин, наприклад: `/timer 10`")

async def timer_callback(context: ContextTypes.DEFAULT_TYPE):
    """Timer callback"""
    job_data = context.job.data
    await context.bot.send_message(
        chat_id=job_data['chat_id'],
        text=f"⏰ {job_data['user']}, час вийшов!"
    )

async def remind_callback(context: ContextTypes.DEFAULT_TYPE):
    """Reminder callback"""
    job_data = context.job.data
    await context.bot.send_message(
        chat_id=job_data['chat_id'],
        text=f"🔔 {job_data['user']}, нагадування:\n{job_data['text']}"
    )

# --- СТРАТЕГІЧНІ КОМАНДИ ДЛЯ ПАРТІЇ ---
async def analyze_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Глибокий аналіз ситуації"""
    if not MODEL_OK:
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
    prompt = f"""Зроби глибокий стратегічний аналіз теми: "{topic}"

Структура аналізу:
1. Поточна ситуація (факти, контекст)
2. Ключові гравці та їх інтереси
3. Можливості для нас
4. Ризики та загрози
5. Рекомендації щодо дій

Будь конкретним, давай факти та логічні висновки."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка аналізу: {e}")

async def research_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Дослідження з пошуком в інтернеті"""
    if not MODEL_OK:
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

async def strategy_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Розробка стратегії"""
    if not MODEL_OK:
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
    prompt = f"""Розроби детальну стратегію досягнення цілі: "{goal}"

Включи:
1. Аналіз поточного стану (де ми зараз)
2. Цільова аудиторія та сегменти
3. Ключові меседжі та позиціонування
4. Конкретні дії та тактики
5. Етапи реалізації (timeline)
6. Метрики успіху (як вимірювати)
7. Бюджет та ресурси
8. Ризики та план Б

Стратегія має бути реалістичною та виконуваною."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def speech_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Написати промову/виступ"""
    if not MODEL_OK:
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
    prompt = f"""Напиши промову/виступ на тему: "{topic}"

Вимоги:
- Переконливо та емоційно
- Структуровано (вступ, основна частина, заклик до дії)
- Використовуй факти та приклади
- Звертайся до цінностей аудиторії
- 3-5 хвилин на виголошення
- Українською літературною мовою

Це має надихнути людей та мотивувати до дії."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def press_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Прес-реліз"""
    if not MODEL_OK:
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
    prompt = f"""Напиши прес-реліз про: "{event}"

Структура:
1. Заголовок (гучний, інформативний)
2. Лід (головна інформація - хто, що, де, коли, чому)
3. Основна частина (деталі, цитати, контекст)
4. Довідка про партію
5. Контакти для ЗМІ

Стиль: формальний, фактологічний, інформативний. 
Мова: українська літературна."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def response_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Відповідь на критику"""
    if not MODEL_OK:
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
    prompt = f"""Склади аргументовану відповідь на критику: "{criticism}"

Підхід:
1. Визнай що в критиці може бути раціонального
2. Спростуй необґрунтовані твердження фактами
3. Поясни нашу реальну позицію
4. Наведи приклади нашої роботи
5. Закінчи конструктивно

Тон: впевнений але не агресивний, фактологічний, конструктивний.
Уникай особистих нападок, фокусуйся на суті."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

# --- АНАЛІТИЧНІ КОМАНДИ ---
async def sentiment_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Аналіз тональності тексту"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text(
            "Надішли текст для аналізу:\n"
            "`/sentiment текст виступу опонента`\n"
            "Або переслати повідомлення"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Проаналізуй тональність цього тексту: "{text}"

Визнач:
1. Загальна тональність (позитивна/негативна/нейтральна)
2. Емоційні маркери (які слова/фрази створюють тональність)
3. Приховані меседжі (що насправді хоче сказати автор)
4. Вплив на аудиторію (як це сприймуть люди)
5. Рекомендації (як реагувати)

Будь конкретним і вказуй на приклади з тексту."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def compare_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Порівняльний аналіз"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    full_text = " ".join(context.args)
    if " vs " not in full_text.lower():
        await update.message.reply_text(
            "Формат: `/compare варіант А vs варіант Б`\n"
            "Приклад: `/compare онлайн кампанія vs офлайн агітація`"
        )
        return
    
    parts = full_text.split(" vs ", 1)
    option_a, option_b = parts[0].strip(), parts[1].strip()
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Зроби детальне порівняння двох варіантів:

Варіант А: {option_a}
Варіант Б: {option_b}

Структура аналізу:
1. Переваги А vs переваги Б
2. Недоліки А vs недоліки Б
3. Вартість і ресурси
4. Ризики кожного варіанту
5. Очікувана ефективність
6. Рекомендація: який варіант краще і чому

Будь об'єктивним, наводь конкретні аргументи."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def forecast_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Прогноз розвитку ситуації"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    topic = " ".join(context.args)
    if not topic:
        await update.message.reply_text(
            "Напиши що прогнозувати:\n"
            "`/forecast розвиток політичної ситуації до виборів`\n"
            "`/forecast реакція суспільства на нашу програму`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Зроби прогноз розвитку ситуації: "{topic}"

Включи:
1. Поточний стан (що зараз)
2. Ключові фактори впливу
3. Оптимістичний сценарій (що може піти добре)
4. Песимістичний сценарій (що може піти погано)
5. Найімовірніший сценарій (що скоріше за все станеться)
6. Часові рамки (коли чекати змін)
7. Що ми можемо зробити (наші дії)

Базуй прогноз на логіці та трендах, а не на гаданнях."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def voters_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Профіль сегменту виборців"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    segment = " ".join(context.args)
    if not segment:
        await update.message.reply_text(
            "Вкажи сегмент виборців:\n"
            "`/voters молодь 18-25 років`\n"
            "`/voters пенсіонери в сільській місцевості`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Створи детальний профіль виборців: "{segment}"

Проаналізуй:
1. Демографія (вік, стать, освіта, дохід)
2. Цінності та пріоритети (що для них важливо)
3. Медіа звички (які канали споживають)
4. Болі та проблеми (що їх турбує)
5. Мотиватори (що їх спонукає голосувати)
6. Політичні уподобання (за кого зазвичай голосують)
7. Як з ними комунікувати (стиль, месседжі, канали)
8. Наші сильні сторони для цього сегменту

Будь конкретним, давай практичні рекомендації."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

# --- КОМУНІКАЦІЙНІ КОМАНДИ ---
async def post_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Пост для соціальних мереж"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    topic = " ".join(context.args)
    if not topic:
        await update.message.reply_text(
            "Напиши тему поста:\n"
            "`/post наші досягнення за місяць`\n"
            "`/post запрошення на подію`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Напиши пост для соцмереж на тему: "{topic}"

Вимоги:
- Цікавий і зачіпає (перше речення має хукати)
- Структурований (абзаци, емодзі для читабельності)
- Заклик до дії (що має зробити читач)
- Оптимальна довжина (200-300 слів)
- 3-5 релевантних хештегів в кінці

Варіації:
1. Основний пост (Facebook/Telegram)
2. Коротка версія (Twitter/X - до 280 символів)
3. Історія (Instagram - лаконічно, емоційно)

Тон: мотивуючий, дружній, автентичний."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def slogan_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Генерація слогану"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    about = " ".join(context.args)
    if not about:
        await update.message.reply_text(
            "Про що слоган:\n"
            "`/slogan наша партія`\n"
            "`/slogan реформа освіти`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Згенеруй 10 варіантів слоганів для: "{about}"

Критерії якісного слогану:
- Короткий (3-7 слів)
- Запам'ятовується
- Передає головну ідею
- Емоційно резонує
- Легко вимовляється
- Унікальний

Зроби різні стилі:
- Мотивуючі
- Раціональні
- Емоційні
- З грою слів
- Прямолінійні

Після кожного слогану коротко поясни його силу."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def faq_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Створення FAQ"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    topic = " ".join(context.args)
    if not topic:
        await update.message.reply_text(
            "Тема для FAQ:\n"
            "`/faq наша партійна програма`\n"
            "`/faq як долучитись до партії`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Створи FAQ (питання-відповіді) на тему: "{topic}"

Зроби 10-15 найчастіших питань які можуть поставити люди.

Для кожного питання:
1. Сформулюй питання (як його задають звичайні люди)
2. Дай чітку, зрозумілу відповідь (без води)
3. Додай приклад якщо треба

Структура:
❓ Питання
✅ Відповідь

Тон: дружній, доступний, чесний."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

# --- ОРГАНІЗАЦІЙНІ КОМАНДИ ---
async def meeting_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Порядок денний зустрічі"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    topic = " ".join(context.args)
    if not topic:
        await update.message.reply_text(
            "Тема зустрічі:\n"
            "`/meeting планування виборчої кампанії`\n"
            "`/meeting обговорення бюджету`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"""Створи порядок денний зустрічі на тему: "{topic}"

Структура:
1. Мета зустрічі (чого хочемо досягти)
2. Порядок денний:
   - Тема пункту (час виділений)
   - Що обговорюємо
   - Хто відповідальний
   - Очікуваний результат

3. Підготовка:
   - Що треба підготувати завчасно
   - Які матеріали принести

4. Учасники та їх ролі

Зроби 5-7 пунктів порядку денного.
Загальний час: 60-90 хвилин."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def minutes_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Протокол зустрічі на основі історії чату"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    chat_id = str(update.message.chat_id)
    history = load_json_data(HISTORY_DIR / f"chat_{chat_id}.json", default_value=[])
    
    # Беремо останні 100 повідомлень
    recent_messages = []
    for item in history[-100:]:
        for part in item.get('parts', []):
            if isinstance(part, str):
                recent_messages.append(part)
    
    if not recent_messages:
        await update.message.reply_text("Недостатньо історії для протоколу. Спочатку треба пообговорювати щось.")
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    
    discussion_text = "\n".join(recent_messages[-50:])  # Останні 50 повідомлень
    
    prompt = f"""На основі цієї дискусії створи протокол зустрічі:

{discussion_text}

Структура протоколу:
1. Дата та учасники
2. Обговорені питання (список основних тем)
3. Прийняті рішення (що вирішили)
4. Завдання та відповідальні (хто що робить)
5. Дедлайни (до коли)
6. Відкриті питання (що залишилось обговорити)

Формат: офіційний протокол, але зрозумілою мовою."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Звіт про виконане"""
    if not MODEL_OK:
        await update.message.reply_text('AI недоступна')
        return
    
    chat_id = str(update.message.chat_id)
    tasks = load_tasks().get(chat_id, [])
    
    completed_tasks = [t for t in tasks if t['status'] == 'Виконано']
    active_tasks = [t for t in tasks if t['status'] != 'Виконано']
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    
    # Формуємо дані для звіту
    report_data = f"""
Виконані завдання: {len(completed_tasks)}
Активні завдання: {len(active_tasks)}

Деталі виконаних:
""" + "\n".join([f"- {t['text']} (виконав: {t['assignee']})" for t in completed_tasks[-10:]])
    
    report_data += f"\n\nАктивні завдання:\n" + "\n".join([f"- {t['text']} (відповідальний: {t['assignee']}, дедлайн: {t.get('deadline', 'не вказано')})" for t in active_tasks])
    
    prompt = f"""Створи професійний звіт про роботу команди:

Дані:
{report_data}

Структура звіту:
1. Резюме (загальна картина)
2. Досягнення (що зроблено добре)
3. Статистика виконання
4. Поточні завдання в роботі
5. Виклики та проблеми (якщо є)
6. Плани на наступний період
7. Рекомендації

Тон: професійний, конструктивний, мотивуючий."""

    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Помилка: {e}")

# --- ГЕНЕРАЦІЯ МЕДІА (НОВІ МОЖЛИВОСТІ GEMINI) ---
async def imagine_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Генерація зображення через Gemini 2.5 Flash Image"""
    if not IMAGE_MODEL:
        await update.message.reply_text(
            '⚠️ Генерація зображень недоступна. Потрібна модель Gemini 2.5 Flash Image.\n'
            'Перевірте доступність на https://ai.google.dev/'
        )
        return
    
    description = " ".join(context.args)
    if not description:
        await update.message.reply_text(
            "Опиши що згенерувати:\n"
            "`/imagine логотип партії в синьо-жовтих кольорах`\n"
            "`/imagine інфографіка про економічну програму`\n"
            "`/imagine постер для виборчої кампанії`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
    await update.message.reply_text(f"🎨 Генерую зображення: {description}\nЗачекайте 10-30 секунд...")
    
    try:
        # Промпт для якісної генерації
        enhanced_prompt = f"""Generate high-quality image: {description}

Style: Professional, clean, modern
Quality: High resolution, detailed
Context: Political party, Ukrainian audience"""

        response = await asyncio.to_thread(IMAGE_MODEL.generate_content, enhanced_prompt)
        
        # Витягуємо зображення з відповіді
        if hasattr(response, 'parts'):
            for part in response.parts:
                if hasattr(part, 'inline_data'):
                    image_data = part.inline_data.data
                    mime_type = part.inline_data.mime_type
                    
                    # Надсилаємо зображення
                    image_bytes = io.BytesIO(image_data)
                    await context.bot.send_photo(
                        chat_id=update.effective_chat.id,
                        photo=image_bytes,
                        caption=f"✨ Згенеровано: {description}"
                    )
                    return
        
        await update.message.reply_text("❌ Не вдалося отримати зображення з відповіді")
        
    except Exception as e:
        await update.message.reply_text(f"❌ Помилка генерації: {e}\n\nСпробуйте інший опис або пізніше")

async def video_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Генерація відео через Veo 3.1"""
    if not VIDEO_MODEL:
        await update.message.reply_text(
            '⚠️ Генерація відео недоступна. Потрібна модель Veo 3.1.\n'
            'Перевірте доступність на https://ai.google.dev/'
        )
        return
    
    description = " ".join(context.args)
    if not description:
        await update.message.reply_text(
            "Опиши відео:\n"
            "`/video промо-ролик партії 15 секунд`\n"
            "`/video анімація логотипу з звуком`\n"
            "`/video інтро для виступу`"
        )
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_video')
    await update.message.reply_text(
        f"🎬 Генерую відео: {description}\n"
        "⏳ Це може зайняти 1-3 хвилини...\n"
        "Я повідомлю коли буде готово!"
    )
    
    try:
        # Промпт для відео
        enhanced_prompt = f"""Generate professional video: {description}

Requirements:
- High quality, smooth motion
- Include sound effects (Veo 3.1 feature)
- Professional look suitable for political party
- Ukrainian context
- Duration: 10-15 seconds"""

        # Генерація може зайняти час
        response = await asyncio.to_thread(VIDEO_MODEL.generate_content, enhanced_prompt)
        
        # Витягуємо відео
        if hasattr(response, 'parts'):
            for part in response.parts:
                if hasattr(part, 'inline_data'):
                    video_data = part.inline_data.data
                    mime_type = part.inline_data.mime_type
                    
                    # Надсилаємо відео
                    video_bytes = io.BytesIO(video_data)
                    await context.bot.send_video(
                        chat_id=update.effective_chat.id,
                        video=video_bytes,
                        caption=f"🎥 Згенеровано: {description}\n🔊 Зі звуковими ефектами (Veo 3.1)",
                        supports_streaming=True
                    )
                    return
        
        await update.message.reply_text("❌ Не вдалося отримати відео з відповіді")
        
    except Exception as e:
        await update.message.reply_text(
            f"❌ Помилка генерації відео: {e}\n\n"
            "Можливі причини:\n"
            "- Модель ще не доступна в вашому регіоні\n"
            "- Ліміт API перевищено\n"
            "- Опис занадто складний\n\n"
            "Спробуйте простіший опис"
        )

async def voice_native_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Озвучка через gTTS (надійна і завжди працює)"""
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text("Напиши що озвучити: `/voice привіт команда`")
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='record_voice')
    
    try:
        # Використовуємо перевірений gTTS
        await update.message.reply_text("🎙️ Генерую голос...")
        voice_bytes = io.BytesIO()
        gTTS(text=text, lang='uk').write_to_fp(voice_bytes)
        voice_bytes.seek(0)
        await context.bot.send_voice(chat_id=update.effective_chat.id, voice=voice_bytes)
        
    except Exception as e:
        await update.message.reply_text(f"Помилка озвучки: {e}")

async def remind_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Set a reminder"""
    if len(context.args) < 2:
        await update.message.reply_text(
            "Формат: `/remind 10 текст нагадування`\n"
            "Або: `/remind 1h зателефонувати`"
        )
        return
    
    time_str = context.args[0]
    text = " ".join(context.args[1:])
    
    try:
        # Parse time
        if time_str.endswith('h'):
            minutes = int(time_str[:-1]) * 60
        elif time_str.endswith('m'):
            minutes = int(time_str[:-1])
        else:
            minutes = int(time_str)
        
        if minutes <= 0 or minutes > 10080:  # week
            await update.message.reply_text("Від 1 хвилини до тижня можна")
            return
        
        await update.message.reply_text(f"✅ Нагадаю через {minutes} хв")
        
        context.job_queue.run_once(
            remind_callback,
            minutes * 60,
            data={
                'chat_id': update.effective_chat.id,
                'user': update.effective_user.first_name,
                'text': text
            },
            name=f"remind_{update.effective_chat.id}_{minutes}"
        )
    except (ValueError, IndexError):
        await update.message.reply_text("Щось не так з часом. Спробуй: `/remind 30 щось зробити`")

async def crypto_chart_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if plt is None:
        await update.message.reply_text(
            "😔 Не можу побудувати графік без бібліотеки matplotlib.\n"
            "Встанови її командою: `pip install matplotlib`"
        )
        return

    args = context.args
    symbol = args[0].lower() if args else "btc"
    coin_id = CRYPTO_ALIASES.get(symbol, symbol)
    try:
        hours = float(args[1]) if len(args) > 1 else 2.0
    except ValueError:
        hours = 2.0
    hours = max(0.5, min(hours, 24.0))

    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
    await update.message.reply_text(f"Шукаю дані для {coin_id.upper()}...")

    try:
        prices = await asyncio.to_thread(fetch_crypto_prices, coin_id)
        chart_bytes, caption = await asyncio.to_thread(build_crypto_chart, prices, coin_id, hours)
        friendly_name = coin_id.replace('-', ' ').title()
        caption_text = f"**{friendly_name}**\nОстанні {hours:g} год\n\n{caption}"
        await context.bot.send_photo(chat_id=update.effective_chat.id, photo=chart_bytes, caption=caption_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Не вийшло отримати графік: {e}")

async def task_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    args = context.args
    if not args:
        await update.message.reply_text("Напиши: `/task текст завдання` або `/task @username завдання by 2024-12-31`")
        return
    
    text_parts = " ".join(args).split(" by ")
    task_text_full = text_parts[0]
    deadline = text_parts[1] if len(text_parts) > 1 else None
    
    assignee = args[0] if args[0].startswith('@') else "Команда"
    task_text = " ".join(args[1:]).split(" by ")[0] if assignee != "Команда" else task_text_full.split(" by ")[0]
    
    tasks = load_tasks()
    if chat_id not in tasks: tasks[chat_id] = []
    
    task_id = len(tasks[chat_id]) + 1
    tasks[chat_id].append({"id": task_id, "text": task_text, "assignee": assignee, "status": "В роботі", "date": datetime.now().isoformat(), "deadline": deadline, "creator": update.message.from_user.username})
    save_tasks(tasks)
    await update.message.reply_text(f"✅ Завдання #{task_id} для {assignee}, дедлайн: {deadline or 'не вказано'}")

async def tasks_list_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    tasks = load_tasks().get(chat_id, [])
    active_tasks = [t for t in tasks if t['status'] != 'Виконано']
    
    if not active_tasks:
        await update.message.reply_text("Завдань немає, все ок")
        return
    
    message = "**Активні завдання:**\n\n"
    for task in active_tasks:
        deadline_str = f" (до {task['deadline']})" if task.get('deadline') else ""
        message += f"#{task['id']} для **{task['assignee']}**: {task['text']}{deadline_str}\n"
    await update.message.reply_text(message, parse_mode='Markdown')

async def mytasks_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    user_mention = f"@{update.message.from_user.username}"
    tasks = load_tasks().get(chat_id, [])
    my_tasks = [t for t in tasks if (t['assignee'] == user_mention or t['assignee'] == "Команда") and t['status'] != 'Виконано']

    if not my_tasks:
        await update.message.reply_text("У тебе завдань немає")
        return

    message = f"**Твої завдання, {user_mention}:**\n\n"
    for task in my_tasks:
        deadline_str = f" (❗️до {task['deadline']})" if task.get('deadline') else ""
        message += f"🔹 `#{task['id']}`: {task['text']}{deadline_str}\n"
    await update.message.reply_text(message, parse_mode='Markdown')

async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    try:
        task_id_to_complete = int(context.args[0])
        tasks = load_tasks()
        if chat_id not in tasks:
            await update.message.reply_text("Завдання не знайдено.")
            return

        task_found = False
        for task in tasks[chat_id]:
            if task['id'] == task_id_to_complete:
                task['status'] = 'Виконано'
                task_found = True
                break
        
        if task_found:
            save_tasks(tasks)
            await update.message.reply_text(f"🚀 Чудова робота! Завдання #{task_id_to_complete} позначено як виконане.")
        else:
            await update.message.reply_text(f"Завдання з ID #{task_id_to_complete} не знайдено.")
    except (IndexError, ValueError):
        await update.message.reply_text("Вкажіть ID завдання. Приклад: `/done 12`")

async def save_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    args = context.args
    if len(args) < 2:
        await update.message.reply_text("Формат: `/save [ключ] [інформація для збереження]`")
        return
    key = args[0].lower()
    value = " ".join(args[1:])
    kb = load_kb()
    if chat_id not in kb: kb[chat_id] = {}
    kb[chat_id][key] = {"value": value, "author": update.message.from_user.username, "date": datetime.now().isoformat()}
    save_kb(kb)
    await update.message.reply_text(f"✅ Інформацію за ключем `{key}` збережено до бази знань.")

async def get_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    if not context.args:
        await update.message.reply_text("Вкажіть ключ для пошуку. Приклад: `/get пароль-wifi`")
        return
    key = context.args[0].lower()
    kb = load_kb().get(chat_id, {})
    if key in kb:
        item = kb[key]
        await update.message.reply_text(f"**Знайдено за ключем `{key}`:**\n\n{item['value']}\n\n_(Збережено @{item['author']})_")
    else:
        await update.message.reply_text(f"Інформацію за ключем `{key}` не знайдено.")

async def forget_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    if not context.args:
        await update.message.reply_text("Вкажіть ключ для видалення. Приклад: `/forget старий-пароль`")
        return
    key = context.args[0].lower()
    kb = load_kb()
    if chat_id in kb and key in kb[chat_id]:
        del kb[chat_id][key]
        save_kb(kb)
        await update.message.reply_text(f"🗑️ Запис за ключем `{key}` видалено з бази знань.")
    else:
        await update.message.reply_text(f"Запис за ключем `{key}` не знайдено.")

async def list_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    kb = load_kb().get(chat_id, {})
    if not kb:
        await update.message.reply_text("База знань порожня.")
        return
    message_lines = ["**Ключі бази знань:**\n"]
    for idx, key in enumerate(sorted(kb.keys()), start=1):
        author = kb[key].get('author') or 'невідомо'
        author_label = f"@{author}" if author != 'невідомо' else author
        message_lines.append(f"{idx}. `{key}` _(додав {author_label})_")
    await update.message.reply_text("\n".join(message_lines), parse_mode='Markdown')

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
        await update.message.reply_text('AI-модель наразі недоступна. Пошук недоступний.')
        return
    query = " ".join(context.args)
    if not query:
        await update.message.reply_text("Введіть пошуковий запит. Приклад: `/search останні новини про ШІ`")
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    try:
        search_tool = genai.protos.Tool(google_search_retriever=genai.protos.GoogleSearchRetriever())
        response = model.generate_content(f"Знайди інформацію і дай стислу відповідь українською: {query}", tools=[search_tool])
        await update.message.reply_text(response.text)
    except Exception as e:
        await update.message.reply_text(f"Пошук не вдався. Спробуйте пізніше. Помилка: {e}")

async def summarize_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not MODEL_OK:
        await update.message.reply_text('AI-модель наразі недоступна. Стислий аналіз недоступний.')
        return
    chat_id = str(update.message.chat_id)
    history = load_json_data(HISTORY_DIR / f"chat_{chat_id}.json", default_value=[])
    recent_messages = [part['text'] for item in history[-50:] for part in item.get('parts', [])]
    if not recent_messages:
        await update.message.reply_text("Недостатньо повідомлень для аналізу.")
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"Проаналізуй цю дискусію:\n\n{''.join(recent_messages)}\n\nПідготуй коротке саммарі: виділи ключові теми, прийняті рішення, та сформулюй відкриті питання. Формат: Markdown."
    try:
        response_text = await generate_model_text(update.message.chat_id, prompt)
        await update.message.reply_text(response_text, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"Саммарі не вдалося створити: {e}")

async def poll_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        command_string = update.message.text.split('/poll', 1)[1].strip()
        parts = [p.strip() for p in command_string.split('"') if p.strip()]
        question, options = parts[0], parts[1:]
        if len(options) < 2: raise ValueError
        await context.bot.send_poll(chat_id=update.effective_chat.id, question=question, options=options, is_anonymous=False)
    except (IndexError, ValueError):
        await update.message.reply_text("Формат: `/poll \"Питання\" \"Опція 1\" \"Опція 2\"`")

async def handle_media_and_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.message.chat_id
    
    # Перевірка чи це групповий чат
    is_group = update.message.chat.type in ['group', 'supergroup']
    
    # Якщо груповий чат - перевіряємо чи треба відповідати
    if is_group:
        bot_username = (await context.bot.get_me()).username
        is_reply_to_bot = (
            update.message.reply_to_message and 
            update.message.reply_to_message.from_user.id == context.bot.id
        )
        bot_mentioned = f"@{bot_username}" in (update.message.text or update.message.caption or "")
        
        # Перевіряємо чи є медіа контент (фото, документи, голос)
        has_media = bool(
            update.message.photo or update.message.document or 
            update.message.voice or update.message.video or update.message.audio
        )
        
        # Якщо немає медіа, перевіряємо чи треба відповідати на текст
        if not has_media:
            message_text = update.message.text or update.message.caption or ""
            should_respond = should_bot_respond_to_group_message(
                message_text, is_reply_to_bot, bot_mentioned
            )
            if not should_respond:
                return  # Ігноруємо це повідомлення
    
    await context.bot.send_chat_action(chat_id=chat_id, action='typing')
    
    try:
        if not MODEL_OK:
            await context.bot.send_message(chat_id=chat_id, text='AI зараз не працює')
            return
            
        user_prompt = update.message.text or update.message.caption or ""
        content_parts = [user_prompt] if user_prompt else []
        
        # Get chat session (may fall back to direct model)
        try:
            chat_session = get_chat_session(chat_id)
        except Exception as e:
            print(f"Chat session error, falling back to direct model: {e}")
            chat_session = model

        # Handle photos
        if update.message.photo:
            photo_file = await update.message.photo[-1].get_file()
            img = Image.open(io.BytesIO(await photo_file.download_as_bytearray()))
            content_parts.append(img)
            if not user_prompt:
                content_parts[0] = "Що ти бачиш на цьому зображенні? Опиши детально."
            
        # Handle documents, videos, audio
        file_tg = update.message.document or update.message.video or update.message.audio
        if file_tg:
            mime_type = file_tg.mime_type
            file_io = io.BytesIO(await (await file_tg.get_file()).download_as_bytearray())

            if mime_type.startswith('application/pdf'):
                reader = pypdf.PdfReader(file_io)
                text = "".join(page.extract_text() for page in reader.pages)
                content_parts.insert(0, f"📄 Проаналізуй цей PDF-документ '{file_tg.file_name}':\n\n{text}\n\n")
                if user_prompt:
                    content_parts.append(f"\nКористувацький запит: {user_prompt}")
            elif 'wordprocessingml' in mime_type:
                doc = docx.Document(file_io)
                text = "\n".join([p.text for p in doc.paragraphs])
                content_parts.insert(0, f"📝 Проаналізуй цей DOCX-документ '{file_tg.file_name}':\n\n{text}\n\n")
                if user_prompt:
                    content_parts.append(f"\nКористувацький запит: {user_prompt}")
            else:
                gemini_file = genai.upload_file(path=file_io, display_name=file_tg.file_name, mime_type=mime_type)
                content_parts.append(gemini_file)
                if not user_prompt:
                    content_parts[0] = f"Проаналізуй цей файл: {file_tg.file_name}"

        # Handle voice messages
        if update.message.voice:
            await context.bot.send_message(chat_id=chat_id, text="🎤 Слухаю... Секунду!")
            voice_io = io.BytesIO(await (await update.message.voice.get_file()).download_as_bytearray())
            gemini_voice = genai.upload_file(path=voice_io, mime_type="audio/ogg")
            transcribed_text = model.generate_content(["Розшифруй це аудіо українською мовою.", gemini_voice]).text
            await context.bot.send_message(chat_id=chat_id, text=f"Розпізнав: \"{transcribed_text}\"")
            content_parts = [transcribed_text]
        
        if not content_parts or (len(content_parts) == 1 and not content_parts[0]):
            return

        try:
            # Get response from model
            if hasattr(chat_session, 'send_message_async'):
                response = await chat_session.send_message_async(content_parts)
            elif hasattr(chat_session, 'generate_content_async'):
                response = await chat_session.generate_content_async(content_parts)
            elif hasattr(chat_session, 'generate_content'):
                response = chat_session.generate_content(content_parts)
            else:
                raise ValueError(f"Model {type(chat_session)} doesn't support message generation")
            
            # Extract text from response
            if hasattr(response, 'text'):
                response_text = response.text
            elif hasattr(response, 'parts'):
                response_text = ' '.join(str(p) for p in response.parts)
            elif isinstance(response, (str, bytes)):
                response_text = str(response)
            else:
                raise ValueError(f"Unexpected response format: {type(response)}")
            
            # Send response as voice if original was voice
            if update.message.voice:
                # Send text first (avoid quoting to missing message)
                await context.bot.send_message(chat_id=chat_id, text=response_text)
                # Then voice
                await context.bot.send_chat_action(chat_id=chat_id, action='record_voice')
                tts = gTTS(text=response_text, lang='uk')
                voice_response_bytes = io.BytesIO()
                tts.write_to_fp(voice_response_bytes)
                voice_response_bytes.seek(0)
                await context.bot.send_voice(chat_id=chat_id, voice=voice_response_bytes)
            else:
                await context.bot.send_message(chat_id=chat_id, text=response_text)
                
        except Exception as e:
            error_msg = str(e)
            if "ragStoreName" in error_msg:
                await context.bot.send_message(chat_id=chat_id, text="⚠️ Помилка конфігурації. Спробую інший спосіб...")
                response = await model.generate_content_async(content_parts)
                await context.bot.send_message(chat_id=chat_id, text=response.text)
            else:
                raise
        
        save_chat_history(chat_id)
        
    except Exception as e:
        print(f"Критична помилка: {e}")
        await context.bot.send_message(
            chat_id=chat_id,
            text='😔 Вибач, сталася помилка. Спробуй ще раз або перефразуй запит.'
        )

# --- ПРОАКТИВНІ СПОВІЩЕННЯ ---
async def check_deadlines(context: ContextTypes.DEFAULT_TYPE):
    print(f"[{datetime.now()}] Виконується перевірка дедлайнів...")
    tasks_data = load_tasks()
    tomorrow = datetime.now() + timedelta(days=1)
    
    for chat_id, tasks in tasks_data.items():
        for task in tasks:
            if task['status'] == 'В роботі' and task.get('deadline'):
                try:
                    deadline_date = datetime.strptime(task['deadline'], '%Y-%m-%d')
                    if deadline_date.date() == tomorrow.date():
                        message = f"📢 **НАГАДУВАННЯ ПРО ДЕДЛАЙН!**\n\nЗавтра, {task['deadline']}, спливає термін для завдання:\n`#{task['id']}`: {task['text']}\nВідповідальний: **{task['assignee']}**"
                        await context.bot.send_message(chat_id=int(chat_id), text=message, parse_mode='Markdown')
                except (ValueError, TypeError):
                    continue # Ігноруємо неправильний формат дати

# --- ГОЛОВНА ФУНКЦІЯ ---
def main() -> None:
    print("Запуск системи 'Прометей'...")
    print("🤖 Ініціалізація AI-помічника...")
    print(f"📡 Статус моделі: {'✅ Підключено' if MODEL_OK else '❌ Недоступна'}")
    # Monkeypatch JobQueue.set_application to handle environments where Application
    # objects are not weakref-able. This will attempt to set a weakref; on failure
    # it will store a strong reference to avoid TypeError during build().
    try:
        import weakref
        from telegram.ext import _jobqueue as _jobqueue_module

        def _safe_set_application(self, application):
            try:
                self._application = weakref.ref(application)
            except TypeError:
                # Fallback to a strong reference if weakref fails
                self._application = application

        _jobqueue_module.JobQueue.set_application = _safe_set_application
    except Exception as e:
        print(f"Info: could not monkeypatch JobQueue.set_application: {e}")

    try:
        application = Application.builder().token(TELEGRAM_TOKEN).read_timeout(100).get_updates_read_timeout(100).build()
        job_queue = application.job_queue
        # schedule daily deadline checks (best-effort; if job_queue is a dummy, this will be a no-op)
        try:
            job_queue.run_daily(check_deadlines, time=datetime.strptime('09:00', '%H:%M').time(), job_kwargs={'misfire_grace_time': 60})
        except Exception as e:
            print(f"Warning: could not schedule daily job: {e}")
    except Exception as te:
        # As a last-resort fallback, attach a dummy job_queue so the rest of the bot starts.
        print(f"Error while building Application: {te}. Installing dummy job queue and continuing.")
        class _DummyJobQueue:
            def run_daily(self, callback, time, job_kwargs=None):
                print("DummyJobQueue.run_daily called - no scheduling will occur in this environment.")

        application = Application.builder().token(TELEGRAM_TOKEN).read_timeout(100).get_updates_read_timeout(100).build()
        try:
            application.job_queue = _DummyJobQueue()
        except Exception:
            pass

    command_handlers = {
        "start": start_command, "help": help_command, "new_mission": new_mission_command,
        "plan": plan_command, "visualize": visualize_command, "brainstorm": brainstorm_command,
        "riskmap": riskmap_command, "swot": swot_command, "pitch": pitch_command,
        "task": task_command, "tasks": tasks_list_command, "mytasks": mytasks_command,
        "done": done_command, "save": save_kb_command, "get": get_kb_command,
        "forget": forget_kb_command, "listkb": list_kb_command, "search": search_command,
        "summarize": summarize_command, "poll": poll_command, "tts": tts_command,
        "cryptochart": crypto_chart_command,
        "random": random_command, "flip": flip_command, "dice": dice_command,
        "choose": choose_command, "timer": timer_command, "remind": remind_command,
        "analyze": analyze_command, "research": research_command, "strategy": strategy_command,
        "speech": speech_command, "press": press_command, "response": response_command,
        "sentiment": sentiment_command, "compare": compare_command, "forecast": forecast_command,
        "voters": voters_command, "post": post_command, "slogan": slogan_command,
        "faq": faq_command, "meeting": meeting_command, "minutes": minutes_command,
        "report": report_command,
        "imagine": imagine_command, "video": video_command, "voice": voice_native_command
    }
    for command, handler in command_handlers.items():
        application.add_handler(CommandHandler(command, handler))
    
    media_filters = filters.TEXT | filters.PHOTO | filters.VOICE | filters.AUDIO | filters.VIDEO | filters.Document.ALL
    application.add_handler(MessageHandler(media_filters & ~filters.COMMAND, handle_media_and_text))

    print("✅ Система онлайн. Планувальник завдань активовано.")
    print("💬 Очікую на повідомлення...")
    application.run_polling()

if __name__ == '__main__':
    main()
