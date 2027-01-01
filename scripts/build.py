#!/usr/bin/env python3
"""Static site generator from games.json. EN default at /, plus /es/ and /pt/.
Deploy: Cloudflare Pages runs `python3 scripts/build.py`, output `dist`.
AI: edit games.json, commit, push -> Pages auto-deploys.
"""
import html, json, re, shutil, unicodedata, hashlib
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
  "search": "Search games...", "all": "All", "play": "▶ Play", "play_now": "▶ Play now", "play_online_free": "Play Online Free", "all_games": "All games", "studio": "Studio", "studio_games": "Games by LowPixelByte",
  "play_on": "Play on Playgama", "dev_ref": "Publish your games on Playgama (developer referral):",
  "similar": "Similar games", "howto": "How to play", "categories": "Categories",
  "latest": "Latest releases", "popular": "Most played", "empty": "No games found.",
  "free_online": "Free Online Games", "new_games": "New games", "games_in": "Games in",
  "about": "About", "privacy": "Privacy Policy", "terms": "Terms of Use", "contact": "Contact", "home": "Home", "free": "Free to play", "follow": "Follow LowPixelByte",
  "random": "Random game", "footer": "free browser games."},
 "es": {"desc": "Juega gratis en tu navegador: acción, puzzles, terror y aventura, sin descargas.",
  "search": "Buscar juegos...", "all": "Todos", "play": "▶ Jugar", "play_now": "▶ Jugar ahora", "play_online_free": "Jugar gratis online", "all_games": "Todos los juegos", "studio": "Estudio", "studio_games": "Juegos de LowPixelByte",
  "play_on": "Jugar en Playgama", "dev_ref": "Publica tus juegos en Playgama (referencia de desarrollador):",
  "similar": "Juegos similares", "howto": "Cómo jugar", "categories": "Categorías",
  "latest": "Últimos lanzamientos", "popular": "Más jugados", "empty": "No se encontraron juegos.",
  "free_online": "Juegos Gratis Online", "new_games": "Juegos nuevos", "games_in": "Juegos de",
  "about": "Acerca de", "privacy": "Privacidad", "terms": "Términos de uso", "contact": "Contacto", "home": "Inicio", "free": "Gratis", "follow": "Sigue a LowPixelByte",
  "random": "Juego aleatorio", "footer": "juegos gratis en el navegador."},
 "pt": {"desc": "Jogue grátis no navegador: ação, puzzle, terror e aventura, sem baixar nada.",
  "search": "Buscar jogo...", "all": "Todos", "play": "▶ Jogar", "play_now": "▶ Jogar agora", "play_online_free": "Jogar grátis online", "all_games": "Todos os jogos", "studio": "Estúdio", "studio_games": "Jogos da LowPixelByte",
  "play_on": "Jogar no Playgama", "dev_ref": "Publique seus jogos no Playgama (referência de desenvolvedor):",
  "similar": "Jogos parecidos", "howto": "Como jogar", "categories": "Categorias",
  "latest": "Lançamentos", "popular": "Mais jogados", "empty": "Nenhum jogo encontrado.",
  "free_online": "Jogos Grátis Online", "new_games": "Novos jogos", "games_in": "Jogos de",
  "about": "Sobre", "privacy": "Privacidade", "terms": "Termos de uso", "contact": "Contato", "home": "Início", "free": "Grátis", "follow": "Siga a LowPixelByte",
  "random": "Jogo aleatório", "footer": "jogos grátis no navegador."},
 "de": {"desc": "Spiele kostenlos im Browser: Action, Puzzle, Horror und Abenteuer, ohne Downloads.",
  "search": "Spiele suchen...", "all": "Alle", "play": "▶ Spielen", "play_now": "▶ Jetzt spielen", "play_online_free": "Kostenlos online spielen", "all_games": "Alle Spiele", "studio": "Studio", "studio_games": "Spiele von LowPixelByte",
  "play_on": "Auf Playgama spielen", "dev_ref": "Veröffentliche deine Spiele auf Playgama (Entwickler-Referral):",
  "similar": "Ähnliche Spiele", "howto": "So spielst du", "categories": "Kategorien",
  "latest": "Neueste Spiele", "popular": "Beliebteste Spiele", "empty": "Keine Spiele gefunden.",
  "free_online": "Kostenlose Online-Spiele", "new_games": "Neue Spiele", "games_in": "Spiele in",
  "about": "Über uns", "privacy": "Datenschutz", "terms": "Nutzungsbedingungen", "contact": "Kontakt", "home": "Start", "free": "Kostenlos", "follow": "Folge LowPixelByte",
  "random": "Zufälliges Spiel", "footer": "kostenlose Browserspiele."},
}
CAT_DESC = {
 "en": "Play {cat} games free online. {n} browser games, no download, works on desktop and mobile.",
 "es": "Juega gratis a juegos de {cat} online. {n} juegos en el navegador, sin descargas, en PC y móvil.",
 "pt": "Jogue grátis jogos de {cat} online. {n} jogos no navegador, sem baixar, no PC e no celular.",
 "de": "Spiele {cat}-Spiele kostenlos online. {n} Browserspiele, ohne Download, auf PC und Mobil.",
}
NEW_DESC = {
 "en": "New free browser games just released. Play the latest action, puzzle and horror games online, no download.",
 "es": "Nuevos juegos gratis para navegador recién lanzados. Juega los últimos juegos de acción, puzzles y terror online, sin descargas.",
 "pt": "Novos jogos grátis de navegador recém-lançados. Jogue os últimos jogos de ação, puzzle e terror online, sem baixar nada.",
 "de": "Neue kostenlose Browserspiele! Spiele die neuesten Action-, Puzzle- und Horror-Spiele online, ohne Download.",
}
RANDOM_DESC = {
 "en": "Open a random free game from LowPixelByte and play instantly in your browser.",
 "es": "Abre un juego gratis aleatorio de LowPixelByte y juega al instante en tu navegador.",
 "pt": "Abra um jogo grátis aleatório da LowPixelByte e jogue na hora no navegador.",
 "de": "Öffne ein zufälliges kostenloses Spiel von LowPixelByte und spiele sofort im Browser.",
}
LANGS = ["en", "es", "pt", "de"]
DEV_REFERRAL = "https://developer.playgama.com/r/99ACF83C267A5B40"
PG_CLID = "p_22c10274-fa14-471f-9ddd-0d652f31668a"  # Playgama partner id (widgets profile) - revenue attribution
base_url = "https://lowpixelbyte.pages.dev"
STYLE_HREF = "/assets/style.min.css"

