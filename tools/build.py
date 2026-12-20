#!/usr/bin/env python3
"""黄昏タクシー: one game, two builds.

    python3 tools/build.py            # both
    python3 tools/build.py mobile     # dist/mobile only
    python3 tools/build.py steam      # dist/steam only

Needs Python 3.9+ and Pillow (pip install Pillow).

index.html at the top of the repository stays the one we play and work on (BUILD = 'web'),
and GitHub Pages keeps serving it. This script writes:

  dist/steam   everything, at full size. The phone-only smaller pictures (*_s) are left out.
               It runs with no network: three.js and the fonts are fetched once (into
               .build-cache) and put inside, in vendor/ and fonts/.
  dist/mobile  the pictures that fill the screen made smaller (see SHRINK), and *_s put in
               place of the big ones they stand for.

Code only one build needs is wrapped in marks, and the other build drops it:

  JS / CSS:  /*@steam*/ ... /*@/steam*/      /*@mobile*/ ... /*@/mobile*/
  HTML:      <!--@steam--> ... <!--@/steam-->  <!--@mobile--> ... <!--@/mobile-->

`const BUILD = 'web';` becomes 'steam' or 'mobile'.

Pictures made smaller are kept in .build-cache, so only changed ones are done again.
"""
import hashlib, io, json, os, re, shutil, sys, tarfile, urllib.request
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


UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def fetch(url):
    key = hashlib.sha1(url.encode()).hexdigest()[:20]
    f = os.path.join(CACHE, 'net', key)
    if os.path.exists(f):
        with open(f, 'rb') as fh:
            return fh.read()
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'wb') as fh:
        fh.write(data)
    return data


def vendor_three(html, out):
    m = re.search(r'"three":"https://cdn\.jsdelivr\.net/npm/three@([0-9.]+)/build/three\.module\.js"', html)
    if not m:
        raise SystemExit('the importmap for three.js was not found')
    ver = m.group(1)
    tgz = fetch(f'https://registry.npmjs.org/three/-/three-{ver}.tgz')
    with tarfile.open(fileobj=io.BytesIO(tgz)) as t:
        js = t.extractfile('package/build/three.module.js').read()
        lic = t.extractfile('package/LICENSE').read()
    os.makedirs(os.path.join(out, 'vendor'), exist_ok=True)
    with open(os.path.join(out, 'vendor', 'three.module.js'), 'wb') as fh:
        fh.write(js)
    with open(os.path.join(out, 'vendor', 'three.LICENSE.txt'), 'wb') as fh:
        fh.write(lic)
    say(f'  steam: three.js {ver} inside')
    return html.replace(m.group(0), '"three":"./vendor/three.module.js"')


def vendor_fonts(html, out):
    m = re.search(r'<link href="(https://fonts\.googleapis\.com/css2\?[^"]+)" rel="stylesheet">', html)
    if not m:
        return html
    css = fetch(m.group(1).replace('&amp;', '&')).decode()
    os.makedirs(os.path.join(out, 'fonts'), exist_ok=True)
    n = size = 0

    def local(u):
        nonlocal n, size
        data = fetch(u.group(1))
        name = hashlib.sha1(u.group(1).encode()).hexdigest()[:16] + '.woff2'
        with open(os.path.join(out, 'fonts', name), 'wb') as fh:
            fh.write(data)
        n += 1
        size += len(data)
        return f'url(./{name})'
    # only the pieces whose characters the game writes somewhere (Google splits each font by unicode-range)
    used = {ord(c) for c in html}
    lang = os.path.join(ROOT, 'lang')
    for f in (os.listdir(lang) if os.path.isdir(lang) else []):
        if f.endswith('.js'):
            with open(os.path.join(lang, f), encoding='utf-8') as fh:
                used |= {ord(c) for c in fh.read()}

    def needed(block):
        r = re.search(r'unicode-range:\s*([^;]+);', block)
        if not r:
            return True
        for part in r.group(1).split(','):
            part = part.strip()[2:]
            lo, _, hi = part.partition('-')
            lo, hi = int(lo.replace('?', '0'), 16), int((hi or lo).replace('?', 'F'), 16)
            if any(lo <= c <= hi for c in used):
                return True
        return False
    blocks = re.findall(r'(?:/\*[^*]*\*/\s*)?@font-face\s*\{[^}]*\}', css)
    css = '\n'.join(b for b in blocks if needed(b))
    css = re.sub(r'url\((https://fonts\.gstatic\.com/[^)]+)\)', local, css)
    with open(os.path.join(out, 'fonts', 'fonts.css'), 'w', encoding='utf-8') as fh:
        fh.write(css)
    # the Open Font License goes with the fonts
    lic = []
    for fam in sorted(set(re.findall(r"font-family:\s*'([^']+)'", css))):
        d = re.sub(r'[^a-z0-9]', '', fam.lower())
        lic.append(f'===== {fam} =====\n' + fetch(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{d}/OFL.txt').decode())
    with open(os.path.join(out, 'fonts', 'LICENSE.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n\n'.join(lic))
    html = html.replace(m.group(0), '<link href="fonts/fonts.css" rel="stylesheet">')
    html = re.sub(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">\n?', '', html)
    say(f'  steam: fonts inside ({n} files, {size / 2**20:.1f} MB; SIL Open Font License)')
    return html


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
    page = vendor_fonts(vendor_three(strip_marks(html, 'steam'), out), out)
    page = re.sub(r'<title>[^<]*</title>', '<title>黄昏タクシー</title>', page, count=1)  # the window's name on the PC
    if re.search(r'<(script|link)[^>]+https?://', page):
        raise SystemExit('steam: something is still read from the network')
    write_top(out, page)
    say(f'  steam: img {n / 2**20:.1f} MB')


def write_top(out, page):
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(page)
    for f in TOP_FILES[1:]:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(out, f))
    # the translations: only what the page loads (lang/xx.js), not the sources they are made from
    lang = os.path.join(ROOT, 'lang')
    if os.path.isdir(lang):
        os.makedirs(os.path.join(out, 'lang'), exist_ok=True)
        for f in sorted(os.listdir(lang)):
            if f.endswith('.js') and not f.endswith('.rules.js'):
                shutil.copy2(os.path.join(lang, f), os.path.join(out, 'lang', f))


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
