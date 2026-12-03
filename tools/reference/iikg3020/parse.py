import re, html, json, sys
from PIL import Image

LINE_RE = re.compile(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', re.S)
SKIP = re.compile(r'^(Utskrift / PDF|IIKG3020 Høst \d+|\d+/\d+|Maks poeng: \d+)$')


def green_marks(png):
    im = Image.open(png).convert('RGB')
    w, h = im.size
    px = im.load()
    rows = {}
    for y in range(h):
        for x in range(int(w * 0.6), w):
            r, g, b = px[x, y]
            if g > r + 50 and g > b + 50:
                rows.setdefault(y, 0)
                rows[y] += 1
    # cluster rows
    ys = sorted(rows)
    clusters, cur = [], []
    for y in ys:
        if cur and y - cur[-1] > 3:
            clusters.append(cur); cur = []
        cur.append(y)
    if cur: clusters.append(cur)
    return [(c[0] + c[-1]) / 2 for c in clusters if len(c) >= 4]


def parse(tag, bbox, pngprefix, npages):
    pages = open(bbox, encoding='utf-8').read().split('<page ')[1:]
    stream = []  # (page, x, y0, y1, text)
    marks = []
    for pi, p in enumerate(pages):
        for m in LINE_RE.finditer(p):
            words = re.findall(r'>([^<]*)</word>', m.group(5))
            txt = html.unescape(' '.join(words)).strip()
            if not txt or SKIP.match(txt):
                continue
            stream.append([pi, float(m.group(1)), float(m.group(2)), float(m.group(4)), txt])
        width = len(str(npages))
        png = f'{pngprefix}-{str(pi + 1).zfill(width)}.png'
        for cy in green_marks(png):
            marks.append((pi, cy))

    qs = []
    q = None
    state = None
    for i, (pi, x, y0, y1, txt) in enumerate(stream):
        mnum = re.match(r'^(\d{1,2})(?:\s+(.*))?$', txt)
        if x < 45 and mnum:
            q = {'num': int(mnum.group(1)), 'q': [], 'opts': [], 'lines': []}
            qs.append(q)
            state = 'q'
            if mnum.group(2):
                q['q'].append(mnum.group(2))
            continue
        if q is None:
            continue
        if txt.startswith('Select one alternative'):
            state = 'o'; last = None
            continue
        if state == 'q':
            if re.match(r'^H\d\d Question \d+$', txt):
                continue
            q['q'].append(txt)
        elif state == 'o':
            if x < 70:  # stray text outside options
                q.setdefault('after', []).append(txt)
                continue
            if last is not None and last[0] == pi and y0 - last[1] < 22:
                q['opts'][-1] += ' ' + txt
                q['lines'][-1][2] = y1
            else:
                q['opts'].append(txt)
                q['lines'].append([pi, y0, y1])
            last = (pi, y0, y1)

    # assign marks
    for q in qs:
        q['ans'] = []
    for (pi, cy) in marks:
        best = None
        for qi, q in enumerate(qs):
            for oi, (lp, a, b) in enumerate(q['lines']):
                if lp != pi:
                    continue
                d = 0 if a - 4 <= cy <= b + 4 else min(abs(cy - a), abs(cy - b))
                if best is None or d < best[0]:
                    best = (d, qi, oi)
        if best and best[0] < 10:
            qs[best[1]]['ans'].append(best[2])
        else:
            print('UNMATCHED mark', tag, pi, cy, best, file=sys.stderr)
    out = []
    for q in qs:
        out.append({'id': f'{tag}-{q["num"]}', 'exam': tag, 'num': q['num'],
                    'question': ' '.join(q['q']), 'options': q['opts'], 'answer': q['ans'],
                    'extra': q.get('after')})
    return out


if __name__ == '__main__':
    allq = []
    for tag, n in [('H23', 24), ('H24', 10), ('H25', 14)]:
        y = tag[1:]
        allq += parse(tag, f'h{y}.bbox.html', f'h{y}', n)
    json.dump(allq, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for q in allq:
        flag = '' if len(q['answer']) == 1 and len(q['options']) >= 2 else '  <<< CHECK'
        print(q['id'], len(q['options']), q['answer'], q['question'][:70], flag, ('EXTRA:' + str(q['extra'])) if q['extra'] else '')
