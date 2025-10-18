# 🚀 Швидкий старт — Прометей

## ⚡ За 5 хвилин до запуску

### Крок 1: Встановлення (1 хв)
```powershell
# Перейти в папку проєкту
cd "D:\Gemini Bot"

# Встановити залежності
pip install -r requirements.txt
```

### Крок 2: Налаштування (2 хв)

#### Отримати Telegram Bot Token:
1. Знайти [@BotFather](https://t.me/botfather) в Telegram
2. Надіслати `/newbot`
3. Вибрати ім'я та username
4. Скопіювати токен

#### Отримати Gemini API Key:
1. Відкрити [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Натиснути "Create API Key"
3. Скопіювати ключ

#### Встановити змінні (PowerShell):
```powershell
$env:TELEGRAM_TOKEN = "YOUR_TOKEN_HERE"
$env:GEMINI_API_KEY = "YOUR_KEY_HERE"
```

### Крок 3: Запуск (1 хв)
```powershell
python Geminibot.py
```

Має з'явитись:
```
🤖 Ініціалізація AI-помічника...
📡 Статус моделі: ✅ Підключено
✅ Система онлайн. Планувальник завдань активовано.
💬 Очікую на повідомлення...
```

### Крок 4: Перший тест (1 хв)
1. Знайти свого бота в Telegram
2. Надіслати `/start`
3. Надіслати `/help`
4. Написати "Привіт!"

**Готово!** Бот працює! 🎉

---

## 🎯 Перші команди для тесту

### Базові:
```
/start
/help
Привіт, як справи?
```

### Планування:
```
/plan Створити канал в Telegram
/task Написати 5 постів by 2025-12-31
/tasks
```

### Візуалізація:
```
/visualize етапи запуску проекту
/cryptochart btc 2
```

### Креатив:
```
/brainstorm Ідеї для YouTube каналу
/pitch Мій новий стартап
```

### Медіа:
- Надішли фото і запитай: "Що на цьому зображенні?"
- Надішли голосове: "Привіт, як тебе звати?"
- Надішли PDF документ

---

## ⚙️ Налаштування для постійної роботи

### Windows (автозапуск):
1. Створити bat файл `start_bot.bat`:
```batch
@echo off
cd "D:\Gemini Bot"
set TELEGRAM_TOKEN=YOUR_TOKEN
set GEMINI_API_KEY=YOUR_KEY
python Geminibot.py
pause
```

2. Додати в автозапуск:
   - Win+R → `shell:startup`
   - Скопіювати bat файл

### Linux/Mac:
```bash
# Створити service file
sudo nano /etc/systemd/system/prometheus-bot.service

# Додати:
[Unit]
Description=Prometheus Telegram Bot
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/path/to/bot
Environment="TELEGRAM_TOKEN=your_token"
Environment="GEMINI_API_KEY=your_key"
ExecStart=/usr/bin/python3 Geminibot.py
Restart=always

[Install]
WantedBy=multi-user.target

# Активувати:
sudo systemctl enable prometheus-bot
sudo systemctl start prometheus-bot
```

---

## 🐛 Типові проблеми

### Бот не запускається
```
Помилка: ModuleNotFoundError: No module named 'telegram'
Рішення: pip install -r requirements.txt
```

```
Помилка: Invalid token
Рішення: Перевірити TELEGRAM_TOKEN
```

### AI не працює
```
Помилка: 📡 Статус моделі: ❌ Недоступна
Рішення: Перевірити GEMINI_API_KEY
```

### Графіки не працюють
```
Помилка: matplotlib не встановлено
Рішення: pip install matplotlib
```

---

## 📚 Корисні посилання

- [Документація Telegram Bot API](https://core.telegram.org/bots/api)
- [Google AI Studio](https://makersuite.google.com/)
- [Python Telegram Bot](https://python-telegram-bot.org/)
- [Gemini API](https://ai.google.dev/)

---

## 💡 Поради

1. **Безпека**: Ніколи не публікуй токени та ключі!
2. **Резервні копії**: Папка `data/` містить всі дані — роби бекапи
3. **Логи**: Дивись консоль для діагностики
4. **Оновлення**: `git pull` для отримання оновлень
5. **Тестування**: Використай `TEST_CHECKLIST.md`

---

## 🆘 Потрібна допомога?

1. Перегляни `IMPROVEMENTS.md` — що нового
2. Перевір `TEST_CHECKLIST.md` — чек-лист тестування
3. Читай `README.md` — повну документацію
4. Відкрий issue на GitHub

---

**Успіхів з твоїм новим AI-помічником!** 🚀
