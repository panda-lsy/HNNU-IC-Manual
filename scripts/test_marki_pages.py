"""Verify public artifact equivalence, navigation, content safety and exact routes."""
from __future__ import annotations
from pathlib import Path
from urllib.parse import unquote, urlsplit
from bs4 import BeautifulSoup
import argparse
import hashlib
import json
import re

from build_pages import ROOT, DOCS, ASSETS, ALIASES, MANIFEST, HEADING_ALIASES, to_html

def check(output:Path):
    def get(rel):return json.loads((output/rel).read_text(encoding="utf-8"))
    index=get("marki-data/index.json")
    release=get("release.json")
    search=get("search-index.json")
    assert release["frontend"]=="Marki"
    assert (output/"CNAME").read_text(encoding="utf-8").strip()==MANIFEST["custom_domain"]
    assert set(index["documents"])=={"/"+p for p in DOCS}
    assert len(index["documents"])==len(set(index["documents"].values()))
    assert len(index["search"])==len(search)
    assert {(x["path"],x["title"],x["text"]) for x in index["search"]}=={
        ("/"+next(p for p in DOCS if to_html(p)==unquote(x["url"])),x["title"],x["text"]) for x in search}
    def navpaths(items):
        return [p for n in items for p in ([n["path"]] if n["path"] else [])+navpaths(n["children"])]
    nav=navpaths(index["navigation"])
    assert len(nav)==release["marki_navigation_entries"]
    assert all(p in index["documents"] for p in nav)
    assert len(index["assets"])==len(ASSETS)
    for a in ASSETS:
        raw=(output/a["output"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==a["sha256"]
    fragments={}
    count=0
    fingerprint=[]
    for p in DOCS:
        slug=hashlib.sha256(p.encode("utf-8")).hexdigest()
        assert index["documents"]["/"+p]==slug
        data=get("marki-data/documents/"+slug+".json")
        source_sha=hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
        assert data["sourceSha256"]==source_sha
        fingerprint.append((p,source_sha))
        assert data["path"]=="/"+p
        classic="classic.html" if p=="README.md" else to_html(p)
        legacy=BeautifulSoup((output/classic).read_text(encoding="utf-8"),"html.parser").select_one("main article.content")
        for x in legacy.select(":scope > .crumb,:scope > footer"):x.decompose()
        frag=BeautifulSoup(data["content"],"html.parser")
        assert frag.get_text(" ",strip=True)==legacy.get_text(" ",strip=True),p
        selector="h1[id],h2[id],h3[id],h4[id],h5[id],h6[id],span.anchor-alias[id]"
        ids={x["id"] for x in frag.select(selector)}
        assert ids=={x["id"] for x in legacy.select(selector)}
        for old_id,target in HEADING_ALIASES.get(p,{}).items():
            assert old_id in ids and target in ids
            if old_id!=target: assert frag.find(id=old_id).get("class")==["anchor-alias"]
        assert not frag.select("script,iframe,form,object,embed,svg,math,style")
        for node in frag.find_all(string=True):
            if not node.find_parent(["pre","code"]):
                assert not re.search(r"<\/?(?:br|table|thead|tbody|tr|th|td|div)(?:\s[^<>]*?)?\s*/?>",str(node),re.I),p
        assert all(not any(k.lower().startswith("on") or k in {"style","srcset"} for k in t.attrs)
                   for t in frag.find_all(True))
        fragments["/"+p]=(frag,ids)
        assert (output/("view/"+p+"/index.html")).read_bytes()==(output/"index.html").read_bytes()
    assert index.get("aliases",{})=={"/"+old:"/"+current for old,current in ALIASES.items()}
    for old,current in ALIASES.items():
        old_page=BeautifulSoup((output/to_html(old)).read_text(encoding="utf-8"),"html.parser").select_one("main article.content")
        new_page=BeautifulSoup((output/to_html(current)).read_text(encoding="utf-8"),"html.parser").select_one("main article.content")
        for el in (old_page,new_page):
            for t in el.select(":scope > .crumb,:scope > footer"):t.decompose()
        assert old_page.get_text(" ",strip=True)==new_page.get_text(" ",strip=True),old
        assert {t["id"] for t in old_page.select("[id]")}=={t["id"] for t in new_page.select("[id]")},old
        assert (output/("view/"+old+"/index.html")).read_bytes()==(output/"index.html").read_bytes()
        assert not (output/old).is_file()
    fingerprint_hash=hashlib.sha256("".join(p+"\0"+h+"\n" for p,h in sorted(fingerprint)).encode("utf-8")).hexdigest()
    assert fingerprint_hash==release["approved_source_sha256"]
    for path,(frag,_) in fragments.items():
        for x in frag.select("a[href]"):
            url=x["href"]
            if url.startswith("/#/view/"):
                target,_,query=url[len("/#/view"):].partition("?")
                target=unquote(target)
                assert target in fragments
                if query:
                    assert query.startswith("anchor=")
                    assert unquote(query[len("anchor="):]) in fragments[target][1]
            elif url.startswith("/"):
                assert url in index["assets"]
            else:
                u=urlsplit(url);assert u.scheme in ("http","https") and u.netloc
                assert not re.search(r"(?:[?&](?:token|pwd|access_token|api_key|password|client_secret)=|open\.ai-moshu\.cc)",url,re.I)
            count+=1
        for x in frag.select("img[src]"):
            assert x["src"] in index["assets"]
            assert x["src"].startswith(("/assets/wiki/","/assets/legacy/"))
            assert (output/unquote(x["src"].lstrip("/"))).is_file()
            count+=1
    denied=[".git/HEAD",".github/workflows/pages.yml","scripts/build_pages.py","site-manifest.json","requirements-pages.txt","README.md","技术栈/AI/调用大模型.md","image/2024-2025学年班级测评细则.webp",".gitbook/assets/image01.png","日常/uploads/2023版培养方案.pdf","admin","settings.json"]
    assert all(not (output/x).exists() for x in denied)
    shell=BeautifulSoup((output/"index.html").read_text(encoding="utf-8"),"html.parser")
    csp=shell.find("meta",attrs={"http-equiv":"Content-Security-Policy"})
    assert csp and "script-src 'self'" in csp["content"] and "connect-src 'self'" in csp["content"]
    assert all((output/x["src"].lstrip("/")).is_file() for x in shell.select("script[src]"))
    assert not list(output.rglob("*.map"))
    assert not any(x.is_file() for x in output.rglob("*.md"))
    assert (output/"marki-license.txt").is_file() and (output/"LICENSE.txt").is_file()
    print(json.dumps({"equivalent_documents":len(DOCS),"exact_asset_hashes":len(ASSETS),
                      "nav":len(nav),"fulltext_index":len(search),"checked_fragment_references":count,
                      "route_aliases":len(DOCS)+len(ALIASES),"legacy_routes":len(ALIASES),"excluded_paths":len(denied),"source_fingerprint":fingerprint_hash,
                      "security_gate":"PASS"},ensure_ascii=False))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    check(Path(parser.parse_args().output).resolve())
