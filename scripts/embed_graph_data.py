#!/usr/bin/env python3
"""Embed graph.json into graph.data.js for offline graph.html viewing."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH_JSON = ROOT / "graph.json"
GRAPH_DATA_JS = ROOT / "graph.data.js"


def main() -> None:
    raw = GRAPH_JSON.read_text(encoding="utf-8")
    data = json.loads(raw)
    GRAPH_DATA_JS.write_text(
        "window.__GRAPH_DATA__ = " + json.dumps(data, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {GRAPH_DATA_JS} ({GRAPH_DATA_JS.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
