"""Do not load a developer's provider credentials while collecting tests."""
import os

os.environ.update(
    MEKO_API_KEY="dummy", MEKO_DATAPACK_ID="dummy", MEKO_DEMO_DATAPACK_ID="",
    MEKO_MCP_URL="http://127.0.0.1:1/mcp", GEMINI_API_KEY="dummy", GEMINI_MODEL="dummy",
    OPSHIVE_CAPTURE="0",
)
