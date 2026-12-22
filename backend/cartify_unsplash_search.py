"""
Cartify Unsplash image review search
------------------------------------
Searches Unsplash for product photo candidates and creates a local HTML gallery.
This script DOES NOT change Django product records or local product images.

Run from the backend folder:
    venv\Scripts\activate
    python cartify_unsplash_search.py

Each run searches up to 40 new products to stay below the Unsplash Demo
limit of 50 requests/hour. Progress and previous results are saved so the
next run continues where the previous run stopped.
"""

import csv
import html
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "cartify_unsplash_review"
THUMBNAIL_DIR = OUTPUT_DIR / "thumbnails"  # reserved for optional local notes; images are hotlinked
STATE_FILE = OUTPUT_DIR / "search_state.json"
CSV_FILE = OUTPUT_DIR / "unsplash_candidates.csv"
HTML_FILE = OUTPUT_DIR / "review_images.html"

PROTECTED_PRODUCT_IDS = {2, 3, 56, 57, 113, 159}
MAX_PRODUCTS_PER_RUN = 40
RESULTS_PER_PRODUCT = 5
REQUEST_DELAY_SECONDS = 1.2
API_URL = "https://api.unsplash.com/search/photos"

load_dotenv(BASE_DIR / ".env")
ACCESS_KEY = os.getenv("UNSPLASH_ACCESS_KEY", "").strip()

if not ACCESS_KEY:
    print("ERROR: UNSPLASH_ACCESS_KEY was not found in backend\\.env")
    sys.exit(1)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
try:
    import django
    django.setup()
    from products.models import Product
except Exception as exc:
    print("ERROR: Could not load Django products.")
    print(exc)
    sys.exit(1)


def load_state():
    OUTPUT_DIR.mkdir(exist_ok=True)
    THUMBNAIL_DIR.mkdir(exist_ok=True)
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            print("Warning: search_state.json could not be read; starting a fresh search.")
    return {"processed_product_ids": [], "products": {}}


def save_state(state):
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def make_query(product):
    category_name = clean_text(product.category.name) if product.category else ""
    # Keep the product name exact and add product-photo context.
    parts = [clean_text(product.name)]
    if category_name and category_name.lower() not in product.name.lower():
        parts.append(category_name)
    parts.append("product")
    return " ".join(parts)


def search_unsplash(query):
    params = {
        "query": query,
        "per_page": RESULTS_PER_PRODUCT,
        "content_filter": "high",
        "orientation": "squarish",
    }
    url = API_URL + "?" + urlencode(params)
    request = Request(
        url,
        headers={
            "Authorization": f"Client-ID {ACCESS_KEY}",
            "Accept-Version": "v1",
            "User-Agent": "CartifyProductImageReview/1.0",
        },
    )
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def candidate_record(photo, product, query, rank):
    user = photo.get("user") or {}
    urls = photo.get("urls") or {}
    links = photo.get("links") or {}
    user_links = user.get("links") or {}

    # Add Unsplash referral parameters to attribution links.
    photographer_url = user_links.get("html", "")
    photo_page = links.get("html", "")
    if photographer_url:
        photographer_url += ("&" if "?" in photographer_url else "?") + "utm_source=Cartify&utm_medium=referral"
    if photo_page:
        photo_page += ("&" if "?" in photo_page else "?") + "utm_source=Cartify&utm_medium=referral"

    return {
        "product_id": product.id,
        "product_name": product.name,
        "category": clean_text(product.category.name) if product.category else "",
        "search_query": query,
        "candidate_number": rank,
        "photo_id": photo.get("id", ""),
        "description": clean_text(photo.get("alt_description") or photo.get("description") or ""),
        "image_url": urls.get("regular") or urls.get("small") or "",
        "preview_url": urls.get("small") or urls.get("thumb") or "",
        "photographer_name": clean_text(user.get("name", "")),
        "photographer_username": clean_text(user.get("username", "")),
        "photographer_url": photographer_url,
        "photo_page_url": photo_page,
        "download_location": links.get("download_location", ""),
        "width": photo.get("width", ""),
        "height": photo.get("height", ""),
        "likes": photo.get("likes", ""),
    }


