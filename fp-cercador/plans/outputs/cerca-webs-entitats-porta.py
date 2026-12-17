import json,re,time,html,gzip,sys,unicodedata,collections
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import urljoin,urlparse,quote_plus,unquote
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup
UA='Mozilla/5.0 (compatible; course-availability-check/0.1)'
norm=lambda s:''.join(c for c in unicodedata.normalize('NFD',(s or '').lower()) if not 0x300<=ord(c)<0x370)
STOP=set('de del la el los las en y e con para por a al un una sector nivel basico curso c'.split())
E=json.load(open('ents.json'))
SPEC={}
for c,v in E.items():
    toks=[t for t in re.findall(r'[a-z0-9]+',norm(v['titol'])) if t not in STOP and len(t)>1]
    if c=='CTRL0028': toks=['ingles','c2']
    if c=='ARGG002PO': toks=['illustrator']
    SPEC[c]={'toks':toks,'code':re.compile(r'(?<![a-z0-9])'+c.lower()+r'(?![a-z0-9])'),'title':v['titol']}
def score(c,t):
    t=norm(t); s=SPEC[c]
    if s['code'].search(t): return 2
    t=re.sub(r'\bc[ .\-]+(\d)\b',r'c\1',t); w=set(re.findall(r'[a-z0-9]+',t))
    f=sum(1 for k in s['toks'] if k in w or any(x.startswith(k[:7]) and len(k)>7 for x in w))/len(s['toks'])
    return f if f>=0.75 else 0
CAMPUS=re.compile(r'^(campus|aula|moodle|elearning|virtual|formacion|plataforma|cursos|online)')
def text(so):
    for x in so(['script','style','noscript','nav','header','footer','svg']): x.extract()
    return re.sub(r'\s+',' ',so.get_text(' ',strip=True))
