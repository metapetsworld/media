#!/usr/bin/env python3
"""Felicia's Tales: a new-language version of a tale video from its English video.

The English narration is replaced passage by passage. A passage is a run of English subtitle cues with less than
1 s between them; each is recorded in the new language in one take (passages/Pnn.mp3). The picture between one
passage start and the next is slowed down when the new passage needs more time (never sped up, never frozen),
the music bed (the English soundtrack with the voice removed by Demucs) is stretched with it, and the new voice
is laid on top at the English level. The song part is added when a song file is given.

usage: dub.py TALE_DIR
TALE_DIR/job.json:
  {"video": base English mp4, "vtt": English subtitles, "cues": text file (kotxt format),
   "bed": no_vocals.wav (English tale audio, voice removed), "envoice": vocals.wav (for the level),
   "lang": "ko", "out": output mp4, "song": optional song mp3, "song_vtt_lines": optional timed lyrics json,
   "song_picture": optional mp4 whose picture from "song_picture_t0" is used under the song}
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtt import read as read_vtt
from kotxt import read as read_cues
import numpy as np, librosa, soundfile as sf

FPS = 24
GAP_KEEP = 1.2      # silence kept after a passage when the picture has to be slowed down
MAXF = 1.45         # most a block may be slowed down


def sh(*a):
    subprocess.run(a, check=True)


def trim(y, sr):
    _, idx = librosa.effects.trim(y, top_db=40)
    a = max(0, idx[0] - int(0.03 * sr)); b = min(len(y), idx[1] + int(0.08 * sr))
    return y[a:b]


def active_rms(y):
    f = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]
    f = f[f > f.max() * 0.1]
    return float(np.sqrt((f ** 2).mean())) if len(f) else 1e-4


def cue_times(text_cues, audio, sr, lang, model):
    """Start/end of each cue inside one recorded passage, from Whisper word times matched to the text."""
    sys.path.insert(0, '/home/claude/media/tools/karaoke')
    from align import times_by_recognition, fill_and_tidy
    pcm = librosa.resample(audio, orig_sr=sr, target_sr=16000)
    segs, _ = model.transcribe(pcm, language=lang, word_timestamps=True, condition_on_previous_text=False)
    words = [(w.word, w.start, w.end) for s in segs for w in (s.words or [])]
    lines = [c.replace('\n', ' ') for c in text_cues]
    t, _ = times_by_recognition(lines, words)
    out = fill_and_tidy(lines, t, len(audio) / sr)
    return [(a, b) for a, b, _ in out]


def main(d):
    job = json.load(open(f'{d}/job.json'))
    W = f'{d}/work'; os.makedirs(W, exist_ok=True)
    cues = read_vtt(job['vtt'])
    song0 = next(c[0] for c in cues if c[2].startswith('♪'))
    nar = [c for c in cues if not c[2].startswith('♪') and c[0] < song0]
    groups, cur = [], [nar[0]]
    for p, x in zip(nar, nar[1:]):
        if x[0] - p[1] >= 1.0:
            groups.append(cur); cur = [x]
        else:
            cur.append(x)
    groups.append(cur)
    ps = read_cues(job['cues'])
    assert [len(g) for g in groups] == [len(p['cues']) for p in ps], 'passage/cue counts differ from English'

    sr = 44100
    bed, _ = librosa.load(job['bed'], sr=sr, mono=False)
    if bed.ndim == 1: bed = np.vstack([bed, bed])
    en_level = active_rms(librosa.load(job['envoice'], sr=sr)[0])
    voices = [trim(librosa.load(f'{d}/passages/{p["id"]}.mp3', sr=sr)[0], sr) for p in ps]
    gain = en_level / active_rms(np.concatenate(voices))

    from faster_whisper import WhisperModel
    model = WhisperModel('small', device='cpu', compute_type='int8')

    starts = [g[0][0] for g in groups] + [song0]
    blocks = [(0.0, starts[0], 1.0, None)]           # (src start, src end, stretch, passage index)
    for i, g in enumerate(groups):
        s, e = starts[i], starts[i + 1]
        L = e - s; gap = L - (g[-1][1] - s)
        k = len(voices[i]) / sr
        D = max(L, k + min(gap, GAP_KEEP))
        f = D / L
        if f > MAXF: print(f'warning: {ps[i]["id"]} needs x{f:.2f}')
        blocks.append((s, e, f, i))

    # picture
    seglist = []
    for j, (a, b, f, _) in enumerate(blocks):
        out = f'{W}/v{j:02d}.mp4'
        n_out = round((b - a) * f * FPS)
        sh('ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a + 0.2:.3f}', '-i', job['video'],
           '-an', '-vf', f'setpts={f:.5f}*(PTS-STARTPTS),fps={FPS}', '-frames:v', str(n_out),
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out)
        seglist.append(out)

    # audio + subtitles
    track = []; subs = []; t = 0.0
    for (a, b, f, i) in blocks:
        n_out = round((b - a) * f * FPS) / FPS
        seg = bed[:, int(a * sr):int(b * sr)]
        if abs(f - 1) > 1e-3:
            seg = np.vstack([librosa.effects.time_stretch(ch, rate=1 / f) for ch in seg])
        need = int(round(n_out * sr))
        seg = seg[:, :need] if seg.shape[1] >= need else np.pad(seg, ((0, 0), (0, need - seg.shape[1])))
        if i is not None:
            v = voices[i] * gain
            seg[:, :len(v)] += v[:seg.shape[1]]
            for (cs, ce), txt in zip(cue_times(ps[i]['cues'], voices[i], sr, job['lang'], model), ps[i]['cues']):
                subs.append((t + cs, t + ce, txt))
        track.append(seg); t += n_out
    tale_audio = np.concatenate(track, axis=1)
    tale_end = t

    final_v = seglist
    if job.get('song'):
        song, _ = librosa.load(job['song'], sr=sr, mono=False)
        if song.ndim == 1: song = np.vstack([song, song])
        sd = song.shape[1] / sr
        pic = job.get('song_picture', job['video']); p0 = job.get('song_picture_t0', song0)
        pd = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', pic])) - p0
        f = sd / pd
        out = f'{W}/vsong.mp4'
        sh('ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{p0:.3f}', '-i', pic, '-an',
           '-vf', f'setpts={f:.5f}*(PTS-STARTPTS),fps={FPS}', '-frames:v', str(round(sd * FPS)),
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out)
        final_v = seglist + [out]
        full = np.concatenate([tale_audio, song], axis=1)
        if job.get('song_title'):
            subs.append((tale_end + 0.3, tale_end + 6.0, f'♪ «{job["song_title"]}» ♪'))
        for a, b, line in (json.load(open(job['song_vtt_lines'])) if job.get('song_vtt_lines') else []):
            subs.append((tale_end + a, tale_end + b, '♪ ' + line))
    else:
        fade = int(2.0 * sr); full = tale_audio.copy(); full[:, -fade:] *= np.linspace(1, 0, fade)
    peak = np.abs(full).max()
    if peak > 0.98: full *= 0.98 / peak
    sf.write(f'{W}/audio.wav', full.T, sr)
    with open(f'{W}/list.txt', 'w') as fh:
        for s in final_v: fh.write(f"file '{os.path.abspath(s)}'\n")
    sh('ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{W}/list.txt', '-i', f'{W}/audio.wav',
       '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', job['out'])

    def ts(x):
        h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
        return f'{h:02d}:{m:02d}:{s:06.3f}'
    with open(job['out'][:-4] + f'.{job["lang"]}.vtt', 'w', encoding='utf-8') as fh:
        fh.write('WEBVTT\n\n')
        for a, b, txt in subs:
            fh.write(f'{ts(a)} --> {ts(b)}\n{txt}\n\n')
    print('tale', round(tale_end, 2), 's; total', round(full.shape[1] / sr, 2), 's; voice gain', round(20 * np.log10(gain), 1), 'dB')


if __name__ == '__main__':
    main(sys.argv[1])
