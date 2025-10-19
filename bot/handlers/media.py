from telegram import Update
from telegram.ext import ContextTypes
import base64
import urllib.parse
import asyncio
import io
from bot.services import gemini_service
import logging
from bot import utils
from PIL import Image
import pypdf
import docx
import google.generativeai as genai
from gtts import gTTS
from bot import router

logger = logging.getLogger(__name__)

async def imagine_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Генерація зображення через Gemini 2.5 Flash Image"""
    try:
        if not gemini_service.IMAGE_MODEL:
            await update.message.reply_text(
                '⚠️ Генерація зображень недоступна. Потрібна модель Gemini 2.5 Flash Image.\n'
                'Перевірте доступність на https://ai.google.dev/'
            )
            return

        description = " ".join(context.args)
        if not description:
            await update.message.reply_text(
                "Опиши що згенерувати:\n"
                "`/imagine логотип партії в синьо-жовтих кольорах`\n"
                "`/imagine інфографіка про економічну програму`\n"
                "`/imagine постер для виборчої кампанії`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_photo')
        await update.message.reply_text(f"🎨 Генерую зображення: {description}\nЗачекайте 10-30 секунд...")

        enhanced_prompt = f"""Generate high-quality image: {description}

Style: Professional, clean, modern
Quality: High resolution, detailed
Context: Political party, Ukrainian audience"""

        response = await asyncio.to_thread(gemini_service.IMAGE_MODEL.generate_content, enhanced_prompt)

        if hasattr(response, 'parts'):
            for part in response.parts:
                if hasattr(part, 'inline_data'):
                    image_data = part.inline_data.data

                    image_bytes = io.BytesIO(image_data)
                    await context.bot.send_photo(
                        chat_id=update.effective_chat.id,
                        photo=image_bytes,
                        caption=f"✨ Згенеровано: {description}"
                    )
                    return

        await update.message.reply_text("❌ Не вдалося отримати зображення з відповіді")

    except Exception as e:
        logger.error(f"Помилка в /imagine: {e}")
        await update.message.reply_text(f"❌ Помилка генерації: {e}\n\nСпробуйте інший опис або пізніше")

async def video_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Генерація відео через Veo 3.1"""
    try:
        if not gemini_service.VIDEO_MODEL:
            await update.message.reply_text(
                '⚠️ Генерація відео недоступна. Потрібна модель Veo 3.1.\n'
                'Перевірте доступність на https://ai.google.dev/'
            )
            return

        description = " ".join(context.args)
        if not description:
            await update.message.reply_text(
                "Опиши відео:\n"
                "`/video промо-ролик партії 15 секунд`\n"
                "`/video анімація логотипу з звуком`\n"
                "`/video інтро для виступу`"
            )
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='upload_video')
        await update.message.reply_text(
            f"🎬 Генерую відео: {description}\n"
            "⏳ Це може зайняти 1-3 хвилини...\n"
            "Я повідомлю коли буде готово!"
        )

        enhanced_prompt = f"""Generate professional video: {description}

Requirements:
- High quality, smooth motion
- Include sound effects (Veo 3.1 feature)
- Professional look suitable for political party
- Ukrainian context
- Duration: 10-15 seconds"""

        response = await asyncio.to_thread(gemini_service.VIDEO_MODEL.generate_content, enhanced_prompt)

        if hasattr(response, 'parts'):
            for part in response.parts:
                if hasattr(part, 'inline_data'):
                    video_data = part.inline_data.data

                    video_bytes = io.BytesIO(video_data)
                    await context.bot.send_video(
                        chat_id=update.effective_chat.id,
                        video=video_bytes,
                        caption=f"🎥 Згенеровано: {description}\n🔊 Зі звуковими ефектами (Veo 3.1)",
                        supports_streaming=True
                    )
                    return

        await update.message.reply_text("❌ Не вдалося отримати відео з відповіді")

    except Exception as e:
        logger.error(f"Помилка в /video: {e}")
        await update.message.reply_text(
            f"❌ Помилка генерації відео: {e}\n\n"
            "Можливі причини:\n"
            "- Модель ще не доступна в вашому регіоні\n"
            "- Ліміт API перевищено\n"
            "- Опис занадто складний\n\n"
            "Спробуйте простіший опис"
        )

