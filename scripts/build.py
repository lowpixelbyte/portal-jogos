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
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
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

FOOT = """<footer class="site-footer"><p>{site} — jogos grátis no navegador.</p>
<nav><a href="/sobre/">SOBRE</a> · <a href="/privacidade/">PRIVACIDADE</a> · <a href="/termos/">TERMOS</a> · <a href="/contato/">CONTATO</a> · <a href="/novos/">NOVOS JOGOS</a> · <a href="/random/">JOGO ALEATÓRIO</a></nav></footer>
</body></html>
"""

def page(title, site, desc, url, css, body):
    return HEAD.format(title=esc(title), site=esc(site), desc=esc(desc), url=url, css=css) + body + FOOT.format(site=esc(site))

def card(base, g):
    cover = f'<img loading="lazy" src="{esc(g["cover"])}" alt="Capa de {esc(g["title"])}">' if g.get("cover") else ""
    return (f'<a class="card" href="{base}/jogo/{g["slug"]}/" data-title="{esc(g["title"].lower())}" data-cat="{esc(g["category"].lower())}" data-tags="{esc(" ".join(g.get("tags") or []).lower())}">'
            f'{cover}<span class="play">▶ Jogar</span><div class="card-body"><h3>{esc(g["title"])}</h3>'
            f'<span class="cat">{esc(g["category"])}</span></div></a>')

def main():
    data = json.loads((ROOT / "games.json").read_text(encoding="utf-8"))
    site, games = data["site"], data["games"]
    base = site["url"].rstrip("/")
    for g in games:
        g.setdefault("slug", slugify(g["title"]))
        for k in ("description", "category", "cover", "url", "embed", "mobile", "instructions", "date_added"):
            g.setdefault(k, "")
        g.setdefault("views", 0); g.setdefault("tags", [])

    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if (ROOT / "covers").exists(): shutil.copytree(ROOT / "covers", OUT / "covers")

    cats = sorted({g["category"] for g in games if g["category"]})
    chips = "".join(f'<button class="chip{" active" if not c else ""}" data-cat="{esc(c.lower())}">{esc(c or "Todos")}</button>' for c in [""] + cats)
    cards = "\n".join(card(base, g) for g in games)
    extra = ""
    if any(g["views"] for g in games):
        top = "".join(card(base, g) for g in sorted(games, key=lambda x: -x["views"])[:8])
        extra += f'<h2 class="section-title">Mais jogados</h2><section class="grid">{top}</section>'
    if any(g["date_added"] for g in games):
        rec = "".join(card(base, g) for g in sorted(games, key=lambda x: x["date_added"], reverse=True)[:8])
        extra += f'<h2 class="section-title">Lançamentos</h2><section class="grid">{rec}</section>'
    if cats:
        links = "".join(f'<a class="chip" href="/categoria/{slugify(c)}/">{esc(c)} ({sum(1 for g in games if g["category"]==c)})</a>' for c in cats)
        extra += f'<h2 class="section-title">Categorias</h2><nav class="filters">{links}</nav>'
    body = f"""<main class="wrap">
<section class="hero"><h1>{esc(site['title'])}</h1><p>{esc(site['description'])}</p>
<input id="q" type="search" placeholder="Buscar jogo..." aria-label="Buscar jogo"></section>
<div class="filters">{chips}</div>
<section class="grid" id="all-grid">{cards}</section>
<p class="empty-msg" hidden>Nenhum jogo encontrado.</p>
{extra}
</main>
<script>
const q=document.querySelector('#q'),cards=[...document.querySelectorAll('#all-grid .card')],chips=[...document.querySelectorAll('.chip[data-cat]')],empty=document.querySelector('.empty-msg');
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
        rel = "".join(card(base, o) for o in sorted((x for x in games if x is not g), key=lambda o: (-len(set(o["tags"]) & set(g["tags"])), o["category"] != g["category"]))[:4])
        how = f'<section class="howto"><h2>Como jogar</h2><p>{esc(g["instructions"])}</p></section>' if g["instructions"] else ""
        mob = f'<p class="mobile">📱 {esc(g["mobile"])}</p>' if g["mobile"] else ""
        b = f"""<main class="wrap"><section class="game-head"><h1>{esc(g['title'])}</h1>
