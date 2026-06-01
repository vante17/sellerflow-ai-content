from __future__ import annotations

import hashlib
from app.models import Product


def build_fallback_product(product_id: str) -> Product:
    digest = hashlib.sha1(product_id.encode("utf-8")).hexdigest()[:6]
    product_url = f"https://www.aliexpress.com/item/{product_id}.html"
    return Product(
        product_id=product_id,
        title=f"AliExpress Smart Lifestyle Gadget {digest}",
        product_url=product_url,
        affiliate_url=product_url,
        price="19.99",
        currency="USD",
        rating=4.7,
        image_urls=[],
        raw={"fallback": True, "source": "local-optional-fallback"},
    )
