#!/usr/bin/env python3
"""mpkg-registry 教程文档生成器：把注册表里带 knowledge 标签的包渲染成静态 HTML。

- 输入：index.json + packages/*.mpkg（离线、确定性，不联网）
- 输出：tutorials/index.html（由 index.html 侧边栏链接进入）
- CI：.github/workflows/tutorials.yml 在 main 上运行本脚本，
  用 tools/reindex.py --check 验证有变化后再提交。

用法: python3 tools/build-tutorials.py [--check]
  --check  只生成到内存，若与盘上文件不同则退出码 2（不写盘）。
"""
import html
import json
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tutorials" / "index.html"
KNOWLEDGE_TAGS = {"knowledge", "learning", "tutorial"}


def md_to_html(md: str) -> str:
    """极简 Markdown → HTML（标题、列表、表格、引用、代码、粗体、链接）。"""
    lines = md.splitlines()
    out, i = [], 0
    in_list = in_ol = in_quote = in_code = False

    def close_all():
        nonlocal in_list, in_ol, in_quote
        if in_list:
            out.append("</ul>")
            in_list = False
        if in_ol:
            out.append("</ol>")
            in_ol = False
        if in_quote:
            out.append("</blockquote>")
            in_quote = False

    def inline(s: str) -> str:
        s = html.escape(s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" target="_blank" rel="noreferrer">\1</a>', s)
        return s

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            close_all()
            if not in_code:
                out.append("<pre><code>")
                in_code = True
            else:
                out.append("</code></pre>")
                in_code = False
            i += 1
            continue
        if in_code:
            out.append(html.escape(ln))
            i += 1
            continue
        if not ln.strip():
            close_all()
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            close_all()
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            i += 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1]):
            close_all()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], rows[2:]
            t = ["<table><thead><tr>"] + [f"<th>{inline(c)}</th>" for c in head] + ["</tr></thead><tbody>"]
            for r in body:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table>")
            out.append("".join(t))
            continue
        if ln.startswith("> "):
            if not in_quote:
                out.append("<blockquote>")
                in_quote = True
            out.append(inline(ln[2:]))
            i += 1
            continue
        m = re.match(r"^[-*]\s+(.*)", ln)
        if m:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(m.group(1))}</li>")
            i += 1
            continue
        m = re.match(r"^\d+\.\s+(.*)", ln)
        if m:
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline(m.group(1))}</li>")
            i += 1
            continue
        close_all()
        out.append(f"<p>{inline(ln)}</p>")
        i += 1
    if in_code:
        out.append("</code></pre>")
    close_all()
    return "\n".join(out)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", s.lower()).strip("-")


def collect():
    idx = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    pkgs = []
    for p in idx.get("packages", []):
        tags = set(p.get("tags") or [])
        if not (tags & KNOWLEDGE_TAGS):
            continue
        f = ROOT / p["file"]
        if not f.exists():
            continue
        with zipfile.ZipFile(f) as z:
            manifest = json.loads(z.read("mpkg.json"))
            atoms = []
            for a in manifest.get("atoms", []):
                if a.get("kind") == "text" and a["path"].endswith(".md"):
                    try:
                        atoms.append({"title": a.get("title") or a["path"], "html": md_to_html(z.read(a["path"]).decode("utf-8"))})
                    except KeyError:
                        pass
        pkgs.append({**p, "intent_full": manifest.get("intent", ""), "atoms": atoms})
    pkgs.sort(key=lambda x: (x.get("published_at") or "", x["name"]), reverse=True)
    return pkgs


