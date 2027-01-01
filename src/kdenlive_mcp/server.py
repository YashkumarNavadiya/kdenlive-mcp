from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from kdenlive_mcp.http_transport import serve_http
from typing import Optional

logger = logging.getLogger("kdenlive_mcp")


def _resolve_bin(name: str) -> Optional[str]:
    override = os.environ.get(f"KDENLIVE_MCP_{name.upper()}")
    if override:
        return override if Path(override).exists() or shutil.which(override) else None
    return shutil.which(name)


def _check_allowed_path(path: str) -> Path:
    resolved = Path(path).expanduser().resolve()
    roots_raw = os.environ.get("KDENLIVE_MCP_ALLOWED_ROOTS", "").strip()
    if not roots_raw:
        return resolved
    roots = [Path(r).expanduser().resolve() for r in roots_raw.split(os.pathsep) if r.strip()]
    for root in roots:
        if resolved == root or root in resolved.parents:
            return resolved
    raise PermissionError(f"Path '{resolved}' is outside KDENLIVE_MCP_ALLOWED_ROOTS")


PROFILES: dict[str, dict[str, Any]] = {
    "1080p24": {"width": 1920, "height": 1080, "fps_num": 24, "fps_den": 1},
    "1080p30": {"width": 1920, "height": 1080, "fps_num": 30, "fps_den": 1},
    "720p24": {"width": 1280, "height": 720, "fps_num": 24, "fps_den": 1},
    "shorts_1080x1920": {"width": 1080, "height": 1920, "fps_num": 30, "fps_den": 1},
}


TOOLS: list[dict[str, Any]] = [
    {
        "name": "kdenlive_status",
        "description": "Check kdenlive, melt (MLT), ffmpeg, and ffprobe availability",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "kdenlive_project",
        "description": "Project ops: create, inspect, set_profile, validate",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "create",
                        "inspect",
                        "set_profile",
                        "validate"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "kdenlive_media",
        "description": "Media & bin ops: probe, list_producers, add_clip, add_title, add_color",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "probe",
                        "list_producers",
                        "add_clip",
                        "add_title",
                        "add_color"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "kdenlive_timeline",
        "description": "Multi-track timeline ops: list_tracks, add_track, insert_clip, remove_clip, add_blank",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "list_tracks",
                        "add_track",
                        "insert_clip",
                        "remove_clip",
                        "add_blank"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "kdenlive_effect",
        "description": "Effects & transitions: add_filter, add_transition, set_speed",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "add_filter",
                        "add_transition",
                        "set_speed"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "kdenlive_render",
        "description": "Render ops: render_mp4, render_audio, export_frame",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "render_mp4",
                        "render_audio",
                        "export_frame"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "kdenlive_batch",
        "description": "Execute multiple project/timeline/effect actions in one MCP call",
        "inputSchema": {
            "type": "object",
            "properties": {
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object"
                    }
                }
            },
            "required": [
                "steps"
            ]
        }
    },
    {
        "name": "kdenlive_launch_gui",
        "description": "Open a .kdenlive project in the Kdenlive desktop GUI",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {
                    "type": "string"
                }
            },
            "required": [
                "project_path"
            ]
        }
    }
]


def _load_xml(project_path: str) -> tuple[ET.ElementTree, ET.Element]:
    p = _check_allowed_path(project_path)
    if not p.is_file():
        raise FileNotFoundError(f"Kdenlive project not found: {project_path}")
    raw = p.read_text(encoding="utf-8")
    upper = raw.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise ValueError("Unsafe XML constructs (DOCTYPE/ENTITY) are not allowed")
    root = ET.fromstring(raw)  # nosec B314 - DOCTYPE/ENTITY explicitly rejected above
    return ET.ElementTree(root), root


def _save_xml(tree: ET.ElementTree, project_path: str) -> None:
    p = _check_allowed_path(project_path)
    ET.indent(tree, space="  ")
    tree.write(str(p), encoding="utf-8", xml_declaration=True)


def _next_id(root: ET.Element, prefix: str, tag: str) -> str:
    existing = {el.get("id", "") for el in root.findall(f".//{tag}")}
    idx = 1
    while f"{prefix}{idx}" in existing:
        idx += 1
    return f"{prefix}{idx}"


