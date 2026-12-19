import os

# Токен бота от @BotFather (локально можно вписать прямо сюда в кавычках)
BOT_TOKEN = os.getenv("BOT_TOKEN", "9274294225:AAHAAtb6seVJ1Ip-xAaBarooaF7e7jAAr_4")

# Откуда читаем (публичный канал, без @)
SOURCE_CHANNEL = "crimea_radar82"

# Куда пишем (бот должен быть админом этого канала)
TARGET_CHANNEL = "@yalta_alert"

# Слова-фильтры
CITY_KEYWORDS = ["ялт"]
DANGER_KEYWORDS = ["беспилот", "бпла", "дрон", "опасност"]
REQUIRE_DANGER = True      # нужен и город, и слово опасности
STOP_WORDS = []

ADD_SOURCE = True          # добавлять ссылку на оригинал
POLL_SECONDS = 30          # как часто проверять канал
