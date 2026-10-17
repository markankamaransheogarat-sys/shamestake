import base64
import json

from openai import AsyncOpenAI

from app.config import settings

_client = AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)

_VERDICT_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "proof_verdict",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "passed": {"type": "boolean"},
                "confidence": {"type": "number"},
                "reason": {"type": "string"},
            },
            "required": ["passed", "confidence", "reason"],
            "additionalProperties": False,
        },
    },
}


async def verify_with_gpt4o(image_bytes: bytes, task: str, instruction: str) -> dict:
    """Sends the proof photo to GPT-4o-mini vision and returns a structured verdict.

    Fails closed: any API/parsing error is treated as a rejected proof so a flaky
    call can never silently refund a deposit that wasn't actually verified.
    """
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    try:
        response = await _client.chat.completions.create(
            model=settings.openai_vision_model,
            response_format=_VERDICT_SCHEMA,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты строгий валидатор фото-доказательств выполнения бытовой задачи. "
                        "Оценивай только то, что реально видно на фото. Если есть сомнения, "
                        "признаки старого/стокового фото, монтажа или несоответствия инструкции — "
                        "отклоняй с passed=false."
                    ),
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"Задача пользователя: {task}\nИнструкция для пруфа: {instruction}",
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"},
                        },
                    ],
                },
            ],
        )
        verdict = json.loads(response.choices[0].message.content)
        return verdict
    except Exception as exc:  # noqa: BLE001 - deliberate fail-closed boundary
        return {"passed": False, "confidence": 0.0, "reason": f"Ошибка валидации ИИ: {exc}"}
