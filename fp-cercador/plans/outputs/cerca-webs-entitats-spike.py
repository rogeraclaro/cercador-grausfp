import json,re,sys,time,html,gzip,ipaddress,socket
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin,urlparse,quote_plus,unquote
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup
UA='Mozilla/5.0 (compatible; course-availability-check/0.1)'
norm=lambda s:''.join(c for c in __import__('unicodedata').normalize('NFD',(s or '').lower()) if not 0x300<=ord(c)<0x370)
HIT=re.compile(r'ssce\s?-?22\b|tutori[zs]aci\w*\W+(?:\w+\W+){0,4}?(?:teleformaci\w*|e-?learning|on-?line|en linea)|tutor(?:/a|a|es)?\W+(?:\w+\W+){0,3}?(?:teleformaci\w*|e-?learning|on-?line)|teletutor\w*|tutorizacion[- ]+(?:en[- ]+)?teleformacion')
URLHIT=re.compile(r'ssce-?22|teletutor|tutor\w*[-_/].{0,25}(?:teleform|e-?learning|online|on-line)|teleformacion')
def run(w):
    web,ents=w; out={'web':web,'ents':ents,'status':'','pages':0,'search':None,'hits':[],'sitemap':0,'js':False}
    s=requests.Session(); s.headers.update({'User-Agent':UA,'Accept-Language':'es,ca;q=0.8'}); last=[0]; rp=None; t0=time.time()
    def get(u):
        if time.time()-t0>150: return None
        if not u.startswith('http'): return None
        if rp and not rp.can_fetch(UA,u): out['robots']=True; return None
        d=0.7-(time.time()-last[0]); 
        if d>0: time.sleep(d)
        try:
            r=s.get(u,timeout=(8,15),stream=True); b=r.raw.read(4_000_000,decode_content=True); last[0]=time.time(); r._content=b; out['pages']+=1; return r
        except Exception as e: last[0]=time.time(); out.setdefault('err',type(e).__name__); return None
    base=web.strip(); base=base if re.match('https?://',base) else 'https://'+base
    r=get(base)
    if r is None: r=get(re.sub('^https?','http',base))
    if r is None: out['status']='inaccessible'; return out
    out['code']=r.status_code; out['final']=r.url
    if r.status_code>=400: out['status']=f'http {r.status_code}'; return out
    root='{0.scheme}://{0.netloc}'.format(urlparse(r.url)); host=urlparse(r.url).netloc.removeprefix('www.')
    rb=get(root+'/robots.txt')
    if rb is not None and rb.status_code==200 and '<' not in rb.text[:50]:
        rp=RobotFileParser(); rp.parse(rb.text.splitlines())
        if not rp.can_fetch(UA,root+'/'): out['status']='robots'; return out
    sm=re.findall(r'(?im)^sitemap:\s*(\S+)',rb.text) if rb is not None and rb.status_code==200 else []
    cand={}
    def links(resp,src):
        so=BeautifulSoup(resp.content,'html.parser')
        for a in so.find_all('a',href=True):
            u=urljoin(resp.url,a['href']).split('#')[0]
            if urlparse(u).netloc.removeprefix('www.')!=host or re.search(r'\.(jpe?g|png|zip|pdf)$',u,re.I): continue
            t=norm(a.get_text(' ',strip=True))
            if HIT.search(t) or (URLHIT.search(norm(unquote(u))) and '?s=' not in u): cand.setdefault(u,src)
        return so
    def text(so):
        for x in so(['script','style','noscript']): x.extract()
        return re.sub(r'\s+',' ',so.get_text(' ',strip=True))
    so=links(r,'home'); n=len(text(BeautifulSoup(r.content,'html.parser'))); out['js']=n<400; out['home_len']=n
    # site search: WP + any GET search form
    srch=[root+'/?s='+quote_plus(q) for q in ('tutorización teleformación','SSCE22')]
    for f in so.find_all('form'):
        if (f.get('method') or 'get').lower()!='get': continue
        for i in f.find_all('input'):
            if i.get('type') in (None,'text','search') and i.get('name') and i['name']!='s': srch.append(urljoin(r.url,f.get('action') or '')+'?'+i['name']+'='+quote_plus('tutorización teleformación')); break
    for u in srch[:3]:
        x=get(u)
        if x is not None and x.status_code==200: out['search']=True; links(x,'search')
    q=list(dict.fromkeys(sm+[root+'/sitemap.xml',root+'/wp-sitemap.xml',root+'/sitemap_index.xml'])); seen=set()
    while q and len(seen)<25:
        u=q.pop(0)
        if u in seen: continue
        seen.add(u); x=get(u)
        if x is None or x.status_code!=200: continue
        b=x.content
        if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
        b=b.decode('utf8','ignore'); locs=[html.unescape(l.strip()) for l in re.findall(r'<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>',b,re.S)]
        if '<sitemapindex' in b: q=sorted(locs,key=lambda l:0 if re.search('curs|course|product|form',l) else 1)[:20]+q
        else:
            out['sitemap']+=len(locs)
            for l in locs:
                if URLHIT.search(norm(unquote(l))): cand.setdefault(l,'sitemap')
    # catalogue pages one hop from home
    if len(cand)<3:
        cat=[urljoin(r.url,a['href']).split('#')[0] for a in so.find_all('a',href=True) if re.search(r'curso|formacion|catalogo|courses|cursos|docencia|subvenciona|gratuit',norm(a.get_text(' ')+a['href']))]
        cat=[u for u in dict.fromkeys(cat) if urlparse(u).netloc.removeprefix('www.')==host][:10]
        for u in cat:
            x=get(u)
            if x is not None and x.status_code==200:
                links(x,'catalogue')
                if HIT.search(norm(text(BeautifulSoup(x.content,'html.parser')))): cand.setdefault(u,'catalogue-page')
    pr=lambda u:(0 if re.search('ssce-?22|tutoriza',norm(u)) else 1 if 'tutor' in norm(u) else 2, len(u))
    out['ncand']=len(cand)
    for u in sorted(cand,key=pr)[:7]:
        x=get(u)
        if x is None or x.status_code!=200: continue
        p=BeautifulSoup(x.content,'html.parser'); ti=p.title.get_text(strip=True) if p.title else ''; t=text(p); nt=norm(t)
        ms=list(HIT.finditer(nt))
        if not ms: continue
        sn=[]; e=-1
        for m in ms:
            if m.start()>e: sn.append(t[max(0,m.start()-150):m.end()+250]); e=m.end()+250
            if len(sn)>=3: break
        dt=[t[max(0,m.start()-60):m.end()+60] for m in re.finditer(r'(?i)(fecha|inicio|comienzo|comença|convocatoria|matr[ií]cula abierta|plazas|próxim|finalizad|inscripci[oó]n)[^.]{0,60}?(20\d\d|\d{1,2}/\d{1,2}|enero|febrero|marzo|abril|mayo|junio|julio|septiembre|octubre|noviembre|diciembre|abiert|cerrad|agotad)',t)][:4]
        out['hits'].append({'url':x.url,'via':cand[u],'title':ti[:120],'ssce22':bool(re.search(r'ssce\s?-?22\b',nt)),'snips':sn,'dates':dt,'mod':x.headers.get('Last-Modified')})
    out['status']='ok'; out['secs']=round(time.time()-t0); return out
E_=json.load(open('ents.json')); g={}
for e in E_: g.setdefault(e['web'].strip().lower().rstrip('/'),[]).append(e['nom'])
with ThreadPoolExecutor(16) as ex: R=list(ex.map(lambda w:(lambda:run(w))() ,g.items()))
json.dump(R,open('res.json','w'),ensure_ascii=False,indent=1)
import collections
print(len(R),collections.Counter(r['status'] for r in R),'js',sum(r['js'] for r in R),'hits',sum(bool(r['hits']) for r in R),'ssce22',sum(any(h['ssce22'] for h in r['hits']) for r in R))
for r in R: print(r['web'][:45],r['status'],r.get('err',''),'len',r.get('home_len'),'sm',r['sitemap'],'cand',r.get('ncand'),'hits',len(r['hits']),'*' if any(h['ssce22'] for h in r['hits']) else '')
