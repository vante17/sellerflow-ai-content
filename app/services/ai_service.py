from __future__ import annotations

import json
from app.config import settings
from app.models import AnalysisResult, Product, ScriptResult


class AIService:
    def analyze_product(self, product: Product) -> AnalysisResult:
        if settings.openai_api_key:
            try:
                return self._analyze_with_openai(product)
            except Exception:
                pass

        return AnalysisResult(
            hook="This tiny find solves an everyday problem without taking up space.",
            benefits=[
                "Easy to use in daily routines",
                "Compact enough for small desks, bags, or shelves",
                "Strong impulse-buy appeal for short-form video",
            ],
            target_audience="People who like useful, affordable gadgets",
            selling_angle="Affordable practical upgrade with a quick visual payoff",
        )

    def generate_script(self, product: Product, analysis: AnalysisResult) -> ScriptResult:
        narration = (
            f"Stop scrolling. This is {product.title}. "
            f"{analysis.hook} First, it is simple enough to use right away. "
            f"Second, it fits into your routine without clutter. "
            f"And for about {product.price} {product.currency}, it is an easy product to test. "
            "Check the link details before it sells out."
        )
        captions = [
            "Stop scrolling",
            "Useful daily AliExpress find",
            "Compact, affordable, practical",
            f"About {product.price} {product.currency}",
            "Check the product details",
        ]
        return ScriptResult(
            title=f"{product.title} #shorts",
            narration=narration,
            captions=captions,
            hashtags=["#AliExpressFinds", "#Shorts", "#Gadget", "#Deals"],
        )

    def _analyze_with_openai(self, product: Product) -> AnalysisResult:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        prompt = {
            "product": product.model_dump(),
            "task": "Return JSON with hook, benefits array, target_audience, selling_angle for a Shorts ad.",
        }
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": "You are a concise short-form commerce strategist."},
                {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
            ],
            response_format={"type": "json_object"},
        )
        data = json.loads(response.choices[0].message.content or "{}")
        return AnalysisResult(**data)
