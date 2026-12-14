"""Build the profile images and README.md from profile.config.json.

Usage (from the repository root):
    python scripts/build.py

Requires: pip install playwright && python -m playwright install chromium
"""
import hashlib
import html
import json
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets-src"
OUT = ROOT / "assets"
THEMES = ("dark", "light")
SUFFIX = {"dark": "escuro", "light": "claro"}

cfg = json.loads((ROOT / "profile.config.json").read_text(encoding="utf-8"))
esc = html.escape


def ul(items):
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def banner(narrow=False):
    return (
        f'<div class="banner{" narrow" if narrow else ""}">'
        f'<div class="bk b1"><h2>{esc(cfg["name"])}</h2>{ul(cfg["roles"])}</div>'
        f'<div class="bk b2 count"><strong>{cfg["projects"]["count"]}</strong>'
        f'<span>{esc(cfg["projects"]["caption"])}</span></div>'
        f'<div class="bk b3"><h3>{esc(cfg["areas"]["title"])}</h3>{ul(cfg["areas"]["items"])}</div>'
        "</div>"
    )


def stack_group(i, g, narrow=False):
    cls = ("grp first" if i == 0 else "grp sep") + (" narrow" if narrow else "")
    chips = "".join(f'<span class="chip">{esc(x)}</span>' for x in g["items"])
    return f'<div class="{cls}"><p class="lbl">{esc(g["label"])}</p><div class="chips">{chips}</div></div>'


def card(c, with_button, narrow=False):
    bottom = (f'<span class="pill">{esc(c["button"])}</span>' if with_button
              else f'<span class="note">{esc(c["note"])}</span>')
    return (f'<div class="card{" narrow" if narrow else ""}"><h3>{esc(c["title"])}</h3><p>{esc(c["text"])}</p>'
            f'<div class="bottom">{bottom}</div></div>')


def wide_card(c, narrow=False):
    return (f'<div class="card wide{" narrow" if narrow else ""}"><div><h3>{esc(c["title"])}</h3>'
            f'<p>{esc(c["text"])}</p></div><span class="pill">{esc(c["button"])}</span></div>')


def notebook_entries():
    nb = cfg.get("notebook")
    return nb["entries"] if nb and nb.get("enabled") else []


def exp_number(i):
    """Newest entry on top: with numbering "descending" the first entry gets the highest number."""
    n = len(notebook_entries())
    return n - i if cfg["notebook"].get("numbering") == "descending" else i + 1


def entry(i, e, narrow=False):
    date = esc(e.get("date") or "")
    head = (f'<div class="nb-head"><span class="nb-exp">EXP. {exp_number(i):02d}</span>'
            f'<span class="nb-date">{date}</span></div>')
    title = f'<h3>{esc(e["title"])}</h3><p class="nb-tag">{esc(e["tag"])}</p>'
    rows = [("Result", e["result"])] if narrow else \
        [("Objective", e["objective"]), ("Method", e["method"]), ("Result", e["result"])]
    body = "".join(f'<div class="nb-row"><span class="nb-lbl">{k}</span><span>{esc(v)}</span></div>'
                   for k, v in rows)
    return f'<div class="nb{" narrow" if narrow else ""}">{head}{title}{body}</div>'


def assets():
    """name -> markup, for every image (each one is rendered in both themes)."""
    a = {"banner": banner(), "banner-estreito": banner(narrow=True)}
    for i, g in enumerate(cfg["stack"]["groups"]):
        a[f"stack-{g['id']}"] = stack_group(i, g)
        a[f"stack-{g['id']}-estreito"] = stack_group(i, g, narrow=True)
    if notebook_entries():
        for i, e in enumerate(notebook_entries()):
            a[f"caderno-{i + 1:02d}"] = entry(i, e)
            a[f"caderno-{i + 1:02d}-estreito"] = entry(i, e, narrow=True)
        a["cartao-full-portfolio-largo"] = wide_card(cfg["cards"]["portfolio"])
        a["cartao-full-portfolio-largo-estreito"] = wide_card(cfg["cards"]["portfolio"], narrow=True)
        return a
    for key, name, button in (("main", "cartao-main-projects", False), ("portfolio", "cartao-full-portfolio", True)):
        a[name] = card(cfg["cards"][key], with_button=button)
        a[f"{name}-estreito"] = card(cfg["cards"][key], with_button=button, narrow=True)
    return a


