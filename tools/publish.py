#!/usr/bin/env python3
"""Publish one article to One Page a Day.

Usage:
    python3 tools/publish.py path/to/article.md

The Markdown file starts with a small header block:

    ---
    title: The Box That Ate the Docks
    date: 2026-12-11
    category: Economics
    ---

category is one of: History, Economics, Books, Ideas, Society.

Supported Markdown: ## and ### headings, paragraphs, - bullet lists,
1. numbered lists, > blockquotes, | pipe | tables |, **bold**, *italic*, [text](url).
End the article with a "## Sources" section.

The script writes YYYY-MM-DD.html, links it to the previous page, makes it
"today" on index.html (moving the old one into the archive grid) and refreshes
the counters. Re-running it for the same date replaces that page cleanly.
"""
import datetime as dt
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATEGORIES = ["History", "Economics", "Books", "Ideas", "Society"]
WPM = 210

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,500;0,9..144,700;0,9..144,800;1,9..144,500;1,9..144,700&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&family=Familjen+Grotesk:wght@500;600;700&display=swap">'
         '<link rel="stylesheet" href="style.css"><script>try{var s=localStorage.getItem("opad-theme");if(s)document.documentElement.setAttribute("data-theme",s)}catch(e){}</script>')
MARK = ('<svg class="mark" viewBox="0 0 28 28" aria-hidden="true"><rect x="3" y="5" width="22" height="20" rx="3" fill="currentColor"/>'
        '<rect x="8" y="2.5" width="2.6" height="6" rx="1.3" fill="var(--accent)"/><rect x="17.4" y="2.5" width="2.6" height="6" rx="1.3" fill="var(--accent)"/>'
        '<rect x="7" y="12" width="14" height="2" rx="1" fill="var(--bg)"/><rect x="7" y="16.5" width="9" height="2" rx="1" fill="var(--bg)"/></svg>')
TOGGLE = ('<button class="tog" id="tog" aria-label="Switch colour theme" type="button"><svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true">'
          '<path d="M10 2a8 8 0 1 0 8 8 6 6 0 0 1-8-8z" fill="currentColor"/></svg></button>')
FOOTER = ('<footer class="foot"><div class="wrap foot-in"><span class="fb">One Page a Day</span><span>A daily reader of history, books, economics and ideas. Written for Vikas.</span></div></footer>'
          "<script>(function(){var r=document.documentElement,b=document.getElementById('tog');try{var s=localStorage.getItem('opad-theme');if(s)r.setAttribute('data-theme',s)}catch(e){}\n"
          "if(b)b.addEventListener('click',function(){var t=r.getAttribute('data-theme');var dark=t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;var n=dark?'light':'dark';r.setAttribute('data-theme',n);try{localStorage.setItem('opad-theme',n)}catch(e){}});})();</script>")
PROGRESS = ("<script>(function(){var p=document.getElementById('prog');function u(){var h=document.documentElement,m=h.scrollHeight-h.clientHeight;"
            "p.style.transform='scaleX('+(m>0?Math.min(1,h.scrollTop/m):0)+')'}addEventListener('scroll',u,{passive:true});u()})();</script>")


def esc(s):
    return html.escape(s, quote=True)


def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (m.group(2).replace('"', "%22"), m.group(1)), t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"<em>\1</em>", t)
    return t