def kdenlive_status() -> dict[str, Any]:
    return {
        "kdenlive": shutil.which("kdenlive") or "",
        "melt": shutil.which("melt") or "",
        "ffmpeg": shutil.which("ffmpeg") or "",
        "ffprobe": shutil.which("ffprobe") or "",
    }


def create_project(out_path: str, profile: str = "1080p24", title: str = "Untitled Project") -> dict[str, Any]:
    prof = PROFILES.get(profile, PROFILES["1080p24"])
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    root = ET.Element("mlt", {"LC_NUMERIC": "C", "version": "7.0.0", "title": title})
    ET.SubElement(root, "profile", {
        "description": profile,
        "width": str(prof["width"]),
        "height": str(prof["height"]),
        "frame_rate_num": str(prof["fps_num"]),
        "frame_rate_den": str(prof["fps_den"]),
        "progressive": "1",
    })
    ET.SubElement(root, "playlist", {"id": "main_bin"})
    v1 = ET.SubElement(root, "playlist", {"id": "track_v1"})
    a1 = ET.SubElement(root, "playlist", {"id": "track_a1"})
    tractor = ET.SubElement(root, "tractor", {"id": "tractor0"})
    ET.SubElement(tractor, "track", {"producer": v1.get("id", "track_v1")})
    ET.SubElement(tractor, "track", {"producer": a1.get("id", "track_a1"), "hide": "video"})

    tree = ET.ElementTree(root)
    _save_xml(tree, str(out))
    return {"status": "created", "project_path": str(out), "profile": profile, **prof}


def inspect_project(project_path: str) -> dict[str, Any]:
    _, root = _load_xml(project_path)
    prof = root.find("profile")
    producers = [{"id": p.get("id"), "resource": _get_prop(p, "resource")} for p in root.findall("producer")]
    tracks = []
    for pl in root.findall("playlist"):
        pid = pl.get("id", "")
        if pid == "main_bin":
            continue
        entries = [dict(e.attrib) for e in pl.findall("entry")]
        tracks.append({"id": pid, "entry_count": len(entries), "entries": entries})
    return {
        "status": "ok",
        "title": root.get("title", ""),
        "profile": dict(prof.attrib) if prof is not None else {},
        "producers": producers,
        "tracks": tracks,
    }


def _get_prop(el: ET.Element, name: str) -> str:
    for prop in el.findall("property"):
        if prop.get("name") == name:
            return prop.text or ""
    return ""


def probe_media(media_path: str) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found in PATH")
    if not Path(media_path).is_file():
        raise FileNotFoundError(f"Media not found: {media_path}")
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height", "-of", "json", media_path],
        capture_output=True, text=True, check=True, timeout=15,
    )
    return json.loads(proc.stdout)


def add_producer(project_path: str, resource: str, producer_id: str | None = None, length_frames: int = 120) -> dict[str, Any]:
    tree, root = _load_xml(project_path)
    pid = producer_id or _next_id(root, "producer", "producer")
    prod = ET.SubElement(root, "producer", {"id": pid, "in": "0", "out": str(max(1, length_frames - 1))})
    prop = ET.SubElement(prod, "property", {"name": "resource"})
    prop.text = resource
    main_bin = root.find("playlist[@id='main_bin']")
    if main_bin is not None:
        ET.SubElement(main_bin, "entry", {"producer": pid, "in": "0", "out": str(max(1, length_frames - 1))})
    _save_xml(tree, project_path)
    return {"status": "added", "producer_id": pid, "resource": resource, "length_frames": length_frames}


def insert_clip(project_path: str, track_id: str, producer_id: str, in_frame: int = 0, out_frame: int = 119) -> dict[str, Any]:
    tree, root = _load_xml(project_path)
    pl = root.find(f"playlist[@id='{track_id}']")
    if pl is None:
        raise KeyError(f"Track not found: {track_id}")
    if root.find(f"producer[@id='{producer_id}']") is None:
        raise KeyError(f"Producer not found: {producer_id}")
    ET.SubElement(pl, "entry", {"producer": producer_id, "in": str(in_frame), "out": str(out_frame)})
    _save_xml(tree, project_path)
    return {"status": "inserted", "track_id": track_id, "producer_id": producer_id, "in": in_frame, "out": out_frame}


