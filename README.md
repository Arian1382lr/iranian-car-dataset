# Iranian Car Images Dataset Scraper

A Python web scraper that collects images of 12 popular Iranian car models from [Divar](https://divar.ir) and organizes them into a dataset ready for machine learning (image classification).

**Course:** [PYTHON_LRARNING](https://www.tahlildadeh.com/coursedetails/1165/%D8%AF%D9%88%D8%B1%D9%87-%D8%A2%D9%85%D9%88%D8%B2%D8%B4%DB%8C-%D9%BE%D8%A7%DB%8C%D8%AA%D9%88%D9%86.aspx)


## Car Models

`206`, `207`, `405`, `504`, `Peride`, `Samand_LX`, `Samand_Soren`, `Tara`, `Dena`, `Rana`, `206_SD`, `L90`

## How It Works

1. **Search:** Instead of parsing HTML, the scraper uses Divar's internal JSON API (`/v8/postlist/w/search`), found by inspecting network requests in browser DevTools. This is faster and more reliable than HTML parsing.
2. **Pagination:** Each search response contains a `pagination` object. It is sent back with the next request until `has_next_page` is false or the target number of images is reached.
3. **Label filtering:** Search results can include similar models (e.g. a search for "206" also returns "206 SD"). Each ad title is normalized (Persian digits to English, Arabic letters to Persian) and checked against `require` / `exclude` keyword rules for each model.
4. **High-quality images:** For each ad, the full-size images are fetched from the ad detail API instead of using the small list thumbnails.
5. **Saving:** Only the first 3 images of each ad are kept, because the first photos usually show the car's exterior. Images are converted from WebP to JPG with Pillow, and images smaller than 200px are skipped.

## Robustness

- **Retry with backoff:** failed requests are retried up to 3 times; HTTP 429 (rate limit) triggers a longer wait.
- **Polite scraping:** a 1.5 second delay between requests to avoid overloading the server.
- **Resume support:** if the script stops, running it again continues where it left off. Existing images are counted and already-processed ads (from `labels.csv`) are skipped.
- **No duplicates:** each ad is processed only once across all models.

## Exploration

The `exploration/` folder shows how the scraping approach was found:

- `explore.py`: sends a test search request to Divar's API and saves the response (`sample_response.json`) to study its structure.
- `explore_post.py`: fetches a single ad and recursively searches the JSON to find where full-size image URLs are stored (`sample_post.json`).

## Installation

```bash
git clone <your-repo-url>
cd <repo-folder>
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

## Usage

Scrape all models (200 images each):

```bash
python scraper.py
```

Scrape specific models or change the number of images:

```bash
python scraper.py --models Peride Tara --per-model 50
```

## Dataset Structure

```
dataset/
├── 206/
│   ├── 206_0001.jpg
│   ├── 206_0002.jpg
│   └── ...
├── Peride/
│   ├── Peride_0001.jpg
│   └── ...
└── ...
```

- Each folder name is the label.
- Each file name starts with its label, so an image can be mapped to its class even outside its folder.

`labels.csv` contains metadata for every image:

| Column | Description |
|---|---|
| `filename` | path relative to `dataset/` |
| `label` | car model |
| `post_token` | Divar ad ID |
| `post_title` | original ad title |
| `image_url` | source image URL |

## Using the Dataset

The folder structure is compatible with common ML tools. For example, with PyTorch:

```python
from torchvision import datasets, transforms

dataset = datasets.ImageFolder(
    "dataset",
    transform=transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
    ]),
)
print(dataset.classes)
```

Or with TensorFlow / Keras:

```python
import tensorflow as tf

train_ds = tf.keras.utils.image_dataset_from_directory(
    "dataset", image_size=(224, 224), batch_size=32
)
```

## Notes

- The `504` class has fewer images (47) because there are very few active ads for this older model on Divar. All available ads were scraped.
- Images are collected automatically from user ads, so a small percentage may show the interior or documents instead of the car exterior. A quick manual review is recommended before training.
- This project is for educational purposes only.