def loc(g, base_key, lang):
    if lang == "en": return g.get(base_key, "")
    return g.get(f"{base_key}_{lang}") or g.get(base_key, "")

def _meta(s_, n=158):
    s_ = " ".join(str(s_ or "").split())
    return s_ if len(s_) <= n else s_[:n-1].rsplit(" ", 1)[0] + "…"

def head(title, site, desc, url, lang, prefix, path, jsonld="", image="", robots=""):
    rel = path[len(prefix):] or "/"
    hrefs = "".join(
        f'<link rel="alternate" hreflang="{l}" href="{base_url}{"" if l=="en" else "/"+l}{rel}">'
        for l in LANGS)
    hrefs += f'<link rel="alternate" hreflang="x-default" href="{base_url}{rel}">'
    desc = _meta(desc)
    ogimg = f'<meta property="og:image" content="{esc(image)}">' if image else ""
    robots_meta = f'<meta name="robots" content="{robots}">' if robots else ""
    ld = f'<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0b0b0b">
<title>{esc(title)} | {esc(site)}</title>
<meta name="description" content="{esc(desc)}">
{robots_meta}
<link rel="canonical" href="{url}">{hrefs}
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="/assets/favicon-16.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/PressStart2P.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/VT323.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{STYLE_HREF}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(site)}">
<meta property="og:title" content="{esc(title)} | {esc(site)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
{ogimg}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)} | {esc(site)}">
<meta name="twitter:description" content="{esc(desc)}">
{ld}
</head><body>
<header class="topbar"><a class="logo" href="{prefix}/">▶ {esc(site)}_</a>
<nav class="topnav" aria-label="Main"><a href="{prefix}/new-games/">{UI[lang]['new_games'].upper()}</a> <a href="{prefix}/categories/">{UI[lang]['categories'].upper()}</a> <a href="{prefix}/studio/">{UI[lang]['studio'].upper()}</a></nav></header>
"""

def foot(site, lang, prefix):
    u = UI[lang]
    return f"""<footer class="site-footer"><div class="foot-brand"><a class="logo" href="{prefix}/">▶ {esc(site)}_</a><p>{esc(site)} — {u['footer']}</p></div>
