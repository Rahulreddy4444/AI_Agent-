import asyncio
from pathlib import Path
from fastmcp import Client

# SERVER_FILE = "mcp_servers/weather_mcp_server.py"
# SAMPLE_INPUTS = {"get_current_time": {}, "get_city_weather": {"city": "Bangalore"}, "get_city": {}}

SERVER_FILE = "mcp_servers/KnowledgeBase/knowledgebase_server.py"
SAMPLE_INPUTS = {"search_knowledge_base": {"query": "What are the benefits of maternity leave?"}}


def result_to_text(result):
    parts = []
    for item in  result.content:
        if item.type == "text":
            parts.append(item.text)
    return "\n".join(parts).strip()


async def main():
    async with Client(Path(SERVER_FILE)) as client:
        tools = await client.list_tools()
        print(f"{SERVER_FILE} has {len(tools)} tools available.")
        print("Available tools:")
        for tool in tools:
            print(f"Tool Name: {tool.name}")
            print(f"Description: {tool.description}")
            print(f"Parameters: {tool.input_schema}")

            result = await client.call_tool(tool.name, SAMPLE_INPUTS.get(tool.name, {}))
            print(f"Result:", result_to_text(result))


asyncio.run(main())

