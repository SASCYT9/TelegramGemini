# Прометей — Telegram бот (Geminibot)

Це локальна копія бота "Прометей" для Telegram, яка використовує Google Gemini (Generative AI) та python-telegram-bot.

Кроки для запуску локально (Windows PowerShell):

1. Створіть та активуйте віртуальне середовище:

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2. Встановіть залежності:

```powershell
pip install -r requirements.txt
```

3. Налаштуйте змінні оточення (безпечніше, ніж вбудовувати ключі у код):

```powershell
$env:TELEGRAM_TOKEN = "ваш_telegram_token"
$env:GEMINI_API_KEY = "ваш_gemini_api_key"
```

4. Запустіть бота:

```powershell
python "Geminibot.py"
```

Поради безпеки
- Не зберігайте секрети у репозиторії. Використовуйте GitHub Secrets для CI/CD чи змінні оточення на сервері.
- Директорія `data/` і файли історії і завдань додаються до `.gitignore`.

GitHub — як задеплоїти
1. Ініціалізуйте git, додайте remote і пушьте:

```powershell
git init
git add .
git commit -m "Initial import of Geminibot"
git remote add origin https://github.com/<your-username>/<your-repo>.git
git branch -M main
git push -u origin main
```

2. Додайте ваші ключі як GitHub Secrets (`TELEGRAM_TOKEN`, `GEMINI_API_KEY`) якщо використовуєте Actions.

CI
Є базовий workflow для перевірки синтаксису при пуші (додається у `.github/workflows/`).