<nav aria-label="Site"><a href="{prefix}/studio/">{u['studio'].upper()}</a><a href="{prefix}/about/">{u['about'].upper()}</a><a href="{prefix}/privacy/">{u['privacy'].upper()}</a><a href="{prefix}/terms/">{u['terms'].upper()}</a><a href="{prefix}/contact/">{u['contact'].upper()}</a></nav>
<nav aria-label="Explore"><a href="{prefix}/new-games/">{u['new_games'].upper()}</a><a href="{prefix}/categories/">{u['categories'].upper()}</a><a href="{prefix}/random/">{u['random'].upper()}</a></nav>
<p class="foot-copy">© {esc(site)} — {u['footer']}</p></footer>
<script>
document.addEventListener("mouseover",function(e){{var v=e.target.closest(".featured-media video");if(v&&window.matchMedia("(hover:hover)").matches){{v.play().catch(function(){{}})}}}});
document.addEventListener("mouseout",function(e){{var v=e.target.closest(".featured-media video");if(v){{v.pause()}}}});
document.addEventListener("click",function(e){{var f=e.target.closest(".game-facade");if(f&&!f.dataset.loaded){{f.dataset.loaded=1;var i=document.createElement("iframe");i.src=f.dataset.src;i.allow="autoplay; fullscreen; gamepad; clipboard-write";i.allowFullscreen=true;i.title=f.dataset.title;f.innerHTML="";f.appendChild(i);return}}var b=e.target.closest(".studio-banner.facade");if(b&&!b.dataset.loaded){{b.dataset.loaded=1;var v=document.createElement("video");v.src=b.dataset.video;v.poster=b.dataset.poster||"";v.autoplay=true;v.muted=true;v.loop=true;v.playsInline=true;v.controls=true;b.innerHTML="";b.appendChild(v);return}}if(e.target.closest("#game-fs")){{var w=document.querySelector(".frame-wrap"),f=w&&w.querySelector("iframe");if(!f&&w&&w.classList.contains("game-facade")){{w.click();f=w.querySelector("iframe")}}if(f&&f.requestFullscreen){{f.requestFullscreen()}}}}}});
</script>
</body></html>"""

def page(title, site, desc, url, lang, prefix, path, body, jsonld="", image="", robots=""):
    return head(title, site, desc, url, lang, prefix, path, jsonld, image, robots) + body + foot(site, lang, prefix)

def url_for(base, path):
    return base.rstrip("/") + path

def ldjson(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

def breadcrumb(items):
    return {
      "@context": "https://schema.org", "@type": "BreadcrumbList",
      "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, **({"item": u} if u else {})}
                          for i, (n, u) in enumerate(items)],
    }

def card(g, lang, prefix, eager=False, tag="h3", big=False):
    load = 'loading="eager" fetchpriority="high"' if eager == 2 else ('loading="eager"' if eager else 'loading="lazy"')
    cover = f'<img {load} src="{esc(g["cover"])}" alt="{esc(g["title"])}" width="384" height="216">' if g.get("cover") else ""
    cls = "card card-big" if big else "card"
    return (f'<a class="{cls}" href="{prefix}/game/{g["slug"]}/" data-title="{esc(g["title"].lower())}" data-cat="{esc(cat_label(g["category"], lang).lower())}" data-tags="{esc(" ".join(g.get("tags") or []).lower())}">'
            f'{cover}<span class="play">{UI[lang]["play"]}</span><div class="card-body"><{tag}>{esc(g["title"])}</{tag}>'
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
    studio_path = ROOT / "studio.json"
    studio = json.loads(studio_path.read_text(encoding="utf-8")) if studio_path.exists() else {}
    def sl(d):
        if isinstance(d, dict): return d.get(lang) or d.get("en") or ""
        return d or ""
    socials = studio.get("socials", [])
    featured = studio.get("featured", [])
    def banners_html():
        bs = "".join(f'<a class="cta-banner" href="{esc(b["url"])}" target="_blank" rel="noopener"><img loading="lazy" decoding="async" src="{esc(b["img"])}" alt="{esc(sl(b.get("alt")))}" width="1200" height="375"></a>' for b in studio.get("banners", []))
        return f'<section class="cta-banners">{bs}</section>' if bs else ""
    for g in games:
        g.setdefault("slug", slugify(g["title"]))
        for k in ("description", "category", "cover", "url", "embed", "mobile", "instructions", "date_added"):
            g.setdefault(k, "")
        g.setdefault("views", 0); g.setdefault("tags", [])

    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if (ROOT / "covers_webp").exists(): shutil.copytree(ROOT / "covers_webp", OUT / "covers_webp")
    elif (ROOT / "covers").exists(): shutil.copytree(ROOT / "covers", OUT / "covers")
    css_src = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    css_min = re.sub(r"/\*.*?\*/", "", css_src, flags=re.S)
    css_min = re.sub(r"\s+", " ", css_min)
    css_min = re.sub(r"\s*([{};:,>])\s*", r"\1", css_min).strip()
    (OUT / "assets" / "style.min.css").write_text(css_min, encoding="utf-8")
    global STYLE_HREF
    STYLE_HREF = "/assets/style.min.css?v=" + hashlib.md5(css_min.encode()).hexdigest()[:8]
    if (ROOT / "assets" / "favicon.ico").exists():
        shutil.copyfile(ROOT / "assets" / "favicon.ico", OUT / "favicon.ico")
    (OUT / "site.webmanifest").write_text(json.dumps({
        "name": site["title"], "short_name": site["title"], "start_url": "/", "display": "standalone",
        "background_color": "#0b0b0b", "theme_color": "#0b0b0b",
        "icons": [
            {"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/assets/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"}]},
        ensure_ascii=False), encoding="utf-8")
    (OUT / "_headers").write_text(
        "/assets/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n"
        "/assets/style.min.css*\n  Cache-Control: public, max-age=86400\n"
        "/covers/*\n  Cache-Control: public, max-age=604800\n"
        "/covers_webp/*\n  Cache-Control: public, max-age=604800\n"
        "/assets/showcase/*\n  Cache-Control: public, max-age=604800\n"
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n", encoding="utf-8")

    cats = sorted({g["category"] for g in games if g["category"]})
    urls = []

    for lang in LANGS:
        u = UI[lang]
        prefix = "" if lang == "en" else f"/{lang}"
        root = OUT / lang if lang != "en" else OUT
        root.mkdir(exist_ok=True)

        def emit(rel, title, desc, body, jsonld="", image="", robots=""):
            dest = root / rel; dest.parent.mkdir(parents=True, exist_ok=True)
            path = f"{prefix}/" if rel == "index.html" else f"{prefix}/{rel[:-len('index.html')]}"
            url = base + path
            dest.write_text(page(title, site["title"], desc, url, lang, prefix, path, body, jsonld, image, robots), encoding="utf-8")
            if robots != "noindex":
                urls.append(url)

        chips = "".join(f'<button class="chip{" active" if not c else ""}" data-cat="{esc(cat_label(c, lang).lower())}">{esc(cat_label(c, lang) if c else u["all"])}</button>' for c in [""] + cats)
        extra = ""
        if any(g["views"] for g in games):
            top = "".join(card(g, lang, prefix) for g in sorted(games, key=lambda x: -x["views"])[:8])
            extra += f'<h2 class="section-title">{u["popular"]}</h2><section class="grid">{top}</section>'
        if any(g["date_added"] for g in games):
            lg = sorted(games, key=lambda x: x["date_added"], reverse=True)[:4]
            rec = "".join(card(g, lang, prefix, eager=(2 if i == 0 else 0), big=(i == 0)) for i, g in enumerate(lg))
            extra += f'<h2 class="section-title">{u["latest"]}</h2><section class="picks">{rec}</section>'
        if cats:
            tiles = "".join(f'<a class="cat-tile" href="{prefix}/category/{slugify(c)}/"><strong>{esc(cat_label(c, lang))}</strong><span>{sum(1 for g in games if g["category"]==c)}</span></a>' for c in cats)
            extra += f'<h2 class="section-title">{u["categories"]}</h2><nav class="cat-grid">{tiles}</nav>'

        studio_sec = ""
        if studio:
            soc_html = "".join(f'<a class="social-link" href="{esc(x["url"])}" target="_blank" rel="me noopener">{esc(x["name"])}</a>' for x in socials if "github" not in x["url"].lower())
            banner = (f'<div class="studio-banner facade" data-video="{esc(studio["banner"])}" data-poster="{esc(studio.get("bannerPoster",""))}"><img src="{esc(studio.get("bannerPoster",""))}" alt="{esc(site["title"])} reveal" loading="eager" decoding="async"><button type="button" class="play-btn banner-play" aria-label="Play studio video">▶</button></div>'
                      if studio.get("banner") else "")
            studio_sec = f"""<section class="studio">{banner}
<p class="studio-kicker">{esc(u['studio'])}</p><h2 class="studio-title">{esc(site['title'])}</h2>
<p class="studio-pitch">{esc(sl(studio.get('tagline')))}</p>
<div class="studio-actions"><a class="studio-cta is-primary" href="{prefix}/studio/">{esc(u['studio'])}</a>
<div class="socials">{soc_html}</div></div></section>"""
        feat_sec = ""
        if featured:
            fcards = []
            for f in featured:
                media = (f'<div class="featured-media"><video src="{esc(f["video"])}" poster="{esc(f.get("media") or f.get("cover"))}" muted loop playsinline preload="none"></video></div>'
                         if f.get("video") else
                         (f'<div class="featured-media"><img loading="lazy" decoding="async" src="{esc(f.get("media") or f.get("cover"))}" alt="{esc(f["title"])}"></div>'
                          if (f.get("media") or f.get("cover")) else ""))
                body_inner = f'<div class="featured-body"><h3>{esc(f["title"])}</h3><span class="status-badge">{esc(sl(f.get("status")))}</span><p class="featured-pitch">{esc(sl(f.get("pitch")))}</p><span class="featured-tags">{esc(sl(f.get("genre")))}</span></div>'
                inner = media + body_inner
                fcards.append(f'<a class="featured-card" href="{esc(f["url"])}" target="_blank" rel="noopener">{inner}</a>' if f.get("url") else f'<article class="featured-card">{inner}</article>')
            feat_sec = f'<h2 class="section-title">{esc(u["studio_games"])}</h2><section class="featured-grid">{"".join(fcards)}</section>'
        body = f"""<main class="wrap">
<section class="hero"><h1>{esc(site['title'])}</h1><p>{esc(u['desc'])}</p>
<input id="q" type="search" placeholder="{esc(u['search'])}" aria-label="{esc(u['search'])}"></section>
{studio_sec}
<div class="filters">{chips}</div>
<h2 class="section-title">{u["all_games"]}</h2>
<section class="grid" id="all-grid">{"".join(card(g, lang, prefix, eager=2 if i == 0 else (1 if i < 6 else 0)) for i, g in enumerate(games))}</section>
<p class="empty-msg" hidden>{u['empty']}</p>
{extra}
{feat_sec}
{f'<h2 class="section-title">{u["follow"]}</h2>' + banners_html() if banners_html() else ""}
</main>
<script>
const q=document.querySelector('#q'),cards=[...document.querySelectorAll('#all-grid .card')],chips=[...document.querySelectorAll('.chip[data-cat]')],empty=document.querySelector('.empty-msg');
let cat='';
function apply(){{const t=q.value.toLowerCase();let n=0;cards.forEach(c=>{{const ok=(!cat||c.dataset.cat===cat)&&c.dataset.title.includes(t);c.hidden=!ok;if(ok)n++}});empty.hidden=n>0}}
q.addEventListener('input',apply);
chips.forEach(b=>b.onclick=()=>{{chips.forEach(x=>x.classList.remove('active'));b.classList.add('active');cat=b.dataset.cat;apply()}});
</script>"""
        org = {"@type": "Organization", "@id": base + "/#org", "name": site["title"], "url": base + "/",
               "description": u["desc"], "sameAs": [x["url"] for x in socials] or site.get("sameAs") or ["https://github.com/lowpixelbyte"]}
        home_ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebSite", "@id": base + "/#website", "name": site["title"], "url": base + "/",
             "alternateName": ["LowPixelByte Games", "Low Pixel Byte"], "inLanguage": lang, "publisher": {"@id": base + "/#org"}},
            org]}
        emit("index.html", u["free_online"], u["desc"], body, ldjson(home_ld), (base + games[0]["cover"]) if games and games[0].get("cover") else "")

        for g in games:
            pg_id = g["url"].rstrip("/").split("/")[-1] if "playgama" in g["url"] else ""
            embed_src = "" if g["embed"] == "external" else (g["embed"] or (f"https://playgama.com/export/game/{pg_id}?clid={PG_CLID}" if pg_id else ""))
            poster = f'/covers_webp/{g["slug"]}.jpg' if False else (g.get("cover") or "")
            play = (f'<div class="frame-wrap game-facade" data-src="{esc(embed_src)}" data-title="{esc(g["title"])}">'
                    + (f'<img src="{esc(poster)}" alt="{esc(g["title"])}" loading="eager" decoding="async">' if poster else "")
                    + f'<button type="button" class="play-btn facade-play" aria-label="{esc(u["play_now"])}">{u["play_now"]}</button></div>'
                    if embed_src and g["embed"] == "" and "playgama.com/export" in embed_src else
                    (f'<div class="frame-wrap"><iframe src="{esc(embed_src)}" loading="lazy" allow="autoplay; fullscreen; gamepad; clipboard-write" allowfullscreen title="{esc(g["title"])}"></iframe></div>'
                     if embed_src else
                    f'<a class="play-btn" href="{esc(g["url"])}" target="_blank" rel="noopener">{u["play_now"]}</a>' if g["url"] else ""))
            on_pg = f' <a href="{esc(g["url"])}" target="_blank" rel="noopener">{u["play_on"]}</a>' if pg_id else ""
            devref = f'<section class="howto dev-ref"><p>{u["dev_ref"]} <a href="{DEV_REFERRAL}" target="_blank" rel="noopener sponsored">{DEV_REFERRAL}</a></p></section>' if pg_id else ""
            rel = "".join(card(o, lang, prefix) for o in sorted((x for x in games if x is not g), key=lambda o: (-len(set(o["tags"]) & set(g["tags"])), o["category"] != g["category"]))[:4])
            ins = loc(g, "instructions", lang)
            how = f'<section class="howto"><h2>{u["howto"]}</h2><p>{esc(ins)}</p></section>' if ins else ""
            mob = f'<p class="mobile">📱 {esc(g["mobile"])}</p>' if g["mobile"] else ""
            bc_html = f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{prefix}/">{u["home"]}</a> / <a href="{prefix}/category/{slugify(g["category"])}/">{esc(cat_label(g["category"], lang))}</a> / <span>{esc(g["title"])}</span></nav>'
            b = f"""<main class="wrap">{bc_html}<section class="game-head"><h1>{esc(g['title'])}</h1>
