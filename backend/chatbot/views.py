from django.shortcuts import render
import json
import os

from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt

from dotenv import load_dotenv
from google import genai

from products.models import Product

load_dotenv()


@csrf_exempt
@require_POST
def chatbot_response(request):
    try:
        data = json.loads(request.body)

        message = data.get("message", "").strip()

        if not message:
            return JsonResponse(
                {"error": "Please enter a message."},
                status=400
            )

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            return JsonResponse(
                {"error": "Gemini API key is not configured."},
                status=500
            )

        # Get available products from Cartify database
        products = Product.objects.filter(
            is_available=True,
            stock__gt=0
        ).select_related("category")

        product_data = []

        for product in products:
            product_data.append({
            "id": product.id,
            "name": product.name,
            "category": product.category.name if product.category else "General",
            "description": product.description,
            "price": float(product.price),
            "stock": product.stock,
            "is_available": product.is_available,

            # Product images
            "image_url": product.image_url or "",
            "image": (
                request.build_absolute_uri(product.image.url)
                if product.image
                else ""
            ),
        })

        if not product_data:
            return JsonResponse({
                "reply": "Sorry, there are currently no products available.",
                "products": []
            })

        prompt = f"""
You are Cartify's friendly AI Shopping Assistant.

Help customers find products that suit their needs.

Rules:
1. Recommend products ONLY from the supplied product list.
2. Never invent product names, prices, stock or product IDs.
3. Understand the customer's budget and requirements.
4. Compare products when requested.
5. Ask a short follow-up question if the customer's needs are unclear.
6. Be friendly, helpful and concise.
7. If no product matches, explain that honestly.
8. Return valid JSON only in this format:

{{
    "reply": "Your helpful response",
    "product_ids": [1, 2]
}}

Only use product IDs from the supplied list.
Return an empty product_ids array if no products should be recommended.

AVAILABLE CARTIFY PRODUCTS:
{json.dumps(product_data, ensure_ascii=False)}

CUSTOMER MESSAGE:
{message}
"""

        client = genai.Client(api_key=api_key)

        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config={
                    "response_mime_type": "application/json"
                }
            )
        finally:
            client.close()

        result = json.loads(response.text)

        valid_ids = {
            product["id"] for product in product_data
        }

        recommended_ids = list(dict.fromkeys(
            product_id
            for product_id in result.get("product_ids", [])
            if isinstance(product_id, int)
            and not isinstance(product_id, bool)
            and product_id in valid_ids
        ))

        recommended_products = [
            product for product in product_data
            if product["id"] in recommended_ids
        ]

        return JsonResponse({
            "reply": result.get("reply", "Here are some products you may like."),
            "products": recommended_products
        })

    except json.JSONDecodeError:
        return JsonResponse(
            {"error": "Invalid response or request format."},
            status=400
        )

    except Exception as error:
        print("Cartify chatbot error:", error)

        return JsonResponse(
            {"error": "Sorry, the shopping assistant is temporarily unavailable."},
            status=500
        )