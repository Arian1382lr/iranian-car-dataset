import json
import sys

import requests

sys.stdout.reconfigure(encoding="utf-8")

HEADERS = {
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
    "origin": "https://divar.ir",
    "referer": "https://divar.ir/",
}

TOKEN = "waW45uv-"  # همون آگهی پراید که دیدیم
URL = f"https://api.divar.ir/v8/posts-v2/web/{TOKEN}"

response = requests.get(URL, headers=HEADERS, timeout=15)
print("Status code:", response.status_code)

data = response.json()
with open("sample_post.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)


def find_photo_urls(obj, path="root"):
    """توی کل JSON می‌گرده و هر رشته‌ای که لینک عکس دیوار باشه رو پیدا می‌کنه."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            find_photo_urls(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            find_photo_urls(item, f"{path}[{i}]")
    elif isinstance(obj, str) and "divarcdn.com/static/photo" in obj:
        print(path, "->", obj)


find_photo_urls(data)