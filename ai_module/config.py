import os
from dotenv import load_dotenv

load_dotenv()

GIGACHAT_API_KEY = os.getenv("GIGACHAT_API_KEY", "")
PROXY_URL = os.getenv("PROXY_URL", None)

def validate_config():
    if not GIGACHAT_API_KEY:
        raise ValueError("GIGACHAT_API_KEY не задан в .env")
    return True
