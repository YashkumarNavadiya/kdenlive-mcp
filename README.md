# kdenlive-mcp

An open-source, **token-efficient Model Context Protocol (MCP)** server for **Kdenlive & MLT** multi-track video editing.

## Highlights
- **8 Compact Grouped Tools:** Covers project creation/inspection (`1080p24`, `1080p30`, `720p24`, `shorts_1080x1920`), media probing, multi-track playlists, MLT filters/transitions, headless rendering (`melt` or `ffmpeg`), batch macros, and Kdenlive GUI launch.
- **Zero External Python Dependencies:** Pure Python 3.10+ standard library (`xml.etree.ElementTree`, `subprocess`, `json`).

## Installation

```bash
pip install git+https://github.com/YashkumarNavadiya/kdenlive-mcp.git
```

## MCP Client Configuration

```json
{
  "mcpServers": {
    "kdenlive": {
      "command": "kdenlive-mcp"
    }
  }
}
```

## Tools (8)
- `kdenlive_status` — Check `kdenlive`, `melt`, `ffmpeg`, `ffprobe`
- `kdenlive_project` — `create`, `inspect`, `set_profile`, `validate`
- `kdenlive_media` — `probe`, `list_producers`, `add_clip`, `add_title`, `add_color`
- `kdenlive_timeline` — `list_tracks`, `add_track`, `insert_clip`, `remove_clip`, `add_blank`
- `kdenlive_effect` — `add_filter`, `add_transition`, `set_speed`
- `kdenlive_render` — `render_mp4`, `render_audio`, `export_frame`
- `kdenlive_batch` — Execute multiple tool calls in one turn
- `kdenlive_launch_gui` — Open a `.kdenlive` project in Kdenlive
