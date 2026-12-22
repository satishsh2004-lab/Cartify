
import os
import re
import csv
import shutil
from pathlib import Path
from datetime import datetime

import requests

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "cartify_unsplash_review" / "unsplash_candidates.csv"
PRODUCT_ID = 455
CANDIDATE_NUMBER = "3"
PHOTO_ID = "MtZ3fSwdLAw"
PROTECTED_IDS = {2, 3, 56, 57, 113, 159}


def main():
    # Load environment
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")

    access_key = os.getenv("UNSPLASH_ACCESS_KEY")
    if not access_key:
        raise RuntimeError("Unsplash key missing from backend .env")

    # Find exactly the selected CSV row
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    matches = [
        r for r in rows
        if r["product_id"] == str(PRODUCT_ID)
        and r["candidate_number"] == CANDIDATE_NUMBER
        and r["photo_id"] == PHOTO_ID
    ]

    if len(matches) != 1:
        raise RuntimeError(f"Expected one matching CSV row; found {len(matches)}")

    row = matches[0]

    # Set up Django using the project's manage.py settings
    manage_source = (BASE_DIR / "manage.py").read_text(encoding="utf-8")
    match = re.search(
        r"DJANGO_SETTINGS_MODULE['\"]?\s*,\s*['\"]([^'\"]+)['\"]",
        manage_source
    )
    if not match:
        raise RuntimeError("Could not detect Django settings module")

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", match.group(1))

    import django
    django.setup()

    from django.apps import apps
    from django.core.files.base import ContentFile
    from django.db import transaction

    Product = next(
        model for model in apps.get_models()
        if model.__name__ == "Product"
        and {"image", "image_url", "image_credit_name",
             "image_credit_username", "image_credit_url",
             "image_source_url"}.issubset(
                 {field.name for field in model._meta.get_fields()}
             )
    )

    if PRODUCT_ID in PROTECTED_IDS:
        raise RuntimeError("Protected product ID; update cancelled")

    product = Product.objects.get(pk=PRODUCT_ID)

    if product.name.strip().lower() != "casual shirt":
        raise RuntimeError(
            f"Unexpected product name: {product.name}. Update cancelled."
        )

    print("Product:", product.pk, product.name)
    print("Selected photo:", PHOTO_ID)
    print("Existing image:", product.image.name if product.image else "None")

    # Register download with Unsplash
    headers = {"Authorization": f"Client-ID {access_key}"}
    tracking = requests.get(
        row["download_location"], headers=headers, timeout=45
    )
    tracking.raise_for_status()

    # Download image
    image_url = row["image_url"].strip()
    if not image_url.startswith("https://images.unsplash.com/"):
        raise RuntimeError("Invalid Unsplash image URL")

    response = requests.get(image_url, timeout=45)
    response.raise_for_status()

    if not response.headers.get("Content-Type", "").lower().startswith("image/"):
        raise RuntimeError("Downloaded content is not an image")

    if len(response.content) < 1024:
        raise RuntimeError("Downloaded image is unexpectedly small")

    image_bytes = response.content

    # Back up the current local image, if present
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_status = "No existing image"

    if product.image:
        try:
            old_path = Path(product.image.path)
            if old_path.exists():
                backup_root = BASE_DIR / "media" / (
                    f"products_backup_casual_shirt_{timestamp}"
                )
                backup_path = backup_root / product.image.name
                backup_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(old_path, backup_path)
                backup_status = str(backup_path)
            else:
                backup_status = "Old image file not found"
        except Exception as exc:
            raise RuntimeError(
                f"Could not safely back up existing image: {exc}"
            )

    # Save to a unique filename; never overwrite another image
    filename = f"unsplash_455_{PHOTO_ID}_{timestamp}.jpg"
    saved_name = None

    try:
        with transaction.atomic():
            product.image.save(
                filename, ContentFile(image_bytes), save=False
            )
            saved_name = product.image.name

            product.image_url = row["image_url"]
            product.image_credit_name = row["photographer_name"]
            product.image_credit_username = row["photographer_username"]
            product.image_credit_url = row["photographer_url"]
            product.image_source_url = row["photo_page_url"]

            product.save(update_fields=[
                "image",
                "image_url",
                "image_credit_name",
                "image_credit_username",
                "image_credit_url",
                "image_source_url",
                "updated_at",
            ])

    except Exception:
        if saved_name:
            product.image.storage.delete(saved_name)
        raise

    product.refresh_from_db()

    print("\nSUCCESS!")
    print("Updated product:", product.pk, product.name)
    print("New image file:", product.image.name)
    print("Photographer:", product.image_credit_name)
    print("Backup:", backup_status)


if __name__ == "__main__":
    main()
