# kdenlive-mcp

[![Kdenlive MCP server](https://mcprush.com/badge/yashkumarnavadiya-kdenlive-mcp/card.svg)](https://mcprush.com/to/yashkumarnavadiya-kdenlive-mcp?ref=badge)

[![CI](https://github.com/YashkumarNavadiya/kdenlive-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/YashkumarNavadiya/kdenlive-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

An open-source, **token-efficient Model Context Protocol (MCP)** server for **Kdenlive & MLT** multi-track video editing.

## Highlights
- **8 Compact Grouped Tools:** Covers project creation/inspection (`1080p24`, `1080p30`, `720p24`, `shorts_1080x1920`), media probing, multi-track playlists, MLT filters/transitions, headless rendering (`melt` or `ffmpeg`), batch macros, and Kdenlive GUI launch.
- **MCP Prompts & Resources:** Exposes `kdenlive://profiles` and workflow prompts (`create_youtube_short`, `assemble_highlight_reel`).
- **Zero External Python Dependencies:** Pure Python 3.10+ standard library.
- **Optional Directory Sandboxing:** Restrict file access with `KDENLIVE_MCP_ALLOWED_ROOTS`.

## Prerequisites
- **Python 3.10+**
- **`ffmpeg` & `ffprobe`** (required for probing and fallback rendering)
- **`melt` & `kdenlive`** (optional, for native MLT rendering and GUI launch)

## Installation & Quick Setup

### Option 1: Zero-Install with `uvx` (Recommended)
Add directly to your MCP client config without cloning:

```json
{
  "mcpServers": {
    "kdenlive": {
      "command": "uvx",
      "args": ["kdenlive-studio-mcp"]
    }
  }
}
```

### Option 2: Install with `pip`
```bash
pip install kdenlive-studio-mcp
```

## Client Configuration Locations
- **Claude Desktop (macOS):** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Claude Desktop (Windows):** `%APPDATA%\Claude\claude_desktop_config.json`
- **Claude Desktop (Linux):** `~/.config/Claude/claude_desktop_config.json`
- **Cursor / VS Code:** `.cursor/mcp.json` or `.vscode/mcp.json`

### Example with Environment Variables & Sandboxing
```json
{
  "mcpServers": {
    "kdenlive": {
      "command": "kdenlive-mcp",
      "env": {
        "KDENLIVE_MCP_ALLOWED_ROOTS": "/path/to/videos:/path/to/projects",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

## Environment Variables
| Variable | Description |
| :--- | :--- |
| `KDENLIVE_MCP_ALLOWED_ROOTS` | Optional `:` (or `;` on Windows) separated list of allowed directories |
| `KDENLIVE_MCP_MELT` | Custom path to `melt` binary |
| `KDENLIVE_MCP_FFMPEG` | Custom path to `ffmpeg` binary |
| `KDENLIVE_MCP_FFPROBE` | Custom path to `ffprobe` binary |
| `KDENLIVE_MCP_KDENLIVE` | Custom path to `kdenlive` GUI binary |
| `LOG_LEVEL` | Diagnostic logging to `stderr` (`DEBUG`, `INFO`, `WARNING`) |

## Tools (8)
- `kdenlive_status` — Check `kdenlive`, `melt`, `ffmpeg`, `ffprobe`
- `kdenlive_project` — `create`, `inspect`, `set_profile`, `validate`
- `kdenlive_media` — `probe`, `list_producers`, `add_clip`, `add_title`, `add_color`
- `kdenlive_timeline` — `list_tracks`, `add_track`, `insert_clip`, `remove_clip`, `add_blank`
- `kdenlive_effect` — `add_filter`, `add_transition`, `set_speed`
- `kdenlive_render` — `render_mp4`, `render_audio`, `export_frame`
- `kdenlive_batch` — Execute multiple tool calls in one turn
- `kdenlive_launch_gui` — Open a `.kdenlive` project in Kdenlive

## Example Prompts
- *"Create a `shorts_1080x1920` Kdenlive project at `~/Videos/short.kdenlive`, add `intro.mp4` and `main.mp4` with a luma transition, and render to `out.mp4`."*
- *"Inspect `~/Videos/edit.kdenlive` and add a brightness filter to `producer1`."*

## Troubleshooting
- Logs go to `stderr` (`LOG_LEVEL=DEBUG` or `--log-level DEBUG`) so `stdout` stays strictly valid JSON-RPC.
- If `melt` is not installed, `kdenlive_render` automatically falls back to `ffmpeg`.

## License
MIT — see [LICENSE](LICENSE).

---

*Independent community MCP server; not affiliated with KDE or Kdenlive.*

<!-- mcp-name: io.github.YashkumarNavadiya/kdenlive-mcp -->
