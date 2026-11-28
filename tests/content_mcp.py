"""Real offline presentation MCP and isolated Microsoft Edge rendering checks."""
import asyncio,base64,hashlib,json,os,pathlib,re,subprocess,sys
from html.parser import HTMLParser
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=False)
if (ROOT/'.agents/plugins/marketplace.json').exists():
 data=json.loads((ROOT/'.agents/plugins/marketplace.json').read_text(encoding='utf-8-sig'));PLUGIN=ROOT/next(x['source']['path'] for x in data['plugins'] if x['name']=='offline-presentations')
else:PLUGIN=max((ROOT/'plugins/cache/codex-plugins-api/offline-presentations').glob('*/.codex-plugin/plugin.json'),key=lambda p:tuple(map(int,p.parent.parent.name.split('.')))).parent.parent
image=OUT/'示例.png';image.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jS1sAAAAASUVORK5CYII='))
original=hashlib.sha256(image.read_bytes()).hexdigest()
class Markup(HTMLParser):
 def __init__(self):super().__init__();self.sections=0;self.external=[];self.scripts=0;self.images=[]
 def handle_starttag(self,tag,attrs):
  attrs=dict(attrs)
  if tag=='section':self.sections+=1
  if tag=='script':self.scripts+=1
  if tag=='img':self.images.append(attrs.get('src',''))
  for key in ['src','href']:
   if attrs.get(key,'').startswith(('http:','https:','//')):self.external.append(attrs[key])
async def main():
 params=StdioServerParameters(command='powershell.exe',args=['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(PLUGIN/'scripts/run.ps1')],cwd=str(PLUGIN),env=dict(os.environ,PYTHONUTF8='1'))
 async with stdio_client(params) as (reader,writer):
  async with ClientSession(reader,writer) as c:
   await c.initialize();assert len((await c.list_tools()).tools)==1
   args={'output':str(OUT/'季度汇报.html'),'title':'销售季度回顾','slides':[{'title':'季度经营回顾','subtitle':'演示数据 · 用于插件验证','body':'本期营业额为样例数字，用于检查中文和离线排版。','bullets':['销售趋势有待进一步核实','下季度计划与行动']},{'title':'本地图片与备注','body':'图片已经嵌入，打开文件无需联网。','image_path':str(image),'notes':'这是文件中的演讲备注。'},{'title':'文本转义检查','body':'<script>window.INJECTED=true</script> & "引用"'}]}
   r=await c.call_tool('create_offline_presentation',args);assert not r.isError,r.content
   value=r.structuredContent or json.loads(r.content[0].text);value=value.get('result',value)
   assert value['slides']==3 and value['embedded_images']==1,value
   text=pathlib.Path(value['path']).read_text(encoding='utf-8');markup=Markup();markup.feed(text)
   assert markup.sections==3 and markup.scripts==2 and not markup.external and len(markup.images)==1 and markup.images[0].startswith('data:image/png;base64,'),vars(markup)
   assert '&lt;script&gt;window.INJECTED=true&lt;/script&gt;' in text and 'sourceMappingURL=' not in text
   assert (await c.call_tool('create_offline_presentation',args)).isError
   assert (await c.call_tool('create_offline_presentation',{**args,'output':str(OUT/'empty.html'),'slides':[]})).isError
   assert (await c.call_tool('create_offline_presentation',{**args,'output':str(OUT/'long.html'),'slides':[{'title':'超限','body':'字'*600}]})).isError
   assert hashlib.sha256(image.read_bytes()).hexdigest()==original
   print('PRESENTATION MCP PASS: three Chinese slides, embedded image, escaped scripts, no external resources, overwrite/empty/length rejection',flush=True)
asyncio.run(main())

# Use a fresh Edge profile and headless process, leaving the user's browser profile untouched.
edge=pathlib.Path(os.environ.get('PROGRAMFILES(X86)',r'C:\Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe'
if not edge.exists():edge=pathlib.Path(os.environ.get('PROGRAMFILES',r'C:\Program Files'))/'Microsoft/Edge/Application/msedge.exe'
assert edge.exists(),'Microsoft Edge is required for this rendering verification.'
original_html=(OUT/'季度汇报.html').read_text(encoding='utf-8')
probe='''<script>window.addEventListener('load',()=>setTimeout(()=>{try{const d={ready:Reveal.isReady(),total:Reveal.getTotalSlides(),injected:!!window.INJECTED};Reveal.slide(0);d.initial=Reveal.getIndices().h;Reveal.next();d.after=Reveal.getIndices().h;d.title=Reveal.getCurrentSlide().querySelector('h2').textContent;d.imageLoaded=Reveal.getCurrentSlide().querySelector('img').complete;d.overflow=[...document.querySelectorAll('.slides section')].map(s=>s.scrollHeight>s.clientHeight+2);document.body.setAttribute('data-verification',JSON.stringify(d));}catch(e){document.body.setAttribute('data-verification',JSON.stringify({error:String(e)}));}},1000));</script>'''
probe_file=OUT/'browser-probe.html';probe_file.write_text(original_html.replace('</body>',probe+'</body>'),encoding='utf-8')
args=[str(edge),'--headless','--disable-gpu','--no-first-run','--no-default-browser-check','--user-data-dir='+str(OUT/'edge-profile'),'--virtual-time-budget=3500','--window-size=1280,800','--dump-dom',probe_file.as_uri()]
with (OUT/'edge.stderr').open('wb') as err:
 r=subprocess.run(args,stdout=subprocess.PIPE,stderr=err,timeout=60)
assert r.returncode==0,r.returncode
dump=r.stdout.decode('utf-8',errors='replace');(OUT/'rendered-dom.html').write_text(dump,encoding='utf-8')
class Verify(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag=='body':self.result=dict(attrs).get('data-verification')
parser=Verify();parser.feed(dump);result=json.loads(parser.result)
(OUT/'browser-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
assert result['ready'] and result['total']==3 and result['initial']==0 and result['after']==1 and result['imageLoaded'] and not result['injected'],result
assert not any(result['overflow']),result
print('EDGE RENDER PASS: Reveal initialized, real next-slide navigation, image decoded, text injection absent, no slide overflow',flush=True)
