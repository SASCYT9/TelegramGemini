from telegram.ext import ContextTypes
from bot.services import data_service
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

async def check_deadlines(context: ContextTypes.DEFAULT_TYPE):
    logger.info(f"[{datetime.now()}] Виконується перевірка дедлайнів...")
    tasks_data = data_service.load_tasks()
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
                    logger.warning(f"Неправильний формат дати для завдання #{task['id']} в чаті {chat_id}")
                    continue
