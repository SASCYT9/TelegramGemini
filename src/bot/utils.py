import io
from datetime import datetime, timedelta
import requests
from .. import config

try:
    import matplotlib.pyplot as plt
    from matplotlib.dates import DateFormatter
except ImportError:
    plt = None
    DateFormatter = None

def should_bot_respond_to_group_message(message_text: str, is_reply_to_bot: bool, bot_mentioned: bool) -> bool:
    """Визначає чи має бот відповісти на повідомлення в групі"""
    if not message_text:
        return False

    # Завжди відповідати якщо тегнули або відповіли на його повідомлення
    if bot_mentioned or is_reply_to_bot:
        return True

    message_lower = message_text.lower()

    # Рахуємо збіги ключових слів
    keyword_matches = sum(1 for keyword in config.STRATEGIC_KEYWORDS if keyword in message_lower)

    # Багато ключових слів = точно відповідати
    if keyword_matches >= 3:
        return True

    # 1-2 ключових слова = відповідати іноді (30% шанс, щоб не спамити)
    if keyword_matches >= 1:
        import random
        return random.random() < 0.3

    return False

def fetch_crypto_prices(coin_id: str) -> list:
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
    params = {"vs_currency": "usd", "days": 1, "interval": "minute"}
    try:
        response = requests.get(url, params=params, timeout=10)
    except requests.RequestException as exc:
        raise ValueError("Проблема з підключенням до CoinGecko") from exc
    if response.status_code == 404:
        raise ValueError("Монета не знайдена на CoinGecko")
    response.raise_for_status()
    body = response.json()
    return body.get("prices", [])

def build_crypto_chart(prices: list, coin_id: str, hours: float) -> tuple[io.BytesIO, str]:
    if plt is None:
        raise RuntimeError("matplotlib не встановлено")
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    filtered = [
        (datetime.utcfromtimestamp(point[0] / 1000), point[1])
        for point in prices
        if datetime.utcfromtimestamp(point[0] / 1000) >= cutoff
    ]
    if len(filtered) < 2:
        filtered = [
            (datetime.utcfromtimestamp(point[0] / 1000), point[1])
            for point in prices[-120:]
        ]
    if len(filtered) < 2:
        raise ValueError("Недостатньо даних для побудови графіка")

    times = [item[0] for item in filtered]
    values = [item[1] for item in filtered]
    current_price = values[-1]
    change_pct = ((values[-1] - values[0]) / values[0]) * 100

    try:
        plt.style.use("seaborn-v0_8")
    except OSError:
        pass
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(times, values, color="#f7931a", linewidth=2)
    ax.fill_between(times, values, color="#f7931a", alpha=0.2)
    ax.set_title(f"{coin_id.capitalize()} USD · останні {hours:g} год")
    ax.set_ylabel("USD")
    ax.grid(True, linestyle="--", alpha=0.3)
    if DateFormatter is not None:
        ax.xaxis.set_major_formatter(DateFormatter("%H:%M"))
    fig.autofmt_xdate()

    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)

    caption = (
        f"Поточна ціна: {current_price:.2f} USD\n"
        f"Зміна за періодом: {change_pct:+.2f}%"
    )
    return buf, caption