<p class="desc">{esc(g['description'])}</p><span class="cat">{esc(g['category'])}</span>{mob}</section>
{play}{how}<h2>Jogos parecidos</h2><section class="related grid">{rel}</section></main>"""
        d = OUT / "jogo" / g["slug"]; d.mkdir(parents=True)
        url = f'{base}/jogo/{g["slug"]}/'
        (d / "index.html").write_text(page(g["title"], site["title"], g["description"], url, "/assets/style.css", b), encoding="utf-8")
        urls.append(url)

    for c in cats:
        d = OUT / "categoria" / slugify(c); d.mkdir(parents=True)
        grid = "".join(card(base, g) for g in games if g["category"] == c)
        b = f'<main class="wrap"><section class="game-head"><h1>Jogos de {esc(c)}</h1></section><section class="grid">{grid}</section></main>'
        url = f'{base}/categoria/{slugify(c)}/'
        (d / "index.html").write_text(page(f"Jogos de {c}", site["title"], f"Jogos grátis online de {c} - {site['title']}", url, "/assets/style.css", b), encoding="utf-8")
        urls.append(url)

    static_pages = {
        "sobre": ("Sobre", "A LowPixelByte é um estúdio brasileiro de jogos web. Este portal reúne jogos grátis para jogar no navegador, sem baixar nada."),
        "privacidade": ("Política de Privacidade", "Este site não coleta contas nem senhas. Estatísticas de visita podem ser coletadas por ferramentas de análise e anúncios (ex.: Google). Você pode bloquear cookies no navegador."),
        "termos": ("Termos de Uso", "Jogos pertencem aos seus respectivos autores/plataformas. O uso deste portal é gratuito para entretenimento pessoal. Links externos são de responsabilidade dos sites destino."),
        "contato": ("Contato", "Fale com a LowPixelByte pelo GitHub: https://github.com/lowpixelbyte"),
    }
    for slug, (t, txt) in static_pages.items():
        d = OUT / slug; d.mkdir(parents=True, exist_ok=True)
        b = f'<main class="wrap"><section class="game-head"><h1>{esc(t)}</h1><p class="desc">{esc(txt)}</p></section></main>'
        url = f'{base}/{slug}/'
        (d / "index.html").write_text(page(t, site["title"], txt, url, "/assets/style.css", b), encoding="utf-8")
        urls.append(url)

    d = OUT / "novos"; d.mkdir(parents=True, exist_ok=True)
    grid = "".join(card(base, g) for g in sorted(games, key=lambda x: x["date_added"], reverse=True)[:24])
    b = f'<main class="wrap"><section class="game-head"><h1>Novos jogos</h1></section><section class="grid">{grid}</section></main>'
    (d / "index.html").write_text(page("Novos Jogos", site["title"], "Jogos lançados recentemente", base + "/novos/", "/assets/style.css", b), encoding="utf-8")
    urls.append(base + "/novos/")

    d = OUT / "random"; d.mkdir(parents=True, exist_ok=True)
    links = ",".join(f'"{base}/jogo/{g["slug"]}/"' for g in games)
    b = f'<main class="wrap"><section class="game-head"><h1>Jogo aleatório...</h1><script>location.replace([{links}][Math.floor(Math.random()*{len(games)})])</script></section></main>'
    (d / "index.html").write_text(page("Jogo Aleatório", site["title"], "Um jogo aleatório para você", base + "/random/", "/assets/style.css", b), encoding="utf-8")
    urls.append(base + "/random/")

    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{esc(u)}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    print(f"OK: {len(games)} jogos -> dist/")

if __name__ == "__main__":
    main()
