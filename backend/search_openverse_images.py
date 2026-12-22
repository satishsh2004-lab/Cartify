
import urllib.request
import urllib.parse
import json
import time
from openpyxl import Workbook

API_URL = "https://api.openverse.org/v1/images/"

products = [
    "Wireless Mouse",
    "Bluetooth Speaker",
    "USB-C Hub"
]

workbook = Workbook()
sheet = workbook.active
sheet.title = "Image Candidates"

sheet.append([
    "Product",
    "Image Title",
    "Creator",
    "License",
    "Image URL",
    "Source Page"
])

for product in products:
    print(f"\nSearching: {product}")

    params = {
        "q": product,
        "page_size": 5,
        "page": 1
    }

    url = API_URL + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "CartifyImageSearch/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        results = data.get("results", [])

        if not results:
            print("No results found")
            continue

        for item in results:
            title = item.get("title", "")
            creator = item.get("creator", "")
            license_name = item.get("license", "")
            image_url = item.get("url", "")
            source_page = item.get("foreign_landing_url", "")

            sheet.append([
                product,
                title,
                creator,
                license_name,
                image_url,
                source_page
            ])

            print("Found:", title, "| License:", license_name)

    except Exception as error:
        print("Search failed:", error)

    time.sleep(3)

workbook.save("openverse_image_candidates.xlsx")

print("\nSaved: openverse_image_candidates.xlsx")