def render():
    OUT.mkdir(exist_ok=True)
    css = (SRC / "style.css").as_uri()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1000, "height": 800}, device_scale_factor=2)
        for name, markup in assets().items():
            for theme in THEMES:
                doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8">'
                       f'<base href="{SRC.as_uri()}/"><link rel="stylesheet" href="{css}"></head>'
                       f'<body class="{theme}"><div id="root">{markup}</div></body></html>')
                f = Path(tmp) / "page.html"
                f.write_text(doc, encoding="utf-8")
                page.goto(f.as_uri())
                page.evaluate("document.fonts.ready")
                out = OUT / f"{name}-{SUFFIX[theme]}.png"
                page.locator("#root").screenshot(path=str(out), omit_background=True)
                print(f"{out.relative_to(ROOT)}  {out.stat().st_size // 1024} KB")
        browser.close()


def src(name, theme):
    """Image path plus a short hash of its content, so browsers and GitHub never show an old copy."""
    f = f"{name}-{SUFFIX[theme]}.png"
    v = hashlib.md5((OUT / f).read_bytes()).hexdigest()[:8]
    return f"assets/{f}?v={v}"


def picture(name, alt, width=None, narrow=None):
    """<picture> that follows the visitor's theme (or always dark, if always_dark is on)."""
    w = f' width="{width}"' if width else ""
    alt = esc(alt, quote=True)
    if cfg.get("always_dark"):
        lines = ["<picture>"]
        if narrow:
            lines.append(f'  <source media="(max-width: 600px)" srcset="{src(narrow, 'dark')}">')
        lines.append(f'  <img src="{src(name, 'dark')}" alt="{alt}"{w}>')
        return "\n".join(lines + ["</picture>"])
    lines = ["<picture>"]
    if narrow:
        lines += [
            f'  <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="{src(narrow, 'dark')}">',
            f'  <source media="(max-width: 600px)" srcset="{src(narrow, 'light')}">',
        ]
    lines += [
        f'  <source media="(prefers-color-scheme: dark)" srcset="{src(name, 'dark')}">',
        f'  <img src="{src(name, 'light')}" alt="{alt}"{w}>',
        "</picture>",
    ]
    return "\n".join(lines)


def readme():
    user = cfg["username"]
    links = " ·\n".join(f'  <a href="{esc(c["url"], quote=True)}">{esc(c["label"])}</a>'
                        for c in cfg["contacts"]["items"])
    banner_alt = (f'{cfg["name"]}. {", ".join(cfg["roles"])}. '
                  f'{cfg["projects"]["count"]} {cfg["projects"]["caption"]}. '
                  f'{cfg["areas"]["title"]}: {", ".join(cfg["areas"]["items"])}.')
    stack = "\n\n".join(
        picture(f"stack-{g['id']}", f'{g["label"]}: {", ".join(g["items"])}', width="100%",
                narrow=f"stack-{g['id']}-estreito")
        for g in cfg["stack"]["groups"])
    main, port = cfg["cards"]["main"], cfg["cards"]["portfolio"]
    port_url = port["url"]
    if not port_url.startswith("http"):
        port_url = f"https://github.com/{user}/{user}/blob/HEAD/{port_url}"
    return f"""{picture("banner", banner_alt, width="100%", narrow="banner-estreito")}

<p>
{links}
</p>

<table>
<tr>
<td width="34%" valign="top">

### {cfg["about"]["title"]}

{cfg["about"]["text"]}

</td>
<td valign="top">

### {cfg["stack"]["title"]}

{stack}

</td>
</tr>
</table>

{bottom(main, port, port_url)}
"""


def bottom(main, port, port_url):
    entries = notebook_entries()
    if not entries:
        return f"""{picture("cartao-main-projects", f'{main["title"]}: {main["text"]}', width="49%", narrow="cartao-main-projects-estreito")}
<a href="{port_url}">
{picture("cartao-full-portfolio", f'{port["title"]}: {port["text"]}', width="49%", narrow="cartao-full-portfolio-estreito")}
</a>"""
    parts = [f'### {cfg["notebook"]["title"]}', ""]
    for i, e in enumerate(entries):
        alt = (f'Experiment {exp_number(i):02d}: {e["title"]} ({e["tag"]}). Objective: {e["objective"]} '
               f'Method: {e["method"]} Result: {e["result"]}')
        parts.append(f'<a href="{esc(e["url"], quote=True)}">\n'
                     f'{picture(f"caderno-{i + 1:02d}", alt, width="49%", narrow=f"caderno-{i + 1:02d}-estreito")}\n</a>')
    parts += ["", f'<a href="{port_url}">\n'
              f'{picture("cartao-full-portfolio-largo", f"{port["title"]}: {port["text"]}", width="100%", narrow="cartao-full-portfolio-largo-estreito")}\n</a>']
    return "\n".join(parts)


if __name__ == "__main__":
    render()
    (ROOT / "README.md").write_text(readme(), encoding="utf-8")
    print("README.md written")
