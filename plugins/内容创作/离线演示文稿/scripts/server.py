"""Local reveal.js presentations with escaped text and embedded assets."""
import argparse,base64,hashlib,html,json,re
from pathlib import Path
from pydantic import BaseModel,Field,model_validator
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from file_utils import input_path,new_path,save_new

ROOT=Path(__file__).resolve().parent.parent
server=FastMCP('offline-presentations',log_level='ERROR')
WRITE=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False)

class Slide(BaseModel):
    title:str=Field(min_length=1,max_length=80)
    subtitle:str=Field(default='',max_length=120)
    body:str=Field(default='',max_length=360)
    bullets:list[str]=Field(default_factory=list,max_length=6)
    notes:str=Field(default='',max_length=2000)
    image_path:str|None=None
    @model_validator(mode='after')
    def length_check(self):
        if any(len(v)>80 for v in self.bullets):raise ValueError('Each bullet must be <=80 characters.')
        if len(self.subtitle)+len(self.body)+sum(map(len,self.bullets))>(250 if self.image_path else 500):raise ValueError('Summarize slide text to <=500 characters, or <=250 with an image.')
        return self

def assets():
    directory=ROOT/'scripts/vendor/reveal';hashes=json.loads((ROOT/'upstream-asset-hashes.json').read_text(encoding='utf-8'))
    for name,digest in hashes.items():
        if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=digest:raise ValueError('Bundled reveal.js asset hash mismatch: '+name)
    return directory

def image_uri(value):
    p=input_path(value,{'.png','.jpg','.jpeg'})
    if p.stat().st_size>10*1024*1024:raise ValueError('Each image is limited to 10 MiB.')
    raw=p.read_bytes();is_png=raw.startswith(b'\x89PNG\r\n\x1a\n');is_jpg=raw.startswith(b'\xff\xd8\xff')
    if not (is_png or is_jpg):raise ValueError('Image bytes must be PNG or JPEG.')
    return 'data:image/'+('png' if is_png else 'jpeg')+';base64,'+base64.b64encode(raw).decode('ascii')

@server.tool(annotations=WRITE)
def create_offline_presentation(output:str,title:str,slides:list[Slide],theme:str='light')->dict:
    """Create a NEW self-contained HTML deck, using bundled reveal.js 5.2.1; no CDN or remote requests.

    1..60 structured slides; text escaped; images only local PNG/JPEG embedded as data URLs. theme=light|dark.
    No arbitrary HTML/JS, image generation, external links, PPTX or automatic PDF export. Notes embedded only.
    Open the result in a browser and use arrow keys. Existing output is never overwritten.
    """
    if not 1<=len(slides)<=60 or not 1<=len(title)<=160 or theme not in {'light','dark'}:raise ValueError('Use 1..60 slides, title 1..160 characters, theme light/dark.')
    target=new_path(output,'.html');directory=assets();sections=[];images=0
    esc=html.escape
    for i,slide in enumerate(slides,1):
        picture=''
        if slide.image_path:picture='<img alt="'+esc(slide.title)+'" src="'+image_uri(slide.image_path)+'">';images+=1
        body=''.join('<p>'+esc(v)+'</p>' for v in slide.body.split('\n') if v)
        bullets='<ul>'+''.join('<li>'+esc(v)+'</li>' for v in slide.bullets)+'</ul>' if slide.bullets else ''
        content='<div class="content'+(' has-image' if picture else '')+'"><div>'+body+bullets+'</div>'+picture+'</div>'
        sections.append('<section><div class="eyebrow">'+esc(title)+'</div><h2>'+esc(slide.title)+'</h2>'+('<p class="subtitle">'+esc(slide.subtitle)+'</p>' if slide.subtitle else '')+content+'<footer>'+str(i)+' / '+str(len(slides))+'</footer><aside class="notes">'+esc(slide.notes)+'</aside></section>')
    foreground,background,accent=('#12243A','#F6F8FC','#245A81') if theme=='light' else ('#EDF2FA','#101C2C','#7EC9F5')
    custom=f'''
html,body{{background:{background};color:{foreground}}}
.reveal{{font-family:"Microsoft YaHei","Segoe UI",sans-serif;font-size:28px;color:{foreground}}}
.reveal .slides section{{box-sizing:border-box;height:100%;padding:36px 48px;text-align:left}}
.reveal h2{{font-size:1.7em;line-height:1.25;margin:12px 0 22px;color:{foreground};font-weight:700;overflow-wrap:anywhere}}
.reveal .eyebrow{{color:{accent};font-size:14px;letter-spacing:.06em}}
.reveal .subtitle{{font-size:20px;color:{accent};margin:0 0 18px}}
.reveal .content{{font-size:24px;line-height:1.45;overflow-wrap:anywhere}}
.reveal .content p{{margin:0 0 14px;white-space:pre-wrap}}
.reveal .content ul{{margin:0 0 0 1em}}.reveal .content li{{margin:0 0 10px}}
.reveal .content.has-image{{display:grid;grid-template-columns:1.1fr 1fr;gap:28px;align-items:center}}
.reveal .content img{{max-width:100%;max-height:300px;object-fit:contain;margin:0}}
.reveal footer{{position:absolute;bottom:20px;right:48px;font-size:14px;color:{accent}}}
.reveal .controls{{color:{accent}}}.reveal .progress{{color:{accent};height:4px}}
'''
    css='\n'.join((directory/name).read_text(encoding='utf-8') for name in ['reset.css','reveal.css'])+'\n'+custom
    javascript=(directory/'reveal.js').read_text(encoding='utf-8')
    javascript=re.sub(r'//# sourceMappingURL=[^\n]*','',javascript)
    javascript=re.sub(r'</script',r'<\/script',javascript,flags=re.I)
    license_text=(ROOT/'REVEAL-LICENSE').read_text(encoding='utf-8')
    document='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(title)+'</title><style>'+css+'</style></head><body><!-- Bundled reveal.js license:\n'+license_text+'\n--><div class="reveal"><div class="slides">'+''.join(sections)+'</div></div><script>'+javascript+'</script><script>Reveal.initialize({width:960,height:540,margin:0.04,hash:false,history:false,controls:true,progress:true,center:false,transition:"none"});</script></body></html>'
    result=save_new(target,document.encode('utf-8'));result.update(slides=len(slides),embedded_images=images,format='self-contained-html',reveal_version='5.2.1',warnings=['Browser preview still required to confirm layout and actual display. No PPTX/PDF export performed.'])
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--stdio',action='store_true');a=p.parse_args()
    if a.check:assets();print(json.dumps({'ok':True,'plugin':'offline-presentations','reveal':'5.2.1'}))
    else:server.run(transport='stdio')
