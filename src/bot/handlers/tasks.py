from telegram import Update
from telegram.ext import ContextTypes
from datetime import datetime
from ..services import data_service
import logging

logger = logging.getLogger(__name__)

async def task_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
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

        tasks = data_service.load_tasks()
        if chat_id not in tasks: tasks[chat_id] = []

        task_id = len(tasks[chat_id]) + 1
        tasks[chat_id].append({"id": task_id, "text": task_text, "assignee": assignee, "status": "В роботі", "date": datetime.now().isoformat(), "deadline": deadline, "creator": update.message.from_user.username})
        data_service.save_tasks(tasks)
        await update.message.reply_text(f"✅ Завдання #{task_id} для {assignee}, дедлайн: {deadline or 'не вказано'}")
    except Exception as e:
        logger.error(f"Помилка в /task: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def tasks_list_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = str(update.message.chat_id)
        tasks = data_service.load_tasks().get(chat_id, [])
        active_tasks = [t for t in tasks if t['status'] != 'Виконано']

        if not active_tasks:
            await update.message.reply_text("Завдань немає, все ок")
            return

        message = "**Активні завдання:**\n\n"
        for task in active_tasks:
            deadline_str = f" (до {task['deadline']})" if task.get('deadline') else ""
            message += f"#{task['id']} для **{task['assignee']}**: {task['text']}{deadline_str}\n"
        await update.message.reply_text(message, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /tasks: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def mytasks_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = str(update.message.chat_id)
        user_mention = f"@{update.message.from_user.username}"
        tasks = data_service.load_tasks().get(chat_id, [])
        my_tasks = [t for t in tasks if (t['assignee'] == user_mention or t['assignee'] == "Команда") and t['status'] != 'Виконано']

        if not my_tasks:
            await update.message.reply_text("У тебе завдань немає")
            return

        message = f"**Твої завдання, {user_mention}:**\n\n"
        for task in my_tasks:
            deadline_str = f" (❗️до {task['deadline']})" if task.get('deadline') else ""
            message += f"🔹 `#{task['id']}`: {task['text']}{deadline_str}\n"
        await update.message.reply_text(message, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /mytasks: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = str(update.message.chat_id)
        task_id_to_complete = int(context.args[0])
        tasks = data_service.load_tasks()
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
            data_service.save_tasks(tasks)
            await update.message.reply_text(f"🚀 Чудова робота! Завдання #{task_id_to_complete} позначено як виконане.")
        else:
            await update.message.reply_text(f"Завдання з ID #{task_id_to_complete} не знайдено.")
    except (IndexError, ValueError):
        await update.message.reply_text("Вкажіть ID завдання. Приклад: `/done 12`")
    except Exception as e:
        logger.error(f"Помилка в /done: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")
