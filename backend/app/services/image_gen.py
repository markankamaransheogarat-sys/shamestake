"""Generates a dramatic illustration for a "Wall of Shame" post.

Best-effort only: any failure here must never block posting the shame text
itself, so callers should catch exceptions and fall back to a text-only post.
"""
import base64
import logging

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)

_client = AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)

_PROMPT_TEMPLATE = (
    'Dramatic satirical meme-poster illustrating public failure and a broken promise: "{title}". '
    "A single Telegram star cracking apart and falling into flames against a dark red-and-black "
    "background. Comic-book / propaganda-poster art style, bold dramatic lighting, high contrast, "
    "slightly humorous and over-the-top tone, no readable text, no realistic human faces, square format."
)


async def generate_shame_image(title: str) -> bytes | None:
    prompt = _PROMPT_TEMPLATE.format(title=title[:200])
    try:
        response = await _client.images.generate(
            model="openai/gpt-image-1",
            prompt=prompt,
            size="1024x1024",
            n=1,
        )
        return base64.b64decode(response.data[0].b64_json)
    except Exception:  # noqa: BLE001 - image is a nice-to-have, never break the shame post
        logger.exception("Shame image generation failed")
        return None
