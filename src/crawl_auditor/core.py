import gzip, re, statistics, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, urldefrag
import xml.etree.ElementTree as ET
UA="site-crawl-auditor/0.1 (+authorized site audit; https://github.com/Neaterry6/site-crawl-auditor)"
@dataclass
class PageResult:
    url:str; status:int=0; elapsed_ms:float=0; bytes:int=0; title:str=""; description:str=""
    canonical:str=""; h1:int=0; links:int=0; issues:list=None; error:str=""
    def __post_init__(self):
        if self.issues is None: self.issues=[]
def normalize_url(url):
    if not re.match(r"^https?://",url): url="https://"+url
    url,_=urldefrag(url); return url
def same_host(a,b): return urlparse(a).netloc.lower()==urlparse(b).netloc.lower()
def is_local(url):
    h=(urlparse(url).hostname or "").lower(); return h in ("localhost","127.0.0.1","::1") or h.endswith((".local",".test"))
def fetch(url,timeout=15,method="GET",max_bytes=2_000_000):
    req=urllib.request.Request(url,method=method,headers={"User-Agent":UA,"Accept":"text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.5"})
    start=time.perf_counter()
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r:
            body=r.read(max_bytes+1) if method!="HEAD" else b""
            return r.status,dict(r.headers),body[:max_bytes],(time.perf_counter()-start)*1000,""
    except urllib.error.HTTPError as e:
        try: body=e.read(max_bytes)
        except Exception: body=b""
        return e.code,dict(e.headers or {}),body,(time.perf_counter()-start)*1000,""
    except Exception as e:
        return 0,{},b"",(time.perf_counter()-start)*1000,f"{type(e).__name__}: {e}"
def parse_robots_sitemaps(text):
    return [m.strip() for m in re.findall(r"(?im)^\s*Sitemap:\s*(\S+)",text)]
def parse_sitemap(data):
    if data[:2]==b"\x1f\x8b": data=gzip.decompress(data)
    root=ET.fromstring(data); urls=[]
    for el in root.iter():
        if el.tag.rsplit("}",1)[-1]=="loc" and el.text: urls.append(el.text.strip())
    return urls
def discover_sitemaps(base,timeout=15):
    base=normalize_url(base); origin=f"{urlparse(base).scheme}://{urlparse(base).netloc}"
    candidates=[]
    status,_,body,_,_=fetch(origin+"/robots.txt",timeout)
    if status==200: candidates += parse_robots_sitemaps(body.decode("utf-8","ignore"))
    candidates += [origin+"/sitemap.xml",origin+"/sitemap_index.xml"]
    seen=set(); pages=[]
    queue=list(dict.fromkeys(candidates))
    while queue and len(pages)<5000:
        sm=queue.pop(0)
        if sm in seen: continue
        seen.add(sm); status,_,body,_,_=fetch(sm,timeout)
        if status!=200 or not body: continue
        try: locs=parse_sitemap(body)
        except Exception: continue
        for loc in locs:
            if loc.lower().endswith((".xml",".xml.gz")) and same_host(loc,base): queue.append(loc)
            elif same_host(loc,base): pages.append(normalize_url(loc))
    return list(dict.fromkeys(pages))
class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.title=""; self.description=""; self.canonical=""; self.h1=0; self.links=[]; self._title=False; self.images=0; self.images_no_alt=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="title": self._title=True
        elif tag=="h1": self.h1+=1
        elif tag=="meta" and a.get("name","").lower()=="description": self.description=a.get("content","")
        elif tag=="link" and a.get("rel","").lower()=="canonical": self.canonical=a.get("href","")
        elif tag=="a" and a.get("href"): self.links.append(a["href"])
        elif tag=="img":
            self.images+=1
            if not a.get("alt"): self.images_no_alt+=1
    def handle_endtag(self,tag):
        if tag=="title": self._title=False
    def handle_data(self,data):
        if self._title: self.title+=data.strip()
def audit_page(url,timeout=15):
    status,headers,body,elapsed,error=fetch(url,timeout)
    r=PageResult(url=url,status=status,elapsed_ms=round(elapsed,1),bytes=len(body),error=error)
    ctype=headers.get("Content-Type","")
    if status>=400: r.issues.append(f"HTTP {status}")
    if error: r.issues.append(error)
    if "html" in ctype or body[:15].lower().find(b"<html")>=0 or b"<!doctype" in body[:30].lower():
        p=PageParser(); p.feed(body.decode("utf-8","ignore"))
        r.title,r.description,r.canonical,r.h1=p.title,p.description,p.canonical,p.h1
        r.links=len([x for x in p.links if same_host(urljoin(url,x),url)])
        if not r.title: r.issues.append("Missing <title>")
        elif not 10<=len(r.title)<=70: r.issues.append(f"Title length {len(r.title)} (aim 10-70)")
        if not r.description: r.issues.append("Missing meta description")
        elif not 50<=len(r.description)<=170: r.issues.append(f"Meta description length {len(r.description)} (aim 50-170)")
        if not r.canonical: r.issues.append("Missing canonical link")
        if r.h1!=1: r.issues.append(f"H1 count is {r.h1} (aim 1)")
        if p.images_no_alt: r.issues.append(f"{p.images_no_alt} image(s) missing alt text")
    if elapsed>3000: r.issues.append("Slow response >3s")
    return r
def crawl(base,max_pages=200,concurrency=5,timeout=15,use_sitemap=True):
    base=normalize_url(base); concurrency=max(1,min(concurrency,20)); max_pages=max(1,min(max_pages,5000))
    urls=discover_sitemaps(base,timeout) if use_sitemap else []
    if base not in urls: urls.insert(0,base)
    urls=urls[:max_pages]; results=[]
    with ThreadPoolExecutor(max_workers=concurrency) as ex:
        futs={ex.submit(audit_page,u,timeout):u for u in urls}
        for f in as_completed(futs): results.append(f.result())
    results.sort(key=lambda r:r.url)
    # Broken internal-link pass: pages already checked; surface non-2xx/3xx.
    return results
def summarize(results):
    times=[r.elapsed_ms for r in results if r.status]
    def pct(p):
        if not times: return 0
        s=sorted(times); return round(s[min(len(s)-1,int(len(s)*p))],1)
    n=max(1,len(results)//4)
    first=[r.elapsed_ms for r in results[:n] if r.status]; last=[r.elapsed_ms for r in results[-n:] if r.status]
    return {"pages":len(results),"ok":sum(200<=r.status<400 for r in results),
      "errors":sum(r.status>=400 or r.status==0 for r in results),
      "avg_ms":round(statistics.mean(times),1) if times else 0,"p95_ms":pct(.95),
      "first_window_avg_ms":round(statistics.mean(first),1) if first else 0,
      "last_window_avg_ms":round(statistics.mean(last),1) if last else 0,
      "pages_with_issues":sum(bool(r.issues) for r in results),
      "total_bytes":sum(r.bytes for r in results)}
def to_dicts(results): return [asdict(r) for r in results]