STYLE = """
:root{--bg:#0b0b0d;--rail:#171717;--inset:#1c1c1c;--canvas:#212121;--line:#3f3f3f;--muted:#b4b4b4;--text:#ececec;--gold:#D4AF37;--gold-hi:#E6C875;--gold-lo:#9E7B2F;--iris:#ab698b;--tide:#38889f}
*{box-sizing:border-box;margin:0}
body{background:linear-gradient(180deg,#0c0c10 0%,#111116 48%,#09090c 100%);color:var(--text);font-family:"Noto Sans CJK SC","Inter","PingFang SC",system-ui,sans-serif;min-height:100vh}
.layout{display:grid;grid-template-columns:280px minmax(0,1fr);max-width:1400px;margin:0 auto;gap:32px;padding:32px 24px 80px}
aside{position:sticky;top:32px;align-self:start;max-height:calc(100vh - 64px);overflow:auto}
aside .brand{font-size:22px;font-weight:800;letter-spacing:.04em;margin-bottom:6px}
aside .brand span{color:var(--gold)}
aside .sub{color:var(--muted);font-size:13px;margin-bottom:22px}
aside nav a{display:block;color:var(--text);text-decoration:none;padding:9px 12px;border-radius:10px;font-size:14px;border:1px solid transparent}
aside nav a:hover{background:var(--inset);border-color:var(--line)}
aside nav a .v{color:var(--muted);font-size:12px;margin-left:6px}
aside nav a .tags{display:block;color:var(--muted);font-size:11px;margin-top:3px;letter-spacing:.04em}
main{min-width:0}
header.hero{border:1px solid rgba(212,175,55,.35);border-radius:20px;padding:28px 32px;background:linear-gradient(135deg,rgba(212,175,55,.10),rgba(255,255,255,.02) 45%,rgba(171,105,139,.10));margin-bottom:28px}
header.hero h1{font-size:30px;letter-spacing:-.01em;background:linear-gradient(180deg,#fff3d1 0%,var(--gold-hi) 38%,var(--gold) 66%,var(--gold-lo) 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
header.hero p{color:var(--muted);margin-top:10px;font-size:14px;line-height:1.7}
article{background:rgba(28,28,28,.6);border:1px solid var(--line);border-radius:18px;padding:30px 36px;margin-bottom:26px}
article h1{font-size:13px;letter-spacing:.18em;color:var(--gold-hi);font-weight:600;margin-bottom:6px;text-transform:uppercase}
article h2{font-size:26px;margin:2px 0 6px}
article .meta{color:var(--muted);font-size:12px;margin-bottom:18px;font-family:"JetBrains Mono",ui-monospace,monospace}
article .intent{border-left:3px solid var(--gold);padding:10px 16px;background:rgba(212,175,55,.06);border-radius:0 10px 10px 0;color:var(--text);font-size:14px;line-height:1.7;margin-bottom:22px}
article .atom{border-top:1px solid var(--line);padding-top:22px;margin-top:22px}
article .atom .t{font-size:12px;color:var(--muted);letter-spacing:.12em;margin-bottom:10px}
.md h1{font-size:26px;margin:18px 0 10px;color:var(--text)}.md h2{font-size:21px;margin:26px 0 10px;color:var(--gold-hi)}.md h3{font-size:17px;margin:20px 0 8px}
.md p{line-height:1.8;color:#dcdcdc;margin:8px 0}.md ul,.md ol{margin:8px 0 8px 22px;line-height:1.8;color:#dcdcdc}.md li{margin:3px 0}
.md blockquote{border-left:3px solid var(--iris);padding:6px 14px;color:var(--muted);margin:10px 0;background:rgba(171,105,139,.06)}
.md code{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:.88em;background:rgba(255,255,255,.07);padding:1px 6px;border-radius:6px}
.md pre{background:#0d0d10;border:1px solid var(--line);border-radius:10px;padding:14px 16px;overflow:auto;margin:10px 0}
.md pre code{background:none;padding:0}
.md table{border-collapse:collapse;margin:12px 0;width:100%;font-size:14px}
.md th,.md td{border:1px solid var(--line);padding:7px 11px;text-align:left}
.md th{background:rgba(255,255,255,.04);color:var(--gold-hi)}
.md a{color:var(--gold-hi)}
.empty{color:var(--muted);padding:30px;text-align:center}
footer{color:var(--muted);font-size:12px;margin-top:30px;line-height:1.7}
@media (max-width:860px){.layout{grid-template-columns:1fr}aside{position:static;max-height:none}article{padding:22px 18px}}
"""


def render(pkgs, generated: str) -> str:
    nav = "\n".join(
        f'<a href="#{slug(p["name"])}-{p["version"]}">{html.escape(p["name"])}<span class="v">@{html.escape(p["version"])}</span>'
        f'<span class="tags">{html.escape(" · ".join((p.get("tags") or [])[:4]))}</span></a>'
        for p in pkgs
    )
    arts = []
    for p in pkgs:
        atoms = "\n".join(
            f'<div class="atom"><div class="t">ATOM · {html.escape(a["title"])}</div><div class="md">{a["html"]}</div></div>' for a in p["atoms"]
        ) or '<div class="empty">该包没有可渲染的文本原子。</div>'
        arts.append(
            f'<article id="{slug(p["name"])}-{p["version"]}">'
            f'<h1>MPKG · KNOWLEDGE</h1><h2>{html.escape(p["name"])} <span style="color:var(--muted);font-size:16px">@{html.escape(p["version"])}</span></h2>'
            f'<div class="meta">{html.escape(p["id"][:27])}… · {p.get("size", 0)} B · attest {p.get("attestations", 0)} · {html.escape(p.get("published_at") or "未记录")}</div>'
            f'<div class="intent">{html.escape(p.get("intent_full") or p.get("intent", ""))}</div>{atoms}</article>'
        )
    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>mpkg 教程文档 · 记忆包市场</title>
<style>{STYLE}</style>
</head>
<body>
<div class="layout">
<aside>
  <div class="brand">mpkg <span>教程</span></div>
  <div class="sub">从注册表里的知识包自动生成 · 数据来自 index.json</div>
  <nav>
    <a href="../index.html">← 返回记忆包市场</a>
{nav}
  </nav>
</aside>
<main>
<header class="hero">
  <h1>mpkg 教程文档</h1>
  <p>这里列出注册表中带 <code>knowledge</code> / <code>learning</code> / <code>tutorial</code> 标签的记忆包，
     内容直接取自各包内的文本原子（<code>atoms/*.md</code>），由 <code>tools/build-tutorials.py</code> 离线生成，
     每次推送后由 GitHub Actions 自动重建。</p>
  <p style="margin-top:8px">共 {len(pkgs)} 个知识包 · 生成于 {html.escape(generated)}</p>
</header>
{''.join(arts)}
<footer>mpkg-registry · 本页是确定性生成产物，请勿手改；修改包内容后重新生成即可。</footer>
</main>
</div>
</body>
</html>
"""


def main() -> int:
    pkgs = collect()
    generated = date.today().isoformat()
    if "--check" in sys.argv and OUT.exists():
        # 复用盘上页面的生成日期，让 --check 只比较内容
        m = re.search(r"生成于 (\d{4}-\d{2}-\d{2})", OUT.read_text(encoding="utf-8"))
        if m:
            generated = m.group(1)
    page = render(pkgs, generated)
    if "--check" in sys.argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if cur != page:
            print("[tutorials] 页面过期，请运行 python3 tools/build-tutorials.py", file=sys.stderr)
            return 2
        print(f"[tutorials] 一致（{len(pkgs)} 个知识包）")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"[tutorials] 写入 {OUT}（{len(pkgs)} 个知识包）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
