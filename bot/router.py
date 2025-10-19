import json
import logging
from telegram import Update
from telegram.ext import ContextTypes

from bot.services import gemini_service
from bot.handlers import general, tasks, creative, strategy

logger = logging.getLogger(__name__)

INTENT_PROMPT = """
You are a routing agent for a Ukrainian-speaking Telegram bot. Your task is to analyze the user's message and determine which bot function they are trying to use based on their intent.

Here are the available functions and their descriptions:
- 'plan': The user wants to create a plan for an idea or project. Keywords: план, сплануй, розроби план.
- 'task': The user wants to create a new task for someone. Keywords: задача, завдання, створи задачу, доручи.
- 'tasks': The user wants to see the list of all active tasks. Keywords: які задачі, покажи завдання, список задач.
- 'mytasks': The user wants to see tasks assigned to them. Keywords: мої задачі, мої завдання, що я маю зробити.
- 'done': The user is reporting that a task is completed. They will usually mention the task number. Keywords: готово, зробив, виконав, завершив задачу.
- 'remind': The user wants to set a reminder for a specific time. Keywords: нагадай, нагадування.
- 'crypto': The user is asking about cryptocurrency prices or charts. Keywords: крипта, курс біткоіна, графік eth.
- 'currency': The user is asking about official currency exchange rates (e.g., USD, EUR to UAH). Keywords: курс долара, курс євро, який курс.
- 'analyze': The user wants a deep, strategic analysis of a topic. Keywords: аналіз, проаналізуй, розбери.
- 'brainstorm': The user wants to generate creative ideas. Keywords: ідеї, придумай, мозковий штурм, накидай ідей.
- 'search': The user is asking to find information on the internet. Keywords: знайди, пошукай, що таке, хто такий.
- 'summarize': The user wants a summary of the recent conversation. Keywords: підсумуй, коротко, про що ми говорили.
- 'chat': This is a general chat message, a greeting, a question not related to other functions, or a direct follow-up in a conversation. This is the default if no other intent fits.

Analyze the following user message:
"{{USER_MESSAGE}}"

Your output MUST be a clean JSON object with two keys, and nothing else before or after the JSON:
1. "intent": A string with one of the function names from the list above (e.g., 'plan', 'task', 'chat').
2. "parameters": A string containing the extracted arguments for the function.
   - For 'done', this should be ONLY the task ID number.
   - For 'remind', it should be the time and the reminder text.
   - For 'chat', this field can be an empty string.
   - For other intents, it should be the core subject of the user's request.

Examples:
- User message: "нагадай мені зателефонувати клієнту через 20 хвилин"
- Output: {"intent": "remind", "parameters": "20 зателефонувати клієнту"}

- User message: "створи задачу для @olena підготувати звіт до п'ятниці"
- Output: {"intent": "task", "parameters": "@olena підготувати звіт до п'ятниці"}

- User message: "я закінчив задачу 15"
- Output: {"intent": "done", "parameters": "15"}

- User message: "проаналізуй наших конкурентів на ринку"
- Output: {"intent": "analyze", "parameters": "наших конкурентів на ринку"}

- User message: "Привіт, як справи?"
- Output: {"intent": "chat", "parameters": ""}
"""

async def route_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """
    Analyzes a text message to determine user intent and routes to the appropriate handler.
    Returns True if a specific intent was handled, False otherwise (for general chat).
    """
    user_message = update.message.text
    if not user_message:
        return False

    prompt = INTENT_PROMPT.replace("{{USER_MESSAGE}}", user_message)

    try:
        response_text = await gemini_service.generate_model_text(update.message.chat_id, prompt)

        json_str = response_text.strip()
        if json_str.startswith("```json"):
            json_str = json_str[7:]
        if json_str.endswith("```"):
            json_str = json_str[:-3]

        route = json.loads(json_str)
        intent = route.get("intent")
        parameters = route.get("parameters", "")

        logger.info(f"Router classified intent as '{intent}' with params: '{parameters}'")

        handler_map = {
            "plan": creative.plan_command,
            "task": tasks.task_command,
            "tasks": tasks.tasks_list_command,
            "mytasks": tasks.mytasks_command,
            "done": tasks.done_command,
            "remind": general.remind_command,
            "crypto": general.crypto_chart_command,
            "currency": general.currency_chart_command,
            "analyze": strategy.analyze_command,
            "brainstorm": creative.brainstorm_command,
            "search": strategy.search_command,
            "summarize": general.summarize_command,
        }

        handler = handler_map.get(intent)

        if handler:
            context.args = parameters.split()
            await handler(update, context)
            return True
        else:
            return False

    except Exception as e:
        logger.error(f"Error in intent router: {e}. Falling back to chat.")
        return False
