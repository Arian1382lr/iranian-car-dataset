import argparse
import csv
import io
import logging
import sys
import time
from pathlib import Path

import requests
from PIL import Image

SEARCH_URL = "https://api.divar.ir/v8/postlist/w/search"
POST_URL = "https://api.divar.ir/v8/posts-v2/web/{token}"
CITY_IDS = ["715"]

DATASET_DIR = Path("dataset")
LABELS_FILE = Path("labels.csv")

IMAGES_PER_MODEL = 200
MAX_IMAGES_PER_POST = 3
MIN_IMAGE_SIZE = 200
REQUEST_DELAY = 1.5
MAX_PAGES = 60
MAX_RETRIES = 3

HEADERS = {
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
    "origin": "https://divar.ir",
    "referer": "https://divar.ir/",
}

CAR_MODELS = {
    "206":          {"query": "پژو 206",           "require": ["206"],         "exclude": ["صندوق", "sd"]},
    "207":          {"query": "پژو 207",           "require": ["207"],         "exclude": []},
    "405":          {"query": "پژو 405",           "require": ["405"],         "exclude": []},
    "504":          {"query": "پژو 504",           "require": ["504"],         "exclude": []},
    "Peride":       {"query": "پراید",             "require": ["پراید"],       "exclude": []},
    "Samand_LX":    {"query": "سمند LX",           "require": ["سمند"],        "exclude": ["سورن"]},
    "Samand_Soren": {"query": "سمند سورن",         "require": ["سورن"],        "exclude": []},
    "Tara":         {"query": "تارا",              "require": ["تارا"],        "exclude": []},
    "Dena":         {"query": "دنا",               "require": ["دنا"],         "exclude": []},
    "Rana":         {"query": "رانا",              "require": ["رانا"],        "exclude": []},
    "206_SD":       {"query": "پژو 206 صندوق دار", "require": ["صندوق", "sd"], "exclude": []},
    "L90":          {"query": "تندر 90",           "require": ["90", "l90"],   "exclude": []},
}

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("scraper")

PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def normalize(text: str) -> str:
    return text.translate(PERSIAN_DIGITS).replace("ي", "ی").replace("ك", "ک").lower()


def title_matches(title: str, rules: dict) -> bool:
    t = normalize(title)
    if not any(normalize(word) in t for word in rules["require"]):
        return False
    if any(normalize(word) in t for word in rules["exclude"]):
        return False
    return True


def request_with_retry(session, method, url, **kwargs):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.request(method, url, timeout=15, **kwargs)
            if resp.status_code == 429:
                wait = 10 * attempt
                log.warning("Rate limited, waiting %ss...", wait)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp
        except requests.RequestException as e:
            log.warning("Attempt %d/%d failed for %s: %s", attempt, MAX_RETRIES, url, e)
            time.sleep(2 * attempt)
    return None


def search_page(session, query, pagination_data=None):
    body = {
        "city_ids": CITY_IDS,
        "search_data": {
            "form_data": {"data": {"category": {"str": {"value": "light"}}}},
            "query": query,
        },
    }
    if pagination_data:
        body["pagination_data"] = pagination_data

    resp = request_with_retry(session, "POST", SEARCH_URL, json=body)
    if resp is None:
        return [], None
    data = resp.json()

    posts = []
    for widget in data.get("list_widgets", []):
        if widget.get("widget_type") != "POST_ROW":
            continue
        d = widget.get("data", {})
        if d.get("token"):
            posts.append((d["token"], d.get("title", "")))

    pagination = data.get("pagination", {})
    next_page = pagination.get("data") if pagination.get("has_next_page") else None
    return posts, next_page


def collect_post_image_urls(obj, found):
    if isinstance(obj, dict):
        for value in obj.values():
            collect_post_image_urls(value, found)
    elif isinstance(obj, list):
        for item in obj:
            collect_post_image_urls(item, found)
    elif isinstance(obj, str) and "/webp_post/" in obj and obj not in found:
        found.append(obj)


def get_post_images(session, token):
    resp = request_with_retry(session, "GET", POST_URL.format(token=token))
    if resp is None:
        return []
    urls = []
    collect_post_image_urls(resp.json(), urls)
    return urls


def save_as_jpg(content: bytes, path: Path) -> bool:
    try:
        img = Image.open(io.BytesIO(content)).convert("RGB")
    except Exception:
        return False
    if min(img.size) < MIN_IMAGE_SIZE:
        return False
    img.save(path, "JPEG", quality=95)
    return True


def load_seen_tokens():
    if not LABELS_FILE.exists():
        return set()
    with LABELS_FILE.open(encoding="utf-8-sig") as f:
        return {row["post_token"] for row in csv.DictReader(f)}


def scrape_model(session, label, rules, target, seen_tokens, writer, csv_file):
    folder = DATASET_DIR / label
    folder.mkdir(parents=True, exist_ok=True)
    count = len(list(folder.glob("*.jpg")))

    if count >= target:
        log.info("[%s] already has %d images, skipping.", label, count)
        return count

    log.info("[%s] starting (have %d / %d)", label, count, target)
    pagination = None

    for page in range(1, MAX_PAGES + 1):
        posts, pagination = search_page(session, rules["query"], pagination)
        time.sleep(REQUEST_DELAY)

        for token, title in posts:
            if token in seen_tokens or not title_matches(title, rules):
                continue
            seen_tokens.add(token)

            image_urls = get_post_images(session, token)[:MAX_IMAGES_PER_POST]
            time.sleep(REQUEST_DELAY)

            for url in image_urls:
                resp = request_with_retry(session, "GET", url)
                if resp is None:
                    continue
                filename = f"{label}_{count + 1:04d}.jpg"
                if save_as_jpg(resp.content, folder / filename):
                    count += 1
                    writer.writerow([f"{label}/{filename}", label, token, title, url])
                    csv_file.flush()
                if count >= target:
                    log.info("[%s] done! %d images.", label, count)
                    return count

        log.info("[%s] page %d done, %d / %d images", label, page, count, target)
        if pagination is None:
            break

    log.warning("[%s] finished with only %d / %d images.", label, count, target)
    return count


def main():
    parser = argparse.ArgumentParser(description="Scrape Iranian car images from Divar.")
    parser.add_argument("--models", nargs="+", choices=CAR_MODELS.keys(),
                        default=list(CAR_MODELS.keys()), help="which car models to scrape")
    parser.add_argument("--per-model", type=int, default=IMAGES_PER_MODEL,
                        help="number of images per model")
    args = parser.parse_args()

    seen_tokens = load_seen_tokens()
    is_new_file = not LABELS_FILE.exists()

    with requests.Session() as session, \
         LABELS_FILE.open("a", newline="", encoding="utf-8-sig") as csv_file:
        session.headers.update(HEADERS)
        writer = csv.writer(csv_file)
        if is_new_file:
            writer.writerow(["filename", "label", "post_token", "post_title", "image_url"])

        summary = {}
        for label in args.models:
            summary[label] = scrape_model(session, label, CAR_MODELS[label],
                                          args.per_model, seen_tokens, writer, csv_file)

    log.info("===== SUMMARY =====")
    for label, n in summary.items():
        log.info("%-14s %d images", label, n)


if __name__ == "__main__":
    main()