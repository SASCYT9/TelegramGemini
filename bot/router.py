import logging
from telegram import Update
from telegram.ext import ContextTypes

from bot.services import gemini_service
from bot.handlers import knowledge_base, tasks, creative, strategy, analytical, content, organizational

logger = logging.getLogger(__name__)

async def route_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """
    Analyzes a text message to determine user intent and routes to the appropriate handler
    using Gemini's function calling feature.
    Returns True if a specific function was called, False otherwise.
    """
    user_message = update.message.text
    if not user_message:
        return False

    try:
        parts = await gemini_service.generate_with_function_calling(update.message.chat_id, user_message)

        for part in parts:
            if part.function_call:
                function_call = part.function_call
                function_name = function_call.name
                args = {key: value for key, value in function_call.args.items()}

                logger.info(f"Function call triggered: {function_name} with args: {args}")

                handler_map = {
                    "task": tasks.task_command,
                    "tasks": tasks.tasks_list_command,
                    "mytasks": tasks.mytasks_command,
                    "done": tasks.done_command,
                    "delete": tasks.delete_task_command,
                    "edit": tasks.edit_task_command,
                    "save": knowledge_base.save_kb_command,
                    "find": knowledge_base.find_kb_command,
                    "sentiment": analytical.sentiment_command,
                    "compare": analytical.compare_command,
                    "forecast": analytical.forecast_command,
                    "voters": analytical.voters_command,
                    "post": content.post_command,
                    "slogan": content.slogan_command,
                    "faq": content.faq_command,
                    "meeting": organizational.meeting_command,
                    "report": organizational.report_command,
                }

                handler = handler_map.get(function_name)

                if handler:
                    # Convert args to a list for the context
                    context.args = [str(v) for v in args.values()]
                    await handler(update, context)
                    return True

        return False # No function call was triggered

    except Exception as e:
        logger.error(f"Error in function calling router: {e}. Falling back to general chat.")
        return False
