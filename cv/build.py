"""Génère un brouillon de CV (cv/cv-genere-fr.pdf et -en.pdf) à partir du contenu du site (objet CT de index.html).
Les CV téléchargeables du site (cv/cv-mamadou-malle-fr.pdf et -en.pdf) sont les CV 2026 fournis par Mamadou : ce script ne les touche pas.
Usage : python3 cv/build.py   (nécessite node et Google Chrome)"""
import json, html, pathlib, runpy, subprocess, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
src = (ROOT / "index.html").read_text(encoding="utf-8")
i = src.index("const CT={"); j = src.index("\n};", i)
ct_js = src[i + len("const CT="): j + 2]
CT = json.loads(subprocess.run(["node", "-e", f"process.stdout.write(JSON.stringify({ct_js}))"],
                               capture_output=True, text=True, check=True).stdout)
EN = runpy.run_path(str(ROOT / "i18n" / "en-source.py"))["EN"]

LABELS = {
    "fr": dict(profil="Profil", exp="Expérience", dist="Distinctions", comp="Compétences", log="Logiciels",
               form="Formation", lang="Langues", ia="Outils d'IA", clients="Marques et institutions",
               loisirs="Loisirs", site="Portfolio", tel="Téléphone", nat="Nationalité"),
    "en": dict(profil="Profile", exp="Experience", dist="Awards", comp="Skills", log="Software",
               form="Education", lang="Languages", ia="AI tools", clients="Brands and institutions",
               loisirs="Interests", site="Portfolio", tel="Phone", nat="Nationality"),
}

def tr(v, lang):
    if lang == "fr" or not isinstance(v, str):
        return v
    k = v.strip()
    return v.replace(k, EN[k]) if k in EN else v

def e(v, lang):
    return html.escape(tr(v, lang))

def page(lang):
    L = LABELS[lang]; t = lambda v: e(v, lang)
    jobs = ""
    for jb in CT["parcours"]:
        pts = "".join(f"<li>{t(p)}</li>" for p in jb.get("points", []))
        roles = "".join(f"<div class='role'><b>{t(r[0])}</b> <span>{t(r[1])}</span><p>{t(r[2])}</p></div>" for r in jb.get("roles", []))
        jobs += f"<div class='job'><div class='jh'><h3>{t(jb['poste'])}</h3><span>{t(jb['dates'])}</span></div><p class='org'>{t(jb['org'])}</p>{'<ul>'+pts+'</ul>' if pts else ''}{roles}</div>"
    dl = lambda rows: "".join(f"<div class='kv'><b>{t(a)}</b><span>{t(b)}</span></div>" for a, b in rows)
    clients = ", ".join(t(n) for n, _ in CT["marques"][:18]) + " ; " + ", ".join(t(n) for n, _ in CT["institutions"][:10])
    nat = next((b for a, b in CT["faits"] if a == "Nationalité"), "")
    return f"""<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><title>CV — {html.escape(CT['nom'])}</title>
<style>
@page{{size:A4;margin:10mm 14mm}}
*{{box-sizing:border-box}}body{{margin:0;font:9.2pt/1.38 "Helvetica Neue",Helvetica,Arial,sans-serif;color:#16181d}}
header{{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:3px solid #0b1d45;padding-bottom:9pt;margin-bottom:12pt}}
h1{{margin:0;font-size:26pt;font-weight:300;letter-spacing:-.01em;color:#0b1d45}}h1 b{{font-weight:700}}
.role0{{font-size:12.5pt;font-weight:300;color:#13306b;margin-top:2pt}}.tits{{font-size:8.3pt;color:#555;margin-top:3pt}}
.ct{{text-align:right;font-size:8.6pt;line-height:1.55;color:#333}}.ct a{{color:#13306b;text-decoration:none}}
.grid{{display:grid;grid-template-columns:1fr 62mm;gap:9mm}}
h2{{font-size:8pt;letter-spacing:.14em;text-transform:uppercase;color:#13306b;margin:9pt 0 4pt;padding-bottom:3pt;border-bottom:1px solid #c9d6ff}}
h2:first-child{{margin-top:0}}p{{margin:0 0 5pt}}
.job{{margin-bottom:7pt;break-inside:avoid}}.jh{{display:flex;justify-content:space-between;gap:8pt}}.jh h3{{margin:0;font-size:10.5pt}}.jh span{{color:#555;white-space:nowrap}}
.org{{color:#13306b;margin:1pt 0 3pt}}ul{{margin:0;padding-left:12pt}}li{{margin-bottom:2pt}}
.role{{margin:4pt 0 0}}.role span{{color:#555}}.role p{{margin:1pt 0 0}}
.kv{{margin-bottom:4pt}}.kv b{{display:block;font-size:9pt}}.kv span{{color:#444}}
.small{{font-size:8.6pt;color:#444}}
</style></head><body>
<header><div><h1>{html.escape(CT['nom'].split(' ')[0])} <b>{html.escape(' '.join(CT['nom'].split(' ')[1:]))}</b></h1>
<div class="role0">{t(CT['role'])}</div><div class="tits">{' · '.join(t(x) for x in CT['titres'])}</div></div>
<div class="ct">{html.escape(CT['email'])}<br>{html.escape(CT['telephone'])}<br>{t(CT['ville'])}<br>
<a href="https://martimalle.github.io/portfolio/{'?lang=en' if lang=='en' else ''}">martimalle.github.io/portfolio</a><br>{L['nat']}{' :' if lang=='fr' else ':'} {t(nat)}</div></header>
<div class="grid"><main>
<h2>{L['profil']}</h2><p>{t(CT['accroche'])}</p><p>{t(CT['bio'])}</p>
<h2>{L['exp']}</h2>{jobs}
<h2>{L['dist']}</h2>{dl(CT['distinctions'])}
<h2>{L['clients']}</h2><p class="small">{clients}…</p>
</main><aside>
<h2>{L['comp']}</h2>{dl(CT['competences'])}
<h2>{L['log']}</h2>{dl(CT['logiciels'])}
<h2>{L['ia']}</h2><p class="small">{', '.join(html.escape(n) for n,_ in CT['outilsIA'])}</p>
<h2>{L['form']}</h2>{dl(CT['formation'])}
<h2>{L['lang']}</h2><p class='small'>{'<br>'.join(t(a)+' — '+t(b) for a,b in CT['langues'])}</p>
<h2>{L['loisirs']}</h2><p class="small">{t(CT['loisirs'])}</p>
</aside></div></body></html>"""

for lang in ("fr", "en"):
    h = ROOT / "cv" / f"cv-{lang}.html"
    h.write_text(page(lang), encoding="utf-8")
    out = ROOT / "cv" / f"cv-genere-{lang}.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={out}", h.as_uri()], check=True, capture_output=True)
    h.unlink()
    print(out.name, out.stat().st_size // 1024, "Ko")