def add_filter(project_path: str, target_id: str, mlt_service: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    tree, root = _load_xml(project_path)
    target = root.find(f".//*[@id='{target_id}']")
    if target is None:
        raise KeyError(f"Target not found: {target_id}")
    flt = ET.SubElement(target, "filter", {"id": _next_id(root, "filter", "filter")})
    srv = ET.SubElement(flt, "property", {"name": "mlt_service"})
    srv.text = mlt_service
    for k, v in (params or {}).items():
        p = ET.SubElement(flt, "property", {"name": str(k)})
        p.text = str(v)
    _save_xml(tree, project_path)
    return {"status": "added", "target_id": target_id, "mlt_service": mlt_service}


def add_transition(project_path: str, mlt_service: str = "luma", a_track: int = 0, b_track: int = 1, in_frame: int = 0, out_frame: int = 24) -> dict[str, Any]:
    tree, root = _load_xml(project_path)
    tractor = root.find("tractor")
    if tractor is None:
        raise RuntimeError("No tractor in project")
    tr = ET.SubElement(tractor, "transition", {"id": _next_id(root, "transition", "transition"), "in": str(in_frame), "out": str(out_frame)})
    for k, v in (("mlt_service", mlt_service), ("a_track", a_track), ("b_track", b_track)):
        p = ET.SubElement(tr, "property", {"name": k})
        p.text = str(v)
    _save_xml(tree, project_path)
    return {"status": "added", "mlt_service": mlt_service, "a_track": a_track, "b_track": b_track}


def render_mp4(project_path: str, out_mp4: str) -> dict[str, Any]:
    info = inspect_project(project_path)
    out = Path(out_mp4)
    out.parent.mkdir(parents=True, exist_ok=True)
    melt = _resolve_bin("melt")
    if melt:
        subprocess.run([melt, project_path, "-consumer", f"avformat:{out}", "vcodec=libopenh264", "acodec=aac"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        return {"status": "rendered", "engine": "melt", "out_mp4": str(out)}

    ffmpeg = _resolve_bin("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("Neither melt nor ffmpeg found in PATH")
    prod_map = {p["id"]: p["resource"] for p in info["producers"] if p.get("id") and p.get("resource")}
    clips: list[str] = []
    for tr in info["tracks"]:
        for ent in tr["entries"]:
            res = prod_map.get(ent.get("producer", ""), "")
            if res and Path(res).is_file():
                clips.append(res)
    if not clips:
        raise RuntimeError("No renderable file producers found in timeline")

    with tempfile.TemporaryDirectory() as tmp_dir:
        concat_txt = Path(tmp_dir) / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{c}'" for c in clips) + "\n", encoding="utf-8")
        subprocess.run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:v", "libopenh264", "-b:v", "2M", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300,
        )
    return {"status": "rendered", "engine": "ffmpeg", "out_mp4": str(out)}


def _dispatch_tool(tool_name: str, tool_args: dict[str, Any]) -> dict[str, Any]:
    if tool_name == "kdenlive_status":
        return kdenlive_status()
    if tool_name == "kdenlive_launch_gui":
        kden = shutil.which("kdenlive")
        if not kden:
            raise RuntimeError("kdenlive GUI not installed in PATH")
        subprocess.Popen([kden, str(tool_args["project_path"])], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"status": "launched", "project_path": str(tool_args["project_path"])}
    if tool_name == "kdenlive_batch":
        steps = tool_args.get("steps") or []
        results = [_dispatch_tool(str(s.get("tool") or ""), s.get("arguments") or {}) for s in steps if isinstance(s, dict)]
        return {"status": "ok", "count": len(results), "results": results}

    act = str(tool_args.get("action") or "")
    p = tool_args.get("params") or {}

    if tool_name == "kdenlive_project":
        if act == "create":
            return create_project(str(p["out_path"]), str(p.get("profile", "1080p24")), str(p.get("title", "Untitled Project")))
        if act in {"inspect", "validate"}:
            return inspect_project(str(p["project_path"]))
        if act == "set_profile":
            tree, root = _load_xml(str(p["project_path"]))
            prof = PROFILES[str(p["profile"])]
            el = root.find("profile")
            if el is not None:
                el.set("description", str(p["profile"]))
                el.set("width", str(prof["width"]))
                el.set("height", str(prof["height"]))
                el.set("frame_rate_num", str(prof["fps_num"]))
                el.set("frame_rate_den", str(prof["fps_den"]))
            _save_xml(tree, str(p["project_path"]))
            return {"status": "updated", "profile": str(p["profile"])}

    if tool_name == "kdenlive_media":
        if act == "probe":
            return probe_media(str(p["media_path"]))
        if act == "list_producers":
            return {"producers": inspect_project(str(p["project_path"]))["producers"]}
        if act == "add_clip":
            return add_producer(str(p["project_path"]), str(p["media_path"]), p.get("producer_id"), int(p.get("length_frames", 120)))
        if act == "add_color":
            return add_producer(str(p["project_path"]), f"color:{p.get('color_hex', '#000000')}", p.get("producer_id"), int(p.get("length_frames", 120)))
        if act == "add_title":
            return add_producer(str(p["project_path"]), f"kdenlivetitle:{p.get('text', 'Title')}", p.get("producer_id"), int(p.get("length_frames", 120)))

    if tool_name == "kdenlive_timeline":
        if act == "list_tracks":
            return {"tracks": inspect_project(str(p["project_path"]))["tracks"]}
        if act == "add_track":
            tree, root = _load_xml(str(p["project_path"]))
            tid = str(p.get("track_id") or _next_id(root, "track_v", "playlist"))
            ET.SubElement(root, "playlist", {"id": tid})
            tractor = root.find("tractor")
            if tractor is not None:
                attrs = {"producer": tid}
                if p.get("type") == "audio":
                    attrs["hide"] = "video"
                ET.SubElement(tractor, "track", attrs)
            _save_xml(tree, str(p["project_path"]))
            return {"status": "added", "track_id": tid}
        if act == "insert_clip":
            return insert_clip(str(p["project_path"]), str(p.get("track_id", "track_v1")), str(p["producer_id"]), int(p.get("in_frame", 0)), int(p.get("out_frame", 119)))
        if act == "add_blank":
            tree, root = _load_xml(str(p["project_path"]))
            pl = root.find(f"playlist[@id='{p.get('track_id', 'track_v1')}']")
            if pl is None:
                raise KeyError("Track not found")
            ET.SubElement(pl, "blank", {"length": str(int(p.get("frames", 24)))})
            _save_xml(tree, str(p["project_path"]))
            return {"status": "added", "frames": int(p.get("frames", 24))}
        if act == "remove_clip":
            tree, root = _load_xml(str(p["project_path"]))
            pl = root.find(f"playlist[@id='{p.get('track_id', 'track_v1')}']")
            if pl is None:
                raise KeyError("Track not found")
            entries = pl.findall("entry")
            idx = int(p.get("index", 0))
            if not (0 <= idx < len(entries)):
                raise IndexError("Clip index out of range")
            pl.remove(entries[idx])
            _save_xml(tree, str(p["project_path"]))
            return {"status": "removed", "index": idx}

    if tool_name == "kdenlive_effect":
        if act == "add_filter":
            return add_filter(str(p["project_path"]), str(p["target_id"]), str(p["mlt_service"]), p.get("params"))
        if act == "add_transition":
            return add_transition(str(p["project_path"]), str(p.get("mlt_service", "luma")), int(p.get("a_track", 0)), int(p.get("b_track", 1)), int(p.get("in_frame", 0)), int(p.get("out_frame", 24)))
        if act == "set_speed":
            return add_filter(str(p["project_path"]), str(p["target_id"]), "timewarp", {"speed": p.get("speed", 1.0)})

    if tool_name == "kdenlive_render":
        if act == "render_mp4":
            return render_mp4(str(p["project_path"]), str(p["out_mp4"]))
        if act == "export_frame":
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                raise RuntimeError("ffmpeg not found")
            subprocess.run([ffmpeg, "-y", "-ss", str(p.get("time_sec", 0)), "-i", str(p["media_path"]), "-frames:v", "1", str(p["out_png"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"status": "exported", "out_png": str(p["out_png"])}
        if act == "render_audio":
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                raise RuntimeError("ffmpeg not found")
            subprocess.run([ffmpeg, "-y", "-i", str(p["media_path"]), "-vn", "-c:a", "aac", str(p["out_audio"])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"status": "exported", "out_audio": str(p["out_audio"])}

    raise ValueError(f"Unknown tool/action: {tool_name}/{act}")


PROMPTS: list[dict[str, Any]] = [
    {
        "name": "create_youtube_short",
        "description": "Scaffold a 1080x1920 vertical YouTube Short .kdenlive project with title, video clip, and MP4 render",
        "arguments": [
            {"name": "project_path", "description": "Output .kdenlive file path", "required": True},
            {"name": "clip_path", "description": "Source video clip path", "required": True},
        ],
    },
    {
        "name": "assemble_highlight_reel",
        "description": "Combine multiple clips with luma transitions and render a 1080p30 MP4",
        "arguments": [{"name": "project_path", "description": "Output .kdenlive file path", "required": True}],
    },
]

RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "kdenlive://profiles",
        "name": "Kdenlive Video Profiles",
        "description": "Supported built-in video resolution and framerate profiles",
        "mimeType": "application/json",
    }
]


def handle_rpc_request(req: dict[str, Any]) -> Optional[dict[str, Any]]:
    method = req.get("method")
    params = req.get("params", {}) or {}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req.get("id"),
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}, "prompts": {}, "resources": {}},
                "serverInfo": {"name": "kdenlive-mcp", "version": "0.1.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req.get("id"), "result": {"tools": TOOLS}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req.get("id"), "result": {"prompts": PROMPTS}}
    if method == "prompts/get":
        pname = str(params.get("name") or "")
        pargs = params.get("arguments") or {}
        if pname == "create_youtube_short":
            msg = (
                f"Use kdenlive_batch to create a 'shorts_1080x1920' project at {pargs.get('project_path', 'short.kdenlive')}, "
                f"add clip {pargs.get('clip_path', 'clip.mp4')}, insert it onto track_v1, and render_mp4."
            )
            return {"jsonrpc": "2.0", "id": req.get("id"), "result": {"messages": [{"role": "user", "content": {"type": "text", "text": msg}}]}}
        if pname == "assemble_highlight_reel":
            msg = f"Use kdenlive_project (1080p30) at {pargs.get('project_path', 'reel.kdenlive')}, add clips, insert onto timeline with luma transitions, and render."
            return {"jsonrpc": "2.0", "id": req.get("id"), "result": {"messages": [{"role": "user", "content": {"type": "text", "text": msg}}]}}
        return {"jsonrpc": "2.0", "id": req.get("id"), "error": {"code": -32602, "message": f"Unknown prompt: {pname}"}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req.get("id"), "result": {"resources": RESOURCES}}
    if method == "resources/read":
        uri = str(params.get("uri") or "")
        if uri == "kdenlive://profiles":
            return {"jsonrpc": "2.0", "id": req.get("id"), "result": {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(PROFILES, indent=2)}]}}
        return {"jsonrpc": "2.0", "id": req.get("id"), "error": {"code": -32602, "message": f"Unknown resource: {uri}"}}
    if method == "tools/call":
        try:
            res = _dispatch_tool(str(params.get("name") or ""), params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": req.get("id"), "result": {"content": [{"type": "text", "text": json.dumps(res)}]}}
        except Exception as exc:
            logger.exception("Tool call failed: %s", params.get("name"))
            return {"jsonrpc": "2.0", "id": req.get("id"), "error": {"code": -32602, "message": str(exc)}}
    return {"jsonrpc": "2.0", "id": req.get("id"), "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> None:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--http", action="store_true", help="Run Streamable HTTP transport instead of stdio")
    parser.add_argument("--host", default=os.environ.get("MCP_HTTP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MCP_HTTP_PORT", "8000")))
    args, _ = parser.parse_known_args()
    if args.http or os.environ.get("MCP_TRANSPORT", "").strip().lower() == "http":
        serve_http(server_name="kdenlive-mcp", tools_count=len(TOOLS), rpc_handler=handle_rpc_request, host=args.host, port=args.port)
        return
    level_name = os.environ.get("LOG_LEVEL", "WARNING").upper()
    if "--log-level" in sys.argv:
        idx = sys.argv.index("--log-level")
        if idx + 1 < len(sys.argv):
            level_name = sys.argv[idx + 1].upper()
    logging.basicConfig(stream=sys.stderr, level=getattr(logging, level_name, logging.WARNING), format="%(levelname)s:%(name)s:%(message)s")
    logger.info("Starting kdenlive-mcp stdio server")
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError:
            continue
        resp = handle_rpc_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
