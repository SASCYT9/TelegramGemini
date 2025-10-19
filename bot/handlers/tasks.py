from telegram import Update
from telegram.ext import ContextTypes
from datetime import datetime
from bot.services import data_service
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

        tasks_data = data_service.load_tasks()
        if chat_id not in tasks_data:
            tasks_data[chat_id] = {"tasks": [], "next_id": 1}

        task_id = tasks_data[chat_id]["next_id"]
        tasks_data[chat_id]["next_id"] += 1

        tasks_data[chat_id]["tasks"].append({
            "id": task_id,
            "text": task_text,
            "assignee": assignee,
            "status": "В роботі",
            "date": datetime.now().isoformat(),
            "deadline": deadline,
            "creator": update.message.from_user.username
        })
        data_service.save_tasks(tasks_data)
        await update.message.reply_text(f"✅ Завдання #{task_id} для {assignee}, дедлайн: {deadline or 'не вказано'}")
    except Exception as e:
        logger.error(f"Помилка в /task: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def tasks_list_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = str(update.message.chat_id)
        chat_tasks_data = data_service.load_tasks().get(chat_id, {"tasks": []})
        tasks = chat_tasks_data.get("tasks", [])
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
        chat_tasks_data = data_service.load_tasks().get(chat_id, {"tasks": []})
        tasks = chat_tasks_data.get("tasks", [])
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
        tasks_data = data_service.load_tasks()
        if chat_id not in tasks_data or not tasks_data[chat_id].get("tasks"):
            await update.message.reply_text("Завдання не знайдено.")
            return

        task_found = False
        for task in tasks_data[chat_id]["tasks"]:
            if task['id'] == task_id_to_complete:
                task['status'] = 'Виконано'
                task_found = True
                break

        if task_found:
            data_service.save_tasks(tasks_data)
            await update.message.reply_text(f"🚀 Чудова робота! Завдання #{task_id_to_complete} позначено як виконане.")
        else:
            await update.message.reply_text(f"Завдання з ID #{task_id_to_complete} не знайдено.")
    except (IndexError, ValueError):
        await update.message.reply_text("Вкажіть ID завдання. Приклад: `/done 12`")
    except Exception as e:
        logger.error(f"Помилка в /done: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def delete_task_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Deletes a task by its ID."""
    try:
        chat_id = str(update.message.chat_id)
        task_id_to_delete = int(context.args[0])
        tasks_data = data_service.load_tasks()
        if chat_id not in tasks_data or not tasks_data[chat_id].get("tasks"):
            await update.message.reply_text("Завдання не знайдено.")
            return

        task_found = False
        for i, task in enumerate(tasks_data[chat_id]["tasks"]):
            if task['id'] == task_id_to_delete:
                del tasks_data[chat_id]["tasks"][i]
                task_found = True
                break

        if task_found:
            data_service.save_tasks(tasks_data)
            await update.message.reply_text(f"🗑️ Завдання #{task_id_to_delete} видалено.")
        else:
            await update.message.reply_text(f"Завдання з ID #{task_id_to_delete} не знайдено.")
    except (IndexError, ValueError):
        await update.message.reply_text("Вкажіть ID завдання. Приклад: `/delete 12`")
    except Exception as e:
        logger.error(f"Помилка в /delete: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def edit_task_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Edits a task by its ID."""
    try:
        chat_id = str(update.message.chat_id)
        args = context.args
        if len(args) < 2:
            await update.message.reply_text("Формат: `/edit [ID] [новий текст]`")
            return

        task_id_to_edit = int(args[0])
        new_text = " ".join(args[1:])

        tasks_data = data_service.load_tasks()
        if chat_id not in tasks_data or not tasks_data[chat_id].get("tasks"):
            await update.message.reply_text("Завдання не знайдено.")
            return

        task_found = False
        for task in tasks_data[chat_id]["tasks"]:
            if task['id'] == task_id_to_edit:
                task['text'] = new_text
                task_found = True
                break

        if task_found:
            data_service.save_tasks(tasks_data)
            await update.message.reply_text(f"✏️ Завдання #{task_id_to_edit} оновлено.")
        else:
            await update.message.reply_text(f"Завдання з ID #{task_id_to_edit} не знайдено.")
    except (IndexError, ValueError):
        await update.message.reply_text("Вкажіть ID та новий текст. Приклад: `/edit 12 Новий текст завдання`")
    except Exception as e:
        logger.error(f"Помилка в /edit: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")
