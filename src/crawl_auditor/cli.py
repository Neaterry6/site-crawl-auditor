import argparse,csv,json,sys
from .core import crawl,summarize,to_dicts,normalize_url,is_local
def main(argv=None):
    ap=argparse.ArgumentParser(prog="site-crawl-auditor",description="Polite sitemap crawler + link/SEO/performance auditor for sites you own or may test.")
    ap.add_argument("url"); ap.add_argument("--max-pages",type=int,default=200)
    ap.add_argument("--concurrency",type=int,default=5,help="1-20 (default 5, deliberately polite)")
    ap.add_argument("--timeout",type=float,default=15); ap.add_argument("--no-sitemap",action="store_true")
    ap.add_argument("--json",dest="json_file"); ap.add_argument("--csv",dest="csv_file")
    ap.add_argument("--yes",action="store_true",help="confirm you own or are authorized to test this site")
    a=ap.parse_args(argv); url=normalize_url(a.url)
    if not a.yes and not is_local(url):
        ans=input(f"Confirm you own or have permission to audit {url} [y/N] ").strip().lower()
        if ans not in ("y","yes"): print("Aborted."); return 2
    results=crawl(url,a.max_pages,a.concurrency,a.timeout,not a.no_sitemap); s=summarize(results)
    print(f"\nSite Crawl Auditor — {url}")
    for k,v in s.items(): print(f"  {k}: {v}")
    bad=[r for r in results if r.issues]
    if bad:
        print("\nIssues (first 50):")
        for r in bad[:50]: print(f"  [{r.status}] {r.url} — {'; '.join(r.issues)}")
    if a.json_file:
        open(a.json_file,"w").write(json.dumps({"url":url,"summary":s,"pages":to_dicts(results)},indent=2)); print(f"\nJSON: {a.json_file}")
    if a.csv_file:
        with open(a.csv_file,"w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(to_dicts(results)[0].keys()) if results else ["url"]); w.writeheader()
            for r in to_dicts(results): r["issues"]="; ".join(r["issues"]); w.writerow(r)
        print(f"CSV: {a.csv_file}")
    return 1 if s["errors"] else 0
if __name__=="__main__": sys.exit(main())
