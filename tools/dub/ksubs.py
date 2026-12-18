#!/usr/bin/env python3
"""Korean subtitles for Felicia's Tales.

  ksubs.py v2ko N...   writes subs/tNN/<V>/ko.vtt for every existing video language V (Korean text on that video)
  ksubs.py ko2all N... writes subs/tNN/ko/<L>.vtt for the Korean video (every subtitle language on it)

Narration: the Korean script (ko/txt/tNN_ko.txt) has one cue per cue of subs/tNN/en/en.vtt.
 * On a video V, the English subtitle V/en.vtt is the same English text cut differently; the Korean cues are placed by
   character position in that English text (linear inside each V cue).
 * On the Korean video, times of the English video are carried over cue by cue (en/en.vtt cue i <-> ko cue i).
Song: English lyric line k <-> Korean lyric line k (lyrics/src/tNN-ko.txt has the English song's line count).
"""
import json, os, re, sys, unicodedata
sys.path.insert(0, '/home/claude/ko')
from vtt import read
from kotxt import read as kread

M = '/home/claude/media'
S = f'{M}/site/tales/subs'
VIDEO_LANGS = ['en', 'es', 'pt', 'hi', 'fr', 'it', 'de', 'zh']
SUB_LANGS = ['en', 'es', 'pt', 'hi', 'fr', 'it', 'de', 'zh', 'ta', 'vi', 'dz', 'ko']
SLUGS = None


def norm(s):
    return ''.join(ch for ch in unicodedata.normalize('NFKC', s).lower() if ch.isalnum())


def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f'{h:02d}:{m:02d}:{s:06.3f}'


def write(path, cues):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('WEBVTT\n\n')
        for a, b, t in cues:
            if b - a < 0.3: b = a + 0.3
            f.write(f'{ts(a)} --> {ts(b)}\n{t}\n\n')


def ko_cues(n):
    return [c for p in kread(f'/home/claude/ko/txt/t{n:02d}_ko.txt') for c in p['cues']]


def is_song(c):
    return c[2].startswith('♪')


def split(cues):
    from songstart import song_start
    try: s0 = song_start(cues)
    except ValueError: return cues, []
    return [c for c in cues if c[0] < s0 and not is_song(c)], [c for c in cues if c[0] >= s0 or is_song(c)]


def sung(path):
    return [l.strip() for l in open(path, encoding='utf-8') if l.strip() and not l.strip().startswith('[')]


def titles():
    return json.load(open(f'{M}/lyrics/src/titles.json', encoding='utf-8'))


def en_song_lines(n):
    """The English song's lines, in order, as they are sung (from the timed lyrics of the English song)."""
    en = read(f'{S}/t{n:02d}/en/en.vtt')
    want = set()
    for c in split(en)[1]:
            for x in c[2].split('\n'): want.add(norm(x.replace('♪', '')))
    best, score = None, 0
    for f in sorted(os.listdir(f'{M}/lyrics')):
        if f.endswith('.json') and not f.startswith('t'):
            lines = [x[2] for x in json.load(open(f'{M}/lyrics/{f}', encoding='utf-8'))]
            sc = len(want & {norm(x) for x in lines})
            if sc > score: best, score = lines, sc
    if best and score >= 3:
        return best
    nk = len(ko_song_lines(n))
    for V in VIDEO_LANGS:
        lines = []
        for c in split(read(f'{S}/t{n:02d}/{V}/en.vtt'))[1]:
            if True:
                xs = [x.replace('♪', '').strip() for x in c[2].split('\n')]
                if xs[0][:1] in '“"«„《': continue
                lines += xs
        if len(lines) == nk:
            return lines
    raise SystemExit(f'no English lyrics file for tale {n}')


def ko_song_lines(n):
    return sung(f'{M}/lyrics/src/t{n:02d}-ko.txt')


def song_map(n):
    """normalised English sung line -> Korean line (by line number)."""
    en, ko = en_song_lines(n), ko_song_lines(n)
    assert len(en) == len(ko), (n, len(en), len(ko))
    return {norm(e): k for e, k in zip(en, ko)}


def spans(texts):
    """char spans of each cue in the normalised concatenation."""
    out, pos = [], 0
    for t in texts:
        L = len(norm(t)); out.append((pos, pos + L)); pos += L
    return out, pos


def v2ko(n):
    ko = ko_cues(n)
    en = split(read(f'{S}/t{n:02d}/en/en.vtt'))[0]
    assert len(en) == len(ko), (n, len(en), len(ko))
    ko_sp, total = spans([c[2] for c in en])
    smap = song_map(n); title = titles()[f't{n:02d}-ko']
    for e, k in json.load(open('/home/claude/ko/song_extra_ko.json', encoding='utf-8')).items():
        smap.setdefault(norm(e), k)
    for V in VIDEO_LANGS:
        vv = read(f'{S}/t{n:02d}/{V}/en.vtt')
        nar, vsong = split(vv)
        v_sp, vtotal = spans([c[2] for c in nar])
        scale = total / vtotal if vtotal else 1  # tiny wording differences (… vs ...)

        def at(pos, end=False):
            p = pos / scale
            for (a, b), c in zip(v_sp, nar):
                if (p < b) or (end and p <= b):
                    if b == a: return c[0]
                    f = max(0.0, min(1.0, (p - a) / (b - a)))
                    return c[0] + f * (c[1] - c[0])
            return nar[-1][1]
        out = []
        for (a, b), t in zip(ko_sp, ko):
            out.append([at(a), at(b, end=True), t])
        for i in range(len(out) - 1):  # no overlaps
            if out[i][1] > out[i + 1][0]: out[i][1] = out[i + 1][0] - 0.04
        miss = 0
        for c in vsong:
            lines = [x.replace('♪', '').strip() for x in c[2].split('\n')]
            if lines[0].startswith(('“', '"', '«')):
                out.append([c[0], c[1], f'♪ «{title}» ♪']); continue
            k = [smap.get(norm(x)) for x in lines]
            if any(x is None for x in k):
                miss += 1; k = [x for x in k if x]
                if not k: continue
            out.append([c[0], c[1], '\n'.join('♪ ' + x for x in k)])
        out.sort(key=lambda c: c[0])
        write(f'{S}/t{n:02d}/{V}/ko.vtt', out)
        print(n, V, 'ko.vtt', len(out), 'cues', f'(song lines not matched: {miss})' if miss else '')


