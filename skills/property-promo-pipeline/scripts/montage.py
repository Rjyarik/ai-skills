#!/usr/bin/env python3
"""Montage builder for property promo films (ffmpeg, 1080p, 24 fps).

Edit the EDL section at the bottom, then run:  python3 montage.py
Each S(...) call renders one shot; the shots are joined in order.

S(src, start, end, speed, edge=False, audio='own'|None, fin=False, fout=False)
  speed > 1  : speed-up with motion blur (tmix)
  speed < 1  : slow motion (minterpolate)
  edge=True  : speed-ramp look - sharp centre, blurred frame edges
  audio='own': keep the clip's own sound (speech); None = silence
VOICEOVER(cover_shots, voice_src, start, end): B-roll shots under a stretch of speech.
Music (optional): MUSIC = path; it is ducked automatically under speech.
"""
import subprocess, os, sys, glob

OUT = 'montage_1080p.mp4'
ASPECT = '16:9'       # '16:9' -> 1920x1080, '9:16' -> 1080x1920 (vertical reel)
OW, OH = (1920, 1080) if ASPECT == '16:9' else (1080, 1920)
FIT = f"scale={OW}:{OH}:flags=lanczos:force_original_aspect_ratio=increase,crop={OW}:{OH}" 
MUSIC = None          # e.g. 'music.wav' (licensed or generated)
MASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'edge_mask_854x480.png')
GRADE = ("eq=saturation=0.9:contrast=1.03,colorbalance=rs=-0.04:rm=-0.03:bm=0.02:bh=0.02,"
         "curves=all='0/0.03 0.5/0.5 1/0.98'")
os.makedirs('seg', exist_ok=True)
L = []; n = [0]

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)

def vchain(sp):
    c = []
    if sp > 1: c += [f"tmix=frames={min(5, max(2, round(sp)))}", f"setpts=PTS/{sp}"]
    elif sp < 1: c += [f"minterpolate=fps={int(24/sp)}:mi_mode=mci:mc_mode=aobmc:vsbmc=1", f"setpts=PTS/{sp}"]
    c.append("fps=24"); return ",".join(c)

def render(out, src, ss, to, sp, edge=False, audio=None, fin=False, fout=False):
    d = (to - ss) / sp
    if edge:   # radial mask stretched to the clip's own size (works for 16:9 and 9:16)
        fc = (f"[0:v]{vchain(sp)},split=3[s][b][r];[b]gblur=sigma=12[bb];[2:v]format=gray[m0];[m0][r]scale2ref[m][rr];"
              f"[rr]nullsink;[s][bb][m]maskedmerge,{FIT},{GRADE},unsharp=5:5:0.4[v]")
    else:
        fc = f"[0:v]{vchain(sp)},{FIT},{GRADE},unsharp=5:5:0.4[v]"
    if fin: fc = fc.replace('[v]', ",fade=t=in:st=0:d=0.3[v]")
    if fout: fc = fc.replace('[v]', f",fade=t=out:st={d-0.5:.2f}:d=0.5[v]")
    if audio == 'own':
        a = "[0:a]aresample=48000"; t = sp; p = []
        while t < 0.5: p.append("atempo=0.5"); t /= 0.5
        if abs(t - 1) > 1e-6: p.append(f"atempo={t}")
        if p: a += "," + ",".join(p)
        if fin: a += ",afade=t=in:st=0:d=0.15"
        if fout: a += f",afade=t=out:st={d-0.5:.2f}:d=0.5"
        fc += f";{a},aformat=channel_layouts=stereo,apad,atrim=0:{d:.4f}[a]"
    else:
        fc += f";[1:a]atrim=0:{d:.4f}[a]"
    inp = ['-ss', str(ss), '-to', str(to), '-i', src, '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
    if edge: inp += ['-loop', '1', '-i', MASK]
    run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-t', f'{d:.4f}',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '24',
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out])
    print(os.path.basename(out), os.path.basename(src)[:40], f'{d:.2f}s', flush=True)

def S(*a, **k):
    o = f'seg/{n[0]:03d}.mp4'; n[0] += 1; render(o, *a, **k); L.append(o)

