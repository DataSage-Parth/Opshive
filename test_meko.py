import os
import asyncio
import httpx2
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()


async def main():
    url = os.environ["MEKO_MCP_URL"]

    headers = {
        "Authorization": f"Bearer {os.environ['MEKO_API_KEY']}",
        "User-Agent": "meko-mcp-installer/1.0"
    }

    print("Connecting to Meko...")

    async with httpx2.AsyncClient(
        headers=headers,
        timeout=60.0
    ) as client:

        async with streamable_http_client(
            url, http_client=client
        ) as (read, write):

            async with ClientSession(read, write) as session:

                await session.initialize()

                print("Meko connection successful!")

                tools = await session.list_tools()

                print("\nAvailable Meko tools:\n")

                for tool in tools.tools:
                    print(tool.name)

                print("\nAvailable datapacks:\n")

                result = await session.call_tool(
                    "datapack_list",
                    arguments={}
                )

                for content in result.content:
                    if hasattr(content, "text"):
                        print(content.text)


if __name__ == "__main__":
    asyncio.run(main())