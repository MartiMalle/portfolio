"""Crée la version téléphone (-m, 720 px de large) de chaque image de galerie media/p/<projet>/g<n>.webp.
Les fichiers existants sont gardés : supprimez-les pour les refaire."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WIDTH, QUALITY = 720, 74


def main():
    made = 0
    for src in sorted(ROOT.glob('media/p/*/g*.webp')):
        if src.stem.endswith('-m'):
            continue
        dst = src.with_name(src.stem + '-m.webp')
        if dst.exists():
            continue
        with Image.open(src) as im:
            if im.width <= WIDTH:
                im.save(dst, 'WEBP', quality=QUALITY, method=6)
            else:
                im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS).save(dst, 'WEBP', quality=QUALITY, method=6)
        made += 1
    print(f'{made} vignettes créées')


if __name__ == '__main__':
    main()