<p class="desc">{esc(loc(g, "description", lang))}{on_pg}</p><span class="cat">{esc(cat_label(g["category"], lang))}</span>{mob}</section>
<section class="game-meta"><a class="meta-chip" href="{prefix}/category/{slugify(g["category"])}/">{esc(cat_label(g["category"], lang))}</a><span class="meta-chip">{esc(u["free"])}</span><a class="meta-chip" href="{prefix}/studio/">{esc(site["title"])}</a></section>
<div class="game-toolbar">{f'<button type="button" class="tool-btn" id="game-fs">⛶ {esc(u["play_now"].replace("▶ ", ""))} / Fullscreen</button>' if embed_src else ""}<a class="tool-btn" href="{prefix}/studio/">← {esc(site["title"])}</a></div>
{play}{how}{devref}{banners_html()}<h2>{u['similar']}</h2><section class="related grid">{rel}</section></main>"""
            pg_url = f"{prefix}/game/{g['slug']}/"
            game_ld = {"@type": ["VideoGame", "WebApplication"], "@id": url_for(base, pg_url) + "#game",
                "name": g["title"], "description": _meta(loc(g, "description", lang), 300), "url": url_for(base, pg_url),
                "inLanguage": lang, "genre": cat_label(g["category"], lang),
                "gamePlatform": ["Web browser"], "applicationCategory": "GameApplication",
                "operatingSystem": "Web browser", "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "publisher": {"@id": base + "/#org"}}
            if g.get("cover"):
                game_ld["image"] = base + g["cover"]
            bc = breadcrumb([("Home", base + ("" if lang == "en" else "/" + lang) + "/"),
                             (cat_label(g["category"], lang), base + ("" if lang == "en" else "/" + lang) + f"/category/{slugify(g['category'])}/"),
                             (g["title"], None)])
            emit(f"game/{g['slug']}/index.html", f'{g["title"]}: {u["play_online_free"]}', loc(g, "description", lang), b,
                 ldjson({"@context": "https://schema.org", "@graph": [game_ld, bc]}), (base + g["cover"]) if g.get("cover") else "")

        for c in cats:
            cg = [g for g in games if g["category"] == c]
            grid = "".join(card(g, lang, prefix, eager=1 if i < 4 else 0, tag="h2") for i, g in enumerate(cg))
            cdesc = CAT_DESC[lang].format(cat=cat_label(c, lang), n=len(cg))
            bc_c = f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{prefix}/">{u["home"]}</a> / <span>{esc(cat_label(c, lang))}</span></nav>'
            b = f'<main class="wrap">{bc_c}<section class="game-head"><h1>{u["games_in"]} {esc(cat_label(c, lang))}</h1><p class="desc">{esc(cdesc)}</p></section><section class="grid">{grid}</section></main>'
            cpath = f"/category/{slugify(c)}/"
            c_ld = {"@context": "https://schema.org", "@type": "CollectionPage",
                "name": f'{u["games_in"]} {cat_label(c, lang)}', "description": cdesc,
                "url": url_for(base, ("" if lang == "en" else "/" + lang) + cpath), "inLanguage": lang,
                "isPartOf": {"@id": base + "/#website"},
                "mainEntity": {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": g["title"],
                     "url": url_for(base, ("" if lang == "en" else "/" + lang) + f"/game/{g['slug']}/")} for i, g in enumerate(cg)]}}
            emit(f"category/{slugify(c)}/index.html", f'{u["games_in"]} {cat_label(c, lang)}', cdesc, b, ldjson(c_ld))

        tiles = "".join(f'<a class="cat-tile" href="{prefix}/category/{slugify(c)}/"><strong>{esc(cat_label(c, lang))}</strong><span>{sum(1 for g in games if g["category"]==c)}</span></a>' for c in cats)
        cb = f'<main class="wrap"><nav class="breadcrumbs"><a href="{prefix}/">{u["home"]}</a> / <span>{u["categories"]}</span></nav><section class="game-head"><h1>{u["categories"]}</h1></section><nav class="cat-grid">{tiles}</nav></main>'
        emit("categories/index.html", u["categories"], CAT_DESC[lang].format(cat="", n=len(games)).replace("  ", " "), cb)

        if studio:
            soc_html = "".join(f'<a class="platform-btn" href="{esc(x["url"])}" target="_blank" rel="me noopener">{esc(x["name"])}</a>' for x in socials)
            fcards = []
            for f in featured:
                media = (f'<div class="featured-media"><video src="{esc(f["video"])}" poster="{esc(f.get("media") or f.get("cover"))}" muted loop playsinline preload="none"></video></div>'
                         if f.get("video") else
                         (f'<div class="featured-media"><img loading="lazy" decoding="async" src="{esc(f.get("media") or f.get("cover"))}" alt="{esc(f["title"])}"></div>'
                          if (f.get("media") or f.get("cover")) else ""))
                inner = media + f'<div class="featured-body"><h3>{esc(f["title"])}</h3><span class="status-badge">{esc(sl(f.get("status")))}</span><p class="featured-pitch">{esc(sl(f.get("pitch")))}</p><span class="featured-tags">{esc(sl(f.get("genre")))}</span></div>'
                fcards.append(f'<a class="featured-card" href="{esc(f["url"])}" target="_blank" rel="noopener">{inner}</a>' if f.get("url") else f'<article class="featured-card">{inner}</article>')
            banner = (f'<div class="trailer-wrap"><video src="{esc(studio["banner"])}" poster="{esc(studio.get("bannerPoster",""))}" controls muted playsinline preload="none" loading="lazy"></video></div>'
                      if studio.get("banner") else "")
            sb = f"""<main class="wrap studio-page"><h1>{esc(site['title'])} — {esc(u['studio'])}</h1>
<p class="studio-pitch">{esc(sl(studio.get('tagline')))}</p>
{banner}
<section class="about-block"><div><h2>{esc(u['studio'])}</h2><p>{esc(sl(studio.get('bio')))}</p></div>
<div class="press-kit"><h2>Press kit</h2><p>LowPixelByte · Brazil</p><p><a href="https://github.com/lowpixelbyte" target="_blank" rel="me noopener">github.com/lowpixelbyte</a></p><p><a href="{prefix}/contact/">{esc(u['contact'])}</a></p></div></section>
<h2>{esc(u['studio_games'])}</h2><section class="featured-grid">{"".join(fcards)}</section>
<h2>{esc(u['studio'])} online</h2><div class="platforms">{soc_html}</div>
{f'<h2>{u["follow"]}</h2>' + banners_html() if banners_html() else ""}
</main>"""
            emit("studio/index.html", f"{site['title']} — {u['studio']}", sl(studio.get('tagline')), sb,
                 ldjson({"@context": "https://schema.org", "@type": "AboutPage", "name": f"{site['title']} — {u['studio']}",
                         "url": base + prefix + "/studio/", "inLanguage": lang,
                         "about": {"@id": base + "/#org"}}))

        for slug, texts in STATIC.items():
            t, txt = texts[lang]
            b = f'<main class="wrap"><section class="game-head"><h1>{esc(t)}</h1><p class="desc">{esc(txt)}</p></section></main>'
            emit(f"{slug}/index.html", t, txt, b)

        ng = sorted(games, key=lambda x: x["date_added"], reverse=True)[:24]
        grid = "".join(card(g, lang, prefix, eager=1 if i < 4 else 0, tag="h2") for i, g in enumerate(ng))
        emit("new-games/index.html", u["new_games"], NEW_DESC[lang], f'<main class="wrap"><section class="game-head"><h1>{u["new_games"]}</h1><p class="desc">{esc(NEW_DESC[lang])}</p></section><section class="grid">{grid}</section></main>')

        links = ",".join(f'"{prefix}/game/{g["slug"]}/"' for g in games)
        emit("random/index.html", u["random"], RANDOM_DESC[lang], f'<main class="wrap"><section class="game-head"><h1>{u["random"]}</h1><script>location.replace([{links}][Math.floor(Math.random()*{len(games)})])</script></section></main>', robots="noindex,follow")

    red = []
    for lang in LANGS:
        pre = "" if lang == "en" else f"/{lang}"
        for old, new in (("jogo","game"),("categoria","category"),("novos","new-games"),("sobre","about"),("privacidade","privacy"),("termos","terms"),("contato","contact")):
            red.append(f"{pre}/{old}/* {pre}/{new}/:splat 301")
            red.append(f"{pre}/{old} {pre}/{new}/ 301")
    (OUT / "_redirects").write_text("\n".join(red) + "\n", encoding="utf-8")

    b404 = """<main class="wrap"><section class="game-head"><h1>404 — Page not found</h1><p class="desc">Esta página não existe. / This page does not exist.</p><p><a class="play-btn" href="/">▶ Home</a></p></section></main>"""
    (OUT / "404.html").write_text(page("404 — Page not found", site["title"], "Page not found", base + "/404.html", "en", "", "/404.html", b404, robots="noindex"), encoding="utf-8")

    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{esc(u)}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    print(f"OK: {len(games)} games x {len(LANGS)} langs -> dist/ ({len(urls)} urls)")

if __name__ == "__main__":
    main()
