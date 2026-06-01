import re
from urllib.parse import urlparse


def extract_product_id(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Product URL or product ID is empty")

    if re.fullmatch(r"\d{8,}", value):
        return value

    parsed = urlparse(value)
    candidates = [
        parsed.path,
        parsed.query,
        value,
    ]
    for candidate in candidates:
        match = re.search(r"(\d{8,})", candidate)
        if match:
            return match.group(1)

    raise ValueError(f"Could not extract AliExpress product ID from: {value}")
