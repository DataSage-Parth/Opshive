import os
import time
from functools import lru_cache

from dotenv import load_dotenv
from google import genai

load_dotenv()

@lru_cache(maxsize=1)
def get_client():
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def generate_response(prompt):
    start = time.perf_counter()

    model = os.environ["GEMINI_MODEL"]
    response = get_client().models.generate_content(
        model=model,
        contents=prompt
    )

    elapsed = time.perf_counter() - start

    usage = response.usage_metadata

    return {
        "response": response.text,
        "model": model,
        "reported_model": getattr(response, "model_version", None),
        "input_tokens": (
            usage.prompt_token_count if usage else None
        ),
        "output_tokens": (
            usage.candidates_token_count if usage else None
        ),
        "total_tokens": (
            usage.total_token_count if usage else None
        ),
        "execution_time": round(elapsed, 3)
    }
