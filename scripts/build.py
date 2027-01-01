#!/usr/bin/env python3
"""Static site generator from games.json. EN default at /, plus /es/ and /pt/.
Deploy: Cloudflare Pages runs `python3 scripts/build.py`, output `dist`.
AI: edit games.json, commit, push -> Pages auto-deploys.
"""
import html, json, re, shutil, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist"

def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "jogo"

def esc(s): return html.escape(str(s or ""), quote=True)

CATS = {  # category (games.json, PT) -> per-lang label
    "Ação":        {"en": "Action", "es": "Acción", "pt": "Ação", "de": "Aktion"},
    "Corrida":     {"en": "Racing", "es": "Carreras", "pt": "Corrida", "de": "Rennen"},
    "Terror":      {"en": "Horror", "es": "Terror", "pt": "Terror", "de": "Horror"},
    "Plataforma":  {"en": "Platformer", "es": "Plataformas", "pt": "Plataforma", "de": "Plattform"},
    "Física":      {"en": "Physics", "es": "Física", "pt": "Física", "de": "Physik"},
    "Estratégia":  {"en": "Strategy", "es": "Estrategia", "pt": "Estratégia", "de": "Strategie"},
    "Sobrevivência": {"en": "Survival", "es": "Supervivencia", "pt": "Sobrevivência", "de": "Überleben"},
    "Simulação":   {"en": "Simulation", "es": "Simulación", "pt": "Simulação", "de": "Simulation"},
    "Narrativa":   {"en": "Narrative", "es": "Narrativa", "pt": "Narrativa", "de": "Erzählung"},
    "Tiro":        {"en": "Shooter", "es": "Disparos", "pt": "Tiro", "de": "Shooter"},
    "Aventura":    {"en": "Adventure", "es": "Aventura", "pt": "Aventura", "de": "Abenteuer"},
    "Esportes":    {"en": "Sports", "es": "Deportes", "pt": "Esportes", "de": "Sport"},
    "Música":      {"en": "Music", "es": "Música", "pt": "Música", "de": "Musik"},
    "Luta":        {"en": "Fighting", "es": "Lucha", "pt": "Luta", "de": "Kampf"},
}
def cat_label(cat, lang): return CATS.get(cat, {}).get(lang, cat)

UI = {
 "en": {"desc": "Play free games in your browser: action, puzzle, horror and adventure, no downloads.",
  "search": "Search games...", "all": "All", "play": "▶ Play", "play_now": "▶ Play now",
  "play_on": "Play on Playgama", "dev_ref": "Publish your games on Playgama (developer referral):",
  "similar": "Similar games", "howto": "How to play", "categories": "Categories",
  "latest": "Latest releases", "popular": "Most played", "empty": "No games found.",
  "free_online": "Free Online Games", "new_games": "New games", "games_in": "Games in",
  "about": "About", "privacy": "Privacy Policy", "terms": "Terms of Use", "contact": "Contact",
  "random": "Random game", "footer": "free browser games."},
 "es": {"desc": "Juega gratis en tu navegador: acción, puzzles, terror y aventura, sin descargas.",
  "search": "Buscar juegos...", "all": "Todos", "play": "▶ Jugar", "play_now": "▶ Jugar ahora",
  "play_on": "Jugar en Playgama", "dev_ref": "Publica tus juegos en Playgama (referencia de desarrollador):",
  "similar": "Juegos similares", "howto": "Cómo jugar", "categories": "Categorías",
  "latest": "Últimos lanzamientos", "popular": "Más jugados", "empty": "No se encontraron juegos.",
  "free_online": "Juegos Gratis Online", "new_games": "Juegos nuevos", "games_in": "Juegos de",
  "about": "Acerca de", "privacy": "Privacidad", "terms": "Términos de uso", "contact": "Contacto",
  "random": "Juego aleatorio", "footer": "juegos gratis en el navegador."},
 "pt": {"desc": "Jogue grátis no navegador: ação, puzzle, terror e aventura, sem baixar nada.",
  "search": "Buscar jogo...", "all": "Todos", "play": "▶ Jogar", "play_now": "▶ Jogar agora",
  "play_on": "Jogar no Playgama", "dev_ref": "Publique seus jogos no Playgama (referência de desenvolvedor):",
  "similar": "Jogos parecidos", "howto": "Como jogar", "categories": "Categorias",
  "latest": "Lançamentos", "popular": "Mais jogados", "empty": "Nenhum jogo encontrado.",
  "free_online": "Jogos Grátis Online", "new_games": "Novos jogos", "games_in": "Jogos de",
  "about": "Sobre", "privacy": "Privacidade", "terms": "Termos de uso", "contact": "Contato",
  "random": "Jogo aleatório", "footer": "jogos grátis no navegador."},
 "de": {"desc": "Spiele kostenlos im Browser: Action, Puzzle, Horror und Abenteuer, ohne Downloads.",
  "search": "Spiele suchen...", "all": "Alle", "play": "▶ Spielen", "play_now": "▶ Jetzt spielen",
  "play_on": "Auf Playgama spielen", "dev_ref": "Veröffentliche deine Spiele auf Playgama (Entwickler-Referral):",
  "similar": "Ähnliche Spiele", "howto": "So spielst du", "categories": "Kategorien",
  "latest": "Neueste Spiele", "popular": "Beliebteste Spiele", "empty": "Keine Spiele gefunden.",
  "free_online": "Kostenlose Online-Spiele", "new_games": "Neue Spiele", "games_in": "Spiele in",
  "about": "Über uns", "privacy": "Datenschutz", "terms": "Nutzungsbedingungen", "contact": "Kontakt",
  "random": "Zufälliges Spiel", "footer": "kostenlose Browserspiele."},
}
LANGS = ["en", "es", "pt", "de"]
DEV_REFERRAL = "https://developer.playgama.com/r/99ACF83C267A5B40"
PG_CLID = "p_22c10274-fa14-471f-9ddd-0d652f31668a"  # Playgama partner id (widgets profile) - revenue attribution

