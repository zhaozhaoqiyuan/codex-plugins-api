"""Codex media adapters. No credentials, backend, or GPU required at MCP startup."""
import argparse
import base64
import binascii
from contextlib import ExitStack
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import re
import time
from urllib.parse import quote, urlencode, urlsplit
import uuid

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from file_utils import input_path, new_path, save_new

ROOT = Path(__file__).resolve().parent.parent
PROFILE = json.loads((ROOT/'media-profile.json').read_text(encoding='utf-8-sig'))
PROVIDER, NAME = PROFILE['provider'], PROFILE['name']
server = FastMCP(NAME, log_level='ERROR')
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=True)
MAX_JSON = 48 * 1024 * 1024
MAX_MEDIA = 100 * 1024 * 1024


class ServiceError(ValueError):
    def __init__(self, status):
        self.status = status
        super().__init__('Service HTTP '+str(status)+'; check model access, input schema, balance, and service dashboard. No automatic retry.')


def cache_root():
    return Path(os.environ.get('CODEX_API_PLUGIN_CACHE') or
                Path(os.environ.get('LOCALAPPDATA', str(Path.home())))/'CodexApiPlugins')


def settings():
    file = cache_root()/'config'/(NAME+'.json')
    value = json.loads(file.read_text(encoding='utf-8-sig')) if file.exists() else {}
    cfg = dict(PROFILE['defaults'], **value)
    base = cfg['apiBaseUrl'].rstrip('/')
    parsed = urlsplit(base)
    local = parsed.hostname in ('127.0.0.1', 'localhost', '::1')
    if parsed.username or parsed.password or parsed.query or parsed.fragment or not parsed.hostname:
        raise ValueError('Invalid apiBaseUrl; use an origin with an optional API path and no credentials/query.')
    if parsed.scheme != 'https' and not (local and parsed.scheme == 'http'):
        raise ValueError('API endpoints require HTTPS; HTTP is supported only on loopback.')
    if PROVIDER == 'comfyui' and not local:
        raise ValueError('This ComfyUI edition connects only to a loopback backend.')
    cfg['apiBaseUrl'] = base
    cfg['loopback'] = local
    return cfg


def emit(operation, state, job_id='', http_status=None):
    # Deliberately exclude prompts, inputs, response bodies, credentials and URLs.
    record = {'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'plugin': NAME, 'operation': operation, 'state': state, 'job_id': job_id}
    if http_status is not None:
        record['http_status'] = http_status
    folder = cache_root()/'logs'
    folder.mkdir(parents=True, exist_ok=True)
    with (folder/(NAME+'.requests.jsonl')).open('a', encoding='utf-8') as f:
        f.write(json.dumps(record)+'\n')


def credentials(cfg):
    if PROVIDER == 'comfyui':
        return {}
    env_name = cfg['credentialEnv']
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,100}', env_name):
        raise ValueError('credentialEnv must be an environment variable name.')
    key = os.environ.get(env_name, '')
    if not key:
        raise ValueError('Set '+env_name+' for this service, then restart Codex. No generation was submitted.')
    if len(key) > 8192 or any(ord(c) < 33 or ord(c) > 126 for c in key):
        raise ValueError('Invalid credential header characters.')
    return {'Authorization': ('Key ' if PROVIDER == 'fal' else 'Bearer ')+key}


def api_url(route):
    return settings()['apiBaseUrl']+route


def validate_api_url(url, cfg):
    a, b = urlsplit(url), urlsplit(cfg['apiBaseUrl'])
    if (a.scheme, a.netloc) != (b.scheme, b.netloc) or a.username or a.password or a.fragment:
        raise ValueError('Service returned a URL outside the configured API origin.')
    if b.path and not (a.path == b.path or a.path.startswith(b.path+'/')):
        raise ValueError('Service returned a URL outside the configured API path.')


