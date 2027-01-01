# kdenlive-mcp

[![Kdenlive MCP server](https://mcprush.com/badge/yashkumarnavadiya-kdenlive-mcp/card.svg)](https://mcprush.com/to/yashkumarnavadiya-kdenlive-mcp?ref=badge)

[![PyPI](https://img.shields.io/pypi/v/kdenlive-studio-mcp.svg)](https://pypi.org/project/kdenlive-studio-mcp/) [![CI](https://github.com/YashkumarNavadiya/kdenlive-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/YashkumarNavadiya/kdenlive-mcp/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![MCP Registry](https://img.shields.io/badge/MCP_Registry-Published-38bdf8.svg)](https://registry.modelcontextprotocol.io/)

Token-efficient Model Context Protocol (MCP) server for Kdenlive & MLT video editing

## Highlights

- **Zero runtime dependencies** — pure Python standard library (`urllib`, `json`, `subprocess`, `ssl`), minimal supply-chain footprint.
- **Token-efficient output** — compact structured JSON responses designed to conserve LLM context.
- **Dual transport** — `stdio` (default for desktop clients) and `--http` (Streamable HTTP on `127.0.0.1:8000/mcp`).

## Quickstart & Client Configuration

### Claude Desktop / Cursor / VS Code (`uvx`)

```json
{
  "mcpServers": {
    "kdenlive": {
      "command": "uvx",
      "args": [
        "kdenlive-studio-mcp"
      ],
      "env": {
        "KDENLIVE_MCP_ALLOWED_ROOTS": "your-kdenlive-mcp-allowed-roots"
      }
    }
  }
}
```

### CLI Usage (`pip` / `pipx`)

```bash
pip install kdenlive-studio-mcp
kdenlive-studio-mcp           # stdio (default)
kdenlive-studio-mcp --http    # Streamable HTTP on 127.0.0.1:8000/mcp
```

## Tools (8)

| Tool | Description | Parameters |
|---|---|---|
| `kdenlive_status` | Check kdenlive, melt (MLT), ffmpeg, and ffprobe availability | — |
| `kdenlive_project` | Project ops: create, inspect, set_profile, validate | `action`*, `params` |
| `kdenlive_media` | Media & bin ops: probe, list_producers, add_clip, add_title, add_color | `action`*, `params` |
| `kdenlive_timeline` | Multi-track timeline ops: list_tracks, add_track, insert_clip, remove_clip, add_blank | `action`*, `params` |
| `kdenlive_effect` | Effects & transitions: add_filter, add_transition, set_speed | `action`*, `params` |
| `kdenlive_render` | Render ops: render_mp4, render_audio, export_frame | `action`*, `params` |
| `kdenlive_batch` | Execute multiple project/timeline/effect actions in one MCP call | `steps`* |
| `kdenlive_launch_gui` | Open a .kdenlive project in the Kdenlive desktop GUI | `project_path`* |

*Parameters marked with `*` are required.*

## Environment Variables

| Variable | Required | Secret | Description |
|---|---|---|---|
| `KDENLIVE_MCP_ALLOWED_ROOTS` | No | No | Configuration value for KDENLIVE_MCP_ALLOWED_ROOTS |

## Security & License

- Scanned with `bandit` and tested with `pytest` on every commit via GitHub Actions CI.
- Dependabot vulnerability alerts and automated security updates enabled.
- **License:** MIT — see [LICENSE](LICENSE).

<!-- mcp-name: io.github.YashkumarNavadiya/kdenlive-mcp -->
