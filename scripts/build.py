#!/usr/bin/env python3
"""Gera site estático (home + página por jogo) a partir de games.json.
Deploy: Cloudflare Pages roda `python3 scripts/build.py`, output `dist`.
IA: edita games.json, commita, push -> Pages publica sozinho.
"""
import html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist"

def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "jogo"

def esc(s): return html.escape(str(s or ""), quote=True)

HEAD = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | {site}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<link rel="stylesheet" href="{css}">
</head><body>
<header class="topbar"><a class="logo" href="/">{site}</a></header>
"""

FOOT = """<footer class="site-footer"><p>{site} — jogos grátis no navegador.</p></footer>
</body></html>
"""

def page(title, site, desc, url, css, body):
    return HEAD.format(title=esc(title), site=esc(site), desc=esc(desc), url=url, css=css) + body + FOOT.format(site=esc(site))

def card(base, g):
    cover = f'<img loading="lazy" src="{esc(g["cover"])}" alt="Capa de {esc(g["title"])}">' if g.get("cover") else ""
    return (f'<a class="card" href="{base}/jogo/{g["slug"]}/" data-title="{esc(g["title"].lower())}" data-cat="{esc(g["category"].lower())}">'
            f'{cover}<span class="play">▶ Jogar</span><div class="card-body"><h3>{esc(g["title"])}</h3>'
            f'<span class="cat">{esc(g["category"])}</span></div></a>')

def main():
    data = json.loads((ROOT / "games.json").read_text(encoding="utf-8"))
    site, games = data["site"], data["games"]
    base = site["url"].rstrip("/")
    for g in games:
        g.setdefault("slug", slugify(g["title"]))
        for k in ("description", "category", "cover", "url", "embed"):
            g.setdefault(k, "")

    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if (ROOT / "covers").exists(): shutil.copytree(ROOT / "covers", OUT / "covers")

    cats = sorted({g["category"] for g in games if g["category"]})
    chips = "".join(f'<button class="chip{" active" if not c else ""}" data-cat="{esc(c.lower())}">{esc(c or "Todos")}</button>' for c in [""] + cats)
    cards = "\n".join(card(base, g) for g in games)
    body = f"""<main class="wrap">
<section class="hero"><h1>{esc(site['title'])}</h1><p>{esc(site['description'])}</p>
<input id="q" type="search" placeholder="Buscar jogo..." aria-label="Buscar jogo"></section>
<div class="filters">{chips}</div>
<section class="grid">{cards}</section>
<p class="empty-msg" hidden>Nenhum jogo encontrado.</p>
</main>
<script>
const q=document.querySelector('#q'),cards=[...document.querySelectorAll('.card')],chips=[...document.querySelectorAll('.chip')],empty=document.querySelector('.empty-msg');
let cat='';
function apply(){{const t=q.value.toLowerCase();let n=0;cards.forEach(c=>{{const ok=(!cat||c.dataset.cat===cat)&&c.dataset.title.includes(t);c.hidden=!ok;if(ok)n++}});empty.hidden=n>0}}
q.addEventListener('input',apply);
chips.forEach(b=>b.onclick=()=>{{chips.forEach(x=>x.classList.remove('active'));b.classList.add('active');cat=b.dataset.cat;apply()}});
</script>"""
    (OUT / "index.html").write_text(page("Jogos Grátis Online", site["title"], site["description"], base + "/", "/assets/style.css", body), encoding="utf-8")

    urls = [base + "/"]
    for g in games:
        play = (f'<div class="frame-wrap"><iframe src="{esc(g["embed"])}" allowfullscreen title="{esc(g["title"])}"></iframe></div>'
                if g["embed"] else
                f'<a class="play-btn" href="{esc(g["url"])}" target="_blank" rel="noopener">▶ Jogar agora</a>' if g["url"] else "")
        rel = "".join(card(base, o) for o in [x for x in games if x is not g and x["category"] == g["category"]][:4])
        b = f"""<main class="wrap"><section class="game-head"><h1>{esc(g['title'])}</h1>
<p class="desc">{esc(g['description'])}</p><span class="cat">{esc(g['category'])}</span></section>
{play}<h2>Jogos parecidos</h2><section class="related grid">{rel}</section></main>"""
        d = OUT / "jogo" / g["slug"]; d.mkdir(parents=True)
        url = f'{base}/jogo/{g["slug"]}/'
        (d / "index.html").write_text(page(g["title"], site["title"], g["description"], url, "/assets/style.css", b), encoding="utf-8")
        urls.append(url)

    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{esc(u)}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    print(f"OK: {len(games)} jogos -> dist/")

if __name__ == "__main__":
    main()