def loc(g, base_key, lang):
    if lang == "en": return g.get(base_key, "")
    return g.get(f"{base_key}_{lang}") or g.get(base_key, "")

def head(title, site, desc, url, lang, prefix, path):
    rel = path[len(prefix):] or "/"
    hrefs = "".join(
        f'<link rel="alternate" hreflang="{l}" href="https://lowpixelbyte.pages.dev{"" if l=="en" else "/"+l}{rel}">'
        for l in LANGS)
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | {esc(site)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">{hrefs}
<link rel="stylesheet" href="/assets/style.css">
</head><body>
<header class="topbar"><a class="logo" href="{prefix}/">▶ {esc(site)}_</a></header>
"""

def foot(site, lang, prefix):
    u = UI[lang]
    return f"""<footer class="site-footer"><p>{esc(site)} — {u['footer']}</p>
<nav><a href="{prefix}/about/">{u['about'].upper()}</a> · <a href="{prefix}/privacy/">{u['privacy'].upper()}</a> · <a href="{prefix}/terms/">{u['terms'].upper()}</a> · <a href="{prefix}/contact/">{u['contact'].upper()}</a> · <a href="{prefix}/new-games/">{u['new_games'].upper()}</a> · <a href="{prefix}/random/">{u['random'].upper()}</a></nav></footer>
</body></html>"""

def page(title, site, desc, url, lang, prefix, path, body):
    return head(title, site, desc, url, lang, prefix, path) + body + foot(site, lang, prefix)

def card(g, lang, prefix):
    cover = f'<img loading="lazy" src="{esc(g["cover"])}" alt="{esc(g["title"])}">' if g.get("cover") else ""
    return (f'<a class="card" href="{prefix}/game/{g["slug"]}/" data-title="{esc(g["title"].lower())}" data-cat="{esc(cat_label(g["category"], lang).lower())}" data-tags="{esc(" ".join(g.get("tags") or []).lower())}">'
            f'{cover}<span class="play">{UI[lang]["play"]}</span><div class="card-body"><h3>{esc(g["title"])}</h3>'
            f'<span class="cat">{esc(cat_label(g["category"], lang))}</span></div></a>')

STATIC = {
 "about":     {"en": ("About", "LowPixelByte is a Brazilian web game studio. This portal gathers free browser games, no downloads needed."),
               "es": ("Acerca de", "LowPixelByte es un estudio brasileño de juegos web. Este portal reúne juegos gratis para el navegador, sin descargas."),
               "pt": ("Sobre", "A LowPixelByte é um estúdio brasileiro de jogos web. Este portal reúne jogos grátis para jogar no navegador, sem baixar nada."),
               "de": ("Über uns", "LowPixelByte ist ein brasilianisches Webspiele-Studio. Dieses Portal sammelt kostenlose Browserspiele, ohne Downloads.")},
 "privacy": {"en": ("Privacy Policy", "This site does not collect accounts or passwords. Visit statistics may be collected by analytics/ads tools (e.g. Google). You can block cookies in your browser."),
               "es": ("Política de privacidad", "Este sitio no recoge cuentas ni contraseñas. Las estadísticas pueden ser recopiladas por herramientas de análisis y anuncios (p. ej. Google). Puedes bloquear las cookies en tu navegador."),
               "pt": ("Política de Privacidade", "Este site não coleta contas nem senhas. Estatísticas de visita podem ser coletadas por ferramentas de análise e anúncios (ex.: Google). Você pode bloquear cookies no navegador."),
               "de": ("Datenschutzbestimmungen", "Diese Website erhebt keine Konten oder Passwörter. Besuchsstatistiken können von Analyse-/Werbungstools (z. B. Google) erfasst werden. Sie können Cookies in Ihrem Browser blockieren.")},
 "terms":    {"en": ("Terms of Use", "Games belong to their respective authors/platforms. This portal is free for personal entertainment. External links are the responsibility of the destination sites."),
               "es": ("Términos de uso", "Los juegos pertenecen a sus respectivos autores/plataformas. Este portal es gratuito para entretenimiento personal. Los enlaces externos son responsabilidad de los sitios destino."),
               "pt": ("Termos de Uso", "Jogos pertencem aos seus respectivos autores/plataformas. O uso deste portal é gratuito para entretenimento pessoal. Links externos são de responsabilidade dos sites destino."),
               "de": ("Nutzungsbedingungen", "Die Spiele gehören ihren jeweiligen Autoren/Plattformen. Dieses Portal ist kostenlos zur persönlichen Unterhaltung. Externe Links liegen in der Verantwortung der Zielseiten.")},
 "contact":   {"en": ("Contact", "Contact LowPixelByte on GitHub: https://github.com/lowpixelbyte"),
               "es": ("Contacto", "Contacta a LowPixelByte en GitHub: https://github.com/lowpixelbyte"),
               "pt": ("Contato", "Fale com a LowPixelByte pelo GitHub: https://github.com/lowpixelbyte"),
               "de": ("Kontakt", "Kontaktieren Sie LowPixelByte auf GitHub: https://github.com/lowpixelbyte")},
}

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
    urls = []

    for lang in LANGS:
        u = UI[lang]
        prefix = "" if lang == "en" else f"/{lang}"
        root = OUT / lang if lang != "en" else OUT
        root.mkdir(exist_ok=True)

        def emit(rel, title, desc, body):
            dest = root / rel; dest.parent.mkdir(parents=True, exist_ok=True)
            path = f"{prefix}/" if rel == "index.html" else f"{prefix}/{rel[:-len('index.html')]}"
            url = base + path
            dest.write_text(page(title, site["title"], desc, url, lang, prefix, path, body), encoding="utf-8")
            urls.append(url)

        chips = "".join(f'<button class="chip{" active" if not c else ""}" data-cat="{esc(cat_label(c, lang).lower())}">{esc(cat_label(c, lang) if c else u["all"])}</button>' for c in [""] + cats)
        extra = ""
        if any(g["views"] for g in games):
            top = "".join(card(g, lang, prefix) for g in sorted(games, key=lambda x: -x["views"])[:8])
            extra += f'<h2 class="section-title">{u["popular"]}</h2><section class="grid">{top}</section>'
        if any(g["date_added"] for g in games):
            rec = "".join(card(g, lang, prefix) for g in sorted(games, key=lambda x: x["date_added"], reverse=True)[:8])
            extra += f'<h2 class="section-title">{u["latest"]}</h2><section class="grid">{rec}</section>'
        if cats:
            links = "".join(f'<a class="chip" href="{prefix}/category/{slugify(c)}/">{esc(cat_label(c, lang))} ({sum(1 for g in games if g["category"]==c)})</a>' for c in cats)
            extra += f'<h2 class="section-title">{u["categories"]}</h2><nav class="filters">{links}</nav>'

        body = f"""<main class="wrap">
<section class="hero"><h1>{esc(site['title'])}</h1><p>{esc(u['desc'])}</p>
<input id="q" type="search" placeholder="{esc(u['search'])}" aria-label="{esc(u['search'])}"></section>
<div class="filters">{chips}</div>
<section class="grid" id="all-grid">{"".join(card(g, lang, prefix) for g in games)}</section>
<p class="empty-msg" hidden>{u['empty']}</p>
{extra}
</main>
<script>
const q=document.querySelector('#q'),cards=[...document.querySelectorAll('#all-grid .card')],chips=[...document.querySelectorAll('.chip[data-cat]')],empty=document.querySelector('.empty-msg');
let cat='';
function apply(){{const t=q.value.toLowerCase();let n=0;cards.forEach(c=>{{const ok=(!cat||c.dataset.cat===cat)&&c.dataset.title.includes(t);c.hidden=!ok;if(ok)n++}});empty.hidden=n>0}}
q.addEventListener('input',apply);
chips.forEach(b=>b.onclick=()=>{{chips.forEach(x=>x.classList.remove('active'));b.classList.add('active');cat=b.dataset.cat;apply()}});
</script>"""
        emit("index.html", u["free_online"], u["desc"], body)

        for g in games:
            pg_id = g["url"].rstrip("/").split("/")[-1] if "playgama" in g["url"] else ""
            embed_src = g["embed"] or (f"https://playgama.com/export/game/{pg_id}?clid={PG_CLID}" if pg_id else "")
            play = (f'<div class="frame-wrap"><iframe src="{esc(embed_src)}" allow="autoplay; fullscreen; gamepad; clipboard-write" allowfullscreen title="{esc(g["title"])}"></iframe></div>'
                    if embed_src else
                    f'<a class="play-btn" href="{esc(g["url"])}" target="_blank" rel="noopener">{u["play_now"]}</a>' if g["url"] else "")
            on_pg = f' <a href="{esc(g["url"])}" target="_blank" rel="noopener">{u["play_on"]}</a>' if pg_id else ""
            devref = f'<section class="howto dev-ref"><p>{u["dev_ref"]} <a href="{DEV_REFERRAL}" target="_blank" rel="noopener sponsored">{DEV_REFERRAL}</a></p></section>' if pg_id else ""
            rel = "".join(card(o, lang, prefix) for o in sorted((x for x in games if x is not g), key=lambda o: (-len(set(o["tags"]) & set(g["tags"])), o["category"] != g["category"]))[:4])
            ins = loc(g, "instructions", lang)
            how = f'<section class="howto"><h2>{u["howto"]}</h2><p>{esc(ins)}</p></section>' if ins else ""
            mob = f'<p class="mobile">📱 {esc(g["mobile"])}</p>' if g["mobile"] else ""
            b = f"""<main class="wrap"><section class="game-head"><h1>{esc(g['title'])}</h1>
<p class="desc">{esc(loc(g, "description", lang))}{on_pg}</p><span class="cat">{esc(cat_label(g["category"], lang))}</span>{mob}</section>
{play}{how}{devref}<h2>{u['similar']}</h2><section class="related grid">{rel}</section></main>"""
            emit(f"game/{g['slug']}/index.html", g["title"], loc(g, "description", lang), b)

        for c in cats:
            grid = "".join(card(g, lang, prefix) for g in games if g["category"] == c)
            b = f'<main class="wrap"><section class="game-head"><h1>{u["games_in"]} {esc(cat_label(c, lang))}</h1></section><section class="grid">{grid}</section></main>'
            emit(f"category/{slugify(c)}/index.html", f'{u["games_in"]} {cat_label(c, lang)}', f'{u["games_in"]} {cat_label(c, lang)} - {site["title"]}', b)

        for slug, texts in STATIC.items():
            t, txt = texts[lang]
            b = f'<main class="wrap"><section class="game-head"><h1>{esc(t)}</h1><p class="desc">{esc(txt)}</p></section></main>'
            emit(f"{slug}/index.html", t, txt, b)

        grid = "".join(card(g, lang, prefix) for g in sorted(games, key=lambda x: x["date_added"], reverse=True)[:24])
        emit("new-games/index.html", u["new_games"], u["new_games"], f'<main class="wrap"><section class="game-head"><h1>{u["new_games"]}</h1></section><section class="grid">{grid}</section></main>')

        links = ",".join(f'"{prefix}/game/{g["slug"]}/"' for g in games)
        emit("random/index.html", u["random"], u["random"], f'<main class="wrap"><section class="game-head"><h1>{u["random"]}</h1><script>location.replace([{links}][Math.floor(Math.random()*{len(games)})])</script></section></main>')

    red = []
    for lang in LANGS:
        pre = "" if lang == "en" else f"/{lang}"
        for old, new in (("jogo","game"),("categoria","category"),("novos","new-games"),("sobre","about"),("privacidade","privacy"),("termos","terms"),("contato","contact")):
            red.append(f"{pre}/{old}/* {pre}/{new}/:splat 301")
            red.append(f"{pre}/{old} {pre}/{new}/ 301")
    (OUT / "_redirects").write_text("\n".join(red) + "\n", encoding="utf-8")

    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{esc(u)}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    print(f"OK: {len(games)} games x {len(LANGS)} langs -> dist/ ({len(urls)} urls)")

if __name__ == "__main__":
    main()