def md_to_html(md):
    out, blocks = [], re.split(r"\n\s*\n", md.strip())
    for b in blocks:
        lines = [l.rstrip() for l in b.strip().split("\n")]
        first = lines[0]
        if first.startswith("### "):
            out.append("<h3>%s</h3>" % inline(first[4:].strip()))
            rest = "\n".join(lines[1:]).strip()
            if rest:
                out.append(md_to_html(rest))
        elif first.startswith("## ") or first.startswith("# "):
            out.append("<h2>%s</h2>" % inline(first.split(" ", 1)[1].strip()))
            rest = "\n".join(lines[1:]).strip()
            if rest:
                out.append(md_to_html(rest))
        elif all(re.match(r"[-*] ", l) or l.startswith("  ") for l in lines):
            items = []
            for l in lines:
                if re.match(r"[-*] ", l):
                    items.append(l[2:].strip())
                else:
                    items[-1] += " " + l.strip()
            out.append("<ul>\n" + "\n".join("<li>%s</li>" % inline(i) for i in items) + "\n</ul>")
        elif all(re.match(r"\d+[.)] ", l) or l.startswith("  ") for l in lines):
            items = []
            for l in lines:
                if re.match(r"\d+[.)] ", l):
                    items.append(l.split(" ", 1)[1].strip())
                else:
                    items[-1] += " " + l.strip()
            out.append("<ol>\n" + "\n".join("<li>%s</li>" % inline(i) for i in items) + "\n</ol>")
        elif len(lines) >= 2 and all(l.strip().startswith("|") for l in lines) and re.match(r"^\|?\s*:?-{3,}", lines[1].strip()):
            def cells(l):
                return [c.strip() for c in l.strip().strip("|").split("|")]
            head = "".join("<th>%s</th>" % inline(c) for c in cells(lines[0]))
            body = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in cells(l)) for l in lines[2:])
            out.append('<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (head, body))
        elif all(l.startswith(">") for l in lines):
            txt = " ".join(l.lstrip(">").strip() for l in lines)
            out.append("<blockquote><p>%s</p></blockquote>" % inline(txt))
        else:
            out.append("<p>%s</p>" % inline(" ".join(l.strip() for l in lines)))
    return "\n".join(out)


def parse_source(path):
    raw = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        sys.exit("Missing --- header block with title, date and category.")
    meta = {}
    for line in m.group(1).split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            meta[k.strip().lower()] = v
    body = m.group(2).strip()
    body = re.sub(r"\A#\s+[^\n]*\n+", "", body)  # drop a leading H1 that repeats the title
    for k in ("title", "date", "category"):
        if not meta.get(k):
            sys.exit("Header is missing '%s'." % k)
    cat = meta["category"].strip().capitalize()
    if cat not in CATEGORIES:
        sys.exit("category must be one of %s, got %r" % (", ".join(CATEGORIES), meta["category"]))
    date = dt.date.fromisoformat(meta["date"])
    return meta["title"], date, cat, body


def prose_words(article_html):
    a = re.split(r"<h2>Sources</h2>", article_html)[0]
    return len(re.sub(r"<[^>]+>", " ", a).split())


def excerpt(article_html, limit=240):
    dc = re.findall(r'<p class="dc">(.*?)</p>', article_html, re.S)
    for p in dc + re.findall(r"<p>(.*?)</p>", article_html, re.S):
        text = html.unescape(re.sub(r"<[^>]+>", "", p)).strip()
        if len(text) < 40:
            continue
        if len(text) <= limit:
            return text
        cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:")
        return cut + "..."
    return ""


def pager(prev, nxt):
    parts = []
    if prev:
        parts.append('<a class="pn" href="%s"><span>Earlier page</span>%s</a>' % prev)
    if nxt:
        parts.append('<a class="pn r" href="%s"><span>Next page</span>%s</a>' % nxt)
    return '<nav class="pager" aria-label="More pages">%s</nav>' % "".join(parts)


def page_info(fname):
    s = open(os.path.join(ROOT, fname), encoding="utf-8").read()
    title = re.search(r"<h1>(.*?)</h1>", s, re.S).group(1)
    cat = re.search(r'<p class="eyebrow"><span class="tag t-(\w+)"', s).group(1)
    mins = int(re.search(r"(\d+) min read", s).group(1))
    art = re.search(r'<article class="prose">(.*?)</article>', s, re.S).group(1)
    return {"file": fname, "title": title, "cat": cat, "mins": mins, "art": art, "src": s}


def card(info):
    d = dt.date.fromisoformat(info["file"][:10])
    ex = excerpt(info["art"])
    title_txt = html.unescape(info["title"])
    data_t = esc((title_txt + " " + ex).lower())
    c = info["cat"]
    return ('<li class="card c-{c}" data-c="{c}" data-t="{dt}"><a href="{f}"><span class="leaf sm"><i>{mon}</i><b>{day}</b></span>'
            '<span class="cb"><span class="tag t-{c}">{c}</span><h3>{t}</h3><p>{ex}</p><span class="rt">{m} min read</span></span></a></li>').format(
        c=c, dt=data_t, f=info["file"], mon=d.strftime("%b").upper(), day=d.day, t=info["title"], ex=esc(ex), m=info["mins"])


def today_block(info):
    d = dt.date.fromisoformat(info["file"][:10])
    return ('<a class="today" href="{f}"><span class="band"><i></i><i></i><span>{wd}</span></span><span class="tb"><span class="big"><em>{mon} {yr}</em><b>{day}</b></span>'
            '<span class="tag t-{c}">{c}</span><h2>{t}</h2><p>{ex}</p><span class="go">Read today\'s page <u>{m} min</u></span></span></a>').format(
        f=info["file"], wd=d.strftime("%A"), mon=d.strftime("%b").upper(), yr=d.year, day=d.day, c=info["cat"], t=info["title"],
        ex=esc(excerpt(info["art"])), m=info["mins"])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    title, date, cat, body = parse_source(sys.argv[1])
    fname = date.isoformat() + ".html"
    article = md_to_html(body).replace("<p>", '<p class="dc">', 1)
    words = prose_words(article)
    mins = max(1, round(words / WPM))

    others = sorted(f for f in map(os.path.basename, glob.glob(os.path.join(ROOT, "20??-??-??.html"))) if f != fname)
    earlier = [f for f in others if f < fname]
    later = [f for f in others if f > fname]
    prev = page_info(earlier[-1]) if earlier else None
    nxt = page_info(later[0]) if later else None

    t_esc = esc(title)
    desc = esc(excerpt(article))
    page = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<title>%s | One Page a Day</title><meta name="description" content="%s">%s</head><body class="art">\n'
        '<div class="prog" id="prog"></div>\n'
        '<header class="bar"><div class="wrap bar-in"><a class="brand" href="index.html">%s<span>One Page a Day</span></a><nav><a href="index.html#archive">All pages</a>%s</nav></div></header>\n'
        '<main><header class="ahead"><div class="wrap narrow">\n'
        '<div class="leaf-row"><span class="leaf"><i>%s</i><b>%d</b></span><div><p class="eyebrow"><span class="tag t-%s">%s</span></p>'
        '<p class="meta">%s, %d %s %d <span class="dot">/</span> %d min read</p></div></div>\n'
        '<h1>%s</h1></div></header>\n'
        '<div class="wrap narrow"><article class="prose">%s</article>\n'
        '%s</div></main>\n%s%s</body></html>\n'
    ) % (t_esc, desc, FONTS, MARK, TOGGLE, date.strftime("%b").upper(), date.day, cat, cat,
         date.strftime("%A"), date.day, date.strftime("%B"), date.year, mins, t_esc, article,
         pager((prev["file"], prev["title"]) if prev else None, (nxt["file"], nxt["title"]) if nxt else None),
         FOOTER, PROGRESS)
    with open(os.path.join(ROOT, fname), "w", encoding="utf-8") as fh:
        fh.write(page)

    # Give the neighbouring pages a link to this one.
    if prev:
        p_next = (fname, t_esc)
        p_prev_files = [f for f in others if f < prev["file"]]
        p_prev = page_info(p_prev_files[-1]) if p_prev_files else None
        new_nav = pager((p_prev["file"], p_prev["title"]) if p_prev else None, p_next)
        src = re.sub(r'<nav class="pager"[^>]*>.*?</nav>', lambda m: new_nav, prev["src"], count=1, flags=re.S)
        open(os.path.join(ROOT, prev["file"]), "w", encoding="utf-8").write(src)
    if nxt:
        n_later = [f for f in others if f > nxt["file"]]
        n_next = page_info(n_later[0]) if n_later else None
        new_nav = pager((fname, t_esc), (n_next["file"], n_next["title"]) if n_next else None)
        src = re.sub(r'<nav class="pager"[^>]*>.*?</nav>', lambda m: new_nav, nxt["src"], count=1, flags=re.S)
        open(os.path.join(ROOT, nxt["file"]), "w", encoding="utf-8").write(src)

    rebuild_index(fresh=fname)
    print("Published %s (%s, %d words, %d min): %s" % (fname, cat, words, mins, title))


def rebuild_index(fresh=None):
    path = os.path.join(ROOT, "index.html")
    s = open(path, encoding="utf-8").read()
    files = sorted(map(os.path.basename, glob.glob(os.path.join(ROOT, "20??-??-??.html"))), reverse=True)
    infos = [page_info(f) for f in files]
    latest, rest = infos[0], infos[1:]
    old = {}
    for m in re.finditer(r'<li class="card .*?</li>', s, re.S):
        old[re.search(r'href="([^"]+)"', m.group(0)).group(1)] = m.group(0)
    old.pop(fresh, None)  # a republished page gets a new card
    tm = re.search(r'<a class="today" href="([^"]+)">.*?<h2>(.*?)</h2><p>(.*?)</p>', s, re.S)
    old_today_ex = {tm.group(1): tm.group(3)} if tm else {}

    s = re.sub(r'<a class="today" href=.*?</a>(?=\n)', lambda m: today_block(latest), s, count=1, flags=re.S)
    def card_for(i):
        if i["file"] in old:
            return old[i["file"]]
        c = card(i)
        if i["file"] in old_today_ex:  # keep the excerpt it had as today's page
            ex = old_today_ex[i["file"]]
            c = re.sub(r"<p>.*?</p>", lambda m: "<p>%s</p>" % ex, c, count=1, flags=re.S)
            data_t = esc((html.unescape(i["title"]) + " " + html.unescape(ex)).lower())
            c = re.sub(r'data-t="[^"]*"', lambda m: 'data-t="%s"' % data_t, c, count=1)
        return c
    grid = '<ul class="grid" id="grid">' + "".join(card_for(i) for i in rest) + "</ul>"
    s = re.sub(r'<ul class="grid" id="grid">.*?</ul>', lambda m: grid, s, count=1, flags=re.S)

    total_words = sum(len(re.sub(r"<[^>]+>", " ", i["art"]).split()) for i in infos)
    total_mins = sum(i["mins"] for i in infos)
    stats = ('<dl class="stats"><div><dt>%d</dt><dd>pages so far</dd></div><div><dt>%dk</dt><dd>words</dd></div>'
             '<div><dt>%dh</dt><dd>of reading</dd></div></dl>') % (len(infos), round(total_words / 1000), max(1, round(total_mins / 60)))
    s = re.sub(r'<dl class="stats">.*?</dl>', lambda m: stats, s, count=1, flags=re.S)

    s = re.sub(r'(<button class="chip on" data-c="All" type="button">All <b>)\d+(</b>)', lambda m: m.group(1) + str(len(infos)) + m.group(2), s)
    for c in CATEGORIES:
        n = sum(1 for i in infos if i["cat"] == c)
        s = re.sub(r'(data-c="%s" type="button"><i class="sw t-%s"></i>%s <b>)\d+(</b>)' % (c, c, c), lambda m: m.group(1) + str(n) + m.group(2), s)
    open(path, "w", encoding="utf-8").write(s)


if __name__ == "__main__":
    main()