def timemap(pairs):
    """piecewise-linear map from English-video time to Korean-video time."""
    pts = []
    for (s, e), (s2, e2) in pairs:
        pts += [(s, s2), (e, e2)]
    pts.sort()

    def f(t):
        if t <= pts[0][0]: return pts[0][1] + (t - pts[0][0])
        for (a, a2), (b, b2) in zip(pts, pts[1:]):
            if a <= t <= b:
                return a2 if b == a else a2 + (t - a) * (b2 - a2) / (b - a)
        return pts[-1][1] + (t - pts[-1][0])
    return f


def ko2all(n):
    kv = read(f'/home/claude/ko/out/T{n:02d}-KO-tale.ko.vtt')
    knar = [c for c in kv if not is_song(c)]
    ksong = [c for c in kv if is_song(c) and not c[2].startswith('♪ «')]
    ktitle = [c for c in kv if c[2].startswith('♪ «')]
    en = split(read(f'{S}/t{n:02d}/en/en.vtt'))[0]
    assert len(en) == len(knar), (n, len(en), len(knar))
    f = timemap([((a[0], a[1]), (b[0], b[1])) for a, b in zip(en, knar)])
    en_lines = en_song_lines(n); ko_lines = ko_song_lines(n)
    # Korean sung line k is English line k; find k for every sung cue of the Korean video
    kidx = []
    used = 0
    for c in ksong:
        t = c[2].replace('♪', '').strip()
        k = ko_lines.index(t, used) if t in ko_lines[used:] else (ko_lines.index(t) if t in ko_lines else None)
        kidx.append(k)
        if k is not None: used = k
    tt = titles()
    for L in SUB_LANGS:
        if L == 'ko':
            write(f'{S}/t{n:02d}/ko/ko.vtt', kv); continue
        src = read(f'{S}/t{n:02d}/en/{L}.vtt')
        out = [[f(c[0]), f(c[1]), c[2]] for c in split(src)[0]]
        # last narration cue must end before the song
        if ktitle:
            out = [c for c in out if c[0] < ktitle[0][0]]
            for c in out: c[1] = min(c[1], ktitle[0][0] - 0.05)
        # L text of each English sung line: from the English video (L.vtt vs en.vtt) and the L video (L/L.vtt vs L/en.vtt)
        lm = {}
        if L in ('ta', 'dz'):
            Ls = sung(f'{M}/lyrics/src/t{n:02d}-{L}.txt')
            if len(Ls) == len(en_lines): lm = {norm(e): x for e, x in zip(en_lines, Ls)}
        if L == 'en':
            lm = {norm(e): e for e in en_lines}
        pairs = [(f'{S}/t{n:02d}/en/en.vtt', f'{S}/t{n:02d}/en/{L}.vtt')]
        for V in VIDEO_LANGS:
            if os.path.exists(f'{S}/t{n:02d}/{V}/{L}.vtt'): pairs.append((f'{S}/t{n:02d}/{V}/en.vtt', f'{S}/t{n:02d}/{V}/{L}.vtt'))
        for pe, pl in pairs:
            a = split(read(pe))[1]; b = split(read(pl))[1]
            for c in a:
                best = max(b, key=lambda d: min(d[1], c[1]) - max(d[0], c[0]), default=None)
                if best is None or min(best[1], c[1]) - max(best[0], c[0]) <= 0: continue
                el = [x.replace('♪', '').strip() for x in c[2].split('\n')]
                ll = [x.replace('♪', '').strip() for x in best[2].split('\n')]
                if len(el) == len(ll):
                    for e, x in zip(el, ll): lm.setdefault(norm(e), x)
                elif len(el) == 1:
                    lm.setdefault(norm(el[0]), ' '.join(ll))
        tkey = f't{n:02d}-{L}'
        title = tt.get(tkey)
        if not title:
            tc = split(read(f'{S}/t{n:02d}/en/{L}.vtt'))[1]
            title = tc[0][2].replace('♪', '').strip() if tc else en_lines[0]
        tline = f'♪ {title} ♪' if title[:1] in '“"«„《' else f'♪ «{title}» ♪'
        for c in ktitle: out.append([c[0], c[1], tline])
        miss = 0
        for c, k in zip(ksong, kidx):
            if k is None: continue
            x = lm.get(norm(en_lines[k]))
            if x is None: miss += 1; x = en_lines[k]
            out.append([c[0], c[1], '♪ ' + x])
        out.sort(key=lambda c: c[0])
        write(f'{S}/t{n:02d}/ko/{L}.vtt', out)
        print(n, 'ko video', L, len(out), f'(song lines in English fallback: {miss})' if miss else '')


if __name__ == '__main__':
    mode = sys.argv[1]
    for n in map(int, sys.argv[2:]):
        (v2ko if mode == 'v2ko' else ko2all)(n)
