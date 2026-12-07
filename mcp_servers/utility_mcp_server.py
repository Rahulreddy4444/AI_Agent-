from datetime import datetime
from fastmcp import FastMCP

mcp = FastMCP("Utility MCP Server", "A server that provides utility functions like getting the current time, weather information, and searching a knowledge base.")

@mcp.tool()
def get_current_time():
    """
    Returns the current date and time in the format YYYY-MM-DD HH:MM:SS.
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

@mcp.tool()
def get_city():
    """
    Returns the name of a city.
    """
    return "Bangalore"



mcp.run()

