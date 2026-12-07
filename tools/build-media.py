#!/usr/bin/env python3
"""Prépare les médias web légers des projets à partir du dossier Portfolio.

Pour chaque projet : affiche WebP (+ version mobile), boucle muette courte,
film compressé 720p et images de galerie. Relancer sans risque : les fichiers
déjà produits sont gardés (supprimer media/p/<projet>/ pour les refaire).
Usage : python3 tools/build-media.py [projet ...]
"""
import os, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
SRC = Path.home() / 'Desktop/Portfolio'
OUT = Path(__file__).resolve().parent.parent / 'media/p'
FF = str(Path.home() / '.local/bin/ffmpeg')
POSTER_W, POSTER_MW, GAL_W = 1600, 800, 1400

FIT = "scale='min({w},iw)':'min({h},ih)':force_original_aspect_ratio=decrease,scale=trunc(iw/2)*2:trunc(ih/2)*2"


def run(args):
    r = subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y', *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-600:])


NAVY = (11, 29, 69)
KEY = 'Illustrations/Prez desin Mallé.key'


def kd(*names):
    """Chemins d'images rangées dans le Keynote « Prez desin Mallé » (dossier Data de l'archive)."""
    return [f'{KEY}#Data/{n}' for n in names]


def img(src):
    """Ouvre une image du dossier Portfolio, ou une image rangée dans un Keynote (« fichier.key#chemin »)."""
    if '#' not in src:
        return Image.open(SRC / src)
    arch, member = src.split('#', 1)
    import io, zipfile
    with zipfile.ZipFile(SRC / arch) as z:
        im = Image.open(io.BytesIO(z.read(member)))
        im.load()
    return im


def flat(im):
    """Image sans transparence : les zones transparentes prennent le bleu marine du site."""
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        bg = Image.new('RGB', im.size, NAVY)
        bg.paste(im, mask=im.getchannel('A'))
        return bg
    return im.convert('RGB')


