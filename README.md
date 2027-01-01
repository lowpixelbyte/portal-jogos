# Portal de Jogos — Cloudflare Pages + GitHub

Site estático gerado de `games.json`. Sem servidor, sem banco.

## Fluxo (IA ou manual)

1. Editar `games.json` — adicionar jogo:
   ```json
   {"slug":"meu-jogo","title":"Meu Jogo","description":"...","category":"Ação","tags":["grátis"],"cover":"covers/meu-jogo.jpg","url":"https://link-plataforma","embed":""}
   ```
   - `url`: link externo (CrazyGames/Poki/etc.) → botão "Jogar agora"
   - `embed`: URL de iframe (só se plataforma permitir embed) → player na página
   - `cover`: arquivo em `covers/` (copiar de /Gamedev) ou URL externa
2. `python3 scripts/build.py` — testar local: abrir `dist/index.html`
3. `git add . && git commit -m "add: jogo X" && git push`
4. Cloudflare Pages detecta push → build → publica sozinho em minutos

## Cloudflare Pages (uma vez)

- New project → Connect to Git → escolher este repo
- Build command: `python3 scripts/build.py` · Output: `dist` · Python já vem na imagem
- Depois: trocar `site.url` em `games.json` pela URL `*.pages.dev` (ou domínio próprio)

## i18n (obrigatório)

- EN é o idioma padrão (raiz `/`); versões em `/es/`, `/pt/`, `/de/`
- **Todo texto novo** (UI, descrições, páginas) deve ser traduzido p/ es/pt/de antes do deploy:
  campos `description_es/pt/de` + `instructions_es/pt/de` em `games.json` e dicionários `UI`/`CATS`/`STATIC` em `scripts/build.py`
- Capas/thumbnails sempre coloridas; paleta UI permanece P&B pixel

## Regras p/ agente IA

- Só editar `games.json`, `covers/`, `scripts/build.py`, `assets/style.css`
- Nunca commitar `dist/` (está no .gitignore)
- Nunca inventar URL de jogo — só URLs confirmadas em /Gamedev
