# QCB Research Map for AI agents

An [MCP](https://modelcontextprotocol.io) server that lets Claude, or any MCP client, search USC's Quantitative and Computational Biology faculty and 113 faculty in related USC departments by research interests, and look people up. It reads the map's published data, so you don't need a copy of this repository.

## Tools

| Tool | What it does |
| --- | --- |
| `search_faculty` | Ranks faculty by how strongly their papers use the topics in a free-text description of interests. It uses the same matcher as the map, so the ranking is the one the map shows, and it flags weak matches. Optional: QCB only or all, topics to leave out, how many to return, and whether to include emeritus faculty. |
| `get_faculty` | Everything about one person: title, department, research areas, topics, methods and how they're known, lab size, number of QCB PhD students, recent papers, grants (QCB faculty only), USC co-authors, most similar colleagues, email and links. |
| `similar_faculty` | The five people closest to someone, by research field or by technique. |
| `list_research_areas` | The map's research clusters and who is in each. |
| `faculty_by_method` | Who uses one of 37 quantitative and computational methods, at three levels: shown in their work, reported firsthand, or data the lab generates. |

Every answer carries the map's caveats: it knows nothing about who is taking students, funding or fit, and scores are relative to the best match.

## Add it

The server is one Python file, which needs Python 3.10 or newer and the `mcp` package (version 2).

**With [uv](https://docs.astral.sh/uv/)** (which installs `mcp` by itself), in Claude Code:

```bash
claude mcp add qcb-research-map -- uv run https://richardshizhang.github.io/QBA/faculty-map/mcp/server.py
```

In Claude Desktop, add this to `claude_desktop_config.json` (Settings → Developer → Edit Config):

```json
{
  "mcpServers": {
    "qcb-research-map": {
      "command": "uv",
      "args": ["run", "https://richardshizhang.github.io/QBA/faculty-map/mcp/server.py"]
    }
  }
}
```

**Without uv**, download `server.py`, install the package, and point the client at the file:

```bash
python3 -m pip install "mcp>=2.3,<3"
```

```bash
claude mcp add qcb-research-map -- python3 /path/to/server.py
```

Then ask things like "Which USC faculty work on protein design with machine learning?", "Tell me about Stacey Finley's lab" or "Who does single-cell analysis?".

## For developers

- `python3 mcp/server.py --local` reads `api/` and the match tables from this checkout instead of the website. Use it to test a build before it's published.
- `search_faculty` is a port of the matcher in `index.html` (`readText`, `splitRun`, `textDot`, `rankLinks`, `weakness`). After changing either one, run `python3 mcp/parity.py`. It checks the port against rankings captured from the page in `parity-cases.json`. The matcher needs no packages, so the check runs without `mcp` installed.
- The data comes from `scripts/build_api.py`, which `scripts/build_map_data.py` runs at the end.
