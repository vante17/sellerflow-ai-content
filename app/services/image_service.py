from __future__ import annotations

from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont
from app.models import Product


class ImageService:
    def download_images(self, product: Product, output_dir: Path) -> list[Path]:
        image_dir = output_dir / "images"
        image_dir.mkdir(parents=True, exist_ok=True)

        paths: list[Path] = []
        for idx, url in enumerate(product.image_urls[:5], start=1):
            try:
                if url.startswith("//"):
                    url = "https:" + url
                response = requests.get(url, timeout=20)
                response.raise_for_status()
                path = image_dir / f"product_{idx}.jpg"
                path.write_bytes(response.content)
                paths.append(path)
            except Exception:
                continue

        if not paths:
            paths.append(self._create_placeholder(product, image_dir / "product_1.jpg"))

        return paths

    def _create_placeholder(self, product: Product, path: Path) -> Path:
        image = Image.new("RGB", (1080, 1080), "#f6f1e8")
        draw = ImageDraw.Draw(image)
        try:
            title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 54)
            body_font = ImageFont.truetype("DejaVuSans.ttf", 34)
        except OSError:
            title_font = ImageFont.load_default()
            body_font = ImageFont.load_default()

        draw.rounded_rectangle((90, 90, 990, 990), radius=28, fill="#ffffff", outline="#222222", width=4)
        draw.text((140, 170), "AliExpress Pick", fill="#111111", font=title_font)
        draw.text((140, 280), product.title[:34], fill="#111111", font=body_font)
        draw.text((140, 360), f"${product.price}", fill="#d92d20", font=title_font)
        draw.text((140, 470), "Mock product image", fill="#666666", font=body_font)
        image.save(path, quality=92)
        return path
