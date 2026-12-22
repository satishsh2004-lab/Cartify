r"""
Safely apply Candidate 1 Unsplash images to Cartify products.

Run from: C:\Users\91935\Cartify\backend

Default mode is DRY RUN. Use --apply only after checking the dry-run report.
Existing image files are never overwritten or deleted.
"""

import argparse
import csv
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import requests


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "cartify_unsplash_review" / "unsplash_candidates.csv"
PROTECTED_IDS = {2, 3, 56, 57, 113, 159}
TIMEOUT = 45


def load_environment():
    # Load the backend .env file if python-dotenv is installed.
    env_file = BASE_DIR / ".env"
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        pass

    # Also support a simple KEY=value .env file without requiring python-dotenv.
    if env_file.exists() and not os.environ.get("UNSPLASH_ACCESS_KEY"):
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and line.startswith("UNSPLASH_ACCESS_KEY="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                os.environ["UNSPLASH_ACCESS_KEY"] = value
                break


def setup_django():
    manage_py = BASE_DIR / "manage.py"
    if not manage_py.exists():
        raise FileNotFoundError(f"manage.py not found in {BASE_DIR}")

    source = manage_py.read_text(encoding="utf-8")
    match = re.search(
        r"DJANGO_SETTINGS_MODULE['\"]?\s*,\s*['\"]([^'\"]+)['\"]",
        source
    )
    if not match:
        raise RuntimeError("Could not detect DJANGO_SETTINGS_MODULE from manage.py")

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", match.group(1))

    import django
    django.setup()

    from django.apps import apps
    required_fields = {
        "image", "image_url", "image_credit_name",
        "image_credit_username", "image_credit_url", "image_source_url"
    }

    matches = []
    for model in apps.get_models():
        if model.__name__ != "Product":
            continue
        field_names = {field.name for field in model._meta.get_fields()}
        if required_fields.issubset(field_names):
            matches.append(model)

    if len(matches) != 1:
        names = [f"{m._meta.label}" for m in matches]
        raise RuntimeError(
            "Expected exactly one Product model with Cartify image fields; "
            f"found {len(matches)}: {names}"
        )

    return matches[0]


def read_selected_candidates(csv_path):
    selected = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {
            "product_id", "product_name", "candidate_number", "photo_id",
            "image_url", "photographer_name", "photographer_username",
            "photographer_url", "photo_page_url", "download_location"
        }
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise RuntimeError(f"CSV is missing required columns: {sorted(missing)}")

        for row in reader:
            if str(row["candidate_number"]).strip() != "1":
                continue
            product_id = int(row["product_id"])
            if product_id in PROTECTED_IDS:
                continue
            if product_id in selected:
                raise RuntimeError(f"Duplicate Candidate 1 row for product ID {product_id}")
            selected[product_id] = row

    return selected


def backup_existing_image(product, backup_root):
    old_name = product.image.name if product.image else ""
    if not old_name:
        return "No existing image"

    try:
        source_path = Path(product.image.path)
    except Exception:
        return f"Existing image is not a local filesystem file: {old_name}"

    if not source_path.exists():
        return f"Existing image path missing: {old_name}"

    destination = backup_root / old_name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        shutil.copy2(source_path, destination)
    return str(destination)


def fetch_image(row, access_key):
    headers = {"Authorization": f"Client-ID {access_key}"}

    # Unsplash requires this endpoint to be requested to register a download.
    download_location = (row.get("download_location") or "").strip()
    if download_location:
        tracking_response = requests.get(
            download_location, headers=headers, timeout=TIMEOUT
        )
        tracking_response.raise_for_status()

    image_url = (row.get("image_url") or "").strip()
    if not image_url.startswith("https://images.unsplash.com/"):
        raise RuntimeError("Unexpected or invalid Unsplash image URL")

    response = requests.get(image_url, timeout=TIMEOUT)
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "").lower()
    if not content_type.startswith("image/"):
        raise RuntimeError(f"Downloaded response is not an image: {content_type}")

    if len(response.content) < 1024:
        raise RuntimeError("Downloaded image is unexpectedly small")

    return response.content


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually download images and update Django records. Without this flag, only preview."
    )
    parser.add_argument(
        "--csv",
        default=str(CSV_PATH),
        help="Path to unsplash_candidates.csv"
    )
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.is_absolute():
        csv_path = BASE_DIR / csv_path
    if not csv_path.exists():
        raise FileNotFoundError(f"Candidate CSV not found: {csv_path}")

    load_environment()
    access_key = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()

    selected = read_selected_candidates(csv_path)
    Product = setup_django()

    print("Cartify Unsplash Candidate 1 updater")
    print(f"Mode: {'APPLY' if args.apply else 'DRY RUN (no changes)'}")
    print(f"CSV: {csv_path}")
    print(f"Candidate 1 products: {len(selected)}")
    print(f"Protected IDs skipped: {sorted(PROTECTED_IDS)}")

    if args.apply and not access_key:
        raise RuntimeError(
            "UNSPLASH_ACCESS_KEY was not found. Check backend .env; do not paste the key here."
        )

    products = {
        product.pk: product
        for product in Product.objects.filter(pk__in=selected.keys())
    }

    missing_ids = sorted(set(selected) - set(products))
    if missing_ids:
        print(f"WARNING: Product IDs not found in Django and will be skipped: {missing_ids}")

    eligible = []
    for product_id, row in sorted(selected.items()):
        product = products.get(product_id)
        if product is None:
            continue
        eligible.append((product, row))

    print(f"Matching Django products: {len(eligible)}")
    for product, row in eligible:
        print(
            f"  ID {product.pk}: {product.name} <- "
            f"Candidate 1 ({row['photo_id']}) by {row['photographer_name']}"
        )

    if not args.apply:
        print("\nDRY RUN COMPLETE. No files or Django records were changed.")
        print("If the list looks correct, run the same command with --apply.")
        return

    from django.core.files.base import ContentFile
    from django.db import transaction

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_root = BASE_DIR / "media" / f"products_backup_unsplash_{timestamp}"
    report_path = BASE_DIR / f"cartify_unsplash_update_report_{timestamp}.csv"
    report_rows = []

    success_count = 0
    failure_count = 0

    for index, (product, row) in enumerate(eligible, start=1):
        new_file_name = f"unsplash_{product.pk}_{row['photo_id']}.jpg"
        new_storage_name = f"products/{new_file_name}"
        new_file_saved = False

        try:
            print(f"\n[{index}/{len(eligible)}] Updating {product.pk}: {product.name}")

            image_bytes = fetch_image(row, access_key)

            # Keep a copy of the original file before changing the database reference.
            backup_status = backup_existing_image(product, backup_root)

            # Never overwrite an existing file.
            storage = product.image.storage
            if storage.exists(new_storage_name):
                stem = f"unsplash_{product.pk}_{row['photo_id']}_{timestamp}"
                new_file_name = f"{stem}.jpg"
                new_storage_name = f"products/{new_file_name}"

            saved_storage_name = ""
            with transaction.atomic():
                product.image.save(new_file_name, ContentFile(image_bytes), save=False)
                saved_storage_name = product.image.name
                new_file_saved = True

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

            success_count += 1
            print(f"  SUCCESS: saved {product.image.name}")
            report_rows.append({
                "product_id": product.pk,
                "product_name": product.name,
                "photo_id": row["photo_id"],
                "status": "SUCCESS",
                "image_file": product.image.name,
                "backup": backup_status,
                "error": "",
            })

        except Exception as exc:
            failure_count += 1
            # Remove only the newly created file if the database update failed.
            if new_file_saved:
                try:
                    product.image.storage.delete(saved_storage_name or new_storage_name)
                except Exception:
                    pass

            print(f"  FAILED: {exc}")
            report_rows.append({
                "product_id": product.pk,
                "product_name": product.name,
                "photo_id": row["photo_id"],
                "status": "FAILED",
                "image_file": "",
                "backup": "",
                "error": str(exc),
            })

    fieldnames = [
        "product_id", "product_name", "photo_id", "status",
        "image_file", "backup", "error"
    ]
    with report_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(report_rows)

    print("\n========== UPDATE SUMMARY ==========")
    print(f"Successful: {success_count}")
    print(f"Failed: {failure_count}")
    print(f"Backup folder: {backup_root}")
    print(f"Report: {report_path}")
    print("Protected product IDs were not changed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERROR: {error}")
        sys.exit(1)
