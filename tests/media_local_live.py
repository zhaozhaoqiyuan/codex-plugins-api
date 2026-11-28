"""Actually generate a PNG and silent MP4 via the new ComfyUI MCP; never uses cloud credentials."""
import asyncio,hashlib,json,os,pathlib,struct,sys,time
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=False)
catalog=ROOT/'.agents/plugins/marketplace.json'
if catalog.exists():
    data=json.loads(catalog.read_text(encoding='utf-8-sig'))
    plugin=ROOT/next(x['source']['path'] for x in data['plugins'] if x['name']=='comfyui-media-generation')
else:
    plugin=max((ROOT/'plugins/cache/codex-plugins-api/comfyui-media-generation').glob('*/.codex-plugin/plugin.json'),
               key=lambda p:tuple(map(int,p.parent.parent.name.split('.')))).parent.parent
cache=OUT/'cache';(cache/'config').mkdir(parents=True)
(cache/'config/comfyui-media-generation.json').write_text(json.dumps({'allowedRoot':str(OUT),'apiBaseUrl':'http://127.0.0.1:8188'}),encoding='utf-8')
env=dict(os.environ,PYTHONUTF8='1',CODEX_API_PLUGIN_CACHE=str(cache))
async def main():
    params=StdioServerParameters(command='powershell.exe',args=['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(plugin/'scripts/run.ps1')],cwd=str(plugin),env=env)
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as c:
            await c.initialize()
            async def call(name,args):
                r=await c.call_tool(name,args);assert not r.isError,(name,r.content)
                value=r.structuredContent or json.loads(r.content[0].text);return value.get('result',value)
            assert (await call('media_backend_status',{'probe':True}))['backend_reachable']
            results=[]
            for kind,tool,args,filename in [
                ('image','generate_local_image',{'prompt':'a small red sailboat on a calm blue lake, clean illustration','width':512,'height':512,'steps':12,'seed':42},'真实本地图片.png'),
                ('video','generate_local_video',{'prompt':'A red ball slowly moving on a clean blue background, simple scene','width':256,'height':256,'frames':5,'steps':4,'seed':42},'真实本地短视频.mp4')]:
                result=await call(tool,args);assert result['state']=='queued',result
                job=result['job_id'];print('LOCAL JOB SUBMITTED:',kind,job,flush=True)
                deadline=time.monotonic()+1200
                while time.monotonic()<deadline:
                    status=await call('get_media_job',{'job_id':job})
                    if status['state']=='succeeded':break
                    assert status['state'] in ('queued','running'),status
                    await asyncio.sleep(5)
                else:raise AssertionError('Local generation timed out; task remains recorded, no automatic resubmit.')
                saved=await call('save_media_asset',{'job_id':job,'asset_index':0,'output_path':str(OUT/filename)})
                raw=(OUT/filename).read_bytes()
                if kind=='image':
                    assert raw.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>II',raw[16:24])==(512,512)
                else:assert raw[4:8]==b'ftyp' and len(raw)>1000
                results.append(dict(kind=kind,job_id=job,**saved))
                print('LOCAL REAL GENERATION PASS:',kind,saved['path'],saved['bytes'],'bytes',flush=True)
            (OUT/'real-generation.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
asyncio.run(main())
