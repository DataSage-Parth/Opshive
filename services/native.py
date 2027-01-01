"""Only send fields supported by this server. Never retry a write."""
from benchmarks.native_context import discover, scoped_arguments
from services import meko_client


async def schemas():
    async with meko_client.meko_session() as session:
        return await discover(session)


def arguments(catalog, name, /, **values):
    schema = catalog.get(name)
    if not schema or not values.keys() <= schema.get("properties", {}).keys():
        raise ValueError("Incompatible Meko schema for " + name)
    return scoped_arguments(schema, values)


async def invoke(catalog, name, /, **values):
    args = arguments(catalog, name, **values)
    result = await meko_client.call_tool(name, args)
    if not isinstance(result, dict) or result.get("error"):
        raise RuntimeError("Unconfirmed Meko response")
    return result