def duo(a, b, w=POSTER_W, h=900, pad=60):
    """Deux images verticales côte à côte, centrées sur fond bleu marine (affiche 16:9)."""
    canvas = Image.new('RGB', (w, h), NAVY)
    ims = []
    for src in (a, b):
        im = img(src).convert('RGBA')
        im = im.crop(im.getchannel('A').getbbox())  # même hauteur visible pour les deux images
        th = h - 2 * pad
        ims.append(im.resize((round(im.width * th / im.height), th), Image.LANCZOS))
    gap = max(pad, (w - 2 * pad - sum(i.width for i in ims)) // 6)
    x = (w - sum(i.width for i in ims) - gap) // 2
    for im in ims:
        canvas.paste(im, (x, pad), im)
        x += im.width + gap
    return canvas


def webp(im, dst, width, q=76):
    im = flat(im)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(dst, 'WEBP', quality=q, method=6)


def poster(dst_dir, im):
    webp(im, dst_dir / 'poster.webp', POSTER_W)
    webp(im, dst_dir / 'poster-m.webp', POSTER_MW, 72)


def frame(src, t):
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        tmp = f.name
    run(['-ss', str(t), '-i', str(src), '-frames:v', '1', tmp])
    im = Image.open(tmp)
    im.load()
    os.unlink(tmp)
    return im


def film(src, dst, ss=0, t=None, w=1280, h=720, crf=30):
    a = ['-ss', str(ss)] + (['-t', str(t)] if t else []) + ['-i', str(src),
         '-vf', FIT.format(w=w, h=h), '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf),
         '-maxrate', '1600k', '-bufsize', '3200k', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
         '-c:a', 'aac', '-b:a', '96k', '-ac', '2', '-movflags', '+faststart', str(dst)]
    run(a)


def loop(src, dst, ss, t=6, w=960, h=540):
    run(['-ss', str(ss), '-t', str(t), '-i', str(src), '-an', '-vf', FIT.format(w=w, h=h) + ',fps=25',
         '-c:v', 'libx264', '-preset', 'slow', '-crf', '31', '-maxrate', '900k', '-bufsize', '1800k',
         '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dst)])


def montage(parts, dst, w=1280, h=720, crf=30):
    """parts: [(source, début, durée)] mis bout à bout en 16:9, avec un fondu son court."""
    with tempfile.TemporaryDirectory() as td:
        lst = []
        for i, (s, ss, t) in enumerate(parts):
            p = Path(td) / f'{i}.mp4'
            vf = (f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,"
                  f"setsar=1,fps=25,fade=t=in:st=0:d=0.25,fade=t=out:st={t - 0.25}:d=0.25")
            af = f"aresample=48000,aformat=channel_layouts=stereo,afade=t=in:st=0:d=0.2,afade=t=out:st={t - 0.3}:d=0.3"
            run(['-ss', str(ss), '-t', str(t), '-i', str(SRC / s), '-f', 'lavfi', '-t', str(t), '-i',
                 'anullsrc=r=48000:cl=stereo', '-filter_complex', f'[0:v]{vf}[v];[0:a]{af}[a]', '-map', '[v]', '-map', '[a]',
                 '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', str(p)]) \
                if has_audio(SRC / s) else \
                run(['-ss', str(ss), '-t', str(t), '-i', str(SRC / s), '-f', 'lavfi', '-t', str(t), '-i',
                     'anullsrc=r=48000:cl=stereo', '-vf', vf, '-map', '0:v:0', '-map', '1:a', '-c:v', 'libx264',
                     '-preset', 'veryfast', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-shortest', str(p)])
            lst.append(f"file '{p}'")
        (Path(td) / 'l.txt').write_text('\n'.join(lst))
        run(['-f', 'concat', '-safe', '0', '-i', str(Path(td) / 'l.txt'), '-c:v', 'libx264', '-preset', 'slow',
             '-crf', str(crf), '-maxrate', '1800k', '-bufsize', '3600k', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
             '-b:a', '112k', '-movflags', '+faststart', str(dst)])


def has_audio(src):
    r = subprocess.run([FF.replace('ffmpeg', 'ffprobe'), '-v', 'error', '-select_streams', 'a', '-show_entries',
                        'stream=index', '-of', 'csv=p=0', str(src)], capture_output=True, text=True)
    return bool(r.stdout.strip())


# ---------- projets ----------
F = 'Film & live action/'
A = 'Animation 2D/'
J = 'Jumeaux numériques/'
G = 'Graphisme/'
B = 'Book/AU/'
P = {
    'omea': dict(film=(F + 'JOURNAL OMEA 2eme EDITION MADAGASCAR version courte 29 03 26.mp4', 0, 70), loop=('3D & CGI/JOURNAL OMEA Concept Globe.m4v', 0, 5),
                 poster=('i', 'Espaces/Plateau 3 OMEA Hight Tech A.jpg'),
                 gal=['Espaces/Plateau 3 OMEA Hight Tech A.jpg', 'Espaces/Plateau 2 AFRO OMEA.jpg', 'Espaces/Plateau 1 OMEA minimaliste B.jpg', 'Espaces/Plateau OMEA NEWS.png', 'Espaces/Plateau 3 Hight Tech OMEA B.jpg'],
                 galv=[('3D & CGI/Jingle Intro.mp4', 3), ('3D & CGI/JOURNAL OMEA Concept Loupe.m4v', 3)]),
    'temoins': dict(film=(F + 'spot testimonial Fatoumata valid.mp4', 0, None), loop=(F + 'spot testimonial Bouba valid.mp4', 4),
                    poster=('v', F + 'spot testimonial Fatoumata valid.mp4', 30),
                    galv=[(F + 'spot testimonial Bouba valid.mp4', 33), (F + 'spot testimonial Djouma valid.mp4', 6), (F + 'spot testimonial Nabintou valid.mp4', 36), (F + 'spot testimonial Fatoumata valid.mp4', 14)]),
    'reseau': dict(film=(F + 'Film couverture réseau.mp4', 0, None), loop=(F + 'Film couverture réseau.mp4', 2), poster=('v', F + 'Film couverture réseau.mp4', 3)),
    'ambassadeur': dict(poster=('i', G + 'OGC I Signature Ambassadeur Orange Brand SAIFOND Photo Call 4x2 VAL.png'),
                        gal=['Capture d’écran 2026-12-06 à 23.40.20.png', G + 'OGC I Orange ambassadeur Guirassy écran 68cmx120cm3.jpg', 'Capture d’écran 2026-12-06 à 23.44.10.png', G + 'P2.png', G + 'col 1.png', 'Capture d’écran 2026-12-06 à 23.41.51.png']),
    'orange-est-la': dict(poster=('i', 'Book/jpg/OGC I PROMO HAJJ I 4x3 .jpg'),
                          gal=['Capture d’écran 2026-12-07 à 00.02.11.png', G + 'OGC I REFONTE CHOCO I Digital 1080x1920.png', G + 'OGC I REFONTE CHOCO I Digital 1080x19202.png', G + 'OGC I REFONTE CHOCO I Digital 1080x19203.png', 'Book/jpg/OGC I OFFRE DEPLIANT A5 .jpg', 'Capture d’écran 2026-12-07 à 00.01.39.png']),
    'om-anim': dict(montage=[(A + 'Spot Refonte Pass Nuit 25 09 26.mp4', 1, 12), (A + 'Paiement marchand Djoula 26 08 25.m4v', 2, 6),
                             (A + 'Parrainage Max it O1 12 25.m4v', 8, 6), (A + 'Nouveaux Pass Internet 24 09 25.m4v', 3, 6), (A + 'Spot TV MEGAWIN 2025.m4v', 6, 6),
                             (A + 'Spot Offres Pro OM.m4v', 5, 6), (A + "Tombola Fin d'Année.m4v", 2, 6)],
                    loop=(A + 'Spot Refonte Pass Nuit 25 09 26.mp4', 1), poster=('v', A + 'Spot Refonte Pass Nuit 25 09 26.mp4', 3),
                    galv=[(A + 'Nouveaux Pass Internet 24 09 25.m4v', 3), (A + 'Paiement marchand Djoula 26 08 25.m4v', 8), (A + 'Spot TV MEGAWIN 2025.m4v', 10), (A + 'Parrainage Max it O1 12 25.m4v', 20)]),
    'siege': dict(poster=('i', 'Espaces/Branding Siège Orange Guinnée/IMG_0372.png'),
                  gal=['Espaces/Branding Siège Orange Guinnée/IMG_0373.png', 'Espaces/Branding Siège Orange Guinnée/IMG_0388.png', 'Espaces/Branding Siège Orange Guinnée/IMG_0390.png', 'Espaces/Branding Siège Orange Guinnée/IMG_3264.png',
                       'Espaces/Interieur 2.png', 'Espaces/Interieur 6.png', '3D & CGI/Facade B.png', '3D & CGI/Face bonne.png']),
    'yeli': dict(film=(J + 'Jumeaux numériques Yéli vr.MP4', 0, 62, 540, 960), loop=(J + 'RPReplay_Final1697541244.mov', 20),
                 poster=('v', J + 'RPReplay_Final1697541244.mov', 95),
                 galv=[(J + 'RPReplay_Final1697541525.mov', 20), (J + 'RPReplay_Final1654297305.mov', 30), (J + 'RPReplay_Final1654295314.mov', 40), (J + 'RPReplay_Final1697541874.mov', 30)]),
    'casablanca': dict(film=(F + 'Spot Resto Casablanca.mp4', 0, None), loop=('3D & CGI/Anim LOGO Casa 1.mp4', 0, 6), poster=('v', F + 'Spot Resto Casablanca.mp4', 18)),
    'coyah': dict(film=(F + 'Spot TV Coyah 26 06 19.mp4', 0, None), loop=(F + 'Spot TV Coyah 26 06 19.mp4', 1), poster=('v', F + 'Spot TV Coyah 26 06 19.mp4', 22)),
    'sgg': dict(film=(F + 'SGG FInal PAD.mov', 0, None), loop=(F + 'SGG FInal PAD.mov', 18), poster=('v', F + 'SGG FInal PAD.mov', 20)),
    'danastrol': dict(film=(A + 'Spot DANASTROL.mp4', 0, None), loop=(A + 'Spot DANASTROL.mp4', 10), poster=('v', A + 'Spot DANASTROL.mp4', 20)),
    'bibichic': dict(film=(F + 'eef26175-3b81-4de8-8834-071dfe458e21.mp4', 0, None, 540, 960), poster=('v', F + 'eef26175-3b81-4de8-8834-071dfe458e21.mp4', 30),
                     galv=[(F + '2937fa2b-f8d3-4006-bb7b-d983007d8b8c.mp4', 1), (F + '2937fa2b-f8d3-4006-bb7b-d983007d8b8c.mp4', 14), (F + 'eef26175-3b81-4de8-8834-071dfe458e21.mp4', 2)]),
    'guimi': dict(poster=('i', G + "branding Guimi d'or/Free_Sign_Mockup.png"),
                  gal=[G + "branding Guimi d'or/1.png", G + "branding Guimi d'or/MockUp.png", G + "branding Guimi d'or/Bag_Mockup_v02.png", G + "branding Guimi d'or/Cap_Mockup_v02.png", G + "branding Guimi d'or/Two_Mugs_on_Blue_Background_Mockup.png", G + "branding Guimi d'or/Free_Shopping_Bag_Mockup_4.png"]),
    'packaging': dict(poster=('i', G + 'Viande Sechee2.jpg'), gal=[G + 'Viande Sechee3.jpg', G + 'Viande Sechee4.jpg', G + 'LOGO YADI VALIDE Contour_Plan de travail 1.png']),
    'aod': dict(poster=('i', 'Espaces/Déco Cabinet AOD Avocats/nano-banana-1772899394227.png'),
                gal=['Espaces/Déco Cabinet AOD Avocats/nano-banana-1772898423723.png', 'Espaces/Déco Cabinet AOD Avocats/nano-banana-1772900027440.png', 'Espaces/Déco Cabinet AOD Avocats/nano-banana-1772899898218.png', 'Espaces/Déco Cabinet AOD Avocats/nano-banana-1772900185350.png']),
    'boutiques': dict(poster=('i', 'Espaces/Capture d’écran 2021-09-27 à 22.00.12.png'),
                      gal=['Espaces/Capture d’écran 2021-10-03 à 20.34.29.png', 'Espaces/Capture d’écran 2021-09-12 à 22.34.29.png', 'Espaces/Capture d’écran 2021-10-02 à 23.18.32.png', 'Espaces/Capture d’écran 2021-01-03 à 16.30.25.png']),
    'memisa': dict(poster=('i', 'Illustrations/PAD MEMISA FMG/Im 1 copie.jpg'),
                   gal=[f'Illustrations/PAD MEMISA FMG/im {n} copie.jpg' for n in range(2, 20)]),  # les 18 autres planches de la BD
    'bd-sensib': dict(poster=('duo', *kd('IMG_5177-10903.jpeg', 'IMG_5181-10870.jpeg')),
                      gal=kd('IMG_5177-10903.jpeg', 'IMG_5178-10896.jpeg', 'IMG_5179-10881.jpeg', 'IMG_5180-10875.jpeg',
                             'IMG_5181-10870.jpeg', 'IMG_5176-10908.jpeg')),
    'ill-realistes': dict(poster=('i', *kd('IMG_5146-10644.jpeg')),
                          gal=kd('IMG_5146-10644.jpeg', 'IMG_5148-10669.jpeg', 'IMG_5149-10653.jpeg', 'IMG_5141-10617.jpeg',
                                 'IMG_5142-10612.jpeg', 'IMG_5143-10622.jpeg', 'IMG_5145-10845.jpeg', 'IMG_5151-10953.jpeg',
                                 'IMG_5150-10678.jpeg', 'IMG_5159-10688.jpeg', 'IMG_5167-10706.jpeg', 'IMG_5168-10701.jpeg',
                                 'IMG_5166-10739.jpeg', 'IMG_5160-10785.jpeg', 'IMG_5161-10795.jpeg', 'IMG_5162-10816.jpeg',
                                 'IMG_5165-10717.jpeg', 'IMG_5170-10747.jpeg', 'IMG_5169-10696.jpeg', 'IMG_5163-10830.jpeg',
                                 'IMG_5164-10823.jpeg')),
    'personnages': dict(poster=('duo', *kd('IMG_5156-10936.jpeg', 'IMG_5158-10925.jpeg')),
                        gal=kd('IMG_5156-10936.jpeg', 'IMG_5158-10925.jpeg', 'IMG_5144-10853.jpeg', 'IMG_5152-10975.jpeg',
                               'IMG_5153-11003.jpeg', 'IMG_5154-10968.jpeg', 'IMG_5155-10983.jpeg', 'IMG_5173-10773.jpeg',
                               'IMG_5174-10764.jpeg', 'IMG_5175-10756.jpeg')),
    'caricatures': dict(poster=('duo', 'Illustrations/Caricature 2D.png', 'Illustrations/Caricature 3D.png'),
                        gal=['Illustrations/Caricature 2D.png', 'Illustrations/Caricature 3D.png']),
    'mali': dict(poster=('v', B + 'Total excellium long version finale (1280 x 720)-MPEG-4 .mp4', 20.6),
                 montage=[(B + 'Total excellium long version finale (1280 x 720)-MPEG-4 .mp4', 18, 5), (B + 'Anim Générique Orange Awards.mov', 1, 5),
                          (B + 'Bilboard Afrobasket 2011 (version ORTM).mov', 7, 5), (B + 'Samsung Galaxy Note 3 fr.mov', 8, 5),
                          (B + 'GENERIQUE TNT SAT AFRICA HD2.mp4', 4, 5), (B + 'UNHCR fr.mov', 30, 5)],
                 galv=[(B + 'Anim Générique Orange Awards.mov', 3), (B + 'Bilboard Afrobasket 2011 (version ORTM).mov', 9.8), (B + 'GENERIQUE TNT SAT AFRICA HD2.mp4', 6)]),
}

SHOWREEL = [(F + 'Spot Resto Casablanca.mp4', 40, 4), (A + 'Spot Refonte Pass Nuit 25 09 26.mp4', 1, 3.5), ('3D & CGI/Jingle Intro.mp4', 0.5, 4),
            (F + 'SGG FInal PAD.mov', 40, 4), (F + 'Spot Resto Casablanca.mp4', 14, 3.5), (A + 'Spot DANASTROL.mp4', 10, 3.5),
            (F + 'spot testimonial Bouba valid.mp4', 4, 3.5), (J + 'RPReplay_Final1697541244.mov', 20, 3.5), (F + 'SGG FInal PAD.mov', 18, 3.5),
            (A + 'Spot Offres Pro OM.m4v', 5, 3.5), (F + 'Spot TV Coyah 26 06 19.mp4', 1, 3.5), ('3D & CGI/JOURNAL OMEA Concept Globe.m4v', 0, 3.5),
            (F + 'Film couverture réseau.mp4', 2, 3.5), (F + 'spot testimonial Djouma valid.mp4', 6, 3.5), (A + 'Spot TV MEGAWIN 2025.m4v', 6, 3.5),
            ('3D & CGI/Anim LOGO Casa 1.mp4', 0, 4), (F + 'spot testimonial Fatoumata valid.mp4', 30, 4), ('3D & CGI/FINAL COMP.mp4', 4, 5)]


MUSIC = 'Showreel/Showeel  2D et 3D M Agency 2021.mp4'  # musique du réel 2D et 3D M Agency, posée sous le showreel


def duration(src):
    r = subprocess.run([FF.replace('ffmpeg', 'ffprobe'), '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(src)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def score(video, music, fade_out=2.5):
    """Remplace le son de la vidéo par le début de la musique, avec fondus et volume harmonisé."""
    t = duration(video)
    tmp = video.with_suffix('.tmp.mp4')
    run(['-i', str(video), '-t', str(t), '-i', str(music), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
         '-af', f'afade=t=in:st=0:d=0.3,afade=t=out:st={t - fade_out:.2f}:d={fade_out},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000',
         '-c:a', 'aac', '-b:a', '128k', '-ac', '2', '-shortest', '-movflags', '+faststart', str(tmp)])
    tmp.replace(video)


def build(name, spec):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    if 'poster' in spec and not (d / 'poster.webp').exists():
        kind, src, *t = spec['poster']
        im = frame(SRC / src, t[0]) if kind == 'v' else duo(src, t[0]) if kind == 'duo' else img(src)
        poster(d, im)
    if 'film' in spec and not (d / 'film.mp4').exists():
        src, ss, t, *wh = spec['film']
        film(SRC / src, d / 'film.mp4', ss, t, *(wh or [1280, 720]))
    if 'film' in spec and len(spec['film']) > 3 and not (d / 'fposter.webp').exists():  # film vertical : affiche verticale
        webp(frame(d / 'film.mp4', 3), d / 'fposter.webp', 960, 74)
    if 'montage' in spec and not (d / 'film.mp4').exists():
        montage(spec['montage'], d / 'film.mp4')
    if 'loop' in spec and not (d / 'loop.mp4').exists():
        src, ss, *t = spec['loop']
        loop(SRC / src, d / 'loop.mp4', ss, *(t or [6]))
    n = 0
    for src in spec.get('gal', []):
        n += 1
        if not (d / f'g{n}.webp').exists():
            webp(img(src), d / f'g{n}.webp', GAL_W)
    for src, t in spec.get('galv', []):
        n += 1
        if not (d / f'g{n}.webp').exists():
            webp(frame(SRC / src, t), d / f'g{n}.webp', GAL_W)
    print(f'ok {name}: ' + ' '.join(f'{p.name}={p.stat().st_size // 1024}K' for p in sorted(d.iterdir())), flush=True)


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or [*P, 'showreel']
    for nm in names:
        try:
            if nm == 'showreel':
                d = OUT / 'showreel'
                d.mkdir(parents=True, exist_ok=True)
                if not (d / 'film.mp4').exists():
                    montage(SHOWREEL, d / 'film.mp4')
                    score(d / 'film.mp4', SRC / MUSIC)
                elif '--musique' in sys.argv:
                    score(d / 'film.mp4', SRC / MUSIC)
                if not (d / 'loop.mp4').exists():
                    loop(d / 'film.mp4', d / 'loop.mp4', 0, 22)
                if not (d / 'poster.webp').exists():
                    poster(d, frame(d / 'film.mp4', 9))
                print('ok showreel: ' + ' '.join(f'{p.name}={p.stat().st_size // 1024}K' for p in sorted(d.iterdir())), flush=True)
            else:
                build(nm, P[nm])
        except Exception as e:  # on continue avec les autres projets, l'erreur est affichée
            print(f'ERREUR {nm}: {e}', flush=True)
