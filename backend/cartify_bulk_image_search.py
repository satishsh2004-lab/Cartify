"""Create a review gallery of Openverse image candidates for Cartify products.

This script DOES NOT modify Django products or replace existing images.
Run from the Cartify backend folder:
    venv\\Scripts\\activate
    python cartify_bulk_image_search.py
"""
import os
import sys
import csv
import json
import time
import html
import urllib.parse
import urllib.request
from pathlib import Path

# Django setup
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from products.models import Product

# Keep these six manually replaced images untouched.
SKIP_PRODUCT_IDS = {2, 3, 56, 57, 113, 159}
RESULTS_PER_PRODUCT = 5
REQUEST_DELAY_SECONDS = 0.8
OUTPUT_DIR = BASE_DIR / "cartify_image_review"
THUMB_DIR = OUTPUT_DIR / "thumbnails"


def request_json(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "CartifyProductImageReview/1.0 (personal project)"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def download_thumbnail(url, destination):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "CartifyProductImageReview/1.0 (personal project)"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        data = response.read()
    destination.write_bytes(data)


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    THUMB_DIR.mkdir(exist_ok=True)

    products = list(Product.objects.exclude(id__in=SKIP_PRODUCT_IDS).order_by("id"))
    print(f"Products to search: {len(products)}")
    print(f"Protected product IDs (will not be changed): {sorted(SKIP_PRODUCT_IDS)}")

    csv_path = OUTPUT_DIR / "image_candidates.csv"
    html_path = OUTPUT_DIR / "review_images.html"
    rows = []
    sections = []

    for index, product in enumerate(products, start=1):
        query = f"{product.name} product photo"
        params = urllib.parse.urlencode({
            "q": query,
            "page_size": RESULTS_PER_PRODUCT,
            "license_type": "commercial",
            "filter_dead": "true",
            "mature": "false",
            "extension": "jpg,jpeg,png,webp",
        })
        api_url = "https://api.openverse.org/v1/images/?" + params
        print(f"[{index}/{len(products)}] Searching: {product.name}")

        try:
            payload = request_json(api_url)
            results = payload.get("results", [])
        except Exception as exc:
            print(f"  Search failed: {exc}")
            results = []

        cards = []
        for candidate_no, item in enumerate(results, start=1):
            image_id = item.get("id") or f"{product.id}_{candidate_no}"
            thumb_url = item.get("thumbnail") or item.get("url")
            image_url = item.get("url", "")
            landing_url = item.get("foreign_landing_url", "")
            filename = f"p{product.id}_candidate{candidate_no}.jpg"
            local_thumb = THUMB_DIR / filename
            local_rel = f"thumbnails/{filename}"
            downloaded = False
            if thumb_url:
                try:
                    download_thumbnail(thumb_url, local_thumb)
                    downloaded = True
                except Exception as exc:
                    print(f"  Thumbnail failed ({candidate_no}): {exc}")

            record = {
                "product_id": product.id,
                "product_name": product.name,
                "category": str(product.category) if getattr(product, "category_id", None) else "",
                "candidate_number": candidate_no,
                "title": item.get("title", ""),
                "creator": item.get("creator", ""),
                "license": item.get("license", ""),
                "license_version": item.get("license_version", ""),
                "license_url": item.get("license_url", ""),
                "attribution": item.get("attribution", ""),
                "image_url": image_url,
                "source_page": landing_url,
                "thumbnail_file": local_rel if downloaded else "",
            }
            rows.append(record)

            if downloaded:
                image_markup = f'<img src="{html.escape(local_rel)}" alt="Candidate {candidate_no}">'
            else:
                image_markup = '<div class="no-image">Preview unavailable</div>'
            title = html.escape(item.get("title") or "Untitled")
            creator = html.escape(item.get("creator") or "Unknown creator")
            license_name = html.escape(item.get("license") or "Unknown license")
            source_link = html.escape(landing_url, quote=True)
            cards.append(f'''<article class="candidate">
                {image_markup}
                <div class="meta"><b>Option {candidate_no}: {title}</b><br>
                Creator: {creator}<br>License: {license_name}<br>
                <a href="{source_link}" target="_blank" rel="noopener">Open source page</a></div>
            </article>''')

        if not cards:
            cards.append('<p class="empty">No candidates returned. This product needs a manual search.</p>')

        sections.append(f'''<section class="product">
            <h2>Product ID {product.id}: {html.escape(product.name)}</h2>
            <p class="category">Category: {html.escape(str(product.category) if getattr(product, "category_id", None) else "Uncategorized")}</p>
            <div class="candidates">{''.join(cards)}</div>
        </section>''')
        time.sleep(REQUEST_DELAY_SECONDS)

    fieldnames = [
        "product_id", "product_name", "category", "candidate_number", "title",
        "creator", "license", "license_version", "license_url", "attribution",
        "image_url", "source_page", "thumbnail_file"
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    page = '''<!doctype html><html><head><meta charset="utf-8"><title>Cartify image review</title>
    <style>
    body{font-family:Arial,sans-serif;margin:24px;background:#f6f7fb;color:#222}
    h1{margin-bottom:6px}.intro{color:#555;margin-bottom:24px}
    .product{background:#fff;padding:18px;margin:18px 0;border-radius:10px;box-shadow:0 1px 5px #ddd}
    .category{color:#666;margin-top:-8px}.candidates{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px}
    .candidate{border:1px solid #ddd;border-radius:8px;overflow:hidden;background:#fff}
    .candidate img{width:100%;height:160px;object-fit:contain;background:#f0f0f0}
    .meta{font-size:13px;line-height:1.5;padding:10px;overflow-wrap:anywhere}.meta a{color:#155eef}
    .no-image{height:160px;display:grid;place-items:center;background:#eee;color:#777}
    .empty{color:#a33}
    </style></head><body>
    <h1>Cartify – Product image review</h1>
    <p class="intro">Preview only. No product records or existing images have been changed. Check the source page and license before approving an image.</p>
    ''' + "\n".join(sections) + "</body></html>"
    html_path.write_text(page, encoding="utf-8")

    print("\nFinished. No Django data or product images were changed.")
    print(f"Open this file in your browser: {html_path}")
    print(f"Candidate details CSV: {csv_path}")
    print(f"Candidates found: {len(rows)}")


if __name__ == "__main__":
    main()