def call_api(method, url, *, body=None, form=None, files=None, cfg=None):
    cfg = cfg or settings()
    validate_api_url(url, cfg)
    headers = {'User-Agent': 'CodexApiMedia/1.0', **credentials(cfg)}
    try:
        with httpx.Client(timeout=httpx.Timeout(180, connect=15), follow_redirects=False,
                          trust_env=not cfg['loopback']) as client:
            with client.stream(method, url, json=body, data=form, files=files, headers=headers) as response:
                emit(method, 'http-response', http_status=response.status_code)
                if response.status_code >= 300:
                    # Do not echo provider error text, which may contain customer inputs.
                    raise ServiceError(response.status_code)
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > MAX_JSON:
                        raise ValueError('Service JSON exceeds 48 MiB.')
        return json.loads(raw) if raw else {}
    except httpx.HTTPError:
        raise ValueError('Service connection/timeout failed. A submitted job may already exist; do not blindly resubmit.') from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError('Service returned invalid JSON. Check its dashboard before resubmitting.') from None


def job_dir(job_id):
    if not re.fullmatch(r'[a-f0-9]{32}', job_id):
        raise ValueError('Use the local job_id returned by this plugin.')
    return cache_root()/'data'/NAME/'jobs'/job_id


def store_job(job):
    folder = job_dir(job['job_id'])
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder/(uuid.uuid4().hex+'.tmp')
    temp.write_text(json.dumps(job, ensure_ascii=False), encoding='utf-8')
    os.replace(temp, folder/'job.json')


def load_job(job_id):
    file = job_dir(job_id)/'job.json'
    if not file.is_file():
        raise ValueError('Job not found in this plugin\'s persistent data directory.')
    return json.loads(file.read_text(encoding='utf-8'))


def public_job(job):
    return {k: job[k] for k in ('job_id', 'provider', 'model', 'state', 'remote_id', 'detail') if k in job} | {
        'assets': [{'index': i, 'format': a.get('format', 'unknown')} for i, a in enumerate(job.get('assets', []))]}


