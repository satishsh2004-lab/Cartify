
import os
import django
from decimal import Decimal
from openpyxl import load_workbook

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from products.models import Product, Category

EXCEL_FILE = "cartify_500_sample_products.xlsx"


def import_products():
    workbook = load_workbook(EXCEL_FILE, data_only=True)
    sheet = workbook.active

    headers = [
        str(cell.value).strip().lower()
        for cell in sheet[1]
    ]

    created = 0
    skipped = 0

    for row_number, row in enumerate(
        sheet.iter_rows(min_row=2, values_only=True),
        start=2
    ):
        try:
            data = dict(zip(headers, row))

            name = str(data["name"]).strip()
            category_name = str(data["category"]).strip()

            if category_name.strip().lower() == "clothing":
                category_name = "Fashion"

            category = Category.objects.filter(name__iexact=category_name.strip()).first()

            if not category:
                print(f"Row {row_number}: Category not found - {category_name}")
                skipped += 1
                continue

            if Product.objects.filter(
                name__iexact=name,
                category=category
            ).exists():
                print(f"Skipped duplicate: {name}")
                skipped += 1
                continue

            price = Decimal(str(data["price"]))
            stock = int(data["stock"])

            if price < 0 or stock < 0:
                raise ValueError("Price or stock cannot be negative")

            available = str(
                data.get("is_available", True)
            ).strip().lower() in ("true", "yes", "1")

            Product.objects.create(
                name=name,
                category=category,
                description=str(data.get("description") or ""),
                price=price,
                stock=stock,
                is_available=available
            )

            created += 1
            print(f"Imported: {name}")

        except Exception as error:
            print(f"Error in row {row_number}: {error}")
            skipped += 1

    print("\n========== IMPORT SUMMARY ==========")
    print("Imported:", created)
    print("Skipped:", skipped)
    print("====================================")


if __name__ == "__main__":
    import_products()
