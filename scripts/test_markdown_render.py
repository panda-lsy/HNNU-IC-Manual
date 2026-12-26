"""Regress strict GitBook formatting without enabling active HTML."""
from bs4 import BeautifulSoup
from build_pages import markdown_renderer

def check():
    md=markdown_renderer()
    def render(src):return BeautifulSoup(md.render(src),"html.parser")
    table=render("| 项目 | 说明 |\n|---|---|\n| 科目 | 第一项<br><br>第二项<BR />第三项<br/>第四项 |\n")
    assert len(table.select("table tbody td br"))==4
    assert table.select_one("tbody td:nth-child(2)").get_text(" ",strip=True)=="第一项 第二项 第三项 第四项"
    code=render("`<br>` 和 &lt;br&gt;\n\n```html\n<br><script>alert(1)</script>\n```\n")
    assert not code.find("br") and not code.find("script") and code.code.text=="<br>"
    assert code.pre.code.text=="<br><script>alert(1)</script>\n"
    escaped=render(r"\<br> &lt;br&gt; <br onclick=alert(1)> <img src=x onerror=alert(1)> <script>alert(1)</script>")
    assert not escaped.select("br,img,script")
    assert "<br onclick=alert(1)>" in escaped.text
    prose=render("第一行<br />第二行\n\n[官方文档](https://example.com/docs)\n\n~~删除线~~\n")
    assert len(prose.find_all("br"))==1 and prose.a["href"]=="https://example.com/docs" and prose.find("s")
    print("Markdown formatting and escaping regression: PASS")
if __name__=="__main__":check()