def write_csv(state):
    rows = []
    for product_data in state["products"].values():
        rows.extend(product_data.get("candidates", []))

    fieldnames = [
        "product_id", "product_name", "category", "search_query",
        "candidate_number", "photo_id", "description", "image_url",
        "preview_url", "photographer_name", "photographer_username",
        "photographer_url", "photo_page_url", "download_location",
        "width", "height", "likes",
    ]
    with CSV_FILE.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_html(state):
    sections = []
    product_items = sorted(
        state["products"].values(),
        key=lambda item: (str(item.get("product_name", "")).lower(), int(item.get("product_id", 0)))
    )

    for item in product_items:
        cards = []
        candidates = item.get("candidates", [])
        if not candidates:
            cards.append('<p class="empty">No candidates returned for this product.</p>')
        for candidate in candidates:
            preview = html.escape(candidate.get("preview_url", ""), quote=True)
            image_url = html.escape(candidate.get("image_url", ""), quote=True)
            photo_page = html.escape(candidate.get("photo_page_url", ""), quote=True)
            photographer_url = html.escape(candidate.get("photographer_url", ""), quote=True)
            description = html.escape(candidate.get("description") or "No description supplied")
            photographer = html.escape(candidate.get("photographer_name") or "Unknown photographer")
            username = html.escape(candidate.get("photographer_username", ""))
            number = candidate.get("candidate_number", "")
            if preview:
                image_html = f'<a href="{photo_page}" target="_blank" rel="noopener"><img src="{preview}" alt="{description}" loading="lazy"></a>'
            else:
                image_html = '<div class="no-image">Preview unavailable</div>'
            attribution = f'<a href="{photographer_url}" target="_blank" rel="noopener">{photographer}</a>'
            if username:
                attribution += f' <span class="muted">(@{username})</span>'
            cards.append(f"""
              <article class="candidate">
                {image_html}
                <div class="candidate-body">
                  <strong>Candidate {number}</strong>
                  <p>{description}</p>
                  <p class="credit">Photo by {attribution} on <a href="https://unsplash.com/?utm_source=Cartify&utm_medium=referral" target="_blank" rel="noopener">Unsplash</a></p>
                  <a class="source" href="{photo_page}" target="_blank" rel="noopener">Open photo source</a>
                </div>
              </article>
            """)

        sections.append(f"""
          <section class="product">
            <div class="product-heading">
              <div><h2>{html.escape(item.get("product_name", ""))}</h2>
              <p>Product ID: {item.get("product_id")} · Category: {html.escape(item.get("category", ""))}</p>
              <p class="query">Search: {html.escape(item.get("search_query", ""))}</p></div>
              <span class="count">{len(candidates)} candidates</span>
            </div>
            <div class="candidate-grid">{''.join(cards)}</div>
          </section>
        """)

    total_products = len(product_items)
    total_candidates = sum(len(item.get("candidates", [])) for item in product_items)
    protected = ", ".join(str(i) for i in sorted(PROTECTED_PRODUCT_IDS))
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cartify — Unsplash Image Review</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f7fb;color:#182230;font:15px Arial,sans-serif}}
header{{background:#172554;color:white;padding:24px 5%}}header h1{{margin:0 0 8px}}header p{{margin:5px 0;color:#dbeafe}}
main{{max-width:1450px;margin:24px auto;padding:0 20px}}
.notice{{background:#fff;border:1px solid #dbe3ef;border-radius:10px;padding:15px;margin-bottom:20px;line-height:1.6}}
.product{{background:white;border:1px solid #e1e7ef;border-radius:12px;padding:18px;margin:18px 0}}
.product-heading{{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;flex-wrap:wrap}}
h2{{margin:0 0 6px;font-size:21px}}.product-heading p{{margin:4px 0;color:#64748b}}
.query{{font-size:13px}}.count{{background:#eef2ff;color:#3730a3;padding:6px 10px;border-radius:20px;font-size:13px}}
.candidate-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px;margin-top:16px}}
.candidate{{border:1px solid #e2e8f0;border-radius:9px;overflow:hidden;background:#fff}}
.candidate img{{width:100%;height:190px;object-fit:cover;display:block;background:#f1f5f9}}
.candidate-body{{padding:11px}}.candidate-body p{{margin:8px 0;line-height:1.4;font-size:13px}}
.credit{{color:#475569}}a{{color:#2563eb}}.source{{font-weight:600;font-size:13px}}
.muted,.empty{{color:#64748b}}.no-image{{height:190px;display:grid;place-items:center;background:#e2e8f0;color:#475569}}
footer{{text-align:center;color:#64748b;padding:30px}}
@media(max-width:600px){{main{{padding:0 10px}}.candidate-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}.candidate img{{height:145px}}}}
</style></head>
<body>
<header><h1>Cartify — Unsplash Image Review</h1>
<p>{total_products} products searched · {total_candidates} image candidates</p>
<p>Review-only gallery — no product images or database records were changed.</p></header>
<main>
<div class="notice"><strong>Review carefully:</strong> Unsplash search results can still be unrelated. Only select photos that clearly show the exact product.
<br>Protected product IDs skipped: {protected}.
<br>Images are previewed directly from Unsplash. Photographer and source links are provided for attribution.</div>
{''.join(sections)}
</main><footer>Cartify image review · Unsplash API</footer>
</body></html>"""
    HTML_FILE.write_text(page, encoding="utf-8")


def main():
    state = load_state()
    processed = set(state.get("processed_product_ids", []))
    products = list(
        Product.objects.select_related("category").exclude(
            id__in=PROTECTED_PRODUCT_IDS
        ).order_by("id")
    )
    pending = [p for p in products if p.id not in processed]

    print(f"Products eligible for search: {len(products)}")
    print(f"Already searched: {len(processed)}")
    print(f"Remaining: {len(pending)}")

    if not pending:
        write_csv(state)
        write_html(state)
        print("All eligible products have already been searched.")
        print(f"Review gallery: {HTML_FILE}")
        return

    batch = pending[:MAX_PRODUCTS_PER_RUN]
    print(f"This run will search {len(batch)} products (maximum {MAX_PRODUCTS_PER_RUN}).")
    print(f"Protected product IDs skipped: {sorted(PROTECTED_PRODUCT_IDS)}")

    for index, product in enumerate(batch, start=1):
        query = make_query(product)
        print(f"[{index}/{len(batch)}] Searching product {product.id}: {product.name}")
        try:
            response = search_unsplash(query)
            photos = response.get("results", [])
            candidates = [
                candidate_record(photo, product, query, rank)
                for rank, photo in enumerate(photos, start=1)
            ]
            state["products"][str(product.id)] = {
                "product_id": product.id,
                "product_name": product.name,
                "category": clean_text(product.category.name) if product.category else "",
                "search_query": query,
                "candidates": candidates,
            }
            processed.add(product.id)
            state["processed_product_ids"] = sorted(processed)
            save_state(state)
            print(f"    Found {len(candidates)} candidates.")
        except HTTPError as exc:
            if exc.code == 429:
                print("    Unsplash rate limit reached. Progress has been saved.")
                print("    Wait until the hourly limit resets, then run this script again.")
                break
            print(f"    HTTP error {exc.code}: {exc.reason}. This product will be retried next run.")
            break
        except (URLError, TimeoutError) as exc:
            print(f"    Network error: {exc}. This product will be retried next run.")
            break
        except Exception as exc:
            print(f"    Search failed: {exc}. This product will be retried next run.")
            break
        time.sleep(REQUEST_DELAY_SECONDS)

    save_state(state)
    write_csv(state)
    write_html(state)

    remaining = len([p for p in products if p.id not in processed])
    print("\nSearch batch finished.")
    print(f"Products searched so far: {len(processed)}")
    print(f"Products remaining: {remaining}")
    print(f"Candidates CSV: {CSV_FILE}")
    print(f"Review gallery: {HTML_FILE}")
    print("No Django product records or existing product images were changed.")


if __name__ == "__main__":
    main()
