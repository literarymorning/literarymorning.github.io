import io, json, os, re, sys, time, urllib.parse, urllib.request, subprocess
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1]; T0=time.time()
UA={'User-Agent':'TheLiteraryMorning/1.0 (https://literarymorning.github.io; cover images)'}
API='https://commons.wikimedia.org/w/api.php?'
def get(u,n=3):
    for i in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60) as r: return r.read()
        except Exception as e: err=e; time.sleep(3*(i+1))
    raise err
out=[]
for ln in open(f'scout/q{S}.txt',encoding='utf-8'):
    if time.time()-T0>600: print('시간',ln.strip()); continue
    q,t,by,y=ln.strip().split('|')
    p={'action':'query','format':'json','formatversion':'2','generator':'search','gsrnamespace':'6','gsrsearch':q+' filetype:bitmap','gsrlimit':'9','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'330','iiextmetadatafilter':'LicenseShortName|Artist|DateTimeOriginal'}
    pages=[]
    for k in range(4):
        try: r=json.loads(get(API+urllib.parse.urlencode(p)))
        except Exception as e: print('x',q,repr(e)[:160],flush=True); time.sleep(5); continue
        if 'error' in r or ('warnings' in r and not r.get('query')): print('!',q,json.dumps(r)[:200],flush=True); time.sleep(6*(k+1)); continue
        pages=r.get('query',{}).get('pages',[])
        if pages or k: break
        print('-',q,json.dumps(r)[:160],flush=True); time.sleep(2)
    n=0
    for g in sorted(pages,key=lambda g:g.get('index',99)):
        i=(g.get('imageinfo') or [{}])[0]; lic=i.get('extmetadata',{}).get('LicenseShortName',{}).get('value','')
        if not re.search(r'public domain|^pd|cc0|no restrictions',lic,re.I) or i.get('width',0)<1100 or i.get('height',0)<800 or not i.get('thumburl'): continue
        out.append({'n':len(out),'file':g['title'][5:],'w':i['width'],'h':i['height'],'thumb':i['thumburl'],'title':t,'by':by,'year':y,'lic':lic}); n+=1
        if n==3: break
    print(len(out),q,n,flush=True); time.sleep(1.2)
os.makedirs('scout/t',exist_ok=True)
def dl(o):
    try: open(f"scout/t/{o['n']}.jpg",'wb').write(get(o['thumb']))
    except Exception as e: print('thumb',o['n'],e)
with ThreadPoolExecutor(3) as ex: list(ex.map(dl,out))
json.dump(out,open(f'scout/list{S}.json','w'),ensure_ascii=False,indent=0)
from PIL import Image, ImageDraw
CW,CH=300,250; C,R=7,9
for s in range(0,len(out),C*R):
    W=Image.new('RGB',(C*CW,R*CH),'#222'); d=ImageDraw.Draw(W)
    for k,o in enumerate(out[s:s+C*R]):
        x,y=(k%C)*CW,(k//C)*CH
        try: im=Image.open(f"scout/t/{o['n']}.jpg").convert('RGB'); im.thumbnail((CW-6,CH-26)); W.paste(im,(x+3,y+22))
        except Exception as e: pass
        d.text((x+4,y+4),f"{o['n']}  {o['w']}x{o['h']}",fill='yellow')
    W.save(f'scout/s{S}.jpg',quality=82)
