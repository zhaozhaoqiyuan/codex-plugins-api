"""Discover actual MCP tools from all catalog servers; no model/API inference calls."""
import asyncio
import json
import os
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
catalog = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text(encoding='utf-8-sig'))
semaphore = asyncio.Semaphore(2)


async def inventory(entry):
    plugin = ROOT / entry['source']['path']
    if not (plugin / '.mcp.json').exists():
        return entry['name'], []
    async with semaphore:
        params = StdioServerParameters(command='powershell.exe', args=[
            '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File',
            str(plugin / 'scripts/run.ps1')], cwd=str(plugin), env=dict(os.environ, PYTHONUTF8='1'))
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as client:
                await client.initialize()
                result = await client.list_tools()
                assert not result.nextCursor, 'Unexpected pagination; inventory must include every tool.'
                names = [tool.name for tool in result.tools]
                assert names and len(names) == len(set(names)), entry['name']
                print('MCP INVENTORY PASS:', entry['name'], len(names), flush=True)
                return entry['name'], names


async def main():
    result = dict(await asyncio.gather(*(inventory(entry) for entry in catalog['plugins'])))
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print('MCP TOTAL:', sum(bool(v) for v in result.values()), 'servers;', sum(map(len, result.values())), 'tools', flush=True)


asyncio.run(main())
