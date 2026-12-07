import requests
from fastmcp import FastMCP

mcp = FastMCP("Weather MCP Server", "A server that provides weather information for a specified city.")

@mcp.tool()
def get_city_weather(city: str):
    """
    Returns the current weather information for a specified city.
    """
    url = f"https://wttr.in/{city}?format=3"
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # Raise an exception for HTTP errors
    return response.text if response.status_code == 200 else "Could not retrieve weather information."

mcp.run()
