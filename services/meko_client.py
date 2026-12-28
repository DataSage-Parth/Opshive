import os
import json
import httpx2

from contextlib import asynccontextmanager
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

DATAPACK_ID = os.getenv("MEKO_DATAPACK_ID", "").strip()


@asynccontextmanager
async def meko_session():
    if not all(os.getenv(name, "").strip() for name in ("MEKO_MCP_URL", "MEKO_API_KEY")):
        raise RuntimeError("Configure MEKO_MCP_URL and MEKO_API_KEY")
    headers = {
        "Authorization": f"Bearer {os.environ['MEKO_API_KEY']}",
        "User-Agent": "meko-mcp-installer/1.0"
    }

    async with httpx2.AsyncClient(
        headers=headers,
        timeout=60.0
    ) as client:

        async with streamable_http_client(
            os.environ["MEKO_MCP_URL"],
            http_client=client
        ) as (read, write):

            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session


def parse_response(data):
    if isinstance(data, str):
        try:
            return parse_response(json.loads(data))
        except json.JSONDecodeError:
            return data

    if isinstance(data, dict):
        if data.get("error"):
            raise RuntimeError("Meko reported a tool error")

        if set(data.keys()) == {"result"}:
            return parse_response(data["result"])

    return data


async def call_tool(name, arguments):
    if not arguments.get("datapack_id"):
        raise ValueError("Explicit Meko datapack required")
    async with meko_session() as session:
        result = await session.call_tool(
            name,
            arguments=arguments
        )

        data = result.model_dump(by_alias=True)

        if data.get("isError") or data.get("is_error"):
            raise RuntimeError("Meko tool call failed")

        structured = data.get("structuredContent")

        if structured is None:
            structured = data.get("structured_content")

        if structured is not None:
            return parse_response(structured)

        contents = data.get("content", [])

        if len(contents) == 1:
            text = contents[0].get("text")

            if text:
                return parse_response(text)

        return contents


async def create_conversation(agent_id, title):
    result = await call_tool(
        "conversation_create",
        {
            "agent_id": agent_id,
            "title": title,
            "datapack_id": DATAPACK_ID
        }
    )

    if isinstance(result, dict):
        conversation_id = (
            result.get("id")
            or result.get("conversation_id")
        )

        if conversation_id:
            return conversation_id

    raise RuntimeError(
        "Conversation ID not found"
    )


async def save_memory(
    text,
    conversation_id,
    agent_id,
    metadata=None
):
    return await call_tool(
        "memory_add",
        {
            "text": text,
            "conversation_id": conversation_id,
            "agent_id": agent_id,
            "datapack_id": DATAPACK_ID,
            "metadata": json.dumps(metadata or {})
        }
    )


async def search_memory(
    query,
    conversation_id,
    agent_id,
    limit=5
):
    response = await call_tool(
        "memory_search",
        {
            "query": query,
            "conversation_id": conversation_id,
            "agent_id": agent_id,
            "datapack_id": DATAPACK_ID,
            "limit": limit
        }
    )
    return {**response, "results": memory_rows(response)}


def memory_rows(response):
    if not isinstance(response, dict) or not isinstance(response.get("results"), list):
        raise ValueError("Malformed memory response")
    rows = []
    for item in response["results"]:
        if not isinstance(item, dict):
            raise ValueError("Malformed memory record")
        metadata = item.get("metadata")
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except ValueError:
                metadata = None
        if not isinstance(metadata, dict):
            metadata = {}
        # A missing field never becomes a trusted reference or verified status.
        if any(key in metadata and not isinstance(metadata[key], str)
               for key in ("incident_id", "status", "lifecycle")):
            metadata = {}
        rows.append({**item, "metadata": metadata})
    return rows


async def describe_datapack(conversation_id):
    return await call_tool(
        "datapack_describe",
        {
            "datapack_id": DATAPACK_ID,
            "conversation_id": conversation_id,
            "include_status": True
        }
    )
