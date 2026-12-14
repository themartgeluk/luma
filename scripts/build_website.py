#!/usr/bin/env python3
"""Generate static, crawler-readable LUMA documentation pages and sitemap."""
from __future__ import annotations
import html, json, posixpath, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/"website"
REF=SITE/"reference"
BASE="https://luma-downloads.pages.dev"
REPO="https://github.com/themartgeluk/luma"
BRANCH="phase-29-download-website"
def esc(x): return html.escape(str(x),quote=True)
def slug(x): return re.sub(r"[^a-z0-9]+","-",x.lower()).strip("-")
def resolve(src,target): return posixpath.normpath(posixpath.join(posixpath.dirname(src),target.split("#",1)[0].split("?",1)[0]))
def inline(s,src,catalog):
 s=esc(s)
 s=re.sub(r"\x60([^\x60]+)\x60",lambda m:"<code>"+m.group(1)+"</code>",s)
 def link(m):
  label,target=m.group(1),m.group(2)
  if target.startswith(("https://","http://","mailto:","#")): return f'<a href="{esc(target)}">{label}</a>'
  path=resolve(src,target)
  if path.endswith(".md") and path in catalog:
   href=posixpath.relpath(path[:-3]+".html",posixpath.dirname(src) or ".")
   frag=("#"+target.split("#",1)[1]) if "#" in target else ""
   return f'<a href="{esc(href+frag)}">{label}</a>'
  return f'<a href="{esc(REPO+"/blob/"+BRANCH+"/"+path)}">{label}</a>'
 s=re.sub(r"\[([^\]]+)\]\(([^)]+)\)",link,s)
 s=re.sub(r"\*\*([^*]+)\*\*",r"<strong>\1</strong>",s)
 s=re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)",r"<em>\1</em>",s)
 return s
def render(md,src,catalog):
 lines=md.replace("\r","").split("\n"); out=[]; i=0
 while i<len(lines):
  line=lines[i]
  if not line.strip(): i+=1; continue
  if re.match(r"^\s*(\x60{3,}|~~~+)",line):
   m=re.match(r"^\s*(\x60{3,}|~~~+)\s*(.*)$",line); marker,lang=m.group(1),m.group(2); i+=1; code=[]
   while i<len(lines) and not lines[i].lstrip().startswith(marker): code.append(lines[i]); i+=1
   if i<len(lines): i+=1
   out.append('<div class="code"><div>'+esc(lang or "Code")+'</div><pre><code>'+esc("\n".join(code))+"</code></pre></div>"); continue
  h=re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$",line)
  if h:
   n=len(h.group(1)); title=h.group(2); out.append(f'<h{n} id="{slug(title)}">{inline(title,src,catalog)}</h{n}>'); i+=1; continue
  if re.match(r"^\s*[-*+]\s+",line) or re.match(r"^\s*\d+\.\s+",line):
   ordered=bool(re.match(r"^\s*\d+\.\s+",line)); tag="ol" if ordered else "ul"; pat=r"^\s*\d+\.\s+" if ordered else r"^\s*[-*+]\s+"; items=[]
   while i<len(lines) and re.match(pat,lines[i]): items.append("<li>"+inline(re.sub(pat,"",lines[i]),src,catalog)+"</li>"); i+=1
   out.append(f"<{tag}>{''.join(items)}</{tag}>"); continue
  if line.lstrip().startswith(">"):
   q=[]
   while i<len(lines) and lines[i].lstrip().startswith(">"): q.append(lines[i].lstrip()[1:].lstrip()); i+=1
   out.append("<blockquote>"+"".join("<p>"+inline(x,src,catalog)+"</p>" for x in q)+"</blockquote>"); continue
  if line.strip().startswith("|") and i+1<len(lines) and re.match(r"^\s*\|?\s*:?-{3,}",lines[i+1]):
   cells=lambda x:[z.strip() for z in x.strip().strip("|").split("|")]
   heads=cells(line); i+=2; rows=[]
   while i<len(lines) and lines[i].strip().startswith("|"): rows.append(cells(lines[i])); i+=1
   out.append("<table><thead><tr>"+"".join("<th>"+inline(x,src,catalog)+"</th>" for x in heads)+"</tr></thead><tbody>"+"".join("<tr>"+"".join("<td>"+inline(row[j] if j<len(row) else "",src,catalog)+"</td>" for j in range(len(heads)))+"</tr>" for row in rows)+"</tbody></table>"); continue
  if re.match(r"^\s*([-*_]\s*){3,}$",line): out.append("<hr>"); i+=1; continue
  p=[line.strip()]; i+=1
  while i<len(lines):
   x=lines[i]
   if not x.strip() or re.match(r"^(#{1,6})\s+",x) or re.match(r"^\s*(\x60{3,}|~~~+)",x) or re.match(r"^\s*[-*+]\s+",x) or re.match(r"^\s*\d+\.\s+",x) or x.lstrip().startswith(">") or x.strip().startswith("|") or re.match(r"^\s*([-*_]\s*){3,}$",x): break
   p.append(x.strip()); i+=1
  out.append("<p>"+inline(" ".join(p),src,catalog)+"</p>")
 return "\n".join(out)
