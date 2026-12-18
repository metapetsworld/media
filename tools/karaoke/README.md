# Sing-along lyrics for Felicia's Tales

The site's song player (SongLyrics) lights up each line as it is sung. It reads one small file per song:
`https://metapets-media.b-cdn.net/lyrics/<key>.json`, a list of `[start, end, "line"]` in seconds.
The key is `tNN-<lang>` (for example `t05-ta`); the English and Spanish album songs of tales 1–16 use their slugs.

## What is ready

`lyrics/src/` holds the sung lines of every new version, exactly as they were pasted into Suno
([Section] tags are skipped when timing):

| Tales | Languages | Files |
|---|---|---|
| 1–22 | Korean, Tamil, Dzongkha | `tNN-ko.txt`, `tNN-ta.txt`, `tNN-dz.txt` |
| 17–22 | English, Spanish, Portuguese, Hindi, French, Italian, German, Chinese | `tNN-<lang>.txt` |

Every file has the same number of sung lines as the English song of its tale. `titles.json` holds each title.

## Making the files once the takes are chosen

1. Download the chosen take of each song from Suno (WAV is best) and name it by its key: `t05-ta.wav`.
2. `python3 tools/karaoke/make_all.py /path/to/folder`
   (needs `pip install faster-whisper librosa` and ffmpeg). It writes `songs/tNN/tNN_<lang>.mp3` and
   `lyrics/tNN-<lang>.json`, and prints each title with its length for the site's catalogue.
3. Commit, let the Bunny sync copy `songs/` and `lyrics/` to the CDN, then add the catalogue lines to the site.

## How the lines are timed (align.py)

* Speech recognition (faster-whisper, word timestamps), matched to the lyrics character by character.
  Tested on Tale 1 in Portuguese against the hand-checked file: median start error 0.02 s, mean 0.18 s.
* Dzongkha: Whisper has no Dzongkha, so it is tried as Tibetan (same script); where that matches too little,
  the line times of the Tamil cover of the same take are carried across by aligning the two recordings.
  That warp is much rougher (median 0.8–3.8 s in tests between other covers), so Dzongkha timings must be
  checked by ear, and the Dzongkha lyrics themselves need a native Bhutanese speaker before release.
