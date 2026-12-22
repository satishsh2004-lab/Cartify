
"""
Safely apply Candidate 1 Unsplash images to Cartify products.

Run from:
C:\\Users\\91935\\Cartify\\backend

Default mode is DRY RUN.
Use --apply only after checking the dry-run output.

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
    """Load the backend .env file."""

    env_file = BASE_DIR / ".env"

    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        pass

    if env_file.exists() and not os.environ.get("UNSPLASH_ACCESS_KEY"):
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()

            if (
                line
                and not line.startswith("#")
                and line.startswith("UNSPLASH_ACCESS_KEY=")
            ):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                os.environ["UNSPLASH_ACCESS_KEY"] = value
                break


def setup_django():
    """Initialize Django and locate the Cartify Product model."""

    manage_py = BASE_DIR / "manage.py"

    if not manage_py.exists():
        raise FileNotFoundError(f"manage.py not found in {BASE_DIR}")

    source = manage_py.read_text(encoding="utf-8")

    match = re.search(
        r"os\.environ\.setdefault\(\s*['\"]DJANGO_SETTINGS_MODULE['\"]"
        r"\s*,\s*['\"]([^'\"]+)['\"]",
        source
    )

    if not match:
        raise RuntimeError(
            "Could not detect DJANGO_SETTINGS_MODULE from manage.py"
        )

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", match.group(1))

    import django
    django.setup()

    from django.apps import apps

    required_fields = {
        "image",
        "image_url",
        "image_credit_name",
        "image_credit_username",
        "image_credit_url",
        "image_source_url",
    }

    matches = []

    for model in apps.get_models():
        if model.__name__ != "Product":
            continue

        field_names = {
            field.name for field in model._meta.get_fields()
        }

        if required_fields.issubset(field_names):
            matches.append(model)

    if len(matches) != 1:
        names = [model._meta.label for model in matches]

        raise RuntimeError(
            "Expected exactly one Product model with Cartify image fields; "
            f"found {len(matches)}: {names}"
        )

    return matches[0]


def read_selected_candidates(csv_path):
    """Read only Candidate 1 rows and skip protected product IDs."""

    selected = {}

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)

        required = {
            "product_id",
            "product_name",
            "candidate_number",
            "photo_id",
            "image_url",
            "photographer_name",
            "photographer_username",
            "photographer_url",
            "photo_page_url",
            "download_location",
        }

        missing = required - set(reader.fieldnames or [])

        if missing:
            raise RuntimeError(
                f"CSV is missing required columns: {sorted(missing)}"
            )

        for row in reader:
            if str(row["candidate_number"]).strip() != "1":
                continue

            product_id = int(row["product_id"])

            if product_id in PROTECTED_IDS:
                continue

            if product_id in selected:
                raise RuntimeError(
                    f"Duplicate Candidate 1 row for product ID {product_id}"
                )

            selected[product_id] = row

    return selected


def backup_existing_image(product, backup_root):
    """Copy the current image to a backup folder without deleting it."""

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
    """Register the Unsplash download and download the selected image."""

    headers = {
        "Authorization": f"Client-ID {access_key}"
    }

    download_location = (
        row.get("download_location") or ""
    ).strip()

    if not download_location.startswith("https://api.unsplash.com/"):
        raise RuntimeError("Invalid Unsplash download tracking URL")

    # Register the download as required by Unsplash.
    tracking_response = requests.get(
        download_location,
        headers=headers,
        timeout=TIMEOUT
    )

    tracking_response.raise_for_status()

    image_url = (row.get("image_url") or "").strip()

    if not image_url.startswith("https://images.unsplash.com/"):
        raise RuntimeError("Unexpected or invalid Unsplash image URL")

    response = requests.get(
        image_url,
        timeout=TIMEOUT
    )

    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "").lower()

    if not content_type.startswith("image/"):
        raise RuntimeError(
            f"Downloaded response is not an image: {content_type}"
        )

    if len(response.content) < 1024:
        raise RuntimeError("Downloaded image is unexpectedly small")

    return response.content


def already_applied(product, row):
    """Check whether this exact Candidate 1 image is already applied."""

    if not product.image:
        return False

    if product.image_url != row["image_url"]:
        return False

    if product.image_source_url != row["photo_page_url"]:
        return False

    try:
        return product.image.storage.exists(product.image.name)
    except Exception:
        return False


def write_report(report_path, report_rows):
    """Write the batch report, including partial results."""

    fieldnames = [
        "product_id",
        "product_name",
        "photo_id",
        "status",
        "image_file",
        "backup",
        "error",
    ]

    with report_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(report_rows)


def main():

    parser = argparse.ArgumentParser(
        description="Apply approved Unsplash Candidate 1 images to Cartify."
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually download images and update Django records."
    )

    parser.add_argument(
        "--csv",
        default=str(CSV_PATH),
        help="Path to unsplash_candidates.csv"
    )

    parser.add_argument(
        "--offset",
        type=int,
        default=0,
        help="Number of eligible products to skip."
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=40,
        help="Maximum number of products to process in this batch."
    )

    args = parser.parse_args()

    if args.offset < 0:
        raise ValueError("--offset cannot be negative")

    if args.limit < 1:
        raise ValueError("--limit must be at least 1")

    csv_path = Path(args.csv)

    if not csv_path.is_absolute():
        csv_path = BASE_DIR / csv_path

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Candidate CSV not found: {csv_path}"
        )

    load_environment()

    access_key = os.environ.get(
        "UNSPLASH_ACCESS_KEY",
        ""
    ).strip()

    selected = read_selected_candidates(csv_path)

    Product = setup_django()

    products = {
        product.pk: product
        for product in Product.objects.filter(
            pk__in=selected.keys()
        )
    }

    missing_ids = sorted(
        set(selected) - set(products)
    )

    eligible = []

    for product_id, row in sorted(selected.items()):

        product = products.get(product_id)

        if product is None:
            continue

        eligible.append((product, row))

    total_eligible = len(eligible)

    # Select only the requested batch.
    eligible = eligible[
        args.offset:args.offset + args.limit
    ]

    print("\n==========================================")
    print("Cartify Unsplash Candidate 1 updater")
    print("==========================================")

    print(
        f"Mode: {'APPLY' if args.apply else 'DRY RUN (no changes)'}"
    )

    print(f"CSV: {csv_path}")

    print(f"Candidate 1 products: {len(selected)}")

    print(f"Matching Django products: {total_eligible}")

    print(f"Batch offset: {args.offset}")

    print(f"Batch limit: {args.limit}")

    print(f"Products in this batch: {len(eligible)}")

    print(f"Protected IDs skipped: {sorted(PROTECTED_IDS)}")

    if missing_ids:
        print(
            "WARNING: Product IDs not found in Django: "
            f"{missing_ids}"
        )

    if args.apply and not access_key:
        raise RuntimeError(
            "UNSPLASH_ACCESS_KEY was not found. "
            "Check backend .env. Do not paste the key here."
        )

    print("\nSelected products:")

    for product, row in eligible:
        print(
            f"  ID {product.pk}: {product.name} <- "
            f"Candidate 1 ({row['photo_id']}) "
            f"by {row['photographer_name']}"
        )

    if not args.apply:
        print("\nDRY RUN COMPLETE.")
        print("No files or Django records were changed.")
        print(
            "\nIf the list is correct, run the same command "
            "with --apply."
        )
        return

    if not eligible:
        print("\nNo products found in this batch.")
        return

    from django.core.files.base import ContentFile
    from django.db import transaction

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_root = (
        BASE_DIR
        / "media"
        / f"products_backup_unsplash_{timestamp}"
    )

    report_path = (
        BASE_DIR
        / f"cartify_unsplash_update_report_{timestamp}.csv"
    )

    report_rows = []

    success_count = 0
    failure_count = 0
    skipped_count = 0
    stopped_due_to_api = False

    for index, (product, row) in enumerate(eligible, start=1):

        new_file_name = (
            f"unsplash_{product.pk}_{row['photo_id']}.jpg"
        )

        saved_storage_name = ""
        new_file_saved = False

        print(
            f"\n[{index}/{len(eligible)}] "
            f"Updating {product.pk}: {product.name}"
        )

        # Do not download or apply an image already applied.
        if already_applied(product, row):

            skipped_count += 1

            print("  SKIPPED: This Candidate 1 image is already applied.")

            report_rows.append({
                "product_id": product.pk,
                "product_name": product.name,
                "photo_id": row["photo_id"],
                "status": "SKIPPED_ALREADY_APPLIED",
                "image_file": product.image.name,
                "backup": "",
                "error": "",
            })

            continue

        try:

            image_bytes = fetch_image(row, access_key)

            # Back up the old image before changing the database.
            backup_status = backup_existing_image(
                product,
                backup_root
            )

            with transaction.atomic():

                product.image.save(
                    new_file_name,
                    ContentFile(image_bytes),
                    save=False
                )

                saved_storage_name = product.image.name
                new_file_saved = True

                product.image_url = row["image_url"]

                product.image_credit_name = (
                    row["photographer_name"]
                )

                product.image_credit_username = (
                    row["photographer_username"]
                )

                product.image_credit_url = (
                    row["photographer_url"]
                )

                product.image_source_url = (
                    row["photo_page_url"]
                )

                product.save(
                    update_fields=[
                        "image",
                        "image_url",
                        "image_credit_name",
                        "image_credit_username",
                        "image_credit_url",
                        "image_source_url",
                        "updated_at",
                    ]
                )

            success_count += 1

            print(
                f"  SUCCESS: saved {product.image.name}"
            )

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

            # Delete only the new image if the database update failed.
            if new_file_saved and saved_storage_name:

                try:
                    product.image.storage.delete(
                        saved_storage_name
                    )
                except Exception:
                    pass

            error_message = str(exc)

            print(f"  FAILED: {error_message}")

            report_rows.append({
                "product_id": product.pk,
                "product_name": product.name,
                "photo_id": row["photo_id"],
                "status": "FAILED",
                "image_file": "",
                "backup": "",
                "error": error_message,
            })

            # Stop the batch if Unsplash blocks further API requests.
            response = getattr(exc, "response", None)

            if response is not None and response.status_code in (403, 429):

                stopped_due_to_api = True

                print(
                    "\nSTOPPING BATCH: Unsplash returned HTTP "
                    f"{response.status_code}."
                )

                print(
                    "Wait for API access to become available "
                    "before retrying."
                )

                # Record the remaining products as not processed.
                for remaining_product, remaining_row in eligible[index:]:

                    report_rows.append({
                        "product_id": remaining_product.pk,
                        "product_name": remaining_product.name,
                        "photo_id": remaining_row["photo_id"],
                        "status": "NOT_PROCESSED_API_LIMIT",
                        "image_file": "",
                        "backup": "",
                        "error": (
                            "Batch stopped after Unsplash HTTP "
                            f"{response.status_code}"
                        ),
                    })

                break

        # Save progress after every product.
        write_report(report_path, report_rows)

    # Write the final report.
    write_report(report_path, report_rows)

    print("\n==========================================")
    print("UPDATE SUMMARY")
    print("==========================================")

    print(f"Successful: {success_count}")
    print(f"Failed: {failure_count}")
    print(f"Already applied / skipped: {skipped_count}")

    print(f"Backup folder: {backup_root}")
    print(f"Report: {report_path}")

    if stopped_due_to_api:
        print("Batch stopped because of an Unsplash API restriction.")

    print("Protected product IDs were not changed.")
    print("Existing image files were not intentionally overwritten.")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print(f"\nERROR: {error}")
        sys.exit(1)
