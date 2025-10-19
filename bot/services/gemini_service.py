import google.generativeai as genai
from bot import config
from bot.services import data_service
import logging

logger = logging.getLogger(__name__)

# --- ІНІЦІАЛІЗАЦІЯ GEMINI ---
try:
    genai.configure(api_key=config.GEMINI_API_KEY)
except Exception as e:
    logger.error(f"Помилка конфігурації Gemini: {e}")

group_chats = {}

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
        logger.warning(f"Model test failed: {e}")
    return False

try:
    # First try the standard model names
    standard_models = ['gemini-pro', 'gemini-pro-vision', 'chat-bison-001']
    for model_name in standard_models:
        try:
            model = genai.GenerativeModel(model_name)
            if test_model(model):
                logger.info(f"Successfully connected to model: {model_name}")
                MODEL_OK = True
                break
        except Exception as e:
            logger.warning(f"Could not use {model_name}: {e}")

    # If standard models fail, try listing and using available models
    if not MODEL_OK:
        try:
            available_models = list(genai.list_models())
            logger.info(f"Available models: {[str(m) for m in available_models]}")

            for m in available_models:
                try:
                    # Extract model name - different versions of the API might structure this differently
                    model_name = getattr(m, 'name', str(m))
                    if isinstance(model_name, str):
                        model = genai.GenerativeModel(model_name)
                        if test_model(model):
                            logger.info(f"Successfully connected to discovered model: {model_name}")
                            MODEL_OK = True
                            break
                except Exception as e:
                    logger.warning(f"Failed to use model {model_name}: {e}")
                    continue
        except Exception as e:
            logger.error(f"Error listing models: {e}")

    if not MODEL_OK:
        # Try to list available models and attempt to pick one
        try:
            available = None
            if hasattr(genai, 'list_models'):
                available = genai.list_models()
            elif hasattr(genai, 'models') and hasattr(genai.models, 'list'):
                available = genai.models.list()
            logger.info(f"Available models: {available}")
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
                    logger.info(f"Using discovered model: {candidate}")
                except Exception as e:
                    logger.warning(f"Failed to init discovered model {candidate}: {e}")
        except Exception as e:
            logger.error(f"Could not discover models: {e}")
except Exception as e:
    logger.critical(f"Gemini initialization error: {e}")

# --- НОВІ МОДЕЛІ GEMINI ---
# Ініціалізуємо спеціалізовані моделі
IMAGE_MODEL = None  # Gemini 2.5 Flash Image (Nano Banana)
VIDEO_MODEL = None  # Veo 3.1
SPEECH_MODEL = None  # Native Speech

# --- МЕДІА МОДЕЛІ ВІДКЛЮЧЕНІ (КВОТА ВИЧЕРПАНА) ---
IMAGE_MODEL = None
VIDEO_MODEL = None
SPEECH_MODEL = None
logger.warning("⚠️ Медіа-генерація відключена: квота API вичерпана")
logger.info("💡 Для активації: оновіть API ключ або перейдіть на платний план")

def get_chat_session(chat_id):
    if chat_id not in group_chats:
        history_file = config.HISTORY_DIR / f"chat_{chat_id}.json"
        history = data_service.load_json_data(history_file, default_value=[])

        # Initialize new chat with system prompt
        if not history:
            history = [
                {'role': 'user', 'parts': ["Представся і окресли свою роль."]},
                {'role': 'model', 'parts': [config.SYSTEM_PROMPT]}
            ]

        # Use a model that supports function calling
        tool_model = genai.GenerativeModel('gemini-pro', tools=config.AVAILABLE_TOOLS)

        try:
            # Try to use chat functionality if available
            if hasattr(tool_model, 'start_chat'):
                try:
                    chat = tool_model.start_chat(history=history)
                    group_chats[chat_id] = chat
                    logger.info(f"Started chat session for {chat_id} with function calling support.")
                    return group_chats[chat_id]
                except Exception as e:
                    logger.error(f"Chat initialization with function calling failed: {e}")

            # Fallback: store model instance directly
            logger.info(f"Using direct model interface for {chat_id}")
            group_chats[chat_id] = tool_model

        except Exception as e:
            logger.error(f"Error in chat session setup: {e}")
            group_chats[chat_id] = tool_model

    return group_chats[chat_id]

async def generate_with_function_calling(chat_id, content):
    chat_session = get_chat_session(chat_id)
    try:
        response = await chat_session.send_message_async(content)
        return response.candidates[0].content.parts
    except Exception as e:
        logger.error(f"Помилка генерації з функціональним викликом: {e}")
        raise

async def generate_model_text(chat_id, content):
    chat_session = get_chat_session(chat_id)
    try:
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
    except Exception as e:
        logger.error(f"Помилка генерації тексту: {e}")
        raise

def save_chat_history(chat_id):
    if chat_id in group_chats:
        history_file = config.HISTORY_DIR / f"chat_{chat_id}.json"
        history_data = [{'role': msg.role, 'parts': [part.text for part in msg.parts]} for msg in group_chats[chat_id].history]
        data_service.save_json_data(history_file, history_data)

async def get_embedding(text: str) -> list[float]:
    """Generates a vector embedding for a given text."""
    try:
        result = await genai.embed_content_async(
            model="models/embedding-001",
            content=text,
            task_type="RETRIEVAL_DOCUMENT"
        )
        return result['embedding']
    except Exception as e:
        logger.error(f"Помилка генерації ембедінгу: {e}")
        raise
