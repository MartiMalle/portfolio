"""Génère i18n/en.js (chargé par la page en anglais) à partir de i18n/en-source.py."""
import json, runpy, pathlib

HERE = pathlib.Path(__file__).parent
data = runpy.run_path(str(HERE / "en-source.py"))
payload = {"map": data["EN"], "rules": data["RULES"]}
js = "/* généré par i18n/build.py : ne pas modifier à la main */\nwindow.I18N_DATA=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
(HERE / "en.js").write_text(js, encoding="utf-8")
# version dans l'adresse du fichier : les navigateurs rechargent le dictionnaire dès qu'il change
import hashlib, re
page = HERE.parent / "index.html"
ver = hashlib.sha1(js.encode("utf-8")).hexdigest()[:8]
html, n = re.subn(r'i18n/en\.js(\?v=[0-9a-f]+)?"', f'i18n/en.js?v={ver}"', page.read_text(encoding="utf-8"))
if n != 1:
    raise SystemExit(f"index.html : lien vers i18n/en.js introuvable ({n})")
page.write_text(html, encoding="utf-8")
print(f"{len(payload['map'])} traductions, {len(js)//1024} Ko")
