import gzip,threading,unittest
from http.server import BaseHTTPRequestHandler,HTTPServer
from crawl_auditor.core import parse_robots_sitemaps,parse_sitemap,PageParser,crawl,summarize
class T(unittest.TestCase):
 def test_robots(self): self.assertEqual(parse_robots_sitemaps("Sitemap: https://x.test/s.xml\n"),["https://x.test/s.xml"])
 def test_sitemap_gz(self):
  xml=b'<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://x.test/a</loc></url></urlset>'
  self.assertEqual(parse_sitemap(gzip.compress(xml)),["https://x.test/a"])
 def test_parser(self):
  p=PageParser(); p.feed('<title>Hello World Page</title><meta name="description" content="x"><h1>Hi</h1><a href="/a">a</a><img src="i.png">')
  self.assertEqual((p.title,p.h1,len(p.links),p.images_no_alt),("Hello World Page",1,1,1))
 def test_local_crawl(self):
  class H(BaseHTTPRequestHandler):
   def log_message(self,*a): pass
   def do_GET(self):
    body=b'<html><head><title>Local Test Page Title</title><meta name="description" content="'+b'x'*60+b'"><link rel="canonical" href="/"></head><body><h1>Hi</h1></body></html>'
    if self.path=="/robots.txt": body=b"User-agent: *\n"
    self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
  srv=HTTPServer(("127.0.0.1",0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
  try:
   r=crawl(f"http://127.0.0.1:{srv.server_port}/",max_pages=5,concurrency=2)
   self.assertEqual(summarize(r)["ok"],1); self.assertEqual(r[0].title,"Local Test Page Title")
  finally: srv.shutdown()
if __name__=="__main__": unittest.main()
