import json
from bot import config
import logging

logger = logging.getLogger(__name__)

def load_json_data(filepath, default_value={}):
    try:
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                try:
                    return json.load(f)
                except json.JSONDecodeError:
                    logger.warning(f"Не вдалося декодувати JSON з {filepath}, буде повернуто значення за замовчуванням.")
                    return default_value
        return default_value
    except Exception as e:
        logger.error(f"Помилка завантаження JSON з {filepath}: {e}")
        return default_value

def save_json_data(filepath, data):
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logger.error(f"Помилка збереження JSON до {filepath}: {e}")

def load_tasks():
    return load_json_data(config.TASKS_FILE)

def save_tasks(data):
    save_json_data(config.TASKS_FILE, data)

def load_kb():
    return load_json_data(config.KB_FILE)

def save_kb(data):
    save_json_data(config.KB_FILE, data)
