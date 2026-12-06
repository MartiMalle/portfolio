"""Génère i18n/en.js (chargé par la page en anglais) à partir de i18n/en-source.py."""
import json, runpy, pathlib

HERE = pathlib.Path(__file__).parent
data = runpy.run_path(str(HERE / "en-source.py"))
payload = {"map": data["EN"], "rules": data["RULES"]}
js = "/* généré par i18n/build.py : ne pas modifier à la main */\nwindow.I18N_DATA=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
(HERE / "en.js").write_text(js, encoding="utf-8")
print(f"{len(payload['map'])} traductions, {len(js)//1024} Ko")