def main():
 js=(SITE/"docs.js").read_text(encoding="utf-8")
 entries=re.findall(r'\["([^"]+\.md)","([^"]+)"\]',js)
 paths=[]; seen=set()
 for path,label in entries:
  if path not in seen: paths.append((path,label)); seen.add(path)
 if not paths: raise SystemExit("No docs catalogue entries found.")
 missing=[p for p,_ in paths if not (ROOT/p).is_file()]
 if missing: raise SystemExit("Missing docs:\n"+"\n".join(missing))
 catalog={p for p,_ in paths}; REF.mkdir(parents=True,exist_ok=True); generated=[]
 for i,(path,label) in enumerate(paths):
  source=(ROOT/path).read_text(encoding="utf-8")
  body=render(source,path,catalog)
  plain=re.sub(r"[#>*_ \x60\[\]()]+"," ",source); plain=re.sub(r"\s+"," ",plain).strip()
  desc=(plain[:155].rsplit(" ",1)[0] if len(plain)>155 else plain) or label
  rel=path[:-3]+".html"; dest=REF/rel; dest.parent.mkdir(parents=True,exist_ok=True)
  canonical=BASE+"/reference/"+rel
  def adjacent(offset):
   j=i+offset
   if j<0 or j>=len(paths): return ""
   p,l=paths[j]; href=posixpath.relpath(p[:-3]+".html",posixpath.dirname(rel) or ".")
   return f'<a href="{esc(href)}">'+("← " if offset<0 else "")+esc(l)+("" if offset<0 else " →")+"</a>"
  schema={"@context":"https://schema.org","@type":"TechArticle","headline":label,"description":desc,"url":canonical,"isPartOf":{"@type":"WebSite","name":"LUMA Documentation","url":BASE+"/docs.html"},"publisher":{"@type":"Organization","name":"LUMA"}}
  page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1"><meta name="description" content="{esc(desc)}">
<meta property="og:type" content="article"><meta property="og:site_name" content="LUMA"><meta property="og:title" content="{esc(label)} — LUMA Documentation"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{esc(canonical)}">
<link rel="canonical" href="{esc(canonical)}"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><title>{esc(label)} — LUMA Documentation</title>
<script type="application/ld+json">{json.dumps(schema,ensure_ascii=False).replace("</","<\\/")}</script>
<style>
*{{box-sizing:border-box}}body{{margin:0;color:#222;background:#fff;font:16px/1.65 Arial,Helvetica,sans-serif}}a{{color:#176b9a}}header{{background:#1e415e;border-bottom:4px solid #ffd343;padding:17px max(22px,calc((100% - 1040px)/2));display:flex;justify-content:space-between;gap:20px;align-items:center}}header a{{color:white}}.brand{{font-size:27px;font-weight:bold;text-decoration:none}}main{{max-width:1000px;margin:36px auto;padding:0 22px 65px}}h1{{font-size:clamp(30px,5vw,43px);line-height:1.15;color:#17364f}}h2,h3,h4{{color:#1e415e;margin-top:1.7em}}code{{font-family:Consolas,monospace;background:#f0f3f5;padding:2px 4px}}pre{{overflow:auto;background:#f2f4f5;border:1px solid #d5dadd;padding:16px}}pre code{{background:transparent}}.code>div{{background:#e8edf0;padding:5px 12px;font-size:12px}}table{{border-collapse:collapse;width:100%;margin:20px 0}}th,td{{border:1px solid #d5dadd;padding:9px;text-align:left}}th{{background:#f2f4f5}}blockquote{{padding:2px 18px;border-left:4px solid #ffd343;background:#f8f9fa}}.source{{font-size:13px}}.page-nav{{display:flex;justify-content:space-between;gap:20px;border-top:1px solid #d5dadd;padding-top:20px;margin-top:45px}}footer{{border-top:1px solid #d5dadd;padding:20px max(22px,calc((100% - 1000px)/2));font-size:13px;color:#555}}@media(max-width:600px){{.page-nav{{flex-direction:column}}}}
</style></head><body><header><a class="brand" href="/">LUMA.</a><nav><a href="/docs.html">Documentation index</a> · <a href="/downloads.html">Downloads</a> · <a href="{REPO}">GitHub</a></nav></header>
<main><p><a href="/docs.html">Documentation</a> / {esc(label)}</p><h1>{esc(label)}</h1><p class="source">Source: <a href="{esc(REPO+"/blob/"+BRANCH+"/"+path)}">{esc(path)}</a></p><article>{body}</article><nav class="page-nav" aria-label="Adjacent documentation">{adjacent(-1)}{adjacent(1)}</nav></main><footer>LUMA documentation · <a href="/docs.html">Browse all topics</a></footer></body></html>'''
  dest.write_text(page,encoding="utf-8"); generated.append("/reference/"+rel)
 urls=["/","/downloads.html","/docs.html","/forum.html"]+generated
 sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"  <url><loc>{BASE}{esc(p)}</loc></url>\n" for p in urls)+"</urlset>\n"
 (SITE/"sitemap.xml").write_text(sitemap,encoding="utf-8")
 (SITE/"robots.txt").write_text("# Public LUMA website. robots.txt is advisory only.\nUser-agent: *\nAllow: /\n\n# AI crawlers are covered by the global Allow rule.\nSitemap: "+BASE+"/sitemap.xml\n",encoding="utf-8")
 print(f"Generated {len(generated)} static documentation pages and a {len(urls)}-URL sitemap.")
if __name__=="__main__": main()
