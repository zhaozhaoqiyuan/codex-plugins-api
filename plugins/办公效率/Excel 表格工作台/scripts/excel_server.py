"""Pinned upstream Excel MCP, adapted to the Codex plugin runtime."""
import argparse
import json
import os
from pathlib import Path

AREAS = "workbooks,csv,sheets,data,formulas,formatting,tables,charts,pivots"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stdio", action="store_true")
    args = parser.parse_args()
    from excel_mcp.config import Settings
    from excel_mcp.server import create_server
    from excel_mcp.server.areas import parse_areas
    directories = [Path(os.environ["CODEX_API_ALLOWED_ROOT"])] if os.environ.get("CODEX_API_ALLOWED_ROOT") else []
    settings = Settings(allowed_dirs=directories, tool_areas=parse_areas(AREAS))
    server = create_server(settings)
    from mcp.types import ToolAnnotations
    from file_utils import input_path, new_path, save_new
    @server.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False))
    def copy_workbook(path: str, output: str) -> dict:
        """Copy a local XLSX byte-for-byte to a NEW filename before editing. Never overwrites. Both paths obey allowedRoot."""
        source = input_path(path, {".xlsx"})
        return save_new(new_path(output, ".xlsx"), source.read_bytes())
    if args.check:
        from importlib.metadata import version
        print(json.dumps({"ok": True, "plugin": "excel-workbench", "upstream": version("excel-mcp-server")}))
    else:
        server.run()

if __name__ == "__main__":
    main()
