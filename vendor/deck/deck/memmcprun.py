"""Entry for the deck-memory MCP server (memory only), runnable from any folder: python -B /path/to/deck/memmcprun.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deck.interfaces import memmcp  # noqa: E402

sys.exit(memmcp.serve())