def VOICEOVER(cover, voice_src, ss, to):
    """cover = list of (src, start, end, speed) shown while voice_src[ss:to] plays."""
    parts = []
    for src, a, b, sp in cover:
        o = f'seg/{n[0]:03d}_b.mp4'; n[0] += 1; render(o, src, a, b, sp); parts.append(o)
    lst = f'seg/{n[0]:03d}_bl.txt'
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    broll = f'seg/{n[0]:03d}_broll.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', broll])
    d = to - ss; o = f'seg/{n[0]:03d}.mp4'; n[0] += 1
    run(['ffmpeg', '-v', 'error', '-y', '-i', broll, '-ss', str(ss), '-to', str(to), '-i', voice_src, '-filter_complex',
         f"[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{d:.3f}[a];"
         f"[0:v]tpad=stop_mode=clone:stop_duration=1,trim=0:{d:.3f},setpts=PTS-STARTPTS[v]",
         '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
         '-r', '24', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', o])
    L.append(o); print('voiceover', f'{d:.2f}s')

def finish():
    open('seg/list.txt', 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in L))
    tmp = 'seg/_nomusic.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'seg/list.txt', '-c:v', 'copy',
         '-c:a', 'aac', '-b:a', '192k', tmp])
    if not MUSIC:
        os.replace(tmp, OUT); return
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', tmp]))
    run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-i', MUSIC, '-filter_complex',
         "[0:a]volume=1.5,asplit=2[voice][sc];[1:a]volume=0.75[m];"
         "[m][sc]sidechaincompress=threshold=0.008:ratio=12:attack=15:release=500:makeup=1[md];"
         f"[voice][md]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={dur-1.2:.2f}:d=1.1,alimiter=limit=0.95[a]",
         '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT])

# Speed rules are the same for 9:16; only ASPECT changes. Feed vertical clips for 9:16
# (a 16:9 clip would be centre-cropped to a narrow slice).
# ---------------- EDL (example from the Île Verte chalet film, 46.7 s) ----------------
if __name__ == '__main__':
    U = sys.argv[1] if len(sys.argv) > 1 else '.'
    f = lambda key: glob.glob(os.path.join(U, f'*{key}*.mp4'))[0]
    own = 'own'
    # Hook: her line, quick prep, toss, cut 0.5 s after the hit
    S(f('A1'), 3.5, 5.7, 1, audio=own, fin=True); S(f('A1'), 5.7, 7.3, 3, audio=own)
    S(f('A1'), 7.3, 8.54, 1, audio=own); S(f('A1'), 8.54, 9.04, 1, audio=own)
    # Catch: fast entrance, slightly fast catch, full line
    S(f('A2_A3'), 1.5, 3.8, 3, audio=own); S(f('A2_A3'), 3.8, 4.4, 1.3, audio=own); S(f('A2_A3'), 4.4, 10.9, 1, audio=own)
    # Drone: slow-fast(5x)-slow, ~6 s total
    S(f('01_'), 0, 0.5, 1); S(f('01_'), 0.5, 6.0, 5); S(f('01_'), 6.0, 7.0, 2)
    S(f('02_'), 0.3, 1.1, 1); S(f('02_'), 1.1, 6.5, 5); S(f('02_'), 6.5, 7.0, 1.5)
    S(f('03_'), 0, 6.0, 5); S(f('03_'), 6.0, 6.8, 1.5)
    # Amenities 1.2 s each
    for k in ('Amenities_03', 'Amenities_04', 'Amenities_05'): S(f(k), 0.6, 3.0, 2)
    # Into the house, walk-in x2 with edge blur, first line on camera, rest as voice-over over rooms
    S(f('Amenities_01'), 0.3, 6.0, 3.8)
    S(f('A4'), 0, 4.6, 2, edge=True, audio=own); S(f('A4'), 4.6, 7.25, 1, audio=own)
    VOICEOVER([(f('Interior_01'), 0.3, 3.7, 2.6), (f('Interior_02a'), 0.3, 4.1, 2.6), (f('Interior_03a'), 0.3, 3.2, 2.6),
               (f('Interior_03b'), 0.3, 3.3, 2.6), (f('Amenities_02'), 0.5, 5.3, 3.5), (f('Interior_04'), 0.3, 2.9, 2.6)],
              f('A4'), 7.25, 14.6)
    # Offer: walk x2.5 with edge blur, full speech, fade out
    S(f('A5'), 0, 2.1, 2.5, edge=True, audio=own); S(f('A5'), 2.1, 12.0, 1, audio=own, fout=True)
    finish()
