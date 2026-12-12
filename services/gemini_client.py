import os
import time

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

MODEL = os.environ["GEMINI_MODEL"]


def generate_response(prompt):
    start = time.perf_counter()

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    elapsed = time.perf_counter() - start

    usage = response.usage_metadata

    return {
        "response": response.text,
        "model": MODEL,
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