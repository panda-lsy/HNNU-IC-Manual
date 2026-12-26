"""Build reviewed HNNU-Wiki pages only. No network and no recursive source copy."""
from __future__ import annotations
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from collections import Counter
import argparse
import hashlib
import html
import json
import os
import posixpath
import re
import subprocess
from bs4 import BeautifulSoup
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "site-manifest.json").read_text(encoding="utf-8"))
DOCS = MANIFEST["documents"]
ASSETS = MANIFEST["assets"]
DOMAIN = MANIFEST["custom_domain"]
ALIASES = MANIFEST.get("aliases", {})
HEADING_ALIASES = MANIFEST.get("heading_aliases", {})
ARCHIVE_INDEX = MANIFEST.get("archive_index", "legacy-gitbook-index.md")

def markdown_renderer() -> MarkdownIt:
    """Support the GitBook table line-break syntax without enabling raw HTML.

    The inline parser sees only the exact attribute-free br token, after normal
    escapes, backticks and links have been handled. Other HTML remains escaped.
    """
    md = MarkdownIt("default", {"html": False, "linkify": False, "typographer": False}).enable("table")
    br = re.compile(r"<br[ \t]*/?>", re.IGNORECASE)

    def safe_break(state, silent):
        if state.src[state.pos:state.pos+1] != "<":
            return False
        match = br.match(state.src, state.pos, state.posMax)
        if not match:
            return False
        if not silent:
            state.push("hardbreak", "br", 0)
        state.pos = match.end()
        return True

    md.inline.ruler.before("html_inline", "safe_gitbook_line_break", safe_break)
    return md

def safe_path(base: Path, rel: str) -> Path:
    p = base / rel
    if Path(rel).is_absolute() or ".." in Path(rel).parts or not p.resolve().is_relative_to(base.resolve()) or p.is_symlink():
        raise ValueError("unsafe path")
    return p

def to_html(path: str) -> str:
    return "index.html" if path == "README.md" else path[:-3] + ".html"

def relative(source: str, dest: str) -> str:
    return quote(posixpath.relpath(dest, posixpath.dirname(source) or "."), safe="/._-~")

def slug(value: str) -> str:
    return re.sub(r"[^\w\-\u3400-\u9fff ]", "", value.lower()).replace(" ", "-").strip("-")

def source_link(source: str, raw: str):
    u = urlsplit(raw)
    if u.scheme or u.netloc or raw.startswith("//"):
        return None, u
    if not u.path:
        return source, u
    path = unquote(u.path)
    norm = posixpath.normpath(path.lstrip("/") if path.startswith("/") else posixpath.join(posixpath.dirname(source), path))
    return norm, u

def write(out: Path, name: str, value: str | bytes):
    target = safe_path(out, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, bytes):
        target.write_bytes(value)
    else:
        target.write_text(value, encoding="utf-8", newline="\n")

def build(output: Path):
    if output.exists() and any(output.iterdir()):
        raise RuntimeError("Output must be a new or empty directory")
    output.mkdir(parents=True, exist_ok=True)
    if len(set(DOCS)) != len(DOCS):
        raise RuntimeError("Duplicate documents")
    mapper = {p: to_html(p) for p in DOCS}
    for a in ASSETS:
        p = safe_path(ROOT, a["source"])
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != a["sha256"]:
            raise RuntimeError("Reviewed asset has changed: " + a["source"])
        if a["source"] in mapper:
            raise RuntimeError("Duplicate source")
        mapper[a["source"]] = a["output"]
        write(output, a["output"], raw)
    md = markdown_renderer()
    if not set(HEADING_ALIASES) <= set(DOCS):
        raise RuntimeError("Unknown document in heading aliases")
    soups = {}
    titles = {}
    hids = {}
    source_texts = {}
    for p in DOCS:
        raw = safe_path(ROOT, p).read_text(encoding="utf-8-sig")
        source_texts[p] = raw
        # Guard against reintroducing known high-risk URL or token patterns.
        if re.search(r"(?i)https?://[^\s\)\]]+[?&](?:token|pwd|access_token|api_key|password|client_secret)=", raw) or "open.ai-moshu.cc" in raw:
            raise RuntimeError("Sensitive URL gate blocked: " + p)
        h = BeautifulSoup(md.render(raw), "html.parser")
        seq = Counter()
        ids = set()
        title = h.find("h1")
        titles[p] = title.get_text(" ", strip=True) if title else Path(p).stem
        for tag in h.select("h1,h2,h3,h4,h5,h6"):
            base = slug(tag.get_text(" ", strip=True))
            seq[base] += 1
            id_ = base if seq[base] == 1 else f"{base}-{seq[base]-1}"
            tag["id"] = id_
            ids.add(id_)
        # Preserve previously published deep anchors after a policy rewrite.
        # Only reviewed, manifest-defined aliases to an existing heading are emitted.
        for old_id, target in HEADING_ALIASES.get(p, {}).items():
            if (not old_id or slug(old_id) != old_id or old_id in {"main", "sidebar", "menu-toggle", "search-input"}
                or target not in ids):
                raise RuntimeError("Invalid historical heading alias: " + p)
            if old_id in ids:
                if old_id != target:
                    raise RuntimeError("Historical heading alias collision: " + p)
                continue
            heading = h.find(id=target)
            marker = h.new_tag("span", id=old_id, attrs={"class":"anchor-alias"})
            heading.insert_before(marker)
            ids.add(old_id)
        hids[p] = ids
        soups[p] = h
    groups = []
    current = None
    for line in source_texts["SUMMARY.md"].splitlines():
        m = re.match(r"^##\s+(.+)$", line)
        if m:
            current = [m.group(1), []]
            groups.append(current)
        m = re.match(r"^([ \t]*)\*\s+\[([^\]]+)\]\(([^)]+)\)", line)
        if m and current:
            path, _ = source_link("SUMMARY.md", m.group(3))
            if path in mapper:
                current[1].append((m.group(2), path, min(len(m.group(1)) // 2, 4)))
    counts = Counter()
    missing = []
    preview = {}
    for p in DOCS:
        q = mapper[p]
        h = soups[p]
        for tag in h.select("a[href]"):
            n, u = source_link(p, tag["href"])
            if n is None:
                if u.scheme not in ("http", "https"):
                    del tag["href"]
                    counts["other_scheme_removed"] += 1
                else:
                    tag["rel"] = "noopener noreferrer"
                    counts["external_links_unvisited"] += 1
                continue
            if n not in mapper:
                missing.append((p, n))
                continue
            if u.fragment and n in hids and unquote(u.fragment) not in hids[n]:
                missing.append((p, n + "#" + unquote(u.fragment)))
            tag["href"] = relative(q, mapper[n]) + ("#" + quote(unquote(u.fragment), safe="-_~") if u.fragment else "")
            counts["local_links"] += 1
        for tag in h.select("img[src]"):
            n, u = source_link(p, tag["src"])
            if n not in mapper or n in DOCS:
                missing.append((p, "unapproved image"))
                continue
            tag["src"] = relative(q, mapper[n])
            tag["loading"] = "lazy"
            tag["decoding"] = "async"
            counts["local_images"] += 1
        navs = []
        for label, entries in groups:
            if not entries:
                continue
            part = ['<section class="nav-group"><h3>' + html.escape(label) + '</h3>']
            for title, target, indent in entries:
                active = " active" if target == p else ""
                aria = ' aria-current="page"' if target == p else ""
                part.append('<a class="nav-link'+active+'"'+aria+' style="padding-left:'+str(9+indent*8)+'px" href="'+relative(q, mapper[target])+'">'+html.escape(title)+'</a>')
                counts["navigation_links"] += 1
            part.append("</section>")
            navs.append("".join(part))
        root_path = relative(q, "index.html")
        root_prefix = root_path[:-len("index.html")]
        title = html.escape(titles[p])
        content = str(h)
        section = html.escape(p.split("/")[0] if "/" in p else "阅读手册")
        esc = html.escape
        doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="海南师范大学学生社区维护的学习互助手册">
<title>{title} · HNNU-Wiki</title><link rel="stylesheet" href="{root_prefix}assets/site.css">
<script defer src="{root_prefix}assets/site.js"></script></head>
<body data-root="{root_prefix}"><a href="#main" class="skip">跳到正文</a>
<header class="top"><div class="top-actions"><button id="menu-toggle" class="menu-toggle" aria-controls="sidebar" aria-expanded="false">目录</button><a class="brand" href="{root_path}"><span class="brand-mark">HNNU</span><span>HNNU-Wiki<small>海师学生互助手册</small></span></a></div>
<div class="search-box"><input id="search-input" type="search" placeholder="搜索教程、竞赛、校园生活…" aria-label="搜索手册" autocomplete="off"><div id="search-results" class="search-results" role="region" aria-live="polite" hidden></div></div>
<div class="top-actions"><a href="{relative(q, mapper['SUMMARY.md'])}">全部目录</a><a href="https://github.com/panda-lsy/HNNU-IC-Manual" rel="noopener noreferrer">GitHub</a></div></header>
<div id="nav-shade" class="nav-shade" aria-hidden="true"></div><div class="layout"><aside id="sidebar" class="sidebar"><h2>手册导航</h2>{''.join(navs)}</aside>
<main id="main"><article class="content"><div class="crumb"><a href="{root_path}">首页</a> / {section}</div>{content}
<footer>HNNU-Wiki · 海师学生社区共建的开放学习手册。 <a href="{relative(q, mapper['LICENSE'])}">MIT 许可证</a> · <a href="{relative(q, mapper['来源与审核说明.md'])}">来源与版本</a></footer></article></main></div></body></html>"""
        write(output, q, doc)
        preview[p] = q
    if missing:
        raise RuntimeError("Broken or unreviewed links: " + repr(missing[:16]))
    # Search index only active current articles, not duplicate GitBook legacy pages or historical material.
    nav_paths = list(dict.fromkeys([p for _, entries in groups for _, p, _ in entries]))
    active = [p for p in nav_paths if p in DOCS and p != ARCHIVE_INDEX]
    search = []
    for p in active:
        text = soups[p].get_text(" ", strip=True)
        search.append({"url": quote(preview[p], safe="/._-~"), "title": titles[p], "text": re.sub(r"\s+", " ", text)})
    write(output, "search-index.json", json.dumps(search, ensure_ascii=False, separators=(",", ":")))
    for f in ("site.css", "site.js"):
        write(output, "assets/"+f, safe_path(ROOT,"pages/assets/"+f).read_bytes())
    revision = os.environ.get("GITHUB_SHA") or subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"], text=True).strip()
    write(output,"release.json",json.dumps({"revision":revision,"documents":len(DOCS),"searchable_documents":len(search),"site":"HNNU-Wiki"},ensure_ascii=False)+"\n")
    write(output, "CNAME", DOMAIN+"\n")
    write(output, ".nojekyll", b"")
    write(output, "404.html", '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>页面不存在 · HNNU-Wiki</title><body style="font-family:system-ui;margin:48px"><h1>没有找到该页面</h1><p>旧页面可能已迁移，返回手册目录查找。</p><a href="https://'+DOMAIN+'/">首页</a></body></html>')
    # Historical names are compatibility URLs, not duplicate Markdown sources.
    # Rebase all relative links and resources from the canonical article location
    # to the old rendered path so existing bookmarks, anchors and PDFs still work.
    if set(ALIASES) & set(DOCS) or not set(ALIASES.values()) <= set(DOCS):
        raise RuntimeError("Invalid legacy paths")
    old_outputs = set()
    for old, current in ALIASES.items():
        if not old.endswith(".md") or ".." in Path(old).parts or Path(old).is_absolute():
            raise RuntimeError("Unsafe legacy route")
        old_html, current_html = to_html(old), mapper[current]
        if old_html in mapper.values() or old_html in old_outputs:
            raise RuntimeError("Duplicate legacy output")
        old_outputs.add(old_html)
        complete = BeautifulSoup((output / current_html).read_text(encoding="utf-8"), "html.parser")
        for name, attr in [("a","href"),("img","src"),("link","href"),("script","src")]:
            for element in complete.select(name + "[" + attr + "]"):
                raw = element[attr]; url = urlsplit(raw)
                if url.scheme or url.netloc or not url.path:
                    continue
                target = posixpath.normpath(posixpath.join(posixpath.dirname(current_html), unquote(url.path)))
                if target.startswith("../") or not (output / target).is_file():
                    raise RuntimeError("Missing legacy alias target")
                element[attr] = relative(old_html, target) + ("?" + url.query if url.query else "") + ("#" + url.fragment if url.fragment else "")
        complete.body["data-root"] = relative(old_html, "index.html")[:-len("index.html")]
        canonical = complete.new_tag("link", rel="canonical", href="https://" + DOMAIN + "/" + quote(current_html,safe="/-._~"))
        complete.head.append(canonical)
        write(output, old_html, str(complete))
    expected=set(mapper.values())|old_outputs|{"search-index.json","assets/site.css","assets/site.js","release.json","CNAME",".nojekyll","404.html"}
    actual={x.relative_to(output).as_posix() for x in output.rglob("*") if x.is_file()}
    if expected!=actual:
        raise RuntimeError("artifact allowlist mismatch")
    if any(x.startswith((".git/","scripts/","pages/",".github/")) or x.endswith(".md") for x in actual):
        raise RuntimeError("unexpected source or private file")
    # Verify all actual relative HTML/image/CSS/JS links in the built output.
    full_count=0
    for f in sorted(x for x in output.rglob("*.html")):
        soup=BeautifulSoup(f.read_text(encoding="utf8"),"html.parser")
        for tag,attr in [("a","href"),("img","src"),("link","href"),("script","src")]:
            for x in soup.select(tag+"["+attr+"]"):
                v=x[attr];u=urlsplit(v)
                if u.scheme or u.netloc or not u.path:
                    continue
                p=(f.parent/unquote(u.path)).resolve()
                if not p.is_relative_to(output.resolve()) or not p.is_file():
                    raise RuntimeError("built local reference missing "+f.name)
                full_count+=1
    print(json.dumps({"pages":len(DOCS),"search_entries":len(search),"reviewed_assets":len(ASSETS),"legacy_html_aliases":len(old_outputs),"artifact_files":len(actual),"verified_local_references":full_count,**counts},ensure_ascii=False))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    build(Path(parser.parse_args().output).resolve())