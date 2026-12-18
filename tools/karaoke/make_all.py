#!/usr/bin/env python3
"""Turn the chosen Suno takes into site-ready songs with sing-along lyrics.

Put the downloaded takes (WAV or MP3) in one folder, each named by its song key:
  t05-ta.wav, t05-dz.wav, t05-ko.wav, t17-en.wav, t17-es.wav, t17-pt.wav ...
(key = t + two-digit tale + - + language; the same key the site uses for the lyrics file).

For each file this writes, in this repository:
  songs/tNN/tNN_<lang>.mp3   192 kbps MP3, the address the site plays
  lyrics/tNN-<lang>.json     timed lines from lyrics/src/tNN-<lang>.txt (see align.py)
and prints the catalogue line (title, whole seconds) to paste into the site's tale-songs-i18n.ts.

Reference for the melody-warp fallback: for Dzongkha the Tamil cover of the same tale (both were made from the
same English take), otherwise none. Run it on Tamil before Dzongkha.

  make_all.py /path/to/takes [--only t05-dz] [--model small]
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--model", default="small")
    a = ap.parse_args()
    titles = json.load(open(ROOT / "lyrics/src/titles.json", encoding="utf-8"))
    files = sorted(p for p in pathlib.Path(a.folder).iterdir() if p.suffix.lower() in (".wav", ".mp3"))
    # Tamil before Dzongkha, so the Dzongkha warp has its reference.
    files.sort(key=lambda p: (p.stem.split("-")[0], p.stem.endswith("-dz")))
    report = []
    for p in files:
        key = p.stem
        if a.only and key not in a.only:
            continue
        try:
            tale, lang = key.split("-")
            n = int(tale[1:])
        except ValueError:
            print(f"skip {p.name}: name it like t05-ta.wav", file=sys.stderr)
            continue
        src = ROOT / f"lyrics/src/{key}.txt"
        if not src.exists():
            print(f"skip {key}: no lyrics/src/{key}.txt", file=sys.stderr)
            continue
        mp3 = ROOT / f"songs/t{n:02d}/t{n:02d}_{lang}.mp3"
        mp3.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(p), "-ac", "2", "-ar", "44100",
                        "-c:a", "libmp3lame", "-b:a", "192k", str(mp3)], check=True)
        cmd = [sys.executable, str(HERE / "align.py"), "--audio", str(mp3), "--lyrics", str(src), "--lang", lang,
               "--out", str(ROOT / f"lyrics/{key}.json"), "--model", a.model]
        ref_audio = ROOT / f"songs/t{n:02d}/t{n:02d}_ta.mp3"
        ref_json = ROOT / f"lyrics/t{n:02d}-ta.json"
        if lang == "dz" and ref_audio.exists() and ref_json.exists():
            cmd += ["--ref-audio", str(ref_audio), "--ref-json", str(ref_json)]
        out = subprocess.run(cmd, capture_output=True, text=True)
        print(out.stdout.strip() or out.stderr.strip()[-400:])
        secs = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", str(mp3)]).decode().strip())
        report.append((n, lang, titles.get(key, ""), int(secs)))
    print("\nCatalogue lines (tale, language, title, seconds):")
    for n, lang, title, secs in report:
        print(f'  {n}: {lang}: [{json.dumps(title, ensure_ascii=False)}, {secs}]')


if __name__ == "__main__":
    main()
