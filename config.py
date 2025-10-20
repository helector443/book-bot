import os

# Настройки OpenRouter
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_NAME = "deepseek/deepseek-r1-0528:free"

# Настройки Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Настройки базы данных
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///books.db")

# Настройки маркетплейсов
MARKETPLACES = {
    "ozon": "https://www.ozon.ru/search/?text={}",
    "wildberries": "https://www.wildberries.ru/catalog/0/search.aspx?search={}",
    "litres": "https://www.litres.ru/search/{}"
}

# Northflank настройки
PORT = int(os.getenv("PORT", 8080))