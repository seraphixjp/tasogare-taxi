#!/usr/bin/env python3
"""黄昏タクシー: the words in other languages.

    python3 tools/i18n.py en          # gather the Japanese of index.html into lang/en.json, then write lang/en.js
    python3 tools/i18n.py en --stats  # how much is done

lang/en.json      {"日本語": "English", ...}. A new Japanese phrase comes in with "" (not yet done: it stays Japanese
                  in the game). Phrases no longer in the page are kept under "_gone", in case they come back.
lang/en.rules.js  the phrases that are put together while the game runs (days, fares, times, names...): a list of
                  [RegExp, (m, tr) => English]. Written by hand.
lang/en.js        what the page loads: both of the above. Made by this script; do not edit it.

The phrase is looked up whole, trimmed of the spaces at its ends, as the page puts it on the screen.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JP = re.compile(r'[\u3000-\u30ff\u3400-\u9fff\uff01-\uff60]')


# the one-character words that stand alone on screen (a settings tab, a button)
ONE = set('音客大高中低雨夜（）')


def gather(html):
    out = []
    seen = set()

    def add(t):
        t = t.strip()
        if t and JP.search(t) and t not in seen and len(t) < 600:
            seen.add(t)
            out.append(t)
    # page text between tags, and the attributes read aloud
    body = re.sub(r'<script\b.*?</script>|<style\b.*?</style>', ' ', html, flags=re.S)
    for m in re.finditer(r'>([^<>]+)<', body):
        add(m.group(1))
    for m in re.finditer(r'(?:aria-label|alt|title|label)="([^"]+)"', body):
        add(m.group(1))
    # strings in the scripts. A template's fixed pieces are gathered one by one; the whole goes to rules
    for sc in re.findall(r'<script\b[^>]*>(.*?)</script>', html, flags=re.S):
        sc = re.sub(r'/\*.*?\*/', ' ', sc, flags=re.S)
        for m in re.finditer(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`", sc):
            if m.group(3) is not None:
                for piece in re.split(r'\$\{(?:[^{}]|\{[^{}]*\})*\}', m.group(3)):
                    for part in re.split(r'<[^>]+>', piece):
                        add(part)
            else:
                v = m.group(1) if m.group(1) is not None else m.group(2)
                for part in re.split(r'<[^>]+>', v.replace("\\'", "'").replace('\\"', '"')):
                    add(part)
        # the quoted strings inside a template's ${...} (a ? '...' : '...') are not seen above: one more look for them alone
        for m in re.finditer(r"'((?:[^'\\\n]|\\.)*)'", sc):
            if '${' not in m.group(1):
                for part in re.split(r'<[^>]+>', m.group(1)):
                    add(part)
    return out


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    code = sys.argv[1]
    with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as fh:
        html = fh.read()
    jf = os.path.join(ROOT, 'lang', code + '.json')
    old = {}
    if os.path.exists(jf):
        with open(jf, encoding='utf-8') as fh:
            old = json.load(fh)
    gone = old.pop('_gone', {})
    found = gather(html)
    new = {}
    for t in found:
        new[t] = old.get(t, gone.get(t, ''))
    for t, v in old.items():
        if t not in new and v:
            gone[t] = v
    done = sum(1 for v in new.values() if v)
    if '--stats' in sys.argv:
        print(f'{code}: {done} / {len(new)} phrases ({sum(len(k) for k, v in new.items() if v)} / {sum(len(k) for k in new)} characters)')
        return
    data = dict(new)
    if gone:
        data['_gone'] = dict(sorted(gone.items()))
    os.makedirs(os.path.dirname(jf), exist_ok=True)
    with open(jf, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=0)
        fh.write('\n')
    rf = os.path.join(ROOT, 'lang', code + '.rules.js')
    rules = open(rf, encoding='utf-8').read().strip() if os.path.exists(rf) else '[]'
    # one character alone is mostly a piece of a drawn sign or a word cut in two (日目, 午後...): only the ones that are words on screen go in
    strings = {k.strip(): v for k, v in new.items() if v and (len(k.strip()) > 1 or k.strip() in ONE)}
    # a card puts each piece between ／ on its own line: each line can then be found by itself too
    for k, v in list(strings.items()):
        ks, vs = k.split('／'), v.split('／')
        if len(ks) > 1 and len(ks) == len(vs):
            for a, b in zip(ks, vs):
                if a.strip() and b.strip() and a.strip() not in strings:
                    strings[a.strip()] = b.strip()
    with open(os.path.join(ROOT, 'lang', code + '.js'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('/* made by tools/i18n.py from lang/%s.json and lang/%s.rules.js: do not edit */\n' % (code, code))
        fh.write('self.TT_DICT = {s: ' + json.dumps(strings, ensure_ascii=False, separators=(',', ':')) + ',\nr: ' + rules + '};\n')
    print(f'{code}: {done} / {len(new)} phrases done; wrote lang/{code}.json and lang/{code}.js')


if __name__ == '__main__':
    main()