def crawl(web,codes):
    out={'web':web,'codes':codes,'status':'','req':0,'pages':[],'sitemap':0}
    s=requests.Session(); s.headers.update({'User-Agent':UA,'Accept-Language':'es,ca;q=0.8'}); st={'last':0,'rp':None}; t0=time.time(); budget=200+40*len(codes)
    def get(u):
        if time.time()-t0>budget or not u.startswith('http'): return None
        if st['rp'] and not st['rp'].can_fetch(UA,u): out['robots']=True; return None
        d=0.8-(time.time()-st['last']); time.sleep(max(0,d))
        try:
            r=s.get(u,timeout=(8,20),stream=True); r._content=r.raw.read(5_000_000,decode_content=True); out['req']+=1; return r
        except Exception as e: out['err']=type(e).__name__; return None
        finally: st['last']=time.time()
    base=web if re.match('https?://',web) else 'https://'+web
    r=get(base) or get(re.sub('^https?','http',base))
    if r is None: out['status']='inaccessible'; return out
    if r.status_code>=400: out['status']=f'http {r.status_code}'; return out
    root='{0.scheme}://{0.netloc}'.format(urlparse(r.url)); host=urlparse(r.url).netloc.removeprefix('www.')
    rb=get(root+'/robots.txt'); sm=[]
    if rb is not None and rb.status_code==200 and '<' not in rb.text[:50]:
        st['rp']=RobotFileParser(); st['rp'].parse(rb.text.splitlines()); sm=re.findall(r'(?im)^sitemap:\s*(\S+)',rb.text)
        if not st['rp'].can_fetch(UA,root+'/'): out['status']='robots'; return out
    cand={c:{} for c in codes}
    def consider(u,t,via):
        if urlparse(u).netloc.removeprefix('www.')!=host or re.search(r'\.(jpe?g|png|zip|pdf|webp)$',u,re.I) or re.search(r'[?&](s|q|search|tr_q)=',u): return
        for c in codes:
            sc=max(score(c,t),score(c,unquote(urlparse(u).path).replace('-',' ').replace('_',' ')))
            if sc: 
                if u not in cand[c] or cand[c][u][0]<sc: cand[c][u]=(sc,via)
    def links(x,via):
        so=BeautifulSoup(x.content,'html.parser')
        for a in so.find_all('a',href=True):
            try: u=urljoin(x.url,a['href']).split('#')[0]
            except ValueError: continue
            consider(u,a.get_text(' ',strip=True),via)
        return so
    so=links(r,'home'); out['home_len']=len(text(BeautifulSoup(r.content,'html.parser')))
    for c in codes:
        for q in (E[c]['titol'].split('(')[0].strip(),c):
            x=get(root+'/?s='+quote_plus(q))
            if x is not None and x.status_code==200: links(x,'search')
    q=list(dict.fromkeys(sm+[root+p for p in ('/sitemap.xml','/wp-sitemap.xml','/sitemap_index.xml')])); seen=set()
    while q and len(seen)<30:
        u=q.pop(0)
        if u in seen: continue
        seen.add(u); x=get(u)
        if x is None or x.status_code!=200: continue
        b=x.content
        try: b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
        except Exception: continue
        b=b.decode('utf8','ignore'); locs=[html.unescape(l.strip()) for l in re.findall(r'<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>',b,re.S)]
        if '<sitemapindex' in b: q=sorted(locs,key=lambda l:0 if re.search('curs|course|product|form|portfolio',l) else 1)[:25]+q
        else:
            out['sitemap']+=len(locs)
            for l in locs: consider(l,'','sitemap')
    if any(len(cand[c])==0 for c in codes):
        cat=[]
        for a in so.find_all('a',href=True):
            if re.search(r'curso|formacion|catalogo|courses|subvenciona|gratuit|oferta',norm(a.get_text(' ')+a['href'])):
                try: u=urljoin(r.url,a['href']).split('#')[0]
                except ValueError: continue
                if urlparse(u).netloc.removeprefix('www.')==host: cat.append(u)
        for u in list(dict.fromkeys(cat))[:10]:
            x=get(u)
            if x is not None and x.status_code==200: links(x,'catalogue')
    for c in codes:
        n=0
        for u,(sc,via) in sorted(cand[c].items(),key=lambda k:(-k[1][0],len(k[0])))[:6]:
            x=get(u)
            if x is None or x.status_code!=200 or 'html' not in x.headers.get('Content-Type',''): continue
            p=BeautifulSoup(x.content,'html.parser'); ti=p.title.get_text(strip=True) if p.title else ''; h1=' / '.join(h.get_text(' ',strip=True) for h in p.find_all('h1')[:2])
            ld=[j.get_text() for j in p.find_all('script',type='application/ld+json') if re.search(r'Course|Offer|startDate',j.get_text())]
            t=text(p); code=bool(SPEC[c]['code'].search(norm(t)+' '+norm(ti)))
            if not(code or score(c,ti+' '+h1)): continue
            out['pages'].append({'codi':c,'url':x.url,'via':via,'title':ti[:160],'h1':h1[:160],'code':code,'text':t[:14000],'ld':' '.join(ld)[:3000]}); n+=1
            if n>=3: break
    out['status']='ok'; out['cands']={c:len(v) for c,v in cand.items()}; out['secs']=round(time.time()-t0); return out
def run(web,codes):
    try: o=crawl(web,codes)
    except Exception as e: return {'web':web,'codes':codes,'status':'bug '+repr(e)[:120],'pages':[]}
    h=urlparse(web if '//' in web else 'https://'+web).netloc; p=h.split('.')
    if not o['pages'] and len(p)>2 and CAMPUS.match(h) and o['status']!='robots':
        try: o2=crawl('https://www.'+'.'.join(p[-2:]),codes); o['parent']=o2; o['pages']=o2['pages']
        except Exception: pass
    return o
if __name__=='__main__':
    W=collections.defaultdict(list)
    for c,v in E.items():
        for w in v['webs']: W[re.sub(r'^https?://(www\.)?','',w)].append((w,c))
    J=[(v[0][0],sorted({c for _,c in v})) for v in W.values()]; print('sites',len(J),flush=True); R=[]
    with ThreadPoolExecutor(40) as ex:
        for f in as_completed([ex.submit(run,*j) for j in J]):
            R.append(f.result()); json.dump(R,open('res.json','w'),ensure_ascii=False)
            if len(R)%25==0: print(len(R),flush=True)
    print(collections.Counter(r['status'] for r in R))
    for c in E: print(c,'sites with page',sum(any(p['codi']==c for p in r['pages']) for r in R),'with code',sum(any(p['codi']==c and p['code'] for p in r['pages']) for r in R),'of',sum(c in r['codes'] for r in R))
