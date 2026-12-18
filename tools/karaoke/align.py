#!/usr/bin/env python3
"""Timed sing-along lyrics for one song of Felicia's Tales.

Writes the file the site's SongLyrics player reads: a JSON list of [start, end, "line"], one entry per sung
line, in seconds (https://metapets-media.b-cdn.net/lyrics/<key>.json).

Two ways to time the lines, tried in this order:

1. Speech recognition (faster-whisper, word timestamps). The recognised words are matched to the lyric lines
   character by character, so a misheard word only blurs its own line. Works for every language Whisper
   knows (en, es, pt, hi, fr, it, de, zh, ko, ta...).
2. Melody warp (--ref-audio + --ref-json). Every language version of a tale is a Suno cover of an English
   take, so the melody is shared and only the words change. The spectrogram of a reference recording whose lines
   are already timed is aligned to this one with dynamic time warping and the reference times are carried across.
   It is the safety net when recognition matches too little, above all for Dzongkha: Whisper has no Dzongkha, so
   it is first tried as Tibetan (same script), then warped from the Tamil cover of the same take. The warp is
   rougher (covers can stretch or repeat a section): check those files by ear before release.

Usage:
  align.py --audio t05_ta.mp3 --lyrics ../../lyrics/src/t05-ta.txt --lang ta --out ../../lyrics/t05-ta.json \
           [--ref-audio t05_en.mp3 --ref-json ../../lyrics/fire-in-my-feathers.json] [--model small]
  --lang none skips recognition and uses the melody warp only.

The lyric file is the Suno source: [Section] tags and blank lines are skipped; every other line is one sung line.
"""
import argparse
import difflib
import json
import sys
import unicodedata


def sung_lines(path):
    out = []
    for raw in open(path, encoding="utf-8"):
        s = raw.strip()
        if s and not s.startswith("["):
            out.append(s)
    return out


def norm_chars(s):
    """Letters, digits and combining marks, lower-cased: what both the lyrics and the recognised words share."""
    s = unicodedata.normalize("NFKC", s).lower()
    return [c for c in s if unicodedata.category(c)[0] in "LMN"]


WHISPER_LANGS = {"en", "es", "pt", "hi", "fr", "it", "de", "zh", "ko", "ta", "vi", "bo"}


def recognise(audio, lang, model_name):
    from faster_whisper import WhisperModel

    import librosa

    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    pcm, _ = librosa.load(audio, sr=16000, mono=True)  # decode here: some PyAV builds reject faster-whisper's call
    segs, info = model.transcribe(pcm, language=lang, word_timestamps=True, vad_filter=False,
                                  condition_on_previous_text=False, beam_size=5)
    words = []
    for seg in segs:
        for w in seg.words or []:
            words.append((w.word, float(w.start), float(w.end)))
    return words, float(info.duration)


def times_by_recognition(lines, words):
    """Per line (start, end) or None, and the share of lyric characters that were matched."""
    a, a_line = [], []
    for i, l in enumerate(lines):
        cs = norm_chars(l)
        a += cs
        a_line += [i] * len(cs)
    b, b_t = [], []
    for w, s, e in words:
        cs = norm_chars(w)
        n = len(cs)
        for k, c in enumerate(cs):
            b.append(c)
            b_t.append((s + (e - s) * k / max(n, 1), s + (e - s) * (k + 1) / max(n, 1)))
    hit = [None] * len(a)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for blk in sm.get_matching_blocks():
        if blk.size < 2:  # single characters match by chance
            continue
        for k in range(blk.size):
            hit[blk.a + k] = b_t[blk.b + k]
    res = []
    for i in range(len(lines)):
        idx = [j for j, li in enumerate(a_line) if li == i]
        got = [hit[j] for j in idx if hit[j]]
        if idx and len(got) >= max(2, 0.3 * len(idx)):
            res.append((got[0][0], got[-1][1]))
        else:
            res.append(None)
    matched = sum(1 for h in hit if h) / max(len(a), 1)
    return res, matched


def features(path, sr=22050, hop=1024):
    """Standardised 40-band log-mel frames: in tests on the PT/FR/DE/IT/HI/ZH covers of tales 1, 2, 5 and 9 they
    followed one cover onto another better than chroma, CENS or chroma+MFCC (median line error 0.8-3.8 s)."""
    import librosa
    import numpy as np

    y, sr = librosa.load(path, sr=sr, mono=True)
    s = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=sr, hop_length=hop, n_mels=40))
    s = (s - s.mean(1, keepdims=True)) / (s.std(1, keepdims=True) + 1e-6)
    return s, hop / sr, len(y) / sr


def times_by_warp(ref_audio, ref_json, audio):
    """Carry the reference line times onto this recording along a DTW path over the two spectrograms."""
    import librosa
    import numpy as np

    ref = json.load(open(ref_json, encoding="utf-8"))
    c1, fs, _ = features(ref_audio)
    c2, _, dur = features(audio)
    _, wp = librosa.sequence.dtw(X=c1, Y=c2, metric="cosine", subseq=False)
    wp = wp[::-1]
    t1 = wp[:, 0] * fs
    t2 = wp[:, 1] * fs
    # Monotone map ref time -> this time (average where the path is flat).
    order = np.argsort(t1, kind="stable")
    t1, t2 = t1[order], t2[order]

    def m(t):
        return float(np.interp(t, t1, t2))

    return [(m(s), m(e)) for s, e, _ in ref], dur


def fill_and_tidy(lines, times, duration):
    n = len(lines)
    t = list(times)
    known = [i for i in range(n) if t[i]]
    if not known:
        # Nothing to go on: spread the lines evenly over the middle 90 % of the song.
        a, b = duration * 0.05, duration * 0.95
        step = (b - a) / n
        return [[round(a + i * step, 2), round(a + (i + 1) * step - 0.1, 2), lines[i]] for i in range(n)]
    w = [max(len(norm_chars(l)), 1) for l in lines]
    for i in range(n):
        if t[i]:
            continue
        prev = max([k for k in known if k < i], default=None)
        nxt = min([k for k in known if k > i], default=None)
        lo = t[prev][1] if prev is not None else max(0.0, t[nxt][0] - sum(w[i:nxt]) * 0.25)
        hi = t[nxt][0] if nxt is not None else min(duration, lo + sum(w[prev + 1:]) * 0.25)
        first = (prev + 1) if prev is not None else 0
        last = (nxt - 1) if nxt is not None else n - 1
        span = sum(w[first:last + 1])
        before = sum(w[first:i])
        s = lo + (hi - lo) * before / span
        e = lo + (hi - lo) * (before + w[i]) / span
        t[i] = (s, e)
    out = []
    for i in range(n):
        s, e = t[i]
        if out and s < out[-1][0] + 0.3:
            s = out[-1][0] + 0.3
        if i + 1 < n:
            e = min(e, t[i + 1][0] - 0.05)
        e = max(e, s + 0.8)
        out.append([round(s, 2), round(e, 2), lines[i]])
    for i in range(len(out) - 1):  # never overlap the next line
        out[i][1] = min(out[i][1], round(out[i + 1][0] - 0.05, 2))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--lang", required=True, help="Whisper language code, or dz/none for melody warp only")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref-audio")
    ap.add_argument("--ref-json")
    ap.add_argument("--model", default="small")
    ap.add_argument("--min-match", type=float, default=0.45, help="below this share, prefer the melody warp")
    a = ap.parse_args()

    lines = sung_lines(a.lyrics)
    times, how, duration, score = None, "", None, 0.0
    asr_lang = {"dz": "bo"}.get(a.lang, a.lang)  # Whisper has no Dzongkha; Tibetan shares its script
    if asr_lang in WHISPER_LANGS:
        words, duration = recognise(a.audio, asr_lang, a.model)
        times, score = times_by_recognition(lines, words)
        how = f"recognition ({score:.0%} of lyric characters matched)"
    if (times is None or score < a.min_match) and a.ref_audio and a.ref_json:
        ref_lines = json.load(open(a.ref_json, encoding="utf-8"))
        if len(ref_lines) != len(lines):
            sys.exit(f"reference has {len(ref_lines)} lines, lyrics have {len(lines)}")
        warped, duration = times_by_warp(a.ref_audio, a.ref_json, a.audio)
        if times is None:
            times = warped
        else:  # keep the lines recognition found, take the rest from the warp
            times = [t if t else w for t, w in zip(times, warped)]
        how += (" + " if how else "") + "melody warp"
    if times is None:
        sys.exit("no way to time this song: give --ref-audio and --ref-json for this language")
    if duration is None:
        import librosa
        duration = librosa.get_duration(path=a.audio)
    out = fill_and_tidy(lines, times, duration)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"{a.out}: {len(out)} lines by {how}")


if __name__ == "__main__":
    main()
