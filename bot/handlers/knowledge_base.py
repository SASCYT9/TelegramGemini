from telegram import Update
from telegram.ext import ContextTypes
from bot.services import gemini_service, data_service
import logging
import io
from gtts import gTTS
from datetime import datetime
from bot import utils
import asyncio

logger = logging.getLogger(__name__)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        gemini_service.get_chat_session(update.message.chat_id)
        await update.message.reply_text(
            "Йо, що за движ? Партієць на зв'язку. Пиши якщо треба щось, допоможу 👊"
        )
    except Exception as e:
        logger.error(f"Помилка в /start: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        help_text = """
**Привіт! Я — «Партієць», ваш AI-помічник.**

Я розумію звичайну мову і мені не потрібні спеціальні команди. Просто напишіть, що вам потрібно, і я спробую допомогти.

**Ось кілька прикладів, що я можу:**

🧠 **Аналітика та Стратегія:**
- "проаналізуй настрої щодо нашого нового законопроекту"
- "порівняй нашу програму з програмою конкурентів"
- "зроби прогноз результатів виборів у нашому регіоні"
- "створи профіль виборців віком 30-40 років"

📝 **Контент та Комунікації:**
- "напиши пост для фейсбуку про нашу зустріч з виборцями"
- "придумай слоган для нашої кампанії по захисту довкілля"
- "підготуй відповіді на часті питання про нашу позицію щодо податків"

🗂️ **Організація та Завдання:**
- "створи порядок денний для завтрашньої зустрічі"
- "запиши завдання: підготувати звіт до п'ятниці для @username"
- "покажи всі мої завдання"
- "видали завдання номер 5"

📚 **База знань:**
- "збережи це: наш основний контакт для преси - example@email.com"
- "знайди інформацію про фінансування нашої минулої кампанії"

Просто спілкуйтеся зі мною, як з колегою. Чим точніше ви опишете завдання, тим краще я зможу його виконати.
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /help: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def new_mission_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = str(update.message.chat_id)
        history_file = gemini_service.config.HISTORY_DIR / f"chat_{chat_id}.json"
        if history_file.exists(): history_file.unlink()
        if chat_id in gemini_service.group_chats: del gemini_service.group_chats[chat_id]

        tasks = data_service.load_tasks()
        if chat_id in tasks:
            del tasks[chat_id]
            data_service.save_tasks(tasks)

        kb = data_service.load_kb()
        if chat_id in kb:
            del kb[chat_id]
            data_service.save_kb(kb)

        gemini_service.get_chat_session(chat_id)
        await update.message.reply_text(
            '🔄 Окей, починаємо з чистого аркуша! Історію розмови, завдання та базу знань очищено. '
            'Розкажи, над чим будемо працювати? 🚀'
        )
    except Exception as e:
        logger.error(f"Помилка в /new_mission: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def tts_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        text = " ".join(context.args)
        if not text:
            await update.message.reply_text("Напиши що озвучити, наприклад: `/tts Привіт всім`")
            return
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='record_voice')
        voice_bytes = io.BytesIO()
        gTTS(text=text, lang='uk').write_to_fp(voice_bytes)
        voice_bytes.seek(0)
        await context.bot.send_voice(chat_id=update.effective_chat.id, voice=voice_bytes)
    except Exception as e:
        logger.error(f"Помилка в /tts: {e}")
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
    except Exception as e:
        logger.error(f"Помилка в /random: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def flip_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Flip a coin"""
    import random
    try:
        result = random.choice(["Орел 🦅", "Решка 💰"])
        await update.message.reply_text(result)
    except Exception as e:
        logger.error(f"Помилка в /flip: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def dice_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Roll a dice"""
    import random
    try:
        result = random.randint(1, 6)
        dice_emoji = ["⚀", "⚁", "⚂", "⚃", "⚄", "⚅"]
        await update.message.reply_text(f"{dice_emoji[result-1]} Випало: {result}")
    except Exception as e:
        logger.error(f"Помилка в /dice: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def choose_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Choose random option from list"""
    import random
    try:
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
    except Exception as e:
        logger.error(f"Помилка в /choose: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def timer_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Set a timer"""
    try:
        if not context.args:
            await update.message.reply_text("Скільки хвилин? Наприклад: `/timer 5`")
            return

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
    except Exception as e:
        logger.error(f"Помилка в /timer: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def timer_callback(context: ContextTypes.DEFAULT_TYPE):
    """Timer callback"""
    try:
        job_data = context.job.data
        await context.bot.send_message(
            chat_id=job_data['chat_id'],
            text=f"⏰ {job_data['user']}, час вийшов!"
        )
    except Exception as e:
        logger.error(f"Помилка в timer_callback: {e}")

async def remind_callback(context: ContextTypes.DEFAULT_TYPE):
    """Reminder callback"""
    try:
        job_data = context.job.data
        await context.bot.send_message(
            chat_id=job_data['chat_id'],
            text=f"🔔 {job_data['user']}, нагадування:\n{job_data['text']}"
        )
    except Exception as e:
        logger.error(f"Помилка в remind_callback: {e}")

async def remind_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Set a reminder"""
    try:
        if len(context.args) < 2:
            await update.message.reply_text(
                "Формат: `/remind 10 текст нагадування`\n"
                "Або: `/remind 1h зателефонувати`"
            )
            return

        time_str = context.args[0]
        text = " ".join(context.args[1:])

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
    except Exception as e:
        logger.error(f"Помилка в /remind: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def crypto_chart_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if utils.plt is None:
            await update.message.reply_text(
                "😔 Не можу побудувати графік без бібліотеки matplotlib.\n"
                "Встанови її командою: `pip install matplotlib`"
            )
            return

        args = context.args
        symbol = args[0].lower() if args else "btc"
        coin_id = utils.config.CRYPTO_ALIASES.get(symbol, symbol)
        try:
            hours = float(args[1]) if len(args) > 1 else 2.0
        except ValueError:
            hours = 2.0
        hours = max(0.5, min(hours, 24.0))

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
        await update.message.reply_text(f"Шукаю дані для {coin_id.upper()}...")

        prices = await asyncio.to_thread(utils.fetch_crypto_prices, coin_id)
        chart_bytes, caption = await asyncio.to_thread(utils.build_crypto_chart, prices, coin_id, hours)
        friendly_name = coin_id.replace('-', ' ').title()
        caption_text = f"**{friendly_name}**\nОстанні {hours:g} год\n\n{caption}"
        await context.bot.send_photo(chat_id=update.effective_chat.id, photo=chart_bytes, caption=caption_text, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /cryptochart: {e}")
        await update.message.reply_text(f"Не вийшло отримати графік: {e}")

async def poll_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        command_string = update.message.text.split('/poll', 1)[1].strip()
        parts = [p.strip() for p in command_string.split('"') if p.strip()]
        question, options = parts[0], parts[1:]
        if len(options) < 2: raise ValueError
        await context.bot.send_poll(chat_id=update.effective_chat.id, question=question, options=options, is_anonymous=False)
    except (IndexError, ValueError):
        await update.message.reply_text("Формат: `/poll \"Питання\" \"Опція 1\" \"Опція 2\"`")
    except Exception as e:
        logger.error(f"Помилка в /poll: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def save_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Saves information to the knowledge base with a vector embedding."""
    try:
        chat_id = str(update.message.chat_id)
        args = context.args
        if len(args) < 1:
            await update.message.reply_text("Формат: `/save [інформація для збереження]`")
            return

        value = " ".join(args)

        # Generate embedding
        embedding = await gemini_service.get_embedding(value)

        kb = data_service.load_kb()
        if chat_id not in kb:
            kb[chat_id] = []

        kb[chat_id].append({
            "value": value,
            "author": update.message.from_user.username,
            "date": datetime.now().isoformat(),
            "embedding": embedding
        })

        data_service.save_kb(kb)
        await update.message.reply_text(f"✅ Інформацію збережено до бази знань.")
    except Exception as e:
        logger.error(f"Помилка в /save: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def find_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Finds relevant information in the knowledge base using semantic search."""
    try:
        chat_id = str(update.message.chat_id)
        query = " ".join(context.args)
        if not query:
            await update.message.reply_text("Що шукати в базі знань?\n`/find [запит]`")
            return

        # Generate embedding for the query
        query_embedding = await gemini_service.get_embedding(query)

        kb = data_service.load_kb().get(chat_id, [])
        if not kb:
            await update.message.reply_text("База знань порожня.")
            return

        # Find the most relevant items
        import numpy as np

        for item in kb:
            item['similarity'] = np.dot(query_embedding, item['embedding'])

        kb.sort(key=lambda x: x['similarity'], reverse=True)

        # Display the top 3 results
        results = kb[:3]

        if not results:
            await update.message.reply_text("Нічого релевантного не знайдено.")
            return

        message = "**Знайдено в базі знань:**\n\n"
        for i, item in enumerate(results):
            message += f"{i+1}. {item['value']} (збережено @{item['author']})\n\n"

        await update.message.reply_text(message)

    except Exception as e:
        logger.error(f"Помилка в /find: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def forget_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = str(update.message.chat_id)
        if not context.args:
            await update.message.reply_text("Вкажіть ключ для видалення. Приклад: `/forget старий-пароль`")
            return
        key = context.args[0].lower()
        kb = data_service.load_kb()
        if chat_id in kb and key in kb[chat_id]:
            del kb[chat_id][key]
            data_service.save_kb(kb)
            await update.message.reply_text(f"🗑️ Запис за ключем `{key}` видалено з бази знань.")
        else:
            await update.message.reply_text(f"Запис за ключем `{key}` не знайдено.")
    except Exception as e:
        logger.error(f"Помилка в /forget: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def list_kb_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = str(update.message.chat_id)
        kb = data_service.load_kb().get(chat_id, {})
        if not kb:
            await update.message.reply_text("База знань порожня.")
            return
        message_lines = ["**Ключі бази знань:**\n"]
        for idx, key in enumerate(sorted(kb.keys()), start=1):
            author = kb[key].get('author') or 'невідомо'
            author_label = f"@{author}" if author != 'невідомо' else author
            message_lines.append(f"{idx}. `{key}` _(додав {author_label})_")
        await update.message.reply_text("\n".join(message_lines), parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Помилка в /listkb: {e}")
        await update.message.reply_text("Щось пішло не так. Спробуйте пізніше.")

async def currency_chart_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if utils.plt is None:
            await update.message.reply_text(
                "😔 Не можу побудувати графік без бібліотеки matplotlib.\n"
                "Встанови її командою: `pip install matplotlib`"
            )
            return

        args = context.args
        currency = args[0].upper() if args else "USD"
        try:
            days = int(args[1]) if len(args) > 1 else 30
        except (ValueError, IndexError):
            days = 30
        days = max(7, min(days, 365))

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
        await update.message.reply_text(f"⏳ Отримую дані та будую графік для {currency} за останні {days} днів...")

        rates = await asyncio.to_thread(utils.fetch_currency_rates, currency, days)
        chart_bytes, caption = await asyncio.to_thread(utils.build_currency_chart, rates, currency)

        await context.bot.send_photo(
            chat_id=update.effective_chat.id,
            photo=chart_bytes,
            caption=caption
        )
    except Exception as e:
        logger.error(f"Помилка в /currency: {e}")
        await update.message.reply_text(f"Не вдалося побудувати графік: {e}")
