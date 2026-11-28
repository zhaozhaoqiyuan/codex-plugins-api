"""Real MCP protocol tests against isolated HTTP contract fixtures. NO paid cloud generation."""
import asyncio
import base64
from collections import Counter
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import struct
import sys
import threading
from urllib.parse import urlsplit

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(sys.argv[1]).resolve();OUT=Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=False)
CACHE=Path(os.environ.get('CODEX_MEDIA_TEST_CACHE') or OUT/'cache').resolve()
NAMES={'openai':'openai-image-generation','fal':'fal-media-generation',
       'replicate':'replicate-media-generation','comfyui':'comfyui-media-generation'}
catalog=ROOT/'.agents/plugins/marketplace.json'
if catalog.exists():
    data=json.loads(catalog.read_text(encoding='utf-8-sig'))
    PLUGINS={provider:ROOT/next(e['source']['path'] for e in data['plugins'] if e['name']==name) for provider,name in NAMES.items()}
else:
    PLUGINS={provider:max((ROOT/'plugins/cache/codex-plugins-api'/name).glob('*/.codex-plugin/plugin.json'),
                         key=lambda p:tuple(map(int,p.parent.parent.name.split('.')))).parent.parent for provider,name in NAMES.items()}
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jS1sAAAAASUVORK5CYII=')
# This is a protocol fixture header, deliberately NOT claimed to be a playable video.
MP4=struct.pack('>I',24)+b'ftypisom'+b'\x00\x00\x02\x00isomiso2'
TOKEN='fixture-credential-DO-NOT-LOG';PROMPT='fixture-prompt-DO-NOT-LOG'
calls=Counter();auth_download=[];remote_jobs={};polls=Counter()


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,value,status=200,content_type='application/json'):
        raw=json.dumps(value).encode() if content_type=='application/json' else value
        self.send_response(status);self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        path=urlsplit(self.path).path;calls[('GET',path)]+=1
        if path.startswith('/media/') or path=='/view':
            auth_download.append(self.headers.get('Authorization'))
            if path=='/media/redirect':
                self.send_response(302);self.send_header('Location','http://127.0.0.2:1/should-not-be-called');self.end_headers();return
            if path=='/media/wrong.html':self.send(b'<html>not an image</html>',content_type='text/html');return
            self.send(MP4 if path.endswith('.mp4') else PNG,content_type='video/mp4' if path.endswith('.mp4') else 'image/png');return
        if path=='/v1/models' or path=='/system_stats':self.send({'data':[]});return
        if path.startswith('/v1/models/'):
            self.send({'latest_version':{'id':'a'*64,'openapi_schema':{'components':{'schemas':{'Input':{'type':'object','required':['prompt']}}}}}});return
        if path.startswith('/faljobs/'):
            rid=path.split('/')[2];polls[rid]+=1
            if path.endswith('/status'):
                self.send({'status':'IN_QUEUE' if polls[rid]==1 else 'COMPLETED'});return
            kind=remote_jobs[rid]
            url=BASE+'/media/'+{'video':'output.mp4','redirect':'redirect','html':'wrong.html'}.get(kind,'output.png')
            self.send({'video' if kind=='video' else 'images':{'url':url} if kind=='video' else [{'url':url}]});return
        if path.startswith('/v1/predictions/'):
            rid=path.rsplit('/',1)[1]
            self.send({'id':rid,'status':'succeeded','output':[BASE+('/media/output.mp4' if remote_jobs[rid]=='video' else '/media/output.png')]});return
        if path.startswith('/history/'):
            rid=path.rsplit('/',1)[1]
            self.send({rid:{'status':{'completed':True,'status_str':'success'},'outputs':{'7':{'images':[{'filename':'sample.png','subfolder':'fixture','type':'output'}]}}}});return
        if path=='/queue':self.send({'queue_pending':[[0,rid] for rid in remote_jobs if rid.startswith('comfy')],'queue_running':[]});return
        self.send({},404)
    def do_POST(self):
        path=urlsplit(self.path).path;calls[('POST',path)]+=1
        raw=self.rfile.read(int(self.headers.get('Content-Length','0')))
        if path=='/v1/images/edits':
            assert PNG in raw and b'name="image"' in raw
            self.send({'data':[{'b64_json':base64.b64encode(PNG).decode()}]});return
        body=json.loads(raw or '{}')
        if path=='/v1/images/generations':
            if body['prompt']=='bad-auth':self.send({'error':'DO-NOT-ECHO'},401);return
            if body['prompt']=='uncertain':self.connection.shutdown(2);self.connection.close();return
            self.send({'data':[{'b64_json':base64.b64encode(PNG).decode()}]});return
        if path.startswith('/fal-ai/'):
            rid='fal'+str(len(remote_jobs));remote_jobs[rid]=body.get('kind','image')
            if body.get('bad_origin'):
                self.send({'request_id':rid,'status_url':'https://untrusted.example/status','response_url':BASE+'/faljobs/'+rid,'cancel_url':BASE+'/faljobs/'+rid+'/cancel'});return
            self.send({'request_id':rid,'status_url':BASE+'/faljobs/'+rid+'/status','response_url':BASE+'/faljobs/'+rid,'cancel_url':BASE+'/faljobs/'+rid+'/cancel'});return
        if path.endswith('/cancel'):self.send({'status':'canceled'});return
        if path.endswith('/predictions'):
            rid='rep'+str(len(remote_jobs));remote_jobs[rid]=body['input'].get('kind','image')
            self.send({'id':rid,'status':'starting'});return
        if path=='/prompt':
            assert all('class_type' in v and 'inputs' in v for v in body['prompt'].values())
            rid='comfy'+str(len(remote_jobs));remote_jobs[rid]='image'
            self.send({'prompt_id':rid,'node_errors':{}});return
        if path=='/queue':
            for rid in body['delete']:remote_jobs.pop(rid,None)
            self.send({});return
        self.send({},404)
    def do_PUT(self):calls[('PUT',urlsplit(self.path).path)]+=1;self.send({})


