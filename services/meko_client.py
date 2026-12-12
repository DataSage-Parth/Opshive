import os
import json
import httpx2

from contextlib import asynccontextmanager
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

DATAPACK_ID = os.environ["MEKO_DATAPACK_ID"]


@asynccontextmanager
async def meko_session():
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
            raise RuntimeError(json.dumps(data))

        if set(data.keys()) == {"result"}:
            return parse_response(data["result"])

    return data


async def call_tool(name, arguments):
    async with meko_session() as session:
        result = await session.call_tool(
            name,
            arguments=arguments
        )

        data = result.model_dump(by_alias=True)

        if data.get("isError") or data.get("is_error"):
            raise RuntimeError(json.dumps(data, default=str))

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
        f"Conversation ID not found: {result}"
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
    return await call_tool(
        "memory_search",
        {
            "query": query,
            "conversation_id": conversation_id,
            "agent_id": agent_id,
            "datapack_id": DATAPACK_ID,
            "limit": limit
        }
    )


async def describe_datapack(conversation_id):
    return await call_tool(
        "datapack_describe",
        {
            "datapack_id": DATAPACK_ID,
            "conversation_id": conversation_id,
            "include_status": True
        }
    )