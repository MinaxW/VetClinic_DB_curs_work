import os
from dotenv import load_dotenv

load_dotenv()  # читает .env из корня проекта

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL не задан. Скопируйте .env.example в .env и заполните."
    )