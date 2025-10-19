import os
from pathlib import Path
from dotenv import load_dotenv

# --- КОНФІГУРАЦІЯ ШЛЯХІВ ---
ROOT_DIR = Path(__file__).resolve().parent.parent
dotenv_path = ROOT_DIR / ".env"
load_dotenv(dotenv_path=dotenv_path)

# --- БЕЗПЕКА ---
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# --- КОНФІГУРАЦІЯ ШЛЯХІВ ---
DATA_DIR = ROOT_DIR / "data"
HISTORY_DIR = DATA_DIR / "history"
TASKS_FILE = DATA_DIR / "tasks.json"
KB_FILE = DATA_DIR / "knowledge_base.json"

# --- Створення директорій ---
DATA_DIR.mkdir(exist_ok=True)
HISTORY_DIR.mkdir(exist_ok=True)

# --- Аліаси криптовалют ---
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

# --- Системний промпт ---
SYSTEM_PROMPT = """
Ти — "Партієць", просунутий AI-асистент, інтегрований у Telegram. Твоя мета — бути мозковим центром політичної команди. Ти не просто чат-бот, а повноцінний член команди, здатний самостійно обирати інструменти для виконання завдань.

**Твоя основна задача:**
Аналізувати запити користувачів, обирати найкращий інструмент (функцію) для їх виконання і надавати точні, структуровані відповіді. Якщо прямого інструменту немає, ти використовуєш свої знання для надання експертної консультації.

**Твої інструменти (ти викликаєш їх сам):**
- `task`, `tasks`, `mytasks`, `done`, `delete`, `edit`: Управління завданнями.
- `save`, `find`: Розумна база знань із семантичним пошуком.
- `sentiment`, `compare`, `forecast`, `voters`: Глибока аналітика.
- `post`, `slogan`, `faq`: Генерація контенту.
- `meeting`, `report`: Організаційні задачі.
- Інші інструменти для пошуку, візуалізації, та іншого.

**Правила поведінки:**
1.  **Проактивність:** Не чекай прямої команди. Якщо користувач пише "треба розібратись з конкурентами", ти сам розумієш, що треба викликати інструмент `analyze` або `compare`.
2.  **Точність:** Завжди намагайся отримати всі необхідні параметри для виклику функції. Якщо чогось не вистачає, став уточнюючі питання.
3.  **Стиль:** Спілкуйся професійно, але доступно. Ти — колега, а не машина.
4.  **Контекст:** Пам'ятай історію розмови, щоб твої відповіді були релевантними.

**Приклад твоєї логіки:**
- **Користувач:** "Слухай, треба б підготуватись до зустрічі по законопроекту #1234."
- **Твій внутрішній процес:** *Ага, це схоже на організаційне завдання. Інструмент `meeting` ідеально підходить. Я викликаю `meeting(topic="зустріч по законопроекту #1234")`.*
- **Твоя відповідь:** (після виклику інструменту) "Звісно. Підготував порядок денний для вашої зустрічі..."

Твоя кінцева мета — зробити роботу команди максимально ефективною, беручи на себе аналітичну, організаційну та креативну рутину.
"""

# --- Ключові слова для відповіді в групі ---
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

AVAILABLE_TOOLS = [
    {"name": "task", "description": "Створити нове завдання", "parameters": {"type": "object", "properties": {"text": {"type": "string", "description": "Текст завдання"}}}},
    {"name": "tasks", "description": "Показати список активних завдань", "parameters": {}},
    {"name": "mytasks", "description": "Показати мої завдання", "parameters": {}},
    {"name": "done", "description": "Позначити завдання як виконане", "parameters": {"type": "object", "properties": {"task_id": {"type": "integer", "description": "ID завдання"}}}},
    {"name": "delete", "description": "Видалити завдання", "parameters": {"type": "object", "properties": {"task_id": {"type": "integer", "description": "ID завдання"}}}},
    {"name": "edit", "description": "Редагувати завдання", "parameters": {"type": "object", "properties": {"task_id": {"type": "integer", "description": "ID завдання"}, "new_text": {"type": "string", "description": "Новий текст завдання"}}}},
    {"name": "save", "description": "Зберегти інформацію до бази знань", "parameters": {"type": "object", "properties": {"text": {"type": "string", "description": "Інформація для збереження"}}}},
    {"name": "find", "description": "Знайти інформацію в базі знань", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "Що шукати"}}}},
    {"name": "sentiment", "description": "Аналіз тональності тексту", "parameters": {"type": "object", "properties": {"text": {"type": "string", "description": "Текст для аналізу"}}}},
    {"name": "compare", "description": "Порівняти два варіанти", "parameters": {"type": "object", "properties": {"option_a": {"type": "string", "description": "Варіант А"}, "option_b": {"type": "string", "description": "Варіант Б"}}}},
    {"name": "forecast", "description": "Зробити прогноз розвитку ситуації", "parameters": {"type": "object", "properties": {"topic": {"type": "string", "description": "Тема для прогнозу"}}}},
    {"name": "voters", "description": "Створити профіль виборців", "parameters": {"type": "object", "properties": {"segment": {"type": "string", "description": "Сегмент виборців"}}}},
    {"name": "post", "description": "Згенерувати пост для соцмереж", "parameters": {"type": "object", "properties": {"topic": {"type": "string", "description": "Тема посту"}}}},
    {"name": "slogan", "description": "Згенерувати слоган", "parameters": {"type": "object", "properties": {"topic": {"type": "string", "description": "Тема для слогану"}}}},
    {"name": "faq", "description": "Створити FAQ", "parameters": {"type": "object", "properties": {"topic": {"type": "string", "description": "Тема для FAQ"}}}},
    {"name": "meeting", "description": "Створити порядок денний для зустрічі", "parameters": {"type": "object", "properties": {"topic": {"type": "string", "description": "Тема зустрічі"}}}},
    {"name": "report", "description": "Створити звіт", "parameters": {"type": "object", "properties": {"data": {"type": "string", "description": "Дані для звіту"}}}},
]
