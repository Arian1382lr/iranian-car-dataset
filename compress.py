from pathlib import Path

from PIL import Image

MAX_SIZE = 800
QUALITY = 85

files = list(Path("dataset").rglob("*.jpg"))

for i, path in enumerate(files, 1):
    with Image.open(path) as img:
        img = img.convert("RGB")
    img.thumbnail((MAX_SIZE, MAX_SIZE))
    img.save(path, "JPEG", quality=QUALITY, optimize=True)
    if i % 200 == 0:
        print(f"{i} / {len(files)}")

print("done")