"""The Click Ltd product finder: Amazon search with an offline demo catalog."""

from __future__ import annotations

import difflib
import hashlib
import json
import logging
import math
import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from flask import Flask, redirect, render_template_string, request, send_from_directory, url_for
from PIL import Image, UnidentifiedImageError


APP_DIR = Path(__file__).resolve().parent
IMAGE_DIR = APP_DIR / "Online_Pictures"
SAMPLE_PHOTO_DIR = IMAGE_DIR / "catalog_photos"
PROJECT_EXCEL = APP_DIR / "System_Barinda_24RP08563.xlsx"
DESKTOP_EXCEL = os.path.join(
    os.path.expanduser("~"), "Desktop", "System_Barinda_24RP08563.xlsx"
)
AMAZON_SEARCH_URL = "https://www.amazon.com/s"
AMAZON_BASE_URL = "https://www.amazon.com"
DUMMYJSON_SEARCH_URL = "https://dummyjson.com/products/search"
BOOKS_TO_SCRAPE_URL = "https://books.toscrape.com/"
FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"
RESULT_LIMIT = 24
COMMISSION_RATE = 0.10
_GBP_USD_RATE: float | None = None
_GBP_USD_RATE_DATE = ""

ALTERNATE_HEADERS = {
    "User-Agent": "TheClickProductFinder/1.0 (educational product comparison app)",
    "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

DATA_COLUMNS = [
    "Product_Name",
    "Product_Price",
    "Commission_fee",
    "Total_price",
    "global_rating",
    "retailer_name",
    "Retailer_email",
    "Product_picture_name",
]

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("the_click_product_finder")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "FLASK_SECRET_KEY", "the-click-local-product-finder"
)

AMAZON_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "DNT": "1",
    "Upgrade-Insecure-Requests": "1",
}

SAMPLE_CATALOG: dict[str, dict[str, Any]] = {
    "laptop": {
        "keywords": ("laptop", "notebook", "computer", "pc"),
        "image_asset": "laptop.jpg",
        "description": (
            "Portable computer options for study, office work, browsing, and everyday productivity. "
            "Add screen size, memory, storage, and budget to narrow your search."
        ),
        "products": [
            ("Lenovo IdeaPad Slim 3 15-inch Laptop", 549.99, 4.4, "Lenovo Store"),
            ("Acer Aspire 5 15.6-inch Laptop", 629.00, 4.5, "Best Buy"),
            ("ASUS Vivobook 16 Laptop", 699.99, 4.3, "ASUS Store"),
        ],
    },
    "phone": {
        "keywords": ("phone", "iphone", "smartphone", "mobile", "galaxy"),
        "image_asset": "phone.jpg",
        "description": (
            "Smartphone options for communication, photography, apps, and mobile access. "
            "Compare storage, camera features, battery life, and network compatibility."
        ),
        "products": [
            ("Apple iPhone 15 128GB", 699.00, 4.6, "Apple Store"),
            ("Samsung Galaxy A55 5G 128GB", 399.99, 4.4, "Samsung Store"),
            ("Google Pixel 8a 128GB", 499.00, 4.5, "Google Store"),
        ],
    },
    "shoes": {
        "keywords": ("shoe", "shoes", "sneaker", "sneakers", "trainers", "footwear"),
        "image_asset": "shoes.jpg",
        "description": (
            "Footwear options for everyday wear, running, or training. Check size, fit, "
            "materials, and intended activity against the retailer's full listing."
        ),
        "products": [
            ("Nike Air Max Excee Men's Shoes", 89.99, 4.5, "Nike Store"),
            ("Adidas Run 70s 2.0 Running Shoes", 75.00, 4.4, "Adidas Store"),
            ("New Balance 574 Core Sneakers", 99.99, 4.6, "New Balance Store"),
        ],
    },
    "watch": {
        "keywords": ("watch", "watches", "smartwatch"),
        "image_asset": "watch.jpg",
        "description": (
            "Wearable options for timekeeping and smart features. Review size, connectivity, "
            "fitness functions, and compatibility with your devices."
        ),
        "products": [
            ("Apple Watch SE GPS 40mm", 249.00, 4.7, "Apple Store"),
            ("Samsung Galaxy Watch FE Bluetooth", 199.99, 4.4, "Samsung Store"),
            ("Fitbit Versa 4 Fitness Smartwatch", 179.95, 4.3, "Fitbit Store"),
        ],
    },
    "headphones": {
        "keywords": ("headphone", "headphones", "headset", "earbuds", "earphones"),
        "image_asset": "headphones.jpg",
        "description": (
            "Audio options for calls, music, and daily listening. Compare connection type, "
            "noise cancellation, comfort, and battery life."
        ),
        "products": [
            ("Sony WH-CH720N Wireless Noise-Canceling Headphones", 99.99, 4.5, "Sony Store"),
            ("JBL Tune 770NC Wireless Headphones", 129.95, 4.4, "JBL Store"),
            ("Apple AirPods 4 Wireless Earbuds", 129.00, 4.6, "Apple Store"),
        ],
    },
    "tablet": {
        "keywords": ("tablet", "ipad"),
        "image_asset": "tablet.jpg",
        "description": (
            "Portable touchscreen options for reading, media, study, and browsing. "
            "Compare display size, storage, and keyboard or stylus support."
        ),
        "products": [
            ("Apple iPad 10th Generation 64GB", 349.00, 4.7, "Apple Store"),
            ("Samsung Galaxy Tab S9 FE 10.9-inch", 449.99, 4.5, "Samsung Store"),
            ("Amazon Fire HD 10 Tablet", 139.99, 4.4, "Amazon"),
        ],
    },
    "camera": {
        "keywords": ("camera", "cameras"),
        "image_asset": "camera.jpg",
        "description": (
            "Camera options for photography and video. Compare sensor, lens compatibility, "
            "autofocus, and recording features in the retailer's listing."
        ),
        "products": [
            ("Canon EOS R50 Mirrorless Camera", 679.00, 4.6, "Canon Store"),
            ("Sony Alpha a6400 Mirrorless Camera", 898.00, 4.7, "Sony Store"),
            ("Nikon Z 30 Mirrorless Camera", 606.95, 4.5, "Nikon Store"),
        ],
    },
}


class AmazonSearchError(Exception):
    """Raised when Amazon returns a blocked page or no usable search results."""


def _image_filename(product_name: str, source: str, extension: str) -> str:
    """Create a stable, filesystem-safe name for one product image."""
    slug = re.sub(r"[^a-z0-9]+", "-", product_name.lower()).strip("-")[:42]
    digest = hashlib.sha256(product_name.encode("utf-8")).hexdigest()[:10]
    return f"{slug or 'product'}-{source}-{digest}.{extension}"


def _download_product_image(image_url: str, output_path: Path) -> None:
    """Download and normalize one Amazon image, rejecting oversized responses."""
    with requests.get(
        image_url,
        headers=AMAZON_HEADERS,
        timeout=(4, 8),
        stream=True,
    ) as response:
        response.raise_for_status()
        content = bytearray()
        for chunk in response.iter_content(chunk_size=64 * 1024):
            content.extend(chunk)
            if len(content) > 8 * 1024 * 1024:
                raise ValueError("The product image exceeded the 8 MB limit.")

    with Image.open(BytesIO(content)) as remote_image:
        normalized = remote_image.convert("RGB")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        normalized.save(output_path, format="PNG", optimize=True)


def _parse_price(card: Any) -> float | None:
    price_node = card.select_one(".a-price .a-offscreen")
    price_text = price_node.get_text(" ", strip=True) if price_node else ""
    match = re.search(r"\$\s*([\d,]+(?:\.\d{1,2})?)", price_text)
    if not match:
        whole = card.select_one(".a-price-whole")
        fraction = card.select_one(".a-price-fraction")
        if whole:
            price_text = whole.get_text("", strip=True).replace(",", "")
            cents = fraction.get_text("", strip=True) if fraction else "00"
            match = re.search(r"(\d+)", price_text)
            if match:
                try:
                    return float(f"{match.group(1)}.{cents[:2]:0<2}")
                except ValueError:
                    return None
        return None

    try:
        return float(match.group(1).replace(",", ""))
    except ValueError:
        return None


def _correct_known_category_typos(query: str) -> tuple[str, list[tuple[str, str]]]:
    known_terms = sorted(
        {keyword for details in SAMPLE_CATALOG.values() for keyword in details["keywords"]}
    )
    corrections: list[tuple[str, str]] = []
    corrected_query = query
    for match in reversed(list(re.finditer(r"[A-Za-z]{4,}", query))):
        word = match.group()
        if word.lower() in known_terms:
            continue
        suggestion = difflib.get_close_matches(
            word.lower(), known_terms, n=1, cutoff=0.84
        )
        if not suggestion:
            continue
        replacement = suggestion[0]
        if word.istitle():
            replacement = replacement.title()
        elif word.isupper():
            replacement = replacement.upper()
        corrected_query = (
            corrected_query[: match.start()]
            + replacement
            + corrected_query[match.end() :]
        )
        corrections.append((word, replacement))
    corrections.reverse()
    return corrected_query, corrections


def _amazon_image_url(card: Any) -> str:
    image = card.select_one("img.s-image, img[data-a-dynamic-image]")
    if image is None:
        return ""

    candidates: list[str] = []
    high_resolution = image.get("data-a-hires")
    if high_resolution:
        candidates.append(high_resolution)

    dynamic_images = image.get("data-a-dynamic-image")
    if dynamic_images:
        try:
            image_sizes = json.loads(dynamic_images)
        except json.JSONDecodeError:
            image_sizes = {}
        if isinstance(image_sizes, dict):
            dynamic_candidates = sorted(
                image_sizes.items(),
                key=lambda item: (
                    item[1][0] * item[1][1]
                    if isinstance(item[1], list)
                    and len(item[1]) >= 2
                    and all(isinstance(size, int) for size in item[1][:2])
                    else 0
                ),
                reverse=True,
            )
            candidates.extend(url for url, _ in dynamic_candidates)

    candidates.extend((image.get("data-src") or "", image.get("src") or ""))
    for candidate in candidates:
        parsed = urlparse(candidate)
        hostname = (parsed.hostname or "").lower()
        if parsed.scheme == "https" and (
            hostname == "m.media-amazon.com"
            or hostname.endswith(".media-amazon.com")
            or hostname.endswith(".ssl-images-amazon.com")
        ):
            return candidate
    return ""


def _search_amazon(query: str) -> list[dict[str, Any]]:
    response = requests.get(
        AMAZON_SEARCH_URL,
        params={"k": query},
        headers=AMAZON_HEADERS,
        timeout=(5, 15),
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    page_text = soup.get_text(" ", strip=True).lower()
    if "robot check" in page_text or "enter the characters you see below" in page_text:
        raise AmazonSearchError("Amazon displayed a robot check.")

    products: list[dict[str, Any]] = []
    seen_asins: set[str] = set()
    cards = soup.select(
        'div[data-component-type="s-search-result"], .s-result-item[data-asin]'
    )
    for card in cards:
        title_link = card.select_one("h2 a")
        title_node = title_link.select_one("span") if title_link else None
        if title_node is None:
            title_node = card.select_one("h2 span")
        title = title_node.get_text(" ", strip=True) if title_node else ""
        price = _parse_price(card)
        if not title or price is None:
            continue

        asin = card.get("data-asin", "")
        if asin and asin in seen_asins:
            continue
        if asin:
            seen_asins.add(asin)

        rating_node = card.select_one("span.a-icon-alt")
        rating_text = rating_node.get_text(" ", strip=True) if rating_node else ""
        rating_match = re.search(r"(\d+(?:\.\d+)?)", rating_text)
        rating: float | str = float(rating_match.group(1)) if rating_match else "N/A"

        image_url = _amazon_image_url(card)
        listing_url = ""
        if title_link and title_link.get("href"):
            candidate_url = urljoin(AMAZON_BASE_URL, title_link["href"])
            if urlparse(candidate_url).hostname == "www.amazon.com":
                listing_url = candidate_url

        products.append(
            {
                "name": title,
                "price": price,
                "rating": rating,
                "retailer": "Amazon.com Marketplace",
                "image_url": image_url,
                "listing_url": listing_url,
            }
        )
        if len(products) >= RESULT_LIMIT:
            break

    if not products:
        raise AmazonSearchError("Amazon returned no usable product listings.")
    return products


def _search_dummyjson(query: str) -> list[dict[str, Any]]:
    response = requests.get(
        DUMMYJSON_SEARCH_URL,
        params={"q": query, "limit": min(RESULT_LIMIT, 12)},
        headers=ALTERNATE_HEADERS,
        timeout=(5, 15),
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("products"), list):
        raise ValueError("The alternate product catalog returned an unexpected response.")

    ignored_terms = {
        "a", "and", "best", "cheap", "for", "inch", "inches", "new", "of",
        "over", "price", "size", "than", "the", "under", "with",
    }
    query_terms = {
        term
        for term in re.findall(r"[a-z0-9]+", query.lower())
        if term not in ignored_terms and not term.isdigit()
    }
    products: list[dict[str, Any]] = []
    for item in payload.get("products", []):
        if not isinstance(item, dict):
            continue
        name = str(item.get("title", "")).strip()
        searchable_text = " ".join(
            str(item.get(field, ""))
            for field in ("title", "brand", "category")
        ).lower()
        searchable_terms = set(re.findall(r"[a-z0-9]+", searchable_text))
        if query_terms and not any(term in searchable_terms for term in query_terms):
            continue
        try:
            price = float(item["price"])
        except (KeyError, TypeError, ValueError):
            continue
        image_urls = item.get("images") or []
        if not isinstance(image_urls, list):
            image_urls = []
        image_url = next(
            (
                candidate
                for candidate in [*image_urls, item.get("thumbnail", "")]
                if isinstance(candidate, str)
                and urlparse(candidate).scheme == "https"
                and urlparse(candidate).hostname == "cdn.dummyjson.com"
            ),
            "",
        )
        if not name or not math.isfinite(price) or price < 0 or not image_url:
            continue

        try:
            rating: float | str = float(item.get("rating", "N/A"))
        except (TypeError, ValueError):
            rating = "N/A"
        products.append(
            {
                "name": name,
                "price": price,
                "rating": rating,
                "retailer": "DummyJSON sample catalog",
                "image_url": image_url,
                "description": str(item.get("description", "")).strip()
                or "Product information from the public alternate catalog.",
            }
        )
    return products


def _get_gbp_to_usd_rate() -> float:
    global _GBP_USD_RATE, _GBP_USD_RATE_DATE
    today = datetime.now(timezone.utc).date().isoformat()
    if _GBP_USD_RATE is not None and _GBP_USD_RATE_DATE == today:
        return _GBP_USD_RATE

    response = requests.get(
        FRANKFURTER_URL,
        params={"from": "GBP", "to": "USD"},
        headers=ALTERNATE_HEADERS,
        timeout=(5, 15),
    )
    response.raise_for_status()
    rate = float(response.json()["rates"]["USD"])
    if not 0 < rate < 1000:
        raise ValueError("The currency service returned an invalid GBP-to-USD rate.")

    _GBP_USD_RATE = rate
    _GBP_USD_RATE_DATE = today
    return rate


def _search_books_to_scrape(query: str) -> list[dict[str, Any]]:
    ignored_terms = {
        "a", "about", "and", "book", "books", "best", "cheap", "fiction",
        "for", "hardback", "hardcover", "in", "new", "novel", "novels",
        "of", "on", "or", "paperback", "price", "reading", "the", "textbook",
        "textbooks", "to", "under", "with",
    }
    terms = [
        term
        for term in re.findall(r"[a-z]+", query.lower())
        if len(term) > 1 and term not in ignored_terms
    ]
    page_urls = [BOOKS_TO_SCRAPE_URL] + [
        urljoin(BOOKS_TO_SCRAPE_URL, f"catalogue/page-{page_number}.html")
        for page_number in range(2, 6)
    ]
    matches: list[dict[str, Any]] = []

    for page_url in page_urls:
        response = requests.get(
            page_url,
            headers=ALTERNATE_HEADERS,
            timeout=(5, 15),
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        cards = soup.select("article.product_pod")
        for card in cards:
            link = card.select_one("h3 a")
            title = str(link.get("title", "")).strip() if link else ""
            if not title or (terms and not all(term in title.lower() for term in terms)):
                continue

            price_node = card.select_one(".price_color")
            price_match = (
                re.search(
                    r"\u00a3\s*([\d,]+(?:\.\d{1,2})?)",
                    price_node.get_text(" ", strip=True),
                )
                if price_node
                else None
            )
            image_node = card.select_one("img")
            rating_node = card.select_one(".star-rating")
            if not price_match or not image_node or not image_node.get("src"):
                continue

            image_url = urljoin(page_url, image_node["src"])
            listing_url = urljoin(page_url, link.get("href", "")) if link else ""
            if (
                urlparse(image_url).hostname != "books.toscrape.com"
                or urlparse(listing_url).hostname != "books.toscrape.com"
            ):
                continue
            rating_names = {
                "One": 1.0,
                "Two": 2.0,
                "Three": 3.0,
                "Four": 4.0,
                "Five": 5.0,
            }
            rating_classes = rating_node.get("class", []) if rating_node else []
            rating = next(
                (rating_names[name] for name in rating_classes if name in rating_names),
                "N/A",
            )
            matches.append(
                {
                    "name": title,
                    "price_gbp": float(price_match.group(1).replace(",", "")),
                    "rating": rating,
                    "retailer": "Books to Scrape sample catalog",
                    "image_url": image_url,
                    "listing_url": listing_url,
                    "description": (
                        "Book listing from the public sample catalog. Open the linked "
                        "listing for its full synopsis and format details."
                    ),
                }
            )
            if len(matches) >= min(RESULT_LIMIT, 12):
                break

        if len(matches) >= min(RESULT_LIMIT, 12) or not terms:
            break
        if not soup.select_one("li.next a"):
            break

    if not matches:
        return []

    rate = _get_gbp_to_usd_rate()
    for product in matches:
        product["price"] = round(product.pop("price_gbp") * rate, 2)
    return matches


def _is_book_search_query(query: str) -> bool:
    return re.search(
        r"\b(?:books?|novels?|fiction|textbooks?)\b", query, re.IGNORECASE
    ) is not None


def _search_alternate_catalogs(query: str) -> tuple[list[dict[str, Any]], str]:
    if _is_book_search_query(query):
        try:
            products = _search_books_to_scrape(query)
        except (requests.RequestException, ValueError, KeyError, TypeError) as error:
            logger.warning("Books to Scrape search failed for %r: %s", query, error)
            products = []
        return (products, "books") if products else ([], "")

    try:
        products = _search_dummyjson(query)
    except (requests.RequestException, ValueError, TypeError) as error:
        logger.warning("DummyJSON catalog search failed for %r: %s", query, error)
        products = []
    if products:
        return products, "dummyjson"

    try:
        products = _search_books_to_scrape(query)
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        logger.warning("Books to Scrape search failed for %r: %s", query, error)
        products = []
    if products:
        return products, "books"
    return [], ""


def _sample_category(query: str) -> str | None:
    text, _ = _correct_known_category_typos(query)
    text = text.lower()
    matches: list[tuple[int, str]] = []
    for category, details in SAMPLE_CATALOG.items():
        for keyword in details["keywords"]:
            match = re.search(r"(?<!\w)" + re.escape(keyword) + r"(?!\w)", text)
            if match:
                matches.append((match.start(), category))
    return min(matches)[1] if matches else None


def _offline_products(query: str) -> list[dict[str, Any]]:
    category = _sample_category(query)
    if category is None:
        return []
    details = SAMPLE_CATALOG[category]
    return [
        {
            "name": name,
            "price": price,
            "rating": rating,
            "retailer": retailer,
            "image_url": "",
            "image_asset": details["image_asset"],
            "description": details["description"],
            "source": "demo",
        }
        for name, price, rating, retailer in details["products"]
    ]


def _make_record(product: dict[str, Any], source: str) -> dict[str, Any]:
    name = str(product["name"])
    extension = "jpg" if source == "demo" else "png"
    image_name = _image_filename(name, source, extension)
    image_path = IMAGE_DIR / image_name
    image_saved = False

    if source != "demo" and product.get("image_url"):
        try:
            _download_product_image(str(product["image_url"]), image_path)
            image_saved = True
        except (
            requests.RequestException,
            UnidentifiedImageError,
            OSError,
            ValueError,
        ) as error:
            logger.warning("Could not download the image for %r: %s", name, error)
    elif source == "demo" and product.get("image_asset"):
        try:
            shutil.copyfile(SAMPLE_PHOTO_DIR / str(product["image_asset"]), image_path)
            image_saved = True
        except OSError:
            logger.exception("Could not copy the catalog photo for %r", name)

    price = round(float(product["price"]), 2)
    commission = round(price * COMMISSION_RATE, 2)
    return {
        "Product_Name": name,
        "Product_Price": price,
        "Commission_fee": commission,
        "Total_price": round(price + commission, 2),
        "global_rating": product.get("rating", "N/A"),
        "retailer_name": product.get("retailer") or "Amazon.com Marketplace",
        "Retailer_email": "N/A",
        "Product_picture_name": image_name if image_saved else "N/A",
    }


def _make_records(
    products: list[dict[str, Any]], source: str
) -> list[dict[str, Any]]:
    if source == "demo":
        return [_make_record(product, source) for product in products]
    if not products:
        return []

    with ThreadPoolExecutor(max_workers=min(6, len(products))) as executor:
        futures = [
            executor.submit(_make_record, product, source) for product in products
        ]
        return [future.result() for future in futures]


def _save_workbook(path: str | Path, records: list[dict[str, Any]]) -> None:
    dataframe = pd.DataFrame(records, columns=DATA_COLUMNS)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="Products")
        worksheet = writer.book["Products"]
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        for column_index, column_name in enumerate(DATA_COLUMNS, start=1):
            values = dataframe[column_name].astype(str).tolist()
            width = min(max([len(column_name)] + [len(value) for value in values]) + 2, 48)
            worksheet.column_dimensions[
                worksheet.cell(row=1, column=column_index).column_letter
            ].width = max(width, 14)

        for column_name in ("Product_Price", "Commission_fee", "Total_price"):
            column_index = DATA_COLUMNS.index(column_name) + 1
            for row_index in range(2, len(dataframe) + 2):
                worksheet.cell(row=row_index, column=column_index).number_format = '"$"#,##0.00'


def _save_exports(records: list[dict[str, Any]]) -> tuple[bool, bool]:
    """Save both required workbook copies and report failures explicitly."""
    project_saved = False
    desktop_saved = False
    try:
        _save_workbook(PROJECT_EXCEL, records)
        project_saved = True
    except Exception:
        logger.exception("Could not save the project Excel workbook at %s", PROJECT_EXCEL)

    try:
        os.makedirs(os.path.dirname(DESKTOP_EXCEL), exist_ok=True)
        _save_workbook(DESKTOP_EXCEL, records)
        desktop_saved = True
    except Exception:
        logger.exception("Could not save the Desktop Excel workbook at %s", DESKTOP_EXCEL)
    return project_saved, desktop_saved


def _empty_page_context(**overrides: Any) -> dict[str, Any]:
    context: dict[str, Any] = {
        "query": "",
        "amazon_search_url": "",
        "mode": "online",
        "rows": [],
        "status": "",
        "error": "",
        "project_saved": PROJECT_EXCEL.exists(),
        "desktop_saved": False,
        "average_price": 0.0,
        "commission_total": 0.0,
        "result_count": 0,
    }
    context.update(overrides)
    return context


PAGE_TEMPLATE = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f5f7fc">
  <title>The Click | Product Finder</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #17233b;
      --muted: #71809a;
      --line: #e5eaf2;
      --blue: #426cf5;
      --blue-dark: #3156d7;
      --pale: #edf2ff;
      --green: #159778;
      --surface: #ffffff;
      --canvas: #f5f7fc;
      --shadow: 0 12px 36px rgba(27, 46, 88, .07);
    }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      background: var(--canvas);
      color: var(--ink);
      font: 15px/1.5 Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
    }
    a { color: inherit; text-decoration: none; }
    .topbar {
      position: sticky; top: 0; z-index: 5;
      display: flex; align-items: center; gap: 34px;
      min-height: 76px; padding: 0 max(26px, calc((100vw - 1280px) / 2));
      border-bottom: 1px solid rgba(226, 232, 241, .9);
      background: rgba(255,255,255,.94); backdrop-filter: blur(14px);
    }
    .brand { display: flex; align-items: center; gap: 11px; flex: 0 0 auto; }
    .brand-mark {
      display: grid; width: 39px; height: 39px; place-items: center;
      border-radius: 13px; background: var(--blue); color: white;
      font-size: 15px; font-weight: 850; letter-spacing: -.06em;
      box-shadow: 0 6px 14px rgba(66,108,245,.25);
    }
    .brand-name { font-size: 15px; font-weight: 800; letter-spacing: -.035em; }
    .brand-sub { display: block; color: var(--muted); font-size: 10px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; }
    .nav { display: flex; align-items: center; gap: 27px; margin-left: auto; }
    .nav a { color: #64728a; font-size: 13px; font-weight: 650; transition: color .15s ease; }
    .nav a:hover, .nav a.active { color: var(--blue); }
    .top-pill {
      display: inline-flex; align-items: center; gap: 8px; padding: 8px 12px;
      border: 1px solid var(--line); border-radius: 999px;
      color: #576782; font-size: 12px; font-weight: 650; white-space: nowrap;
    }
    .dot { width: 7px; height: 7px; border-radius: 50%; background: #20b78f; }
    main { width: min(1280px, calc(100% - 52px)); margin: 0 auto; padding: 35px 0 70px; }
    .welcome { display: flex; align-items: flex-end; justify-content: space-between; gap: 20px; margin-bottom: 24px; }
    .eyebrow { color: var(--blue); font-size: 11px; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }
    h1 { margin: 5px 0 4px; font-size: clamp(26px, 3.2vw, 36px); line-height: 1.15; letter-spacing: -.055em; }
    .welcome p { max-width: 610px; margin: 9px 0 0; color: var(--muted); font-size: 14px; }
    .location { color: var(--muted); font-size: 12px; white-space: nowrap; }
    .search-panel, .stat-card, .results-panel, .how-panel {
      border: 1px solid var(--line); border-radius: 18px; background: var(--surface); box-shadow: var(--shadow);
    }
    .search-panel { padding: 22px 24px; }
    .search-title-row { display: flex; justify-content: space-between; align-items: center; gap: 18px; margin-bottom: 16px; }
    h2 { margin: 0; font-size: 17px; letter-spacing: -.025em; }
    .search-title-row p { margin: 3px 0 0; color: var(--muted); font-size: 12px; }
    .source-note { color: #64728a; font-size: 11px; font-weight: 650; white-space: nowrap; }
    .search-form { display: flex; align-items: center; gap: 12px; }
    .input-wrap { position: relative; flex: 1; }
    .search-icon { position: absolute; top: 15px; left: 16px; color: #8995a8; font-size: 17px; }
    .search-input {
      width: 100%; min-height: 67px; padding: 11px 15px 11px 45px;
      border: 1px solid #dfe5ef; border-radius: 11px; outline: none;
      color: var(--ink); background: #fbfcfe; font: inherit; font-size: 14px;
      line-height: 1.45; resize: vertical;
      transition: border-color .15s, box-shadow .15s;
    }
    .search-input:focus { border-color: #9db2ff; box-shadow: 0 0 0 4px rgba(66,108,245,.10); }
    .search-btn, .download-btn {
      display: inline-flex; justify-content: center; align-items: center; gap: 9px;
      min-height: 48px; padding: 0 21px; border: 0; border-radius: 11px;
      background: var(--blue); color: white; font: inherit; font-size: 13px; font-weight: 750;
      cursor: pointer; transition: background .15s, transform .15s; white-space: nowrap;
    }
    .search-btn:hover, .download-btn:hover { background: var(--blue-dark); transform: translateY(-1px); }
    .modes { display: flex; flex-wrap: wrap; align-items: center; gap: 9px; margin-top: 15px; }
    .mode-label { margin-right: 4px; color: var(--muted); font-size: 12px; font-weight: 650; }
    .mode-option { position: relative; }
    .mode-option input { position: absolute; width: 1px; height: 1px; opacity: 0; }
    .mode-option span {
      display: inline-flex; align-items: center; gap: 7px; padding: 7px 12px;
      border: 1px solid var(--line); border-radius: 999px; color: #65738b;
      font-size: 11px; font-weight: 700; cursor: pointer; transition: all .15s;
    }
    .mode-option input:checked + span { border-color: #bfd0ff; background: var(--pale); color: var(--blue-dark); }
    .mode-option input:focus-visible + span { outline: 3px solid rgba(66,108,245,.2); }
    .mode-bullet { width: 7px; height: 7px; border-radius: 50%; background: #21aa83; }
    .demo-bullet { background: #e6a438; }
    .alert {
      margin-top: 16px; padding: 12px 14px; border-radius: 11px;
      background: #f0f8f6; color: #247761; font-size: 12px; font-weight: 600;
    }
    .alert.warning { background: #fff7e8; color: #91651f; }
    .alert.error { background: #fff0ef; color: #b7443c; }
    .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; margin: 18px 0 26px; }
    .stat-card { display: flex; align-items: center; gap: 14px; padding: 17px 19px; box-shadow: none; }
    .stat-icon {
      display: grid; flex: 0 0 auto; width: 42px; height: 42px; place-items: center;
      border-radius: 13px; background: #eef2ff; color: var(--blue); font-size: 18px; font-weight: 800;
    }
    .stat-icon.green { background: #e9f8f3; color: var(--green); }
    .stat-icon.amber { background: #fff5e7; color: #d28a24; }
    .stat-label { color: var(--muted); font-size: 11px; font-weight: 650; }
    .stat-value { margin-top: 2px; font-size: 20px; font-weight: 800; letter-spacing: -.04em; }
    .section-heading { display: flex; justify-content: space-between; align-items: center; gap: 14px; margin: 0 0 13px; }
    .section-heading h2 { font-size: 19px; }
    .section-heading p { margin: 3px 0 0; color: var(--muted); font-size: 12px; }
    .results-meta { display: grid; justify-items: end; gap: 7px; }
    .result-count { padding: 6px 10px; border-radius: 999px; background: #edf1f8; color: #5c6b83; font-size: 11px; font-weight: 750; white-space: nowrap; }
    .amazon-search-link { color: var(--blue-dark); font-size: 11px; font-weight: 750; text-decoration: none; white-space: nowrap; }
    .amazon-search-link:hover { text-decoration: underline; }
    .results-panel { overflow: hidden; }
    .table-scroll { overflow-x: auto; }
    table { width: 100%; min-width: 1180px; border-collapse: collapse; text-align: left; }
    thead { background: #f8faff; }
    th { padding: 13px 14px; border-bottom: 1px solid var(--line); color: #73819a; font-size: 10px; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; white-space: nowrap; }
    td { padding: 13px 14px; border-bottom: 1px solid #edf0f5; color: #53627a; font-size: 12px; vertical-align: middle; }
    tbody tr:last-child td { border-bottom: 0; }
    tbody tr:hover { background: #fbfcff; }
    .product-cell { display: flex; align-items: flex-start; gap: 11px; min-width: 250px; color: var(--ink); font-weight: 700; }
    .product-thumb { width: 64px; height: 58px; flex: 0 0 auto; object-fit: cover; border: 1px solid var(--line); border-radius: 8px; background: #f1f5fb; }
    .product-info { display: grid; min-width: 0; gap: 4px; }
    .product-name { color: var(--ink); font-weight: 750; }
    a.product-name { text-decoration: none; }
    a.product-name:hover { color: var(--blue-dark); text-decoration: underline; }
    .product-description { max-width: 290px; color: var(--muted); font-size: 10px; font-weight: 450; line-height: 1.45; }
    .money { color: #33425c; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .commission { color: var(--green); font-weight: 700; }
    .total { color: var(--ink); font-weight: 800; }
    .rating { color: #a56a11; font-weight: 750; white-space: nowrap; }
    .retailer { max-width: 155px; color: #53627a; }
    .filename { max-width: 190px; color: #748199; font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 10px; overflow-wrap: anywhere; }
    .empty-state { padding: 46px 24px; text-align: center; }
    .empty-icon { display: grid; width: 52px; height: 52px; margin: 0 auto 13px; place-items: center; border-radius: 17px; background: #edf2ff; color: var(--blue); font-size: 21px; }
    .empty-state h3 { margin: 0; font-size: 16px; }
    .empty-state p { max-width: 460px; margin: 7px auto 0; color: var(--muted); font-size: 12px; }
    .results-footer { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 13px 16px; border-top: 1px solid var(--line); }
    .fine-print { color: var(--muted); font-size: 11px; }
    .download-btn { min-height: 38px; padding: 0 14px; border-radius: 9px; font-size: 11px; }
    .download-btn.disabled { background: #aab4c6; cursor: not-allowed; }
    .how-panel { display: grid; grid-template-columns: 1fr 1fr; gap: 25px; margin-top: 19px; padding: 19px 21px; box-shadow: none; }
    .how-panel h2 { font-size: 14px; }
    .how-panel p { margin: 5px 0 0; color: var(--muted); font-size: 11px; }
    .footer { margin-top: 22px; color: #8a96a9; font-size: 10px; text-align: center; }
    @media (max-width: 900px) {
      .topbar { gap: 20px; }
      .nav { gap: 17px; }
      .top-pill { display: none; }
      .stats { gap: 10px; }
      .stat-card { padding: 14px; }
    }
    @media (max-width: 650px) {
      .topbar { min-height: 67px; padding: 0 17px; flex-wrap: wrap; gap: 0 18px; }
      .brand { min-height: 65px; }
      .nav { order: 2; width: 100%; gap: 22px; margin: -4px 0 10px; overflow-x: auto; padding-bottom: 5px; }
      .nav a { font-size: 12px; white-space: nowrap; }
      main { width: calc(100% - 30px); padding-top: 25px; }
      .welcome { display: block; }
      .location { display: block; margin-top: 12px; }
      .search-panel { padding: 18px 15px; }
      .search-title-row { align-items: flex-start; }
      .source-note { display: none; }
      .search-form { align-items: stretch; flex-direction: column; }
      .search-input { min-height: 76px; }
      .search-icon { top: 16px; }
      .search-btn { width: 100%; }
      .stats { grid-template-columns: 1fr; }
      .stat-card { min-height: 72px; }
      .how-panel { grid-template-columns: 1fr; gap: 15px; }
      .results-footer { align-items: flex-start; flex-direction: column; }
      .download-btn { width: 100%; }
      .section-heading { align-items: flex-start; }
      .results-meta { justify-items: start; }
      .amazon-search-link { white-space: normal; }
      .table-scroll { overflow: visible; }
      table { display: block; min-width: 0; }
      thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }
      tbody { display: block; }
      tbody tr {
        display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 12px;
        padding: 9px 13px; border-bottom: 1px solid var(--line);
      }
      tbody tr:last-child { border-bottom: 0; }
      tbody td {
        display: flex; justify-content: space-between; align-items: flex-start; gap: 8px;
        width: 100%; min-width: 0; padding: 7px 0; border: 0; font-size: 11px;
      }
      tbody td::before {
        flex: 0 0 42%; color: var(--muted); content: attr(data-label);
        font-size: 9px; font-weight: 800; line-height: 1.35; overflow-wrap: anywhere;
      }
      tbody td:first-child { display: block; grid-column: 1 / -1; padding: 7px 0 12px; border-bottom: 1px solid var(--line); }
      tbody td:first-child::before { content: none; }
      .product-cell { min-width: 0; gap: 11px; }
      .product-thumb { width: 78px; height: 68px; }
      .product-description { max-width: none; }
      .retailer { max-width: none; text-align: right; }
      .filename { max-width: none; font-size: 9px; word-break: break-word; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <a class="brand" href="{{ url_for('index') }}" aria-label="The Click home">
      <span class="brand-mark">C.</span>
      <span class="brand-name">the click<span class="brand-sub">Product finder</span></span>
    </a>
    <nav class="nav" aria-label="Main navigation">
      <a class="active" href="#search">Search</a>
      <a href="#results">Products</a>
      <a href="#pricing">Commission</a>
      <a href="#export">Excel export</a>
    </nav>
    <span class="top-pill"><span class="dot"></span> Kigali City Tower</span>
  </header>

  <main>
    <section class="welcome">
      <div>
        <div class="eyebrow">The Click Ltd · Kigali</div>
        <h1>Find your next great product.</h1>
        <p>Compare Amazon listings, see the clear 10% service fee, and keep every result ready to export.</p>
      </div>
      <span class="location">Nyarugenge District &nbsp;·&nbsp; Kigali, Rwanda</span>
    </section>

    <section class="search-panel" id="search" aria-labelledby="search-title">
      <div class="search-title-row">
        <div>
          <h2 id="search-title">Search the marketplace</h2>
          <p>Describe the product and the features that matter for a more focused search.</p>
        </div>
        <span class="source-note">Amazon photos online · real stock photos offline</span>
      </div>
      <form class="search-form" method="post" action="{{ url_for('index') }}">
        <div class="input-wrap">
          <span class="search-icon" aria-hidden="true">⌕</span>
          <textarea class="search-input" name="query" maxlength="250" rows="2"
                    placeholder="Example: lightweight 14-inch laptop, 16GB RAM, 512GB SSD, under $800"
                    required aria-label="Product description">{{ query }}</textarea>
        </div>
        <button class="search-btn" type="submit"><span aria-hidden="true">⌕</span> Search products</button>
        <div class="modes" role="group" aria-label="Search mode">
          <span class="mode-label">Mode</span>
          <label class="mode-option">
            <input type="radio" name="mode" value="online" {% if mode == 'online' %}checked{% endif %}>
            <span><i class="mode-bullet"></i> Amazon online</span>
          </label>
          <label class="mode-option">
            <input type="radio" name="mode" value="offline" {% if mode == 'offline' %}checked{% endif %}>
            <span><i class="mode-bullet demo-bullet"></i> Offline demo</span>
          </label>
        </div>
      </form>
      {% if status %}<div class="alert {% if 'could not' in status|lower or 'not saved' in status|lower %}warning{% endif %}" role="status">{{ status }}</div>{% endif %}
      {% if error %}<div class="alert error" role="alert">{{ error }}</div>{% endif %}
    </section>

    <section class="stats" id="pricing" aria-label="Search summary">
      <article class="stat-card">
        <div class="stat-icon">▦</div>
        <div><div class="stat-label">Products found</div><div class="stat-value">{{ result_count }}</div></div>
      </article>
      <article class="stat-card">
        <div class="stat-icon green">↗</div>
        <div><div class="stat-label">Average product price</div><div class="stat-value">${{ "{:,.2f}".format(average_price) }}</div></div>
      </article>
      <article class="stat-card">
        <div class="stat-icon amber">10%</div>
        <div><div class="stat-label">Commission on results</div><div class="stat-value">${{ "{:,.2f}".format(commission_total) }}</div></div>
      </article>
    </section>

    <section id="results" aria-labelledby="results-title">
      <div class="section-heading">
        <div>
          <h2 id="results-title">Product results{% if query %} for “{{ query }}”{% endif %}</h2>
          <p>All prices in USD · The Click service fee is included in the total.</p>
        </div>
        <div class="results-meta">
          <span class="result-count">{{ result_count }} result{% if result_count != 1 %}s{% endif %}</span>
          {% if amazon_search_url %}
          <a class="amazon-search-link" href="{{ amazon_search_url }}" target="_blank" rel="noopener noreferrer">See all Amazon results ↗</a>
          {% endif %}
        </div>
      </div>
      <div class="results-panel">
        {% if rows %}
        <div class="table-scroll">
          <table>
            <thead><tr>
              <th>Product_Name</th><th>Product_Price</th><th>Commission_fee</th><th>Total_price</th>
              <th>global_rating</th><th>retailer_name</th><th>Retailer_email</th><th>Product_picture_name</th>
            </tr></thead>
            <tbody>
              {% for row in rows %}
              <tr>
                <td><div class="product-cell">
                  {% if row.Product_picture_name != 'N/A' %}
                    <img class="product-thumb" src="{{ url_for('product_image', filename=row.Product_picture_name) }}" alt="{{ row.Product_Name }}">
                  {% else %}<span class="product-thumb"></span>{% endif %}
                  <span class="product-info">
                    {% if row.Product_URL %}
                    <a class="product-name" href="{{ row.Product_URL }}" target="_blank" rel="noopener noreferrer">{{ row.Product_Name }}</a>
                    {% else %}
                    <span class="product-name">{{ row.Product_Name }}</span>
                    {% endif %}
                    <small class="product-description">{{ row.Product_Description }}</small>
                  </span>
                </div></td>
                <td class="money" data-label="Product_Price">${{ "{:,.2f}".format(row.Product_Price) }}</td>
                <td class="money commission" data-label="Commission_fee">${{ "{:,.2f}".format(row.Commission_fee) }}</td>
                <td class="money total" data-label="Total_price">${{ "{:,.2f}".format(row.Total_price) }}</td>
                <td class="rating" data-label="global_rating">{% if row.global_rating != 'N/A' %}★ {% endif %}{{ row.global_rating }}</td>
                <td class="retailer" data-label="retailer_name">{{ row.retailer_name }}</td>
                <td data-label="Retailer_email">{{ row.Retailer_email }}</td>
                <td class="filename" data-label="Product_picture_name">{{ row.Product_picture_name }}</td>
              </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
        {% else %}
        <div class="empty-state">
          <div class="empty-icon">⌕</div>
          <h3>{% if query %}No matching products found{% else %}Your product search starts here{% endif %}</h3>
          <p>{% if query %}Try another search term, open the Amazon results link, or use Offline demo for a supported category.{% else %}Describe the product you need. Amazon is searched first, with alternate catalogs used when available.{% endif %}</p>
        </div>
        {% endif %}
        <div class="results-footer" id="export">
          <span class="fine-print">
            {% if project_saved %}Excel workbook is ready.{% else %}Run a search to create the Excel workbook.{% endif %}
            {% if desktop_saved %} A copy was saved to your Desktop.{% endif %}
          </span>
          {% if project_saved %}
            <a class="download-btn" href="{{ url_for('download_excel') }}">↓ &nbsp; Download Excel workbook</a>
          {% else %}
            <span class="download-btn disabled" aria-disabled="true">↓ &nbsp; Excel available after search</span>
          {% endif %}
        </div>
      </div>
    </section>

    <section class="how-panel" aria-label="About the results">
      <div>
        <h2>Transparent pricing</h2>
        <p>Commission_fee is 10% of Product_Price. Total_price is Product_Price plus that fee, rounded to two decimal places.</p>
      </div>
      <div>
        <h2>Online and offline, clearly labeled</h2>
        <p>Amazon is searched first. If it is unavailable, public alternate catalogs are checked where supported and the provider is shown in Retailer_Name. Alternate catalog prices may not be live retailer offers. Offline demo uses real category photos as illustrations.</p>
      </div>
    </section>
    <footer class="footer">The Click Ltd · Kigali City Tower · Product information and ratings are provided for comparison.</footer>
  </main>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(
        PAGE_TEMPLATE,
        **_empty_page_context(
            error=(
                "The Excel workbook has not been generated yet."
                if request.args.get("download_missing")
                else ""
            )
        ),
    )


@app.post("/")
def search():
    query = request.form.get("query", "").strip()[:250]
    mode = request.form.get("mode", "online")
    if mode not in {"online", "offline"}:
        mode = "online"
    if not query:
        return render_template_string(
            PAGE_TEMPLATE,
            **_empty_page_context(mode=mode, error="Enter a product name before searching."),
        )

    status = ""
    error = ""
    source = "demo" if mode == "offline" else "amazon"
    search_query, corrections = _correct_known_category_typos(query)
    amazon_search_url = f"{AMAZON_BASE_URL}/s?k={quote_plus(search_query)}"
    products: list[dict[str, Any]]
    if mode == "offline":
        products = _offline_products(search_query)
        status = "Offline demo catalog selected. Sample offers and real illustrative product photos are shown."
        if corrections:
            status += " Interpreted " + ", ".join(
                f"'{original}' as '{corrected}'"
                for original, corrected in corrections
            ) + "."
    else:
        try:
            products = _search_amazon(search_query)
            status = (
                f"Found {len(products)} Amazon listing(s) on the first results page. "
                "Product images are downloaded when available."
            )
            if corrections:
                status += " Corrected likely typo(s): " + ", ".join(
                    f"'{original}' to '{corrected}'"
                    for original, corrected in corrections
                ) + "."
        except (requests.RequestException, AmazonSearchError, ValueError) as amazon_error:
            logger.warning("Amazon search failed for %r: %s", query, amazon_error)
            products, source = _search_alternate_catalogs(search_query)
            if products and source == "dummyjson":
                status = (
                    "Amazon was unavailable; results are from the DummyJSON sample product catalog. "
                    "Its prices are sample data, not live retailer offers."
                )
            elif products and source == "books":
                status = (
                    "Amazon was unavailable; book results are from the Books to Scrape sample catalog. "
                    "GBP prices were converted to USD using the latest available exchange rate; "
                    "these are not live retailer offers."
                )
            if not products:
                products = _offline_products(search_query)
                source = "demo"
            if products and source != "demo" and corrections:
                status += " Interpreted " + ", ".join(
                    f"'{original}' as '{corrected}'"
                    for original, corrected in corrections
                ) + "."
            if products and source == "demo":
                status = (
                    "Amazon and alternate catalogs had no usable results; matching offline demo "
                    "samples are shown. These are illustrative, not live offers."
                )
                if corrections:
                    status += " Interpreted " + ", ".join(
                        f"'{original}' as '{corrected}'"
                        for original, corrected in corrections
                    ) + "."
            elif not products:
                error = (
                    "Amazon and the alternate catalogs could not find this search. "
                    "Use the Amazon results link to check live listings, or retry later."
                )

    export_rows = _make_records(products, source)
    rows = [
        {
            **record,
            "Product_URL": str(product.get("listing_url") or ""),
            "Product_Description": str(
                product.get("description")
                or "Open the retailer listing for the full product description and specifications."
            ),
        }
        for product, record in zip(products, export_rows)
    ]
    if export_rows:
        project_saved, desktop_saved = _save_exports(export_rows)
    else:
        project_saved = PROJECT_EXCEL.is_file()
        desktop_saved = Path(DESKTOP_EXCEL).is_file()
        status = (status + " " if status else "") + (
            "No product records were found; existing workbook copies were left unchanged."
            if project_saved or desktop_saved
            else "No product records were found, so no workbook was created."
        )
    if not project_saved:
        status = (status + " " if status else "") + "The project Excel workbook could not be saved."
    if not desktop_saved:
        status = (status + " " if status else "") + "The Desktop Excel copy could not be saved."

    average_price = (
        sum(float(row["Product_Price"]) for row in rows) / len(rows) if rows else 0.0
    )
    commission_total = sum(float(row["Commission_fee"]) for row in rows)
    return render_template_string(
        PAGE_TEMPLATE,
        **_empty_page_context(
            query=query,
            amazon_search_url=amazon_search_url,
            mode=mode,
            rows=rows,
            status=status,
            error=error,
            project_saved=project_saved,
            desktop_saved=desktop_saved,
            average_price=average_price,
            commission_total=commission_total,
            result_count=len(rows),
        ),
    )


@app.get("/images/<path:filename>")
def product_image(filename: str):
    return send_from_directory(IMAGE_DIR, filename)


@app.get("/download")
def download_excel():
    if not PROJECT_EXCEL.is_file():
        return redirect(url_for("index", download_missing=1))
    return send_from_directory(
        APP_DIR,
        PROJECT_EXCEL.name,
        as_attachment=True,
        download_name=PROJECT_EXCEL.name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    app.run(host="127.0.0.1", port=5000, debug=False)
