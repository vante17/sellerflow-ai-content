from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime
from typing import Any

from app.api.aliexpress_fallback import build_fallback_product
from app.config import settings
from app.models import Product
from app.utils.ids import extract_product_id


class AliExpressApiError(RuntimeError):
    pass


class AliExpressClient:
    PRODUCT_DETAIL_METHOD = "aliexpress.affiliate.productdetail.get"
    AFFILIATE_LINK_METHOD = "aliexpress.affiliate.link.generate"

    def __init__(self, timeout_seconds: int = 30) -> None:
        self.timeout_seconds = timeout_seconds

    def get_product(self, product_id_or_url: str) -> Product:
        product_id = extract_product_id(product_id_or_url)

        if settings.aliexpress_use_mock:
            return build_fallback_product(product_id)

        try:
            self._validate_credentials(require_tracking_id=True)
            if settings.aliexpress_prefer_library:
                try:
                    return self._get_product_with_library(product_id)
                except Exception as library_exc:
                    detail_payload = self._get_product_detail(product_id)
                    affiliate_url = self.generate_affiliate_link(f"https://www.aliexpress.com/item/{product_id}.html")
                    product = self._to_product(product_id, detail_payload, affiliate_url)
                    product.raw["library_error"] = str(library_exc)
                    product.raw["api_client"] = "requests"
                    return product

            detail_payload = self._get_product_detail(product_id)
            affiliate_url = self.generate_affiliate_link(f"https://www.aliexpress.com/item/{product_id}.html")
            product = self._to_product(product_id, detail_payload, affiliate_url)
            product.raw["api_client"] = "requests"
            return product
        except Exception as exc:
            if settings.aliexpress_mock_fallback:
                fallback = build_fallback_product(product_id)
                fallback.raw["api_error"] = str(exc)
                return fallback
            raise AliExpressApiError(f"AliExpress Affiliate API request failed: {exc}") from exc

    def generate_affiliate_link(self, product_url: str) -> str:
        if settings.aliexpress_use_mock:
            return product_url

        self._validate_credentials(require_tracking_id=True)
        if settings.aliexpress_prefer_library:
            try:
                return self._generate_affiliate_link_with_library(product_url)
            except Exception:
                pass

        response = self._request(
            self.AFFILIATE_LINK_METHOD,
            {
                "promotion_link_type": "0",
                "source_values": product_url,
                "tracking_id": settings.aliexpress_tracking_id,
            },
        )
        links = self._find_first_list(response, ("promotion_links", "promotion_link"))
        if links:
            link = links[0]
            return (
                link.get("promotion_link")
                or link.get("promotion_url")
                or link.get("affiliate_url")
                or product_url
            )
        return self._find_first_value(response, ("promotion_link", "promotion_url", "affiliate_url")) or product_url

    def _get_product_with_library(self, product_id: str) -> Product:
        client, models = self._library_client()
        product_url = f"https://www.aliexpress.com/item/{product_id}.html"
        products = client.get_products_details([product_id], country=settings.aliexpress_ship_to_country)
        if not products:
            raise AliExpressApiError(f"python-aliexpress-api returned no product for product_id={product_id}")

        product_obj = products[0]
        affiliate_url = self._generate_affiliate_link_with_library(product_url)
        return Product(
            product_id=str(getattr(product_obj, "product_id", product_id)),
            title=getattr(product_obj, "product_title", None) or getattr(product_obj, "title", None) or f"AliExpress product {product_id}",
            product_url=getattr(product_obj, "product_detail_url", None) or product_url,
            affiliate_url=affiliate_url,
            price=str(getattr(product_obj, "target_sale_price", None) or getattr(product_obj, "sale_price", "") or ""),
            currency=str(getattr(product_obj, "target_sale_price_currency", None) or settings.aliexpress_target_currency),
            rating=self._safe_float(getattr(product_obj, "evaluate_rate", None) or getattr(product_obj, "avg_evaluation_rating", None)),
            image_urls=self._extract_library_image_urls(product_obj),
            raw={"api_client": "python-aliexpress-api", "product_id": product_id},
        )

    def _generate_affiliate_link_with_library(self, product_url: str) -> str:
        client, models = self._library_client()
        link_type = getattr(models.LinkType, "NORMAL", "0")
        links = client.get_affiliate_links(product_url, link_type=link_type)
        if not links:
            raise AliExpressApiError("python-aliexpress-api returned no affiliate link")
        return str(getattr(links[0], "promotion_link", None) or product_url)

    def _library_client(self):
        try:
            from aliexpress_api import AliexpressApi, models
        except ImportError as exc:
            raise AliExpressApiError("python-aliexpress-api is not installed") from exc

        language = getattr(models.Language, settings.aliexpress_target_language.upper(), models.Language.EN)
        currency = getattr(models.Currency, settings.aliexpress_target_currency.upper(), models.Currency.USD)
        client = AliexpressApi(
            settings.aliexpress_app_key,
            settings.aliexpress_app_secret,
            language,
            currency,
            settings.aliexpress_tracking_id,
        )
        return client, models

    def _get_product_detail(self, product_id: str) -> dict[str, Any]:
        return self._request(
            self.PRODUCT_DETAIL_METHOD,
            {
                "product_ids": product_id,
                "target_currency": settings.aliexpress_target_currency,
                "target_language": settings.aliexpress_target_language,
                "country": settings.aliexpress_ship_to_country,
                "tracking_id": settings.aliexpress_tracking_id,
            },
        )

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        import requests

        common_params: dict[str, Any] = {
            "app_key": settings.aliexpress_app_key,
            "method": method,
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "format": "json",
            "v": "2.0",
            "sign_method": "sha256",
            **params,
        }
        common_params["sign"] = self._sign(common_params)

        response = requests.get(settings.aliexpress_api_base_url, params=common_params, timeout=self.timeout_seconds)
        if response.status_code >= 400:
            raise AliExpressApiError(f"HTTP {response.status_code}: {response.text[:500]}")

        payload = response.json()
        error = self._extract_api_error(payload)
        if error:
            raise AliExpressApiError(error)
        return payload

    def _sign(self, params: dict[str, Any]) -> str:
        sorted_items = sorted((key, value) for key, value in params.items() if key != "sign" and value is not None)
        sign_text = "".join(f"{key}{value}" for key, value in sorted_items)
        digest = hmac.new(
            settings.aliexpress_app_secret.encode("utf-8"),
            sign_text.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return digest.upper()

    def _validate_credentials(self, require_tracking_id: bool = False) -> None:
        missing = []
        if not settings.aliexpress_app_key:
            missing.append("ALIEXPRESS_APP_KEY")
        if not settings.aliexpress_app_secret:
            missing.append("ALIEXPRESS_APP_SECRET")
        if require_tracking_id and not settings.aliexpress_tracking_id:
            missing.append("ALIEXPRESS_TRACKING_ID")
        if missing:
            message = (
                "Missing AliExpress Affiliate API credentials: "
                + ", ".join(missing)
                + ". Set them in .env or set ALIEXPRESS_USE_MOCK=true for local mock mode."
            )
            raise AliExpressApiError(message)

    def _to_product(self, product_id: str, payload: dict[str, Any], affiliate_url: str) -> Product:
        item = self._find_product_item(payload)
        if not item:
            raise AliExpressApiError(f"No product detail found for product_id={product_id}")

        product_url = (
            item.get("product_detail_url")
            or item.get("product_url")
            or item.get("promotion_link")
            or f"https://www.aliexpress.com/item/{product_id}.html"
        )
        image_urls = self._extract_image_urls(item)
        price = (
            item.get("target_sale_price")
            or item.get("sale_price")
            or item.get("target_original_price")
            or item.get("original_price")
            or ""
        )
        currency = item.get("target_sale_price_currency") or item.get("target_original_price_currency") or settings.aliexpress_target_currency
        rating = self._safe_float(item.get("evaluate_rate") or item.get("avg_evaluation_rating"))

        return Product(
            product_id=str(item.get("product_id") or product_id),
            title=item.get("product_title") or item.get("title") or f"AliExpress product {product_id}",
            product_url=product_url,
            affiliate_url=affiliate_url,
            price=str(price),
            currency=str(currency),
            rating=rating,
            image_urls=image_urls,
            raw=payload,
        )

    def _extract_api_error(self, payload: dict[str, Any]) -> str | None:
        if "error_response" in payload:
            return json.dumps(payload["error_response"], ensure_ascii=False)
        for value in payload.values():
            if isinstance(value, dict):
                result = value.get("resp_result") or value.get("result")
                if isinstance(result, dict):
                    code = str(result.get("resp_code") or result.get("code") or "")
                    if code and code not in {"200", "0"}:
                        return result.get("resp_msg") or result.get("message") or json.dumps(result, ensure_ascii=False)
        return None

    def _find_product_item(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        products = self._find_first_list(payload, ("products", "product"))
        if products:
            first = products[0]
            return first if isinstance(first, dict) else None
        product = self._find_first_dict(payload, ("product", "product_detail"))
        return product

    def _extract_image_urls(self, item: dict[str, Any]) -> list[str]:
        urls: list[str] = []
        for key in ("product_main_image_url", "product_small_image_urls", "image_urls"):
            value = item.get(key)
            if isinstance(value, str):
                urls.extend([part.strip() for part in value.split(",") if part.strip()])
            elif isinstance(value, list):
                urls.extend(str(part).strip() for part in value if str(part).strip())
            elif isinstance(value, dict):
                nested = self._find_first_list(value, ("string", "url"))
                if nested:
                    urls.extend(str(part).strip() for part in nested if str(part).strip())
        return list(dict.fromkeys(urls))

    def _extract_library_image_urls(self, product_obj: Any) -> list[str]:
        urls: list[str] = []
        for attr in ("product_main_image_url", "product_small_image_urls", "image_urls"):
            value = getattr(product_obj, attr, None)
            if isinstance(value, str):
                urls.extend([part.strip() for part in value.split(",") if part.strip()])
            elif isinstance(value, list):
                urls.extend(str(part).strip() for part in value if str(part).strip())
            elif value is not None and hasattr(value, "string"):
                nested = getattr(value, "string")
                if isinstance(nested, list):
                    urls.extend(str(part).strip() for part in nested if str(part).strip())
        return list(dict.fromkeys(urls))

    def _find_first_list(self, value: Any, keys: tuple[str, ...]) -> list[Any] | None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in keys:
                    if isinstance(item, list):
                        return item
                    if isinstance(item, dict):
                        nested = item.get(keys[-1])
                        if isinstance(nested, list):
                            return nested
                        return [item]
                found = self._find_first_list(item, keys)
                if found:
                    return found
        elif isinstance(value, list):
            for item in value:
                found = self._find_first_list(item, keys)
                if found:
                    return found
        return None

    def _find_first_dict(self, value: Any, keys: tuple[str, ...]) -> dict[str, Any] | None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in keys and isinstance(item, dict):
                    return item
                found = self._find_first_dict(item, keys)
                if found:
                    return found
        elif isinstance(value, list):
            for item in value:
                found = self._find_first_dict(item, keys)
                if found:
                    return found
        return None

    def _find_first_value(self, value: Any, keys: tuple[str, ...]) -> str | None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in keys and item:
                    return str(item)
                found = self._find_first_value(item, keys)
                if found:
                    return found
        elif isinstance(value, list):
            for item in value:
                found = self._find_first_value(item, keys)
                if found:
                    return found
        return None

    def _safe_float(self, value: Any) -> float | None:
        if value is None:
            return None
        try:
            return float(str(value).replace("%", ""))
        except ValueError:
            return None
