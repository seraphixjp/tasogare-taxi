#!/usr/bin/env python3
"""黄昏タクシー: one game, two builds.

    python3 tools/build.py            # both
    python3 tools/build.py mobile     # dist/mobile only
    python3 tools/build.py steam      # dist/steam only

Needs Python 3.9+ and Pillow (pip install Pillow).

index.html at the top of the repository stays the one we play and work on (BUILD = 'web'),
and GitHub Pages keeps serving it. This script writes:

  dist/steam   everything, at full size. The phone-only smaller pictures (*_s) are left out.
  dist/mobile  the pictures that fill the screen made smaller (see SHRINK), and *_s put in
               place of the big ones they stand for.

Code only one build needs is wrapped in marks, and the other build drops it:

  JS / CSS:  /*@steam*/ ... /*@/steam*/      /*@mobile*/ ... /*@/mobile*/
  HTML:      <!--@steam--> ... <!--@/steam-->  <!--@mobile--> ... <!--@/mobile-->

`const BUILD = 'web';` becomes 'steam' or 'mobile'.

Pictures made smaller are kept in .build-cache, so only changed ones are done again.
"""
import hashlib, io, json, os, re, shutil, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_IMG = os.path.join(ROOT, 'img')
CACHE = os.path.join(ROOT, '.build-cache')
TOP_FILES = ['index.html', 'app.webmanifest', 'robots.txt', '.nojekyll']

# ---------- the mobile pictures ----------
# How much smaller (each side), and how they are stored again.
SCALE = 2 / 3
JPG_Q, WEBP_Q = 84, 82
# Only these are made smaller: pictures laid on in the shaders, read through their own 0..1
# coordinates, so their size in pixels does not matter to the code.
SHRINK = ('pk_', 'm_', 'atk9_', 'mf9_', 'gone_', 'plants2_', 'veh_', 'wk_', 'ridge', 'peak_',
          'rdoor_', 'php_', 'str_')
# Never: pictures the code cuts pieces out of by pixel (him_kan* by META.kan, plants_a/b for the
# faces), and the ones shown as they are on the pages of the menus.
KEEP = ('him_', 'plants_a', 'plants_b', 'ui_', 'icon_', 'ld_', 'logo_', 'odd_', 'kw_', 'mam', 'hands')
MIN_SIDE = 512   # smaller than this is left alone


def say(*a):
    print(*a, flush=True)


def read_meta(html):
    i = html.index('META = {') + len('META = ')
    meta, n = json.JSONDecoder().raw_decode(html[i:])
    return meta, i, i + n


def strip_marks(html, keep):
    drop = {'steam', 'mobile'} - {keep}
    for d in drop:
        html, n1 = re.subn(r'/\*@%s\*/.*?/\*@/%s\*/' % (d, d), '', html, flags=re.S)
        html, n2 = re.subn(r'<!--@%s-->.*?<!--@/%s-->' % (d, d), '', html, flags=re.S)
        if n1 + n2:
            say(f'  {keep}: dropped {n1 + n2} part(s) for {d}')
    for d in ('steam', 'mobile'):  # the marks themselves
        html = re.sub(r'/\*@/?%s\*/|<!--@/?%s-->' % (d, d), '', html)
    if re.search(r'@/?(steam|mobile)\*/|<!--@/?(steam|mobile)-->', html):
        raise SystemExit('a mark is left over: check that every @steam/@mobile has its end')
    a = "const BUILD = 'web';"
    if html.count(a) != 1:
        raise SystemExit("index.html must hold exactly one `const BUILD = 'web';`")
    return html.replace(a, f"const BUILD = '{keep}';")


def fresh_dir(d):
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, 'img'))


def link_or_copy(a, b):
    try:
        os.link(a, b)
    except OSError:
        shutil.copy2(a, b)


def shrink_bytes(data, ext):
    """One picture (JPEG or WebP bytes) made smaller."""
    im = Image.open(io.BytesIO(data))
    im.load()
    w, h = im.size
    if max(w, h) < MIN_SIDE:
        return data, (w, h), (w, h)
    nw, nh = max(1, round(w * SCALE)), max(1, round(h * SCALE))
    mode = 'RGBA' if im.mode in ('RGBA', 'LA', 'P') and ext == 'webp' else 'RGB'
    im = im.convert(mode).resize((nw, nh), Image.LANCZOS)
    out = io.BytesIO()
    if ext == 'webp':
        im.save(out, 'WEBP', quality=WEBP_Q, method=6)
    else:
        im.save(out, 'JPEG', quality=JPG_Q, optimize=True)
    new = out.getvalue()
    # never larger than it was
    return (new if len(new) < len(data) else data), (w, h), (nw, nh)