def content_format(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'): return '.png'
    if data.startswith(b'\xff\xd8\xff'): return '.jpg'
    if data.startswith((b'GIF87a', b'GIF89a')): return '.gif'
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP': return '.webp'
    if len(data) >= 12 and data[4:8] == b'ftyp': return '.mp4'
    if data.startswith(b'\x1a\x45\xdf\xa3'): return '.webm'
    raise ValueError('Result is not a supported PNG/JPEG/WebP/GIF/MP4/WebM file.')


def allowed_download(url, cfg):
    u = urlsplit(url)
    if u.username or u.password or u.fragment or not u.hostname:
        raise ValueError('Invalid media URL.')
    origin = urlsplit(cfg['apiBaseUrl'])
    if cfg['loopback'] and (u.scheme, u.netloc) == (origin.scheme, origin.netloc):
        return
    hosts = cfg['downloadHosts']
    if u.scheme != 'https' or u.port not in (None, 443) or not any(
            u.hostname == h or u.hostname.endswith('.'+h) for h in hosts if re.fullmatch(r'[a-z0-9.-]+', h)):
        raise ValueError('Media host is outside downloadHosts; review and configure the service\'s actual media CDN.')


def assets_from(value, cfg):
    found = []
    def walk(item):
        if isinstance(item, dict):
            for val in item.values(): walk(val)
        elif isinstance(item, list):
            for val in item: walk(val)
        elif isinstance(item, str) and item.startswith(('https://','http://')):
            try: allowed_download(item, cfg)
            except ValueError: return
            if item not in found: found.append(item)
    walk(value)
    if len(found) > 32: raise ValueError('Result contains more than 32 media URLs.')
    return [{'url': url, 'format': 'remote'} for url in found]


def download(url, cfg):
    for _ in range(4):
        allowed_download(url, cfg)
        u = urlsplit(url)
        local = u.hostname in ('127.0.0.1','localhost','::1')
        with httpx.Client(timeout=httpx.Timeout(90, connect=15), follow_redirects=False,
                          trust_env=not local) as client:
            with client.stream('GET', url, headers={'User-Agent':'CodexApiMedia/1.0'}) as response:
                if 300 <= response.status_code < 400:
                    from urllib.parse import urljoin
                    url = urljoin(url, response.headers.get('Location',''))
                    continue
                if response.status_code != 200:
                    raise ValueError('Media download HTTP '+str(response.status_code)+'. Refresh the job or check result expiry.')
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > MAX_MEDIA: raise ValueError('Media file exceeds 100 MiB.')
                return bytes(data)
    raise ValueError('Too many media redirects.')


@server.tool(annotations=READ)
def media_backend_status(probe: bool = False) -> dict:
    """Report configuration without revealing keys. Optional probe checks the service, never generates media."""
    cfg = settings()
    ready = PROVIDER == 'comfyui' or bool(os.environ.get(cfg['credentialEnv']))
    result = {'provider':PROVIDER, 'api_base_url':cfg['apiBaseUrl'], 'credential_configured':ready,
              'credential_env':cfg.get('credentialEnv'), 'probe_performed':False,
              'generation_requires':'An accessible selected model and its required inputs; local models/nodes or cloud service permissions.'}
    if probe and ready:
        route = {'openai':'/models','replicate':'/models','comfyui':'/system_stats'}.get(PROVIDER)
        if route:
            call_api('GET', cfg['apiBaseUrl']+route, cfg=cfg)
            result.update(probe_performed=True, backend_reachable=True)
        else:
            result['note'] = 'fal credentials are checked by the selected model request; no paid probe is submitted.'
    return result


def validate_inputs(model, inputs):
    if not isinstance(inputs, dict) or len(json.dumps(inputs)) > 256*1024:
        raise ValueError('Use an input object of at most 256 KiB.')
    if any(k in inputs for k in ('api_key','token','authorization','headers','webhook','webhook_url')):
        raise ValueError('Service credentials/webhooks do not belong in generation inputs.')
    if not model or len(model) > 200 or any(ord(c)<32 for c in model):
        raise ValueError('Provide the current model/endpoint ID supported by your account.')
    if PROVIDER in ('fal','replicate'):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+(?:\:[a-f0-9]{64})?',model):
            raise ValueError('Use the service model path, optionally owner/name:version for Replicate.')
        if any(part in ('.','..') for part in model.split('/')):
            raise ValueError('Invalid model path.')
        if PROVIDER=='replicate' and len(model.split('/'))!=2:
            raise ValueError('Replicate model must be owner/name or owner/name:version.')


@server.tool(annotations=WRITE)
def submit_media_job(model: str, inputs: dict) -> dict:
    """Submit ONE authorized media generation. Cloud calls may cost money; never automatically retry a POST."""
    validate_inputs(model, inputs)
    cfg = settings()
    credentials(cfg)  # Missing keys fail before a job or network request is created.
    if PROVIDER == 'openai':
        allowed = {'prompt','size','quality','background','output_format','output_compression','n','image_path','mask_path'}
        if set(inputs)-allowed or not isinstance(inputs.get('prompt'),str) or not inputs['prompt'].strip():
            raise ValueError('OpenAI inputs require prompt and only documented image parameters; see references/API.md.')
        if inputs.get('n',1) != 1: raise ValueError('This edition generates one image per explicitly submitted request.')
        if inputs.get('output_format','png') not in ('png','jpeg','webp'): raise ValueError('Use png, jpeg, or webp.')
        image = input_path(inputs['image_path'], {'.png','.jpg','.jpeg','.webp'}) if inputs.get('image_path') else None
        mask = input_path(inputs['mask_path'], {'.png'}) if inputs.get('mask_path') else None
        if mask and not image: raise ValueError('mask_path requires image_path.')
    if PROVIDER == 'comfyui':
        if not inputs or not all(isinstance(v,dict) and 'class_type' in v and isinstance(v.get('inputs'),dict) for v in inputs.values()):
            raise ValueError('ComfyUI requires an exported API workflow object, not the GUI nodes/links document.')
        # Let the backend validate available nodes/models BEFORE queuing execution.
    job = {'job_id':uuid.uuid4().hex, 'provider':PROVIDER, 'model':model, 'state':'submitting',
           'api_base_url':cfg['apiBaseUrl'], 'assets':[]}
    store_job(job)
    emit('submit','started',job['job_id'])
    try:
        if PROVIDER == 'openai':
            payload = dict(inputs, model=model, n=1)
            payload.pop('image_path',None); payload.pop('mask_path',None)
            if image:
                with ExitStack() as stack:
                    files={'image':(image.name,stack.enter_context(image.open('rb')),mimetypes.guess_type(image.name)[0] or 'image/png')}
                    if mask: files['mask']=(mask.name,stack.enter_context(mask.open('rb')),'image/png')
                    form={k:str(v) for k,v in payload.items()}
                    result=call_api('POST',cfg['apiBaseUrl']+'/images/edits',form=form,files=files,cfg=cfg)
            else:
                result=call_api('POST',cfg['apiBaseUrl']+'/images/generations',body=payload,cfg=cfg)
            for item in result.get('data',[]):
                if item.get('b64_json'):
                    raw=base64.b64decode(item['b64_json'],validate=True)
                    if len(raw)>MAX_MEDIA: raise ValueError('Image exceeds 100 MiB.')
                    suffix=content_format(raw)
                    filename=str(len(job['assets']))+suffix
                    (job_dir(job['job_id'])/filename).write_bytes(raw)
                    job['assets'].append({'cache_file':filename,'format':suffix})
                elif item.get('url'):
                    allowed_download(item['url'],cfg)
                    job['assets'].append({'url':item['url'],'format':'remote'})
            job['state']='succeeded' if job['assets'] else 'completed_without_media'
        elif PROVIDER == 'fal':
            result=call_api('POST',cfg['apiBaseUrl']+'/'+model,body=inputs,cfg=cfg)
            job['remote_id']=str(result['request_id'])
            for k in ('status_url','response_url','cancel_url'):
                validate_api_url(result[k],cfg);job[k]=result[k]
            job['state']='queued'
        elif PROVIDER == 'replicate':
            if ':' in model:
                version=model.rsplit(':',1)[1]
                route='/predictions';body={'version':version,'input':inputs}
            else:
                if len(model.split('/'))!=2: raise ValueError('Replicate model must be owner/name or owner/name:version.')
                route='/models/'+model+'/predictions';body={'input':inputs}
            result=call_api('POST',cfg['apiBaseUrl']+route,body=body,cfg=cfg)
            job['remote_id']=str(result['id']);job['state']=result['status']
            job['assets']=assets_from(result.get('output'),cfg)
        else:
            result=call_api('POST',cfg['apiBaseUrl']+'/prompt',body={'prompt':inputs,'client_id':'codex-api-media'},cfg=cfg)
            job['remote_id']=str(result['prompt_id']);job['state']='queued'
        store_job(job);emit('submit',job['state'],job['job_id'])
    except ServiceError as exc:
        state='rejected' if exc.status in (400,401,403,404,405,413,422,429) else 'submission_unknown'
        job.update(state=state,detail=str(exc))
        store_job(job);emit('submit',state,job['job_id'],exc.status)
    except (ValueError,KeyError,TypeError,binascii.Error,OSError):
        job.update(state='submission_unknown',detail='Submission/result handling failed. Check service dashboard or local engine before resubmitting; no automatic retry. See status-only request log.')
        store_job(job);emit('submit','submission_unknown',job['job_id'])
    return public_job(job)


@server.tool(annotations=READ)
def get_media_job(job_id: str) -> dict:
    """Refresh one known job. Returns media asset indices, never credentials or signed download URLs."""
    job=load_job(job_id)
    if PROVIDER == 'openai' or not job.get('remote_id'): return public_job(job)
    cfg=settings()
    if job['api_base_url'] != cfg['apiBaseUrl']: raise ValueError('Restore the original API endpoint to access this job.')
    remote=quote(job['remote_id'],safe='')
    if PROVIDER == 'fal':
        result=call_api('GET',job['status_url'],cfg=cfg)
        state=result.get('status','unknown')
        job['state']={'IN_QUEUE':'queued','IN_PROGRESS':'running','COMPLETED':'succeeded'}.get(state,state.lower())
        if state=='COMPLETED':
            result=call_api('GET',job['response_url'],cfg=cfg)
            job['assets']=assets_from(result,cfg)
    elif PROVIDER == 'replicate':
        result=call_api('GET',cfg['apiBaseUrl']+'/predictions/'+remote,cfg=cfg)
        job['state']=result['status'];job['assets']=assets_from(result.get('output'),cfg)
    else:
        result=call_api('GET',cfg['apiBaseUrl']+'/history/'+remote,cfg=cfg)
        if job['remote_id'] in result:
            history=result[job['remote_id']];status=history.get('status',{})
            job['state']='succeeded' if status.get('completed') and status.get('status_str')=='success' else status.get('status_str','unknown')
            assets=[]
            for node in history.get('outputs',{}).values():
                for values in node.values():
                    if not isinstance(values,list): continue
                    for item in values:
                        if isinstance(item,dict) and item.get('filename') and item.get('type','output')=='output':
                            # Only /view on the configured loopback origin; no filesystem access to the engine directory.
                            query={k:item.get(k,'output' if k=='type' else '') for k in ('filename','subfolder','type')}
                            assets.append({'url':cfg['apiBaseUrl']+'/view?'+urlencode(query),'format':'remote'})
            job['assets']=assets
        else:
            queue=call_api('GET',cfg['apiBaseUrl']+'/queue',cfg=cfg)
            job['state']='not_found'
            for key,state in [('queue_running','running'),('queue_pending','queued')]:
                if any(len(row)>1 and row[1]==job['remote_id'] for row in queue.get(key,[])): job['state']=state
    store_job(job);emit('poll',job['state'],job_id)
    return public_job(job)


@server.tool(annotations=WRITE)
def save_media_asset(job_id: str, asset_index: int, output_path: str) -> dict:
    """Save one job output to a NEW absolute PNG/JPG/WebP/GIF/MP4/WebM path. Maximum 100 MiB; never overwrite."""
    job=load_job(job_id)
    assets=job.get('assets',[])
    if not 0<=asset_index<len(assets): raise ValueError('Refresh the completed job and select a listed asset index.')
    suffix=Path(output_path).suffix.lower()
    if suffix not in ('.png','.jpg','.jpeg','.gif','.webp','.mp4','.webm'): raise ValueError('Unsupported media extension.')
    output=new_path(output_path,suffix)
    item=assets[asset_index]
    cfg=settings()
    if item.get('cache_file'):
        file=(job_dir(job_id)/item['cache_file']).resolve()
        if file.parent!=job_dir(job_id).resolve(): raise ValueError('Invalid cached asset path.')
        raw=file.read_bytes()
    else:
        try:raw=download(item['url'],cfg)
        except httpx.HTTPError: raise ValueError('Media download connection/timeout failed; saved outputs are unchanged.') from None
    actual=content_format(raw)
    if ('.jpg' if suffix=='.jpeg' else suffix)!=actual:
        raise ValueError('Actual media format is '+actual+'; use that extension. No output was written.')
    saved=save_new(output,raw)
    emit('save','completed',job_id)
    return dict(saved,sha256=hashlib.sha256(raw).hexdigest(),format=actual)


if PROVIDER != 'openai':
    @server.tool(annotations=WRITE)
    def cancel_media_job(job_id: str) -> dict:
        """Request cancellation of a specific cloud/queued local job. Does not refund costs or interrupt other local jobs."""
        job=load_job(job_id);cfg=settings()
        if not job.get('remote_id'): raise ValueError('Remote ID unavailable; check the service dashboard.')
        if job['api_base_url']!=cfg['apiBaseUrl']: raise ValueError('Restore the original endpoint for this job.')
        if PROVIDER=='fal': call_api('PUT',job['cancel_url'],cfg=cfg)
        elif PROVIDER=='replicate': call_api('POST',cfg['apiBaseUrl']+'/predictions/'+quote(job['remote_id'],safe='')+'/cancel',cfg=cfg)
        else:
            q=call_api('GET',cfg['apiBaseUrl']+'/queue',cfg=cfg)
            if not any(len(row)>1 and row[1]==job['remote_id'] for row in q.get('queue_pending',[])):
                return dict(public_job(job),detail='Only pending local jobs can be deleted. Running/completed jobs are not globally interrupted.')
            call_api('POST',cfg['apiBaseUrl']+'/queue',body={'delete':[job['remote_id']]},cfg=cfg)
        job['state']='cancellation_requested';store_job(job);emit('cancel',job['state'],job_id)
        return public_job(job)


if PROVIDER=='replicate':
    @server.tool(annotations=READ)
    def inspect_replicate_model(model: str) -> dict:
        """Read the current model's latest input schema, without starting a prediction."""
        if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',model): raise ValueError('Use owner/name.')
        cfg=settings();r=call_api('GET',cfg['apiBaseUrl']+'/models/'+model,cfg=cfg)
        latest=r.get('latest_version') or {}
        schema=latest.get('openapi_schema',{}).get('components',{}).get('schemas',{}).get('Input',{})
        return {'model':model,'latest_version':latest.get('id'),'input_schema':schema}


if PROVIDER=='comfyui':
    from workflows import image_workflow, video_workflow

    @server.tool(annotations=WRITE)
    def generate_local_image(prompt: str, width: int = 512, height: int = 512,
                             steps: int = 20, seed: int = 1, negative_prompt: str = 'blurry, low quality') -> dict:
        """Queue a real local image using the configured SD 1.5-compatible checkpoint; requires ComfyUI and the model."""
        if not prompt.strip() or len(prompt)>12000 or not 0<=seed<2**53: raise ValueError('Check prompt and seed.')
        if width%64 or height%64 or not (256<=width<=1024 and 256<=height<=1024) or not 1<=steps<=50:
            raise ValueError('Dimensions: multiples of 64, 256..1024. Steps: 1..50.')
        cfg=settings();graph=image_workflow(prompt,negative_prompt,width,height,steps,seed)
        graph['1']['inputs']['ckpt_name']=cfg['imageCheckpoint']
        return submit_media_job('local-image',graph)

    @server.tool(annotations=WRITE)
    def generate_local_video(prompt: str, width: int = 512, height: int = 288,
                             frames: int = 33, steps: int = 20, seed: int = 1,
                             negative_prompt: str = 'blurry, low quality') -> dict:
        """Queue a silent Wan 2.1 1.3B video. Requires configured UNet, text encoder, VAE and ComfyUI video nodes."""
        if not prompt.strip() or len(prompt)>12000 or not 0<=seed<2**53: raise ValueError('Check prompt and seed.')
        if width%16 or height%16 or not (256<=width<=832 and 256<=height<=832) or width*height>409600:
            raise ValueError('Dimensions divisible by 16, 256..832, maximum 409600 pixels.')
        if not 5<=frames<=81 or (frames-1)%4 or not 1<=steps<=40: raise ValueError('Frames: 4n+1, 5..81. Steps: 1..40.')
        cfg=settings();graph=video_workflow(prompt,negative_prompt,width,height,frames,steps,seed)
        graph['1']['inputs']['unet_name']=cfg['videoUnet'];graph['2']['inputs']['clip_name']=cfg['videoClip']
        graph['3']['inputs']['vae_name']=cfg['videoVae']
        return submit_media_job('local-video',graph)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--stdio',action='store_true')
    args=p.parse_args()
    if args.check: print(json.dumps({'ok':True,'plugin':NAME,'provider':PROVIDER,'backend_required_at_start':False}))
    else: server.run(transport='stdio')
