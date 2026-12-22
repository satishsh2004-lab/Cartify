
import os
import django
import urllib.request
import urllib.parse
import json
import time
import csv
from pathlib import Path
from django.core.files.base import ContentFile
from openpyxl import load_workbook

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from products.models import Product, Category

EXCEL_FILE = "cartify_500_products_unique_image_urls.xlsx"

# First test only 10 products.
# Change to None after checking the test results.
TEST_LIMIT = 10

API_URL = "https://commons.wikimedia.org/w/api.php"

USER_AGENT = "CartifyImageImporter/1.0 (local development)"

ATTRIBUTION_FILE = "image_attributions.csv"


def search_commons_image(product_name):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": product_name + " product",
        "gsrnamespace": 6,
        "gsrlimit": 10,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime",
        "iiurlwidth": 600
    }

    url = API_URL + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    pages = data.get("query", {}).get("pages", {})

    for page in pages.values():
        image_info = page.get("imageinfo", [])

        if not image_info:
            continue

        info = image_info[0]
        metadata = info.get("extmetadata", {})

        image_url = info.get("thumburl") or info.get("url")
        mime = info.get("thumbmime") or info.get("mime", "")

        license_name = metadata.get(
            "LicenseShortName", {}
        ).get("value", "")

        artist = metadata.get("Artist", {}).get("value", "")
        description_url = metadata.get(
            "Description",
            {}
        ).get("value", "")

        if not image_url or not mime.startswith("image/"):
            continue

        if not license_name:
            continue

        return {
            "url": image_url,
            "title": page.get("title", ""),
            "license": license_name,
            "artist": artist,
            "source": description_url
        }

    return None


def download_image(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        content_type = response.headers.get(
            "Content-Type", ""
        ).split(";")[0].lower()

        image_data = response.read(8 * 1024 * 1024 + 1)

    if len(image_data) > 8 * 1024 * 1024:
        return None

    extensions = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp"
    }

    extension = extensions.get(content_type)

    if not extension:
        return None

    # Basic file signature validation
    valid = (
        (extension == ".jpg" and image_data.startswith(b"\xff\xd8\xff"))
        or (extension == ".png" and image_data.startswith(b"\x89PNG"))
        or (extension == ".webp" and image_data.startswith(b"RIFF"))
    )

    if not valid:
        return None

    return image_data, extension


def import_images():
    workbook = load_workbook(EXCEL_FILE, data_only=True)
    sheet = workbook.active

    headers = [
        str(cell.value).strip().lower()
        if cell.value is not None else ""
        for cell in sheet[1]
    ]

    created = 0
    failed = 0
    processed = 0
    attributions = []

    for row_number, row in enumerate(
        sheet.iter_rows(min_row=2, values_only=True),
        start=2
    ):
        if TEST_LIMIT is not None and processed >= TEST_LIMIT:
            break

        try:
            data = dict(zip(headers, row))

            name = str(data["name"]).strip()
            category_name = str(data["category"]).strip()

            if category_name.lower() == "clothing":
                category_name = "Fashion"

            category = Category.objects.filter(
                name__iexact=category_name
            ).first()

            if not category:
                print(f"Row {row_number}: Category not found")
                failed += 1
                processed += 1
                continue

            product = Product.objects.filter(
                name__iexact=name,
                category=category
            ).first()

            if not product:
                print(f"Row {row_number}: Product not found")
                failed += 1
                processed += 1
                continue

            print(f"\nSearching image: {name}")

            result = search_commons_image(name)

            if not result:
                print("No suitable licensed image found")
                failed += 1
                processed += 1
                time.sleep(2)
                continue

            downloaded = download_image(result["url"])

            if not downloaded:
                print("Image download or validation failed")
                failed += 1
                processed += 1
                time.sleep(2)
                continue

            image_data, extension = downloaded

            old_image_name = product.image.name if product.image else None

            new_name = f"product_{product.id}_commons{extension}"

            # Save the new image first
            product.image.save(
                new_name,
                ContentFile(image_data),
                save=True
            )

            # Delete old image only after new image is saved
            if old_image_name and old_image_name != product.image.name:
                from django.core.files.storage import default_storage
                default_storage.delete(old_image_name)

            attributions.append([
                name,
                result["title"],
                result["artist"],
                result["license"],
                result["source"],
                result["url"]
            ])

            created += 1
            processed += 1

            print(f"Image updated: {name}")
            print(f"License: {result['license']}")

        except Exception as error:
            print(f"Row {row_number}: {error}")
            failed += 1
            processed += 1

        time.sleep(2)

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
                "Image File",
                "Author",
                "License",
                "Source Page",
                "Image URL"
            ])
            writer.writerows(attributions)

    print("\n========== IMAGE IMPORT SUMMARY ==========")
    print("Images saved:", created)
    print("Failed:", failed)
    print("Processed:", processed)
    print("==========================================")


if __name__ == "__main__":
    import_images()
