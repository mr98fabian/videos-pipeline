"""Post-process: PNG sequences to MP4 clips, contact sheets, shoulder strip, montage."""
import subprocess
import os
import sys
import glob

sys.stdout.reconfigure(encoding="utf-8")

FFMPEG = r"C:\Program Files\Ascent\ffmpeg.exe"

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)))
EVIDENCE_DIR = os.path.join(OUT_DIR, "evidencia")

def run(cmd, desc=""):
    print(f"[POST] {desc}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"  STDERR: {r.stderr[:500]}")
    return r.returncode == 0

# ── MP4 clips from PNG sequences ──
clips = {
    "clip_a_sorpresa": ("seq_clip_a_sorpresa", 30, 60),
    "clip_b_walk":     ("seq_clip_b_walk",     30, 48),
    "clip_c_idle":     ("seq_clip_c_idle",     30, 90),
}

for name, (seq_dir, fps, frames) in clips.items():
    seq_path = os.path.join(EVIDENCE_DIR, seq_dir, "frame_%04d.png")
    out_mp4 = os.path.join(EVIDENCE_DIR, f"{name}.mp4")
    run(f'"{FFMPEG}" -y -framerate {fps} -start_number 1 -i "{seq_path}" '
        f'-c:v libx264 -crf 18 -pix_fmt yuv420p -r {fps} "{out_mp4}"',
        f"{name} -> MP4")

# ── Contact sheets (4×3 tile, 12 evenly spaced frames) ──
for name, (seq_dir, fps, total) in clips.items():
    frames_dir = os.path.join(EVIDENCE_DIR, seq_dir)
    pngs = sorted(glob.glob(os.path.join(frames_dir, "frame_*.png")))
    if not pngs:
        print(f"[WARN] No frames in {frames_dir}")
        continue
    # Pick 12 evenly spaced
    step = max(1, len(pngs) // 12)
    selected = pngs[::step][:12]
    # Pad to 12 if needed
    while len(selected) < 12:
        selected.append(selected[-1])

    # Build ffmpeg input + tile
    inputs = " ".join(f'-i "{f}"' for f in selected)
    out_cs = os.path.join(EVIDENCE_DIR, f"contactsheet_{name.replace('clip_', '')}.png")
    filter_str = (
        f"[0:v][1:v][2:v][3:v][4:v][5:v][6:v][7:v][8:v][9:v][10:v][11:v]"
        f"xstack=inputs=12:layout="
        f"0_0|w0_0|w0+w1_0|w0+w1+w2_0|"
        f"0_h0|w0_h0|w0+w1_h0|w0+w1+w2_h0|"
        f"0_h0+h4|w0_h0+h4|w0+w1_h0+h4|w0+w1+w2_h0+h4"
    )
    run(f'"{FFMPEG}" -y {inputs} -filter_complex "{filter_str}" -frames:v 1 "{out_cs}"',
        f"Contact sheet: {name}")

# ── Shoulder strip (12 frames from clip A, 6×2 tile) ──
frames_dir_a = os.path.join(EVIDENCE_DIR, "seq_clip_a_sorpresa")
pngs_a = sorted(glob.glob(os.path.join(frames_dir_a, "frame_*.png")))
if pngs_a:
    step = max(1, len(pngs_a) // 12)
    selected = pngs_a[::step][:12]
    while len(selected) < 12:
        selected.append(selected[-1])
    inputs = " ".join(f'-i "{f}"' for f in selected)
    out_strip = os.path.join(EVIDENCE_DIR, "shoulder_strip_0_150.png")
    filter_str = (
        f"[0:v][1:v][2:v][3:v][4:v][5:v][6:v][7:v][8:v][9:v][10:v][11:v]"
        f"xstack=inputs=12:layout="
        f"0_0|w0_0|w0+w1_0|w0+w1+w2_0|w0+w1+w2+w3_0|w0+w1+w2+w3+w4_0|"
        f"0_h0|w0_h0|w0+w1_h0|w0+w1+w2_h0|w0+w1+w2+w3_h0|w0+w1+w2+w3+w4_h0"
    )
    run(f'"{FFMPEG}" -y {inputs} -filter_complex "{filter_str}" -frames:v 1 "{out_strip}"',
        f"Shoulder strip 6×2")

# ── Montage: concat 3 clips ──
concat_list = os.path.join(EVIDENCE_DIR, "concat.txt")
with open(concat_list, "w") as f:
    for name in ["clip_a_sorpresa", "clip_b_walk", "clip_c_idle"]:
        f.write(f"file '{name}.mp4'\n")

out_montage = os.path.join(EVIDENCE_DIR, "montaje_prueba_25d.mp4")
run(f'"{FFMPEG}" -y -f concat -safe 0 -i "{concat_list}" '
    f'-c:v libx264 -crf 18 -pix_fmt yuv420p "{out_montage}"',
    "Montage (3 clips)")

# ── Silueta (white bg, black character) ──
# Use frame 20 of clip A (arms up) for silhouette
frame20 = os.path.join(EVIDENCE_DIR, "seq_clip_a_sorpresa", "frame_0020.png")
if os.path.exists(frame20):
    out_sil = os.path.join(EVIDENCE_DIR, "silueta_sorpresa.png")
    # Threshold: anything darker than 128 -> black, rest -> white
    run(f'"{FFMPEG}" -y -i "{frame20}" -vf "lutrgb=r=if(lt(val\\,128)\\,0\\,255):g=if(lt(val\\,128)\\,0\\,255):b=if(lt(val\\,128)\\,0\\,255)" "{out_sil}"',
        "Silhouette")

# ── Tadeo in alley (rest pose, single frame) ──
# Use idle frame 1
idle_f1 = os.path.join(EVIDENCE_DIR, "seq_clip_c_idle", "frame_0001.png")
if os.path.exists(idle_f1):
    out_alley = os.path.join(EVIDENCE_DIR, "tadeo_in_alley.png")
    run(f'"{FFMPEG}" -y -i "{idle_f1}" -c:v png "{out_alley}"', "Tadeo in alley")

print("\n[POST] Done. Evidence files generated.")
# List evidence
for f in sorted(os.listdir(EVIDENCE_DIR)):
    if not f.startswith("seq_"):
        fpath = os.path.join(EVIDENCE_DIR, f)
        if os.path.isfile(fpath):
            sz = os.path.getsize(fpath)
            print(f"  {f:45s} {sz:>10,} bytes")
