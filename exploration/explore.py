import json
import sys

import requests

# برای اینکه حروف فارسی توی ترمینال ویندوز درست نمایش داده بشن
sys.stdout.reconfigure(encoding="utf-8")

URL = "https://api.divar.ir/v8/postlist/w/search"

# فقط هدرهای ضروری
HEADERS = {
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
    "content-type": "application/json",
    "origin": "https://divar.ir",
    "referer": "https://divar.ir/",
}

# بدنه‌ی درخواست برای صفحه‌ی اول (بدون pagination_data)
body = {
    "city_ids": ["715"],
    "search_data": {
        "form_data": {"data": {"category": {"str": {"value": "light"}}}},
        "query": "پراید",
    },
}

response = requests.post(URL, headers=HEADERS, json=body, timeout=15)
print("Status code:", response.status_code)

data = response.json()

# کل جواب رو توی یه فایل ذخیره می‌کنیم تا راحت بخونیمش
with open("sample_response.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

# کلیدهای اصلی جواب رو چاپ می‌کنیم
print("Top-level keys:", list(data.keys()))

# ---------- بررسی آگهی‌ها ----------
widgets = data["list_widgets"]
print("\nNumber of widgets:", len(widgets))

# هر ویجت یه نوع داره؛ ببینیم چه نوع‌هایی داریم
types = [w.get("widget_type") for w in widgets]
print("Widget types:", set(types))

# اولین ویجت رو کامل نشون بده
print("\n===== FIRST WIDGET =====")
print(json.dumps(widgets[0], ensure_ascii=False, indent=2))

# ---------- بررسی صفحه‌بندی ----------
print("\n===== PAGINATION =====")
print(json.dumps(data["pagination"], ensure_ascii=False, indent=2))