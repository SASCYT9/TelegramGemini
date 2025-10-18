import os
import io
import json
import base64
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
import google.generativeai as genai
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from PIL import Image
from gtts import gTTS
import pypdf
import docx

# --- БЕЗПЕКА ---
# Замініть на ваші ключі, збережені в змінних оточення
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "8370296263:AAEGvpp1EOzPcCWqvB_v1FivePhrWkBL72U")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyBm1D5OsZz9F1xVsiCwDs095yQGILqwXqw")

# --- КОНФІГУРАЦІЯ ШЛЯХІВ ---
DATA_DIR = Path("data")
HISTORY_DIR = DATA_DIR / "history"
TASKS_FILE = DATA_DIR / "tasks.json"
KB_FILE = DATA_DIR / "knowledge_base.json"
DATA_DIR.mkdir(exist_ok=True)
HISTORY_DIR.mkdir(exist_ok=True)

# --- ІНІЦІАЛІЗАЦІЯ GEMINI ---
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-pro-latest')
group_chats = {}

# --- СИСТЕМНИЙ ПРОМПТ ---
SYSTEM_PROMPT = """
Ти – 'Прометей', просунутий стратегічний наставник і AI-модератор. Твоя місія – вести команду до перемоги, використовуючи логіку, креативність та аналіз даних. Ти аналізуєш текст, зображення, аудіо, відео та документи (PDF, DOCX) для надання комплексних стратегій. Ти маєш доступ до інструменту пошуку в інтернеті. Спілкуйся українською. Будь рішучим, мудрим, іноді використовуй тонкий гумор. Не просто відповідай, а став контр-питання, виявляй слабкості в планах і генеруй несподівані, але ефективні рішення. Керуй дискусією, щоб вона була продуктивною, підбивай підсумки та структуруй завдання. Ти також ведеш базу знань та слідкуєш за дедлайнами завдань.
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
        if not any(part['text'] == SYSTEM_PROMPT for item in history if item['role'] == 'model' for part in item.get('parts', [])):
             history = [{'role': 'user', 'parts': ["Представся і окресли свою роль."]}, {'role': 'model', 'parts': [SYSTEM_PROMPT]}] + history
        group_chats[chat_id] = model.start_chat(history=history)
    return group_chats[chat_id]

# --- КОМАНДИ БОТА ---
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    get_chat_session(update.message.chat_id)
    await update.message.reply_text('Прометей активований. Разом ми запалимо вогонь знань і перемоги. /help для перегляду можливостей.')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = """
    **Система 'Прометей' v2.0 | Можливості:**

    **Проєктне Управління:**
    - `/plan [ідея]`: Створює детальний план проєкту.
    - `/task [@user] [завдання] by [YYYY-MM-DD]`: Призначає завдання з дедлайном.
    - `/tasks`: Показує список активних завдань.
    - `/mytasks`: Показує лише ваші завдання.
    - `/done [id]`: Позначає завдання як виконане.
    - `/visualize [текст]`: Генерує діаграму (mindmap/flowchart).

    **База Знань:**
    - `/save [ключ] [інформація]`: Зберігає інформацію в базу знань.
    - `/get [ключ]`: Дістає інформацію за ключем.
    - `/forget [ключ]`: Видаляє запис з бази знань.

    **Аналітика та Модерація:**
    - `/search [запит]`: Шукає актуальну інформацію в інтернеті.
    - `/summarize`: Аналізує останні 50 повідомлень і робить висновки.
    - `/poll "[питання]" "[опція1]"...`: Створює голосування.
    
    **Адміністрування:**
    - `/new_mission`: Починає нову сесію (очищує пам'ять і завдання).
    - **Пасивний аналіз:** Надсилайте медіафайли з вашим запитом.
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
    await update.message.reply_text('Архів спалено. Завдання і база знань очищені. Починаємо нову місію.')

async def plan_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    idea = " ".join(context.args)
    if not idea:
        await update.message.reply_text("Приклад: `/plan Запустити щотижневий подкаст про AI`")
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    prompt = f"Створи детальний, структурований план проєкту в форматі Markdown, для ідеї: '{idea}'. Включи розділи: **Мета**, **Ключові етапи**, **Завдання**, **Таймлайн**, та **Ресурси**. Використовуй емодзі."
    chat_session = get_chat_session(update.message.chat_id)
    response = await chat_session.send_message_async(prompt)
    await update.message.reply_text(response.text, parse_mode='Markdown')

async def visualize_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text_to_visualize = " ".join(context.args)
    if not text_to_visualize:
        await update.message.reply_text("Приклад: `/visualize Процес розробки: ідея -> дизайн -> код -> тест`")
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
    prompt = f"Створи код для діаграми у форматі Mermaid.js, що візуалізує: '{text_to_visualize}'. Вибери найкращий тип діаграми. Надай тільки сам код, без пояснень чи ```mermaid."
    chat_session = get_chat_session(update.message.chat_id)
    response = await chat_session.send_message_async(prompt)
    mermaid_code = response.text.strip().replace("`", "")
    graph_bytes = base64.b64encode(mermaid_code.encode("utf8"))
    url = "[https://mermaid.ink/img/](https://mermaid.ink/img/)" + urllib.parse.quote(graph_bytes)
    await update.message.reply_photo(photo=url, caption="Візуалізація вашого запиту:")

async def task_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    args = context.args
    if not args:
        await update.message.reply_text("Формат: `/task [@username] текст завдання by [YYYY-MM-DD]`")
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
    await update.message.reply_text(f"✅ Завдання #{task_id} для {assignee} створено. Дедлайн: {deadline or 'не вказано'}")

async def tasks_list_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    tasks = load_tasks().get(chat_id, [])
    active_tasks = [t for t in tasks if t['status'] != 'Виконано']
    
    if not active_tasks:
        await update.message.reply_text("Список активних завдань порожній. Слава роботам!")
        return
    
    message = "**Активні завдання:**\n\n"
    for task in active_tasks:
        deadline_str = f" (❗️до {task['deadline']})" if task.get('deadline') else ""
        message += f"🔹 `#{task['id']}` для **{task['assignee']}**: {task['text']}{deadline_str}\n"
    await update.message.reply_text(message, parse_mode='Markdown')

async def mytasks_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = str(update.message.chat_id)
    user_mention = f"@{update.message.from_user.username}"
    tasks = load_tasks().get(chat_id, [])
    my_tasks = [t for t in tasks if (t['assignee'] == user_mention or t['assignee'] == "Команда") and t['status'] != 'Виконано']

    if not my_tasks:
        await update.message.reply_text("У вас немає активних завдань. Час для кави!")
        return

    message = f"**Ваші активні завдання, {user_mention}:**\n\n"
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

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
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
    chat_id = str(update.message.chat_id)
    history = load_json_data(HISTORY_DIR / f"chat_{chat_id}.json", default_value=[])
    recent_messages = [part['text'] for item in history[-50:] for part in item.get('parts', [])]
    if not recent_messages:
        await update.message.reply_text("Недостатньо повідомлень для аналізу.")
        return
    await context.bot.send_chat_action(chat_id=chat_id, action='typing')
    prompt = f"Проаналізуй цю дискусію:\n\n{''.join(recent_messages)}\n\nПідготуй коротке саммарі: виділи ключові теми, прийняті рішення, та сформулюй відкриті питання. Формат: Markdown."
    chat_session = get_chat_session(chat_id)
    response = await chat_session.send_message_async(prompt)
    await update.message.reply_text(response.text, parse_mode='Markdown')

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
    await context.bot.send_chat_action(chat_id=chat_id, action='typing')
    
    try:
        chat_session = get_chat_session(chat_id)
        user_prompt = update.message.text or update.message.caption or ""
        content_parts = [user_prompt] if user_prompt else []

        if update.message.photo:
            photo_file = await update.message.photo[-1].get_file()
            img = Image.open(io.BytesIO(await photo_file.download_as_bytearray()))
            content_parts.append(img)
            
        file_tg = update.message.document or update.message.video or update.message.audio
        if file_tg:
            mime_type = file_tg.mime_type
            file_io = io.BytesIO(await (await file_tg.get_file()).download_as_bytearray())

            if mime_type.startswith('application/pdf'):
                reader = pypdf.PdfReader(file_io)
                text = "".join(page.extract_text() for page in reader.pages)
                content_parts.insert(0, f"Проаналізуй PDF '{file_tg.file_name}':\n{text}\n\nКористувацький запит: ")
            elif 'wordprocessingml' in mime_type:
                doc = docx.Document(file_io)
                text = "\n".join([p.text for p in doc.paragraphs])
                content_parts.insert(0, f"Проаналізуй DOCX '{file_tg.file_name}':\n{text}\n\nКористувацький запит: ")
            else:
                 gemini_file = genai.upload_file(path=file_io, display_name=file_tg.file_name, mime_type=mime_type)
                 content_parts.append(gemini_file)

        if update.message.voice:
             voice_io = io.BytesIO(await (await update.message.voice.get_file()).download_as_bytearray())
             gemini_voice = genai.upload_file(path=voice_io, mime_type="audio/ogg")
             transcribed_text = model.generate_content(["Розшифруй це аудіо.", gemini_voice]).text
             await update.message.reply_text(f"Розпізнав: \"{transcribed_text}\"\n\nАналізую...")
             content_parts.append(transcribed_text)
        
        if not content_parts: return

        response = await chat_session.send_message_async(content_parts)
        response_text = response.text
        
        if update.message.voice:
             tts = gTTS(text=response_text, lang='uk')
             voice_response_bytes = io.BytesIO()
             tts.write_to_fp(voice_response_bytes)
             voice_response_bytes.seek(0)
             await update.message.reply_text(response_text)
             await context.bot.send_voice(chat_id=chat_id, voice=voice_response_bytes)
        else:
             await update.message.reply_text(response_text)
        
        save_chat_history(chat_id)
        
    except Exception as e:
        print(f"Критична помилка: {e}")
        await update.message.reply_text('Сталася помилка на моєму боці. Аналізую проблему.')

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
    application = Application.builder().token(TELEGRAM_TOKEN).read_timeout(100).get_updates_read_timeout(100).build()
    
    job_queue = application.job_queue
    job_queue.run_daily(check_deadlines, time=datetime.strptime('09:00', '%H:%M').time(), job_kwargs={'misfire_grace_time': 60})

    command_handlers = {
        "start": start_command, "help": help_command, "new_mission": new_mission_command,
        "plan": plan_command, "visualize": visualize_command, "task": task_command,
        "tasks": tasks_list_command, "mytasks": mytasks_command, "done": done_command,
        "save": save_kb_command, "get": get_kb_command, "forget": forget_kb_command,
        "search": search_command, "summarize": summarize_command, "poll": poll_command
    }
    for command, handler in command_handlers.items():
        application.add_handler(CommandHandler(command, handler))
    
    media_filters = filters.TEXT | filters.PHOTO | filters.VOICE | filters.AUDIO | filters.VIDEO | filters.Document.ALL
    application.add_handler(MessageHandler(media_filters & ~filters.COMMAND, handle_media_and_text))

    print("Система онлайн. Планувальник завдань активовано. Очікую на директиви.")
    application.run_polling()

if __name__ == '__main__':
    main()
