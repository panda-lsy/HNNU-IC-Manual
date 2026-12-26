"""Compose an authorized Marki shell with the reviewed, same-origin HNNU snapshot.

The existing static builder remains the single source of link, document and asset
validation. The Marki frontend receives strictly enumerated rendered fragments,
never repository paths, source Markdown, or private history.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from bs4 import BeautifulSoup
import argparse
import hashlib
import json
import os
import posixpath
import re
import subprocess

from build_pages import ROOT, MANIFEST, DOCS, ASSETS, ALIASES, build as build_classic, safe_path, to_html, write

ROOT_LICENSE = ROOT / "marki" / "MARKI-LICENSE.txt"
FRONTEND = ROOT / "marki" / "dist"
FORBIDDEN = {"script", "iframe", "frame", "form", "input", "button", "object", "embed", "base", "style", "link", "meta", "svg", "math"}
ALLOWED_CONTENT = {"h1","h2","h3","h4","h5","h6","p","a","img","pre","code","ul","ol","li","table","thead","tbody","tr","th","td","blockquote","strong","em","s","del","br","hr","span","div","kbd","sub","sup"}
MARKI_REVISION = "526dcbc4b986db8107e16e54d2833ca122e5eb60"

def stringify(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

def absolute(path):
    return "/" + quote(path, safe="/-._~")

def route(path, anchor=""):
    return "/#/view" + absolute(path) + ("?anchor=" + quote(anchor, safe="-._~") if anchor else "")

def local_target(source, raw):
    u = urlsplit(raw)
    if u.scheme or u.netloc:
        if u.scheme not in ("http", "https") or not u.netloc:
            raise ValueError("Unapproved link scheme")
        return None, u
    target = (posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(u.path)))
              if u.path else source)
    if target.startswith("../") or target.startswith("/"):
        raise ValueError("Unexpected relative artifact link")
    return target, u

def navigation():
    result = []
    stack = []
    nav_paths = []
    for line in (ROOT/"SUMMARY.md").read_text(encoding="utf-8").splitlines():
        group = re.match(r"^##\s+(.+)$", line)
        if group:
            current = {"title":group.group(1),"path":"","children":[]}
            result.append(current); stack=[(-1,current["children"])]
            continue
        item = re.match(r"^([ \t]*)[-*+]\s+(.+)$",line)
        if not item or not stack:
            continue
        level=len(item.group(1).replace("\t","    "))
        content=item.group(2).strip()
        link=re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)",content)
        if link:
            p=unquote(link.group(2))
            if p not in DOCS:
                raise RuntimeError("Unapproved navigation document: "+p)
            nav_paths.append(p)
            node={"title":link.group(1),"path":"/"+p,"children":[]}
        else:
            node={"title":content,"path":"","children":[]}
        while len(stack)>1 and level<=stack[-1][0]:
            stack.pop()
        stack[-1][1].append(node)
        stack.append((level,node["children"]))
    return result, nav_paths

def source_bytes(path):
    p=safe_path(ROOT, path)
    raw=p.read_bytes()
    blob=subprocess.check_output(["git","-C",str(ROOT),"show","HEAD:"+path])
    if raw!=blob:
        raise RuntimeError("Checkout differs from committed source (use core.autocrlf=false): "+path)
    return raw

def build(output:Path):
    build_classic(output)
    classic_artifacts={p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
    classic_index=(output/"index.html").read_bytes()
    docmap={to_html(p):p for p in DOCS}
    assetmap={a["output"]:a for a in ASSETS}
    nav, nav_paths = navigation()
    index=json.loads((output/"search-index.json").read_text(encoding="utf-8"))
    searches=[]
    for item in index:
        target=unquote(item["url"])
        if target not in docmap:
            raise RuntimeError("Unapproved search target")
        searches.append({"title":item["title"],"path":"/"+docmap[target],"text":item["text"]})
    if len(searches)!=len({x["path"] for x in searches}):
        raise RuntimeError("Duplicate search entries")
    revision=os.environ.get("GITHUB_SHA") or subprocess.check_output(
        ["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()
    state={"revision":revision,"marki_revision":MARKI_REVISION,
           "navigation":nav,"documents":{},"aliases":{"/"+old:"/"+new for old,new in sorted(ALIASES.items())},"search":searches,"assets":[absolute(a) for a in sorted(assetmap)]}
    emitted=set()
    def emit(rel,data):
        if rel in emitted:
            raise RuntimeError("Duplicate Marki output: "+rel)
        emitted.add(rel);write(output,rel,data)
    counts=Counter()
    source_manifest=[]
    timestamp=subprocess.check_output(["git","-C",str(ROOT),"show","-s","--format=%cI","HEAD"],text=True).strip()
    for p in DOCS:
        static_rel=to_html(p)
        soup=BeautifulSoup((output/static_rel).read_text(encoding="utf-8"),"html.parser")
        article=soup.select_one("main article.content")
        if article is None: raise RuntimeError("Missing reviewed article: "+p)
        for tag in article.select(":scope > .crumb, :scope > footer"): tag.decompose()
        headings=[{"id":t["id"],"text":t.get_text(" ",strip=True),"level":int(t.name[1])}
                  for t in article.select("h1[id],h2[id],h3[id],h4[id],h5[id],h6[id]") if t.get("id")]
        if len(headings)!=len({h["id"] for h in headings}):
            raise RuntimeError("Duplicate anchor")
        for tag in article.find_all(True):
            if tag.name in FORBIDDEN or tag.name not in ALLOWED_CONTENT:
                raise RuntimeError("Unexpected article element "+tag.name)
            if tag.has_attr("style") and tag.name in ("td","th") and re.fullmatch("text-align:(left|center|right)",tag["style"]):
                tag["class"]=["cell-align-"+tag["style"].split(":")[1]]
                del tag["style"]
            if any(k.lower().startswith("on") or k.lower() in ("style","srcset") for k in tag.attrs):
                raise RuntimeError("Unexpected active article attribute")
        for tag in article.select("a[href]"):
            target,u=local_target(static_rel,tag["href"])
            if target is None:
                counts["external_links"]+=1;tag["rel"]="noopener noreferrer"
            elif target in docmap:
                tag["href"]=route(docmap[target],unquote(u.fragment))
                counts["document_links"]+=1
                counts["anchors"]+=bool(u.fragment)
            elif target in assetmap:
                tag["href"]=absolute(target)
                counts["asset_links"]+=1
            else: raise RuntimeError("Unapproved link artifact: "+target)
        for tag in article.select("img[src]"):
            target,u=local_target(static_rel,tag["src"])
            if target not in assetmap:raise RuntimeError("Unapproved image artifact")
            tag["src"]=absolute(target);counts["images"]+=1
        html_fragment=article.decode_contents(formatter="minimal")
        raw=source_bytes(p)
        sha=hashlib.sha256(raw).hexdigest()
        ident=hashlib.sha256(p.encode("utf-8")).hexdigest()
        if ident in state["documents"].values():raise RuntimeError("Document ID collision")
        state["documents"]["/"+p]=ident
        title=headings[0]["text"] if headings else Path(p).stem
        source_manifest.append((p,sha))
        emit("marki-data/documents/"+ident+".json",stringify({
            "path":"/"+p,"content":html_fragment,"headings":headings,
            "metadata":{"title":title,"lastModified":timestamp},
            "classic":"/classic.html" if p=="README.md" else absolute(static_rel),
            "sourceSha256":sha,
        }))
    if set(state["documents"])!={"/"+p for p in DOCS}:
        raise RuntimeError("Marki publication allowlist mismatch")
    emit("marki-data/index.json",stringify(state))
    emit("classic.html",classic_index)
    emit("marki-license.txt",ROOT_LICENSE.read_bytes())
    shell=(FRONTEND/"index.html").read_bytes()
    # Preserve the old static HTML articles; only the homepage is replaced.
    write(output,"index.html",shell)
    files={f.relative_to(FRONTEND).as_posix() for f in FRONTEND.rglob("*") if f.is_file()}
    if "index.html" not in files or len(files)<2:
        raise RuntimeError("Build Marki first")
    for rel in sorted(files-{"index.html"}):
        if not re.fullmatch(r"marki-assets/[A-Za-z0-9_.-]+\.(?:js|css|woff2|svg)",rel):
            raise RuntimeError("Unexpected Marki bundle asset: "+rel)
        emit(rel,safe_path(FRONTEND,rel).read_bytes())
    # Known /view aliases (older Marki URLs) are actual directories, not an
    # arbitrary sitewide catch-all. Their static shell normalizes to a hash route.
    for p in [*DOCS,*ALIASES]:
        emit("view/"+p+"/index.html",shell)
    src_hash=hashlib.sha256("".join(p+"\0"+h+"\n" for p,h in sorted(source_manifest)).encode("utf-8")).hexdigest()
    release=json.loads((output/"release.json").read_text(encoding="utf-8"))
    release.update({"frontend":"Marki","marki_revision":MARKI_REVISION,
                    "approved_source_sha256":src_hash,"marki_navigation_entries":len(nav_paths),
                    "marki_documents":len(state["documents"]),"classic_articles":len(DOCS),
                    "marki_search_entries":len(searches),"legacy_routes":len(ALIASES)})
    write(output,"release.json",stringify(release)+"\n")
    actual={p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
    if actual!=classic_artifacts|emitted:
        raise RuntimeError("Combined artifact allowlist mismatch")
    if any(x.endswith((".md",".map",".py",".yml",".yaml",".ts",".tsx")) or
           x.startswith((".git/","marki/","scripts/","pages/","image/","日常/uploads/")) for x in actual):
        raise RuntimeError("Raw source/private path exposed")
    print(stringify({"frontend":"Marki","marki_documents":len(state["documents"]),
                     "marki_navigation_entries":len(nav_paths),"marki_search_entries":len(searches),"legacy_routes":len(ALIASES),
                     "reviewed_assets":len(ASSETS),"static_articles":len(DOCS),"artifact_files":len(actual),
                     "approved_source_sha256":src_hash,**counts}))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    build(Path(parser.parse_args().output).resolve())