http=ThreadingHTTPServer(('127.0.0.1',0),Handler);BASE='http://127.0.0.1:'+str(http.server_port)
threading.Thread(target=http.serve_forever,daemon=True).start()


def env_for(provider,with_key=True):
    env=dict(os.environ,PYTHONUTF8='1',CODEX_API_PLUGIN_CACHE=str(CACHE))
    for var in ('CODEX_IMAGE_API_KEY','FAL_KEY','REPLICATE_API_TOKEN','CODEX_API_ALLOWED_ROOT'):
        env.pop(var,None)
    cfg=dict(allowedRoot=str(OUT),apiBaseUrl=BASE+('/v1' if provider in ('openai','replicate') else ''))
    cfgdir=CACHE/'config';cfgdir.mkdir(parents=True,exist_ok=True)
    (cfgdir/(NAMES[provider]+'.json')).write_text(json.dumps(cfg),encoding='utf-8')
    if provider!='comfyui' and with_key:
        env[{'openai':'CODEX_IMAGE_API_KEY','fal':'FAL_KEY','replicate':'REPLICATE_API_TOKEN'}[provider]]=TOKEN
    return env


async def session(provider,fn,with_key=True):
    plugin=PLUGINS[provider]
    params=StdioServerParameters(command='powershell.exe',args=['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(plugin/'scripts/run.ps1')],cwd=str(plugin),env=env_for(provider,with_key))
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as c:
            await c.initialize();await fn(c)


async def call(c,name,args=None,error=False):
    r=await c.call_tool(name,args or {})
    assert bool(r.isError)==error,(name,r.content)
    if error:return r
    v=r.structuredContent or json.loads(r.content[0].text)
    return v.get('result',v)


async def main():
    sample=OUT/'original.png';sample.write_bytes(PNG);sample_hash=hashlib.sha256(PNG).hexdigest()
    for provider in NAMES:
        if provider=='comfyui':continue
        async def missing(c):
            before=sum(calls.values());r=await call(c,'media_backend_status')
            assert not r['credential_configured']
            await call(c,'submit_media_job',{'model':'test/image','inputs':{'prompt':PROMPT}},error=True)
            assert sum(calls.values())==before
        await session(provider,missing,False)
    print('MISSING KEY PASS: all cloud MCPs start and list tools without service keys; rejected submit makes zero network requests',flush=True)
    for provider in NAMES:
        async def operations(c):
            tools={t.name for t in (await c.list_tools()).tools}
            expected={'openai':4,'fal':5,'replicate':6,'comfyui':7}[provider]
            assert len(tools)==expected,(provider,tools)
            (OUT/(provider+'-tools.json')).write_text(json.dumps(sorted(tools)),encoding='utf-8')
            await call(c,'media_backend_status',{'probe':provider!='fal'})
            if provider=='replicate':assert (await call(c,'inspect_replicate_model',{'model':'test/image'}))['input_schema']['required']==['prompt']
            model={'openai':'fixture-image-model','fal':'fal-ai/fixture','replicate':'test/image','comfyui':'local-image'}[provider]
            inp={'1':{'class_type':'FixtureNode','inputs':{}}} if provider=='comfyui' else {'prompt':PROMPT}
            job=await call(c,'submit_media_job',{'model':model,'inputs':inp})
            jid=job['job_id']
            for _ in range(3):
                job=await call(c,'get_media_job',{'job_id':jid})
                if job['state']=='succeeded':break
            assert job['state']=='succeeded' and job['assets'],job
            target=OUT/(provider+'.png')
            args={'job_id':jid,'asset_index':0,'output_path':str(target)}
            saved=await call(c,'save_media_asset',args)
            assert target.read_bytes()==PNG and saved['sha256']==sample_hash
            await call(c,'save_media_asset',args,error=True)
            await call(c,'save_media_asset',{**args,'output_path':str(OUT/(provider+'-wrong.jpg'))},error=True)
            await call(c,'save_media_asset',{**args,'output_path':str(OUT.parent/(provider+'-escape.png'))},error=True)
            if provider=='openai':
                edit=await call(c,'submit_media_job',{'model':model,'inputs':{'prompt':PROMPT,'image_path':str(sample)}})
                assert edit['state']=='succeeded'
                denied=await call(c,'submit_media_job',{'model':model,'inputs':{'prompt':'bad-auth'}})
                assert denied['state']=='rejected' and '401' in denied['detail']
                before=calls[('POST','/v1/images/generations')]
                uncertain=await call(c,'submit_media_job',{'model':model,'inputs':{'prompt':'uncertain'}})
                assert uncertain['state']=='submission_unknown' and calls[('POST','/v1/images/generations')]==before+1
            elif provider in ('fal','replicate'):
                job=await call(c,'submit_media_job',{'model':model,'inputs':{'prompt':PROMPT,'kind':'video'}})
                for _ in range(3):
                    status=await call(c,'get_media_job',{'job_id':job['job_id']})
                    if status['state']=='succeeded':break
                output=OUT/(provider+'-fixture.mp4')
                await call(c,'save_media_asset',{'job_id':job['job_id'],'asset_index':0,'output_path':str(output)})
                assert output.read_bytes()==MP4
                cancelled=await call(c,'cancel_media_job',{'job_id':job['job_id']})
                assert cancelled['state']=='cancellation_requested'
                if provider=='replicate':
                    pinned=await call(c,'submit_media_job',{'model':model+':'+'a'*64,'inputs':{'prompt':PROMPT}})
                    assert pinned['state']=='starting' and calls[('POST','/v1/predictions')]==1
                else:
                    bad=await call(c,'submit_media_job',{'model':model,'inputs':{'bad_origin':True}})
                    assert bad['state']=='submission_unknown'
                    for bad_kind in ('redirect','html'):
                        bad=await call(c,'submit_media_job',{'model':model,'inputs':{'kind':bad_kind}})
                        for _ in range(3):
                            state=await call(c,'get_media_job',{'job_id':bad['job_id']})
                            if state['state']=='succeeded':break
                        destination=OUT/('rejected-'+bad_kind+'.png')
                        await call(c,'save_media_asset',{'job_id':bad['job_id'],'asset_index':0,'output_path':str(destination)},error=True)
                        assert not destination.exists()
            else:
                image=await call(c,'generate_local_image',{'prompt':PROMPT,'width':256,'height':256,'steps':1})
                assert image['state']=='queued'
                video=await call(c,'generate_local_video',{'prompt':PROMPT,'width':256,'height':256,'frames':5,'steps':1})
                assert video['state']=='queued'
                cancelled=await call(c,'cancel_media_job',{'job_id':video['job_id']})
                assert cancelled['state']=='cancellation_requested'
                await call(c,'generate_local_video',{'prompt':PROMPT,'frames':6},error=True)
            # Reopened MCP must recover existing task records across process/plugin restarts.
            (OUT/(provider+'-resume.json')).write_text(json.dumps({'job_id':jid}),encoding='utf-8')
        await session(provider,operations)
        async def resume(c):
            jid=json.loads((OUT/(provider+'-resume.json')).read_text())['job_id']
            r=await call(c,'get_media_job',{'job_id':jid});assert r['state']=='succeeded'
        await session(provider,resume)
        print('MEDIA MCP PASS:',provider,'real MCP, HTTP fixture, persistence, download integrity and output safeguards',flush=True)
    assert sample.read_bytes()==PNG and not any(auth_download),'Media download must not receive API Authorization'
    for log in (CACHE/'logs').glob('*.jsonl'):
        text=log.read_text(encoding='utf-8');assert TOKEN not in text and PROMPT not in text and '/media/' not in text
    assert not list(OUT.glob('*-wrong.jpg'))
    summary={'scope':'Local HTTP fixtures, NOT paid cloud generation or playable fixture-video validation',
             'tools':sum(len(json.loads((OUT/(p+'-tools.json')).read_text())) for p in NAMES),
             'providers':list(NAMES),'no_cloud_api_calls':True}
    (OUT/'result.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print('ALL MEDIA CONTRACT CHECKS PASSED: 4 MCP servers, 22 tools, no paid cloud calls; no tokens/prompts in request logs',flush=True)


try:asyncio.run(main())
finally:http.shutdown();http.server_close()
