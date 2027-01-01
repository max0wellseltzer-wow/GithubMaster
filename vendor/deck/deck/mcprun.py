"""Entry for the deck MCP server, runnable from any folder: python -B /path/to/deck/mcprun.py [--full]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deck.interfaces import mcp  # noqa: E402

sys.exit(mcp.serve(full=True if "--full" in sys.argv[1:] else None))