async def voice_native_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Озвучка через gTTS (надійна і завжди працює)"""
    try:
        text = " ".join(context.args)
        if not text:
            await update.message.reply_text("Напиши що озвучити: `/voice привіт команда`")
            return

        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='record_voice')

        await update.message.reply_text("🎙️ Генерую голос...")
        voice_bytes = io.BytesIO()
        gTTS(text=text, lang='uk').write_to_fp(voice_bytes)
        voice_bytes.seek(0)
        await context.bot.send_voice(chat_id=update.effective_chat.id, voice=voice_bytes)

    except Exception as e:
        logger.error(f"Помилка в /voice: {e}")
        await update.message.reply_text(f"Помилка озвучки: {e}")

async def handle_media_and_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        chat_id = update.message.chat_id

        is_group = update.message.chat.type in ['group', 'supergroup']

        # --- Логіка відповіді в групі ---
        if is_group:
            bot_username = (await context.bot.get_me()).username
            is_reply_to_bot = (
                update.message.reply_to_message and
                update.message.reply_to_message.from_user.id == context.bot.id
            )
            bot_mentioned = f"@{bot_username}" in (update.message.text or update.message.caption or "")

            has_media = bool(
                update.message.photo or update.message.document or
                update.message.voice or update.message.video or update.message.audio
            )

            # Якщо це звичайне текстове повідомлення, спочатку перевіряємо, чи потрібно реагувати
            if not has_media and update.message.text:
                should_respond = utils.should_bot_respond_to_group_message(
                    update.message.text, is_reply_to_bot, bot_mentioned
                )
                if not should_respond:
                    return # Ігноруємо повідомлення, якщо воно не стосується бота

        await context.bot.send_chat_action(chat_id=chat_id, action='typing')

        # --- Маршрутизація наміру ---
        if update.message.text:
            handled_by_router = await router.route_message(update, context)
            if handled_by_router:
                return # Якщо маршрутизатор обробив команду, виходимо

        # --- Обробка медіа та загальний чат (якщо маршрутизатор не спрацював) ---
        if not gemini_service.MODEL_OK:
            await context.bot.send_message(chat_id=chat_id, text='AI зараз не працює')
            return

        user_prompt = update.message.text or update.message.caption or ""
        content_parts = [user_prompt] if user_prompt else []

        chat_session = gemini_service.get_chat_session(chat_id)

        if update.message.photo:
            photo_file = await update.message.photo[-1].get_file()
            img = Image.open(io.BytesIO(await photo_file.download_as_bytearray()))
            content_parts.append(img)
            if not user_prompt:
                content_parts[0] = "Що ти бачиш на цьому зображенні? Опиши детально."

        file_tg = update.message.document or update.message.video or update.message.audio
        if file_tg:
            mime_type = file_tg.mime_type
            file_io = io.BytesIO(await (await file_tg.get_file()).download_as_bytearray())

            if mime_type.startswith('application/pdf'):
                reader = pypdf.PdfReader(file_io)
                text = "".join(page.extract_text() for page in reader.pages)
                content_parts.insert(0, f"📄 Проаналізуй цей PDF-документ '{file_tg.file_name}':\n\n{text}\n\n")
                if user_prompt:
                    content_parts.append(f"\nКористувацький запит: {user_prompt}")
            elif 'wordprocessingml' in mime_type:
                doc = docx.Document(file_io)
                text = "\n".join([p.text for p in doc.paragraphs])
                content_parts.insert(0, f"📝 Проаналізуй цей DOCX-документ '{file_tg.file_name}':\n\n{text}\n\n")
                if user_prompt:
                    content_parts.append(f"\nКористувацький запит: {user_prompt}")
            else:
                gemini_file = genai.upload_file(path=file_io, display_name=file_tg.file_name, mime_type=mime_type)
                content_parts.append(gemini_file)
                if not user_prompt:
                    content_parts[0] = f"Проаналізуй цей файл: {file_tg.file_name}"

        if update.message.voice:
            await context.bot.send_message(chat_id=chat_id, text="🎤 Слухаю... Секунду!")
            voice_io = io.BytesIO(await (await update.message.voice.get_file()).download_as_bytearray())
            gemini_voice = genai.upload_file(path=voice_io, mime_type="audio/ogg")
            transcribed_text = gemini_service.model.generate_content(["Розшифруй це аудіо українською мовою.", gemini_voice]).text
            await context.bot.send_message(chat_id=chat_id, text=f"Розпізнав: \"{transcribed_text}\"")
            content_parts = [transcribed_text]

        if not content_parts or (len(content_parts) == 1 and not content_parts[0]):
            return

        response = await gemini_service.generate_model_text(chat_id, content_parts)

        if update.message.voice:
            await context.bot.send_message(chat_id=chat_id, text=response)
            await context.bot.send_chat_action(chat_id=chat_id, action='record_voice')
            tts = gTTS(text=response, lang='uk')
            voice_response_bytes = io.BytesIO()
            tts.write_to_fp(voice_response_bytes)
            voice_response_bytes.seek(0)
            await context.bot.send_voice(chat_id=chat_id, voice=voice_response_bytes)
        else:
            await context.bot.send_message(chat_id=chat_id, text=response)

        gemini_service.save_chat_history(chat_id)

    except Exception as e:
        logger.error(f"Критична помилка в handle_media_and_text: {e}")
        await context.bot.send_message(
            chat_id=update.message.chat_id,
            text='😔 Вибач, сталася помилка. Спробуй ще раз або перефразуй запит.'
        )
