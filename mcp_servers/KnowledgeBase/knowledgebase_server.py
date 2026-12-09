from fastmcp import FastMCP
from rag import search
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("Knowledge Base MCP Server", "A server that provides access to a knowledge base and allows users to ask questions and retrieve relevant information.")

@mcp.tool()
def search_knowledge_base(query):
    """
    Searches the zorvex technologies company knowledge base: leave, HR, medical, hiring, tech, incident
    reports and travel expense policies. use it for any quesiton about the company policies or documents returns the most relevant passages with their source.
    """

    results = search(query, top_k=3)

    logger.info(f"🔍 Search results for query: '{query}'")
    for r in results:
        logger.info(f"  ⤷ Similarity: {r['similarity']:.4f}, Source: {r['source']}, Size: {r['size']}")
        logger.info(f"      Text: {r['text'][:100]}...")  # Log first 100 characters of the text

    blocks = []
    for r in results:
        sourceFilename = r['source']
        chunkId = r['chunk_id'] if 'chunk_id' in r else None
        chunktext = r['text']

        header = f"[{sourceFilename} #{chunkId}]"
        block = f"{header}\n{chunktext}"
        blocks.append(block)

    return "\n\n".join(blocks)


mcp.run()