def cached(key, make):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, key)
    if os.path.exists(f):
        with open(f, 'rb') as fh:
            return fh.read()
    data = make()
    with open(f + '.tmp', 'wb') as fh:
        fh.write(data)
    os.replace(f + '.tmp', f)
    return data


def h(data):
    return hashlib.sha1(data).hexdigest()[:16]


def wants_shrink(name):
    return name.startswith(SHRINK) and not name.startswith(KEEP)


def build_mobile(html, meta, a, b):
    out = os.path.join(ROOT, 'dist', 'mobile')
    fresh_dir(out)
    small = set(meta.get('small', []))
    pk = meta.get('pk', {})
    before = after = 0
    tag = f'{SCALE:.4f}-{JPG_Q}-{WEBP_Q}'
    for f in sorted(os.listdir(SRC_IMG)):
        src = os.path.join(SRC_IMG, f)
        stem, ext = os.path.splitext(f)
        ext = ext[1:].lower()
        # the *_s pictures go out under the name of the big one they stand for
        if stem.endswith('_s') and stem[:-2] in small:
            continue
        if stem in small and os.path.exists(os.path.join(SRC_IMG, stem + '_s.' + ext)):
            src = os.path.join(SRC_IMG, stem + '_s.' + ext)
        with open(src, 'rb') as fh:
            data = fh.read()
        before += os.path.getsize(os.path.join(SRC_IMG, f))
        dst = os.path.join(out, 'img', f)
        if ext not in ('jpg', 'webp') or not wants_shrink(f):
            link_or_copy(src, dst)
            after += len(data)
            continue
        if f.startswith('pk_') and stem[3:] in pk:
            # four JPEGs one after another; each is made smaller, and their lengths are written anew
            L = pk[stem[3:]]
            parts, at = [], 0
            for n in L:
                parts.append(data[at:at + n])
                at += n
            if at != len(data) or not all(p[:2] == b'\xff\xd8' for p in parts):
                raise SystemExit(f'{f}: does not match META.pk')
            new = [cached(f'{h(p)}-{tag}.jpg', lambda p=p: shrink_bytes(p, 'jpg')[0]) for p in parts]
            pk[stem[3:]] = [len(p) for p in new]
            data = b''.join(new)
        else:
            data = cached(f'{h(data)}-{tag}.{ext}', lambda d=data: shrink_bytes(d, ext)[0])
        with open(dst, 'wb') as fh:
            fh.write(data)
        after += len(data)
    meta['pk'] = pk
    meta['small'] = []  # nothing to swap any more: the small ones are already in place
    page = html[:a] + json.dumps(meta, ensure_ascii=False, separators=(', ', ': ')) + html[b:]
    page = strip_marks(page, 'mobile')
    write_top(out, page)
    say(f'  mobile: img {before / 2**20:.1f} MB -> {after / 2**20:.1f} MB')


def build_steam(html):
    out = os.path.join(ROOT, 'dist', 'steam')
    fresh_dir(out)
    meta, _, _ = read_meta(html)
    small = set(meta.get('small', []))
    n = 0
    for f in sorted(os.listdir(SRC_IMG)):
        stem = os.path.splitext(f)[0]
        if stem.endswith('_s') and stem[:-2] in small:
            continue
        link_or_copy(os.path.join(SRC_IMG, f), os.path.join(out, 'img', f))
        n += os.path.getsize(os.path.join(SRC_IMG, f))
    write_top(out, strip_marks(html, 'steam'))
    say(f'  steam: img {n / 2**20:.1f} MB')


def write_top(out, page):
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(page)
    for f in TOP_FILES[1:]:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(out, f))


def main():
    which = sys.argv[1:] or ['steam', 'mobile']
    for w in which:
        if w not in ('steam', 'mobile'):
            raise SystemExit(f'unknown build: {w} (steam or mobile)')
    with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as fh:
        html = fh.read()
    for w in which:
        say(f'{w}:')
        if w == 'steam':
            build_steam(html)
        else:
            meta, a, b = read_meta(html)
            build_mobile(html, meta, a, b)


if __name__ == '__main__':
    main()
