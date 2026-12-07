"""Pages de partage par projet, images d'aperçu et plan du site.

Pour chaque projet de W (index.html), crée :
  p/<m>/index.html      page légère lue par WhatsApp, LinkedIn, Facebook… puis redirection vers /#<m>
  media/og/<m>.jpg      image d'aperçu 1200 × 630
et réécrit sitemap.xml.
Usage : python3 tools/build-share.py   (nécessite node et Pillow)
"""
import html
import json
import pathlib
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://martimalle.github.io/portfolio/"
FONT = "/System/Library/Fonts/HelveticaNeue.ttc"
OG_W, OG_H = 1200, 630
NAVY = (11, 29, 69)


def load_projects():
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    i = src.index("const W=[") + len("const W=")
    j = src.index("].map(p=>", i) + 1
    out = subprocess.run(["node", "-e", f"process.stdout.write(JSON.stringify({src[i:j]}))"],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def font(size, index=0):
    try:
        return ImageFont.truetype(FONT, size, index=index)
    except OSError:
        return ImageFont.load_default()


def og_image(p, dest):
    poster = ROOT / "media" / "p" / p["m"] / "poster.webp"
    if not poster.exists():
        raise FileNotFoundError(f"affiche manquante : {poster}")
    im = Image.open(poster).convert("RGB")
    scale = max(OG_W / im.width, OG_H / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left, top = (im.width - OG_W) // 2, (im.height - OG_H) // 2
    im = im.crop((left, top, left + OG_W, top + OG_H))
    shade = Image.new("L", (1, OG_H))
    for y in range(OG_H):
        bottom = 235 * max(0, (y - OG_H * 0.35) / (OG_H * 0.65)) ** 1.4
        top = 170 * max(0, 1 - y / (OG_H * 0.24))
        shade.putpixel((0, y), int(max(bottom, top)))
    im.paste(Image.new("RGB", (OG_W, OG_H), NAVY), (0, 0), shade.resize((OG_W, OG_H)))
    d = ImageDraw.Draw(im)
    d.text((64, OG_H - 150), p["t"], font=font(58, 1), fill="white")
    d.text((64, OG_H - 78), f"{p['cl']} · {p['y']}", font=font(26), fill=(200, 212, 240))
    d.text((64, 48), "MAMADOU MALLÉ — DIRECTEUR DE CRÉATION", font=font(22), fill="white")
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=78, optimize=True, progressive=True)


def stub(p):
    e = lambda v: html.escape(str(v), quote=True)
    t = p["t"]
    title = f"{t} · {p['cl']} — Mamadou Mallé"
    desc = p["idea"]
    page = f"{SITE}p/{p['m']}/"
    img = f"{SITE}media/og/{p['m']}.jpg"
    target = f"../../#{p['m']}"
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>{e(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(page)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Mamadou Mallé — Directeur de création">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(page)}">
<meta property="og:image" content="{e(img)}">
<meta property="og:image:width" content="{OG_W}">
<meta property="og:image:height" content="{OG_H}">
<meta name="twitter:card" content="summary_large_image">
<meta http-equiv="refresh" content="0;url={e(target)}">
<script>location.replace('../../'+location.search+'#{p['m']}')</script>
</head><body style="font-family:Helvetica Neue,Arial,sans-serif;background:#0a0a0a;color:#fff;padding:40px">
<p><a style="color:#fff" href="{e(target)}">{e(t)} — Mamadou Mallé</a></p>
</body></html>
"""


def sitemap(projects):
    urls = [SITE, SITE + "?lang=en"] + [f"{SITE}p/{p['m']}/" for p in projects]
    body = "\n".join(f"  <url><loc>{html.escape(u)}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'


def main():
    projects = load_projects()
    for p in projects:
        og_image(p, ROOT / "media" / "og" / f"{p['m']}.jpg")
        dest = ROOT / "p" / p["m"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(stub(p), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(sitemap(projects), encoding="utf-8")
    size = sum(f.stat().st_size for f in (ROOT / "media" / "og").glob("*.jpg")) // 1024
    print(f"{len(projects)} pages de partage, images d'aperçu {size} Ko, sitemap.xml")


if __name__ == "__main__":
    main()
