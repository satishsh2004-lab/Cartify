
import os
import re
import json
import csv
import time
import urllib.request
import urllib.parse
import urllib.error

import django
from django.core.files.base import ContentFile

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from products.models import Product

API_URL = "https://api.openverse.org/v1/images/"

USER_AGENT = "CartifyImageImporter/1.0 (local development)"

# First test 10 products. Change to None to process all remaining products.
TEST_LIMIT = None

# Keep the already-approved mouse image unchanged.
EXCLUDED_PRODUCTS = ["Wireless Mouse"]

ALLOWED_LICENSES = {"cc0", "by", "by-sa"}

ATTRIBUTION_FILE = "image_attributions.csv"


def normalize(text):
    text = str(text).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return set(text.split())


def search_openverse(product):
    product_name = product.name

    params = {
        "q": product_name,
        "page_size": 20,
        "page": 1
    }

    url = API_URL + "?" + urllib.parse.urlencode(params)

    for attempt in range(4):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": USER_AGENT}
            )

            with urllib.request.urlopen(
                request, timeout=40
            ) as response:
                data = json.loads(
                    response.read().decode("utf-8")
                )

            results = data.get("results", [])

            product_words = normalize(product_name)
            product_words -= {"model", "version", "new"}

            candidates = []

            for item in results:
                license_name = str(
                    item.get("license", "")
                ).lower()

                if license_name not in ALLOWED_LICENSES:
                    continue

                title = item.get("title", "") or ""

                tags = item.get("tags", [])
                tag_text = " ".join(
                    str(tag.get("name", ""))
                    if isinstance(tag, dict)
                    else str(tag)
                    for tag in tags
                )

                searchable_text = normalize(
                    title + " " + tag_text
                )

                if not product_words:
                    continue

                matches = product_words.intersection(
                    searchable_text
                )

                score = len(matches) / len(product_words)

                # Reject weakly matching results.
                if score < 0.5:
                    continue

                image_url = item.get("url")

                if not image_url:
                    continue

                # Skip Wikimedia because it is rate-limiting downloads
                host = urllib.parse.urlparse(image_url).netloc.lower()

                if "wikimedia.org" in host:
                    continue

                if not image_url:
                    continue

                candidates.append({
                    "score": score,
                    "title": title,
                    "url": image_url,
                    "creator": item.get("creator", ""),
                    "license": license_name.upper(),
                    "source": item.get(
                        "foreign_landing_url", ""
                    )
                })

            if not candidates:
                return None

            candidates.sort(
                key=lambda item: item["score"],
                reverse=True
            )

            return candidates[0]

        except urllib.error.HTTPError as error:
            if error.code == 429 or error.code >= 500:
                wait = 10 * (attempt + 1)
                print(f"Server busy. Retrying in {wait} seconds...")
                time.sleep(wait)
            else:
                print("Search HTTP error:", error)
                return None

        except Exception as error:
            print("Search error:", error)
            time.sleep(5)

    return None


def download_image(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT}
    )

    with urllib.request.urlopen(
    request, timeout=60
) as response:
        content_type = response.headers.get(
            "Content-Type", ""
        ).split(";")[0].lower()

        image_data = response.read(
            8 * 1024 * 1024 + 1
        )

    if len(image_data) > 8 * 1024 * 1024:
        return None

    formats = {
        "image/jpeg": (".jpg", b"\xff\xd8\xff"),
        "image/png": (".png", b"\x89PNG"),
        "image/webp": (".webp", b"RIFF")
    }

    format_info = formats.get(content_type)

    if not format_info:
        return None

    extension, signature = format_info

    if not image_data.startswith(signature):
        return None

    if extension == ".webp" and image_data[8:12] != b"WEBP":
        return None

    return image_data, extension


def import_images():
    products = Product.objects.all().order_by("id")

    products = products.exclude(
        name__in=EXCLUDED_PRODUCTS
    )

    if TEST_LIMIT is not None:
        products = products[:TEST_LIMIT]

    saved = 0
    failed = 0
    attributions = []

    total = products.count()

    print(f"\nProducts to process: {total}")

    for index, product in enumerate(products, start=1):
        print(
            f"\n[{index}/{total}] Searching: {product.name}"
        )

        try:
            result = search_openverse(product)

            if not result:
                print("No suitable matching image found")
                failed += 1
                time.sleep(2)
                continue

            print("Candidate:", result["title"])
            print("License:", result["license"])

            downloaded = download_image(result["url"])

            if not downloaded:
                print("Image download or validation failed")
                failed += 1
                time.sleep(2)
                continue

            image_data, extension = downloaded

            old_image = (
                product.image.name
                if product.image else None
            )

            new_name = (
                f"product_{product.id}_openverse{extension}"
            )

            # Save the new image first.
            product.image.save(
                new_name,
                ContentFile(image_data),
                save=True
            )

            # Remove old image only after successful replacement.
            if old_image and old_image != product.image.name:
                product.image.storage.delete(old_image)

            attributions.append([
                product.name,
                result["title"],
                result["creator"],
                result["license"],
                result["source"],
                result["url"]
            ])

            saved += 1
            print("Image updated successfully!")

        except Exception as error:
            print("Error:", error)
            failed += 1

        # Reduce the chance of API rate limiting.
        time.sleep(3)

    if attributions:
        with open(
            ATTRIBUTION_FILE,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.writer(file)

            writer.writerow([
                "Product",
                "Image Title",
                "Creator",
                "License",
                "Source Page",
                "Image URL"
            ])

            writer.writerows(attributions)

    print("\n========== IMAGE IMPORT SUMMARY ==========")
    print("Images saved:", saved)
    print("Failed:", failed)
    print("Processed:", total)
    print("==========================================")


if __name__ == "__main__":
    import_images()
