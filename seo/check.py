"""Offline adapted SEO preflight. Ensures the preview cannot be marked indexable by this build."""
import json,re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import hashlib

ROOT=Path(__file__).resolve().parents[1]
ORIGIN='https://pravoblank.ru'
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.title='';self.in_title=False;self.h1=0;self.meta={};self.canon=[];self.links=[];self.schema=[];self.current=None;self.lang=''
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='html':self.lang=a.get('lang')
        elif tag=='h1':self.h1+=1
        elif tag=='title':self.in_title=True
        elif tag=='meta':
            k=a.get('name') or a.get('property')
            if k:self.meta.setdefault(k,[]).append(a.get('content',''))
        elif tag=='link' and a.get('rel')=='canonical':self.canon.append(a['href'])
        elif tag=='a':self.links.append(a.get('href',''))
        elif tag=='script' and a.get('type')=='application/ld+json':self.current=''
    def handle_data(self,d):
        if self.in_title:self.title+=d
        if self.current is not None:self.current+=d
    def handle_endtag(self,tag):
        if tag=='title':self.in_title=False
        if tag=='script' and self.current is not None:self.schema.append(json.loads(self.current));self.current=None
def check():
    catalog=json.loads((ROOT/'seo/catalog.json').read_text())
    assert len(catalog)==20 and len({p['id'] for p in catalog})==20
    assert all(p['saleEnabled'] is False for p in catalog)
    paths=['/','/documents/']+[f'/documents/{p["id"]}/' for p in catalog]
    expected=set(paths)
    pages={}
    titles=set()
    for path in paths:
        f=ROOT/path.lstrip('/')/'index.html'; content=f.read_text(encoding='utf-8')
        page=Page();page.feed(content);pages[path]=page
        assert page.lang=='ru' and page.h1==1,(path,'heading')
        assert page.title and page.title not in titles,(path,'unique title')
        titles.add(page.title)
        assert page.canon==[ORIGIN+path],(path,'canonical')
        assert len(page.meta['description'])==1 and len(page.meta['description'][0])>30,(path,'description')
        assert page.meta['robots']==['noindex,nofollow'],(path,'noindex')
        assert page.meta['og:url']==[ORIGIN+path] and page.meta['og:title']==[page.title],(path,'open graph')
        assert len(page.schema)==1 and page.schema[0]['@context']=='https://schema.org'
        assert any(n.get('url')==ORIGIN+path for n in page.schema[0]['@graph'])
        assert '"Offer"' not in content and '"aggregateRating"' not in content
        for link in page.links:
            if link.startswith('/') and not link.startswith('//'):
                assert urlsplit(link).path in expected,(path,link)
    assert '/documents/' in pages['/'].links
    for p in catalog:
        assert f'/documents/{p["id"]}/' in pages['/documents/'].links
        content=(ROOT/'documents'/p['id']/'index.html').read_text()
        assert 'продажа, оплата и выдача файлов пока не доступны' in content
    robots=(ROOT/'robots.txt').read_text()
    assert 'Allow: /' in robots and 'Disallow: /' not in robots and not re.search(r'^Sitemap:',robots,re.M)
    assert not (ROOT/'sitemap.xml').exists()
    x=ET.parse(ROOT/'seo/sitemap-candidate.xml')
    assert [a.text for a in x.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]==[ORIGIN+p for p in paths]
    llms=(ROOT/'llms.txt').read_text()
    assert all(ORIGIN+p in llms for p in paths)
    expected_assets={'index-CCAjvHts.js':'6e936cbbaceb5ef40454c4bd28540a96ca6e82bd','index-D8NlhMjq.css':'f5606e3bdfc0aca2d2a91a8bd8941d2ce2243d5c'}
    for n,h in expected_assets.items():
        b=(ROOT/'assets'/n).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h
    assert not any(p.suffix.lower() in {'.pdf','.docx','.zip'} for p in ROOT.rglob('*'))
    print(f'PASS: {len(paths)} HTML pages, 20 products, 22 canonical URLs in candidate sitemap, all noindex; unchanged React assets; no paid files.')
if __name__=='__main__':check()
