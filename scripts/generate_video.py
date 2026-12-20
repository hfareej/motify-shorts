"""
Assembles the final vertical (1080x1920) video as an IMAGE SLIDESHOW
(not a single video clip): each image gets a slow Ken Burns zoom, and
consecutive images crossfade into each other. Captions are burned in on
top, timed to the voice-over, independently of how many images there are.

Usage:
  python generate_video.py "img1.jpg,img2.jpg,img3.jpg" voice.wav music.mp3 \
      lines.json brand_text output.mp4
"""
import json
import os
import re
import subprocess
import sys

TRANSITION = 1.0  # seconds of crossfade (overridden per mood)

# Per-mood look & feel: cut speed, colour grade, music level, caption motion.
STYLES = {
    "energetic": dict(
        transition=0.3, grade="eq=brightness=-0.02:contrast=1.15:saturation=1.45,unsharp=5:5:0.6",
        zoom=0.0018, music_vol=0.13,
        palette=["&H0038D8FF&", "&H009A4FFF&", "&H00FFE03D&", "&H004FFF7C&", "&H002B8AFF&", "&H00FF7DC7&"],
        start_scale=35, overshoot=135, pop_ms=(50, 110), fade_ms=0, emph_boost=1.0),
    "sad": dict(
        transition=1.3, grade="eq=brightness=-0.13:contrast=0.95:saturation=0.4,colorbalance=bs=0.10:bm=0.06:rh=-0.04,vignette=PI/5",
        zoom=0.0004, music_vol=0.17,
        palette=["&H00FFFFFF&", "&H00F0D8B8&", "&H00D8B0C8&", "&H00C8C8C8&", "&H00E8C890&", "&H00B8D0F0&"],
        start_scale=92, overshoot=100, pop_ms=(350, 450), fade_ms=450, emph_boost=0.9),
    "calm": dict(
        transition=1.0, grade="eq=brightness=-0.05:saturation=1.05",
        zoom=0.0008, music_vol=0.14,
        palette=["&H0038D8FF&", "&H00FFFFFF&", "&H00FFE03D&", "&H00F0D8B8&", "&H004FFF7C&", "&H00FF7DC7&"],
        start_scale=70, overshoot=112, pop_ms=(120, 220), fade_ms=120, emph_boost=1.0),
}
ST = STYLES["energetic"]
ICON_TINTS = {  # (r, g, b) multipliers applied to the white icon PNG
    "energetic": [(1, .85, .22), (1, .31, .6), (.24, .88, 1), (.49, 1, .31), (1, .54, .17)],
    "sad": [(.72, .85, .94)],
    "calm": [(1, .85, .22), (1, 1, 1), (.72, .93, 1)],
}
ICON_SIZE = 330
ICON_CY = 560  # vertical centre of icons (captions sit around y=960)


MOOD = "energetic"


def set_mood(mood):
    global ST, TRANSITION, MOOD
    MOOD = mood if mood in STYLES else "energetic"
    ST = STYLES.get(mood, STYLES["energetic"])
    TRANSITION = ST["transition"]


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ]
    )
    return float(out.strip())


BASE_FS = 80
EMPH_FS = 118  # punch words render ~1.5x bigger — mark them in ideas.json as **word**


def tokenize(line):
    """Splits a line into (word, is_emphasized) tokens. Mark punch words in
    content/ideas.json with **double asterisks**, e.g. "wait for the
    **perfect moment**" — every word inside the markers pops in bigger."""
    tokens = []
    for part in re.split(r"(\*\*.+?\*\*)", line):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            tokens += [(w, True) for w in part[2:-2].split()]
        else:
            tokens += [(w, False) for w in part.split()]
    return tokens


# Word colours (ASS uses BGR order). Each word gets its own colour.
PALETTE = ["&H0038D8FF&",  # yellow
           "&H009A4FFF&",  # hot pink
           "&H00FFE03D&",  # cyan
           "&H004FFF7C&",  # lime
           "&H002B8AFF&",  # orange
           "&H00FF7DC7&",  # purple
           "&H00FFFFFF&"]  # white


def word_color(idx, emphasized):
    return ST["palette"][idx % 6]  # cycles 6 colours; neighbours never match


def word_run(word, emphasized, idx):
    size = int(EMPH_FS * ST["emph_boost"]) if emphasized else BASE_FS
    return f"{{\\fs{size}\\c{word_color(idx, emphasized)}}}{word}"


def build_ass(lines, duration, ass_path, font="Poppins"):
    """Builds TikTok/Reels-style kinetic captions: within each line's time
    slot, words pop in one at a time (scale + fade "pop" animation, with
    marked punch-words rendered larger) and accumulate into the full
    phrase, instead of the whole line appearing at once. Alternates
    white/yellow per line for visual rhythm, matching the high-performing
    reference reels."""
    n = len(lines)
    per_line = duration / n

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: White,{font},{BASE_FS},&H00FFFFFF,&H00000000,&H80000000,1,1,7,3,5,60,60,740
Style: Yellow,{font},{BASE_FS},&H0038D0FE,&H00000000,&H80000000,1,1,7,3,5,60,60,740

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def fmt_time(t):
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = t % 60
        return f"{h:d}:{m:02d}:{s:05.2f}"

    events = []
    gidx = 0
    for i, line in enumerate(lines):
        line_start = i * per_line
        line_end = (i + 1) * per_line
        style = "White" if i % 2 == 0 else "Yellow"

        words = tokenize(line)
        k = max(len(words), 1)
        slot = (line_end - line_start) / k

        for wi in range(k):
            seg_start = line_start + wi * slot
            seg_end = line_end if wi == k - 1 else line_start + (wi + 1) * slot
            seg_dur_ms = int((seg_end - seg_start) * 1000)
            pop_dur = min(ST["pop_ms"][1], max(ST["pop_ms"][0], seg_dur_ms // 3))

            built = " ".join(word_run(w, e, gidx + j) for j, (w, e) in enumerate(words[:wi]))
            new_word, new_emph = words[wi]
            size = int(EMPH_FS * ST["emph_boost"]) if new_emph else BASE_FS
            prefix = f"{built} " if built else ""
            pop_tag = (
                "{\\fs%d\\c%s\\fscx%d\\fscy%d\\alpha&HFF&"
                "\\t(0,%d,\\fscx%d\\fscy%d\\alpha&H00&)"
                "\\t(%d,%d,\\fscx100\\fscy100)}"
                % (size, word_color(gidx + wi, new_emph), ST["start_scale"], ST["start_scale"],
                   pop_dur, ST["overshoot"], ST["overshoot"], pop_dur, pop_dur + 110)
            )
            text = f"{prefix}{pop_tag}{new_word}"
            if wi == k - 1:
                gidx += k
            events.append(
                f"Dialogue: 0,{fmt_time(seg_start)},{fmt_time(seg_end)},{style},,0,0,0,,{text}"
            )

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events) + "\n")


def build_slideshow(images, per_image_len, fps=30):
    """Returns (ffmpeg input args, filter_complex string, output label)."""
    n = len(images)
    frames = int(per_image_len * fps)
    inputs = []
    scale_filters = []
    for i, img in enumerate(images):
        if img.lower().endswith((".mp4", ".mov", ".webm")):
            inputs += ["-stream_loop", "-1", "-t", str(per_image_len), "-i", img]
            scale_filters.append(
                f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                f"crop=1080:1920,setsar=1,fps={fps},format=yuv420p,"
                f"{ST['grade']},setpts=PTS-STARTPTS[v{i}]"
            )
            continue
        inputs += ["-loop", "1", "-t", str(per_image_len), "-i", img]
        zoom_dir = f"zoom+{ST['zoom']}" if i % 2 == 0 else f"zoom-{ST['zoom']}"
        # keep zoom within a sane range either way
        zexpr = f"min({zoom_dir},1.18)" if i % 2 == 0 else f"max({zoom_dir},1.0)"
        scale_filters.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1,{ST['grade']},"
            f"zoompan=z='{zexpr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"s=1080x1920:fps={fps}[v{i}]"
        )

    xfade_parts = []
    prev_label = "v0"
    cumulative = per_image_len
    for i in range(1, n):
        offset = cumulative - TRANSITION
        out_label = f"vx{i}"
        xfade_parts.append(
            f"[{prev_label}][v{i}]xfade=transition=fade:duration={TRANSITION}:offset={offset}[{out_label}]"
        )
        prev_label = out_label
        cumulative = cumulative + per_image_len - TRANSITION

    filter_complex = ";".join(scale_filters + xfade_parts)
    total_duration = cumulative
    return inputs, filter_complex, prev_label, total_duration


def icon_filters(icon_paths, base_idx, per_line, lines_n, video_label):
    """Animated icon per caption line: pops in with overshoot, floats gently,
    fades out. Returns (extra ffmpeg inputs, filter string, final label)."""
    inputs, parts, last = [], [], video_label
    bob_amp, bob_spd = {"energetic": (18, 9), "sad": (8, 2.2)}.get(MOOD, (11, 4))
    tints = ICON_TINTS.get(MOOD, ICON_TINTS["calm"])
    for i, path in enumerate(icon_paths[:lines_n]):
        if not path or not os.path.exists(path):
            continue
        st, en = i * per_line + 0.05, (i + 1) * per_line - 0.05
        idx = base_idx + len(inputs) // 6
        inputs += ["-loop", "1", "-t", f"{en - st + 0.6:.2f}", "-i", path]
        r, g, b = tints[i % len(tints)]
        u = f"(t-{st:.3f})"
        pop = (f"if(lt({u},0.2),{u}/0.2*1.22,if(lt({u},0.34),1.22-({u}-0.2)/0.14*0.22,1))")
        parts.append(
            f"[{idx}:v]format=rgba,colorchannelmixer=rr={r}:gg={g}:bb={b},"
            f"fade=t=in:st=0:d=0.15:alpha=1,fade=t=out:st={en - st - 0.3:.2f}:d=0.3:alpha=1,"
            f"setpts=PTS-STARTPTS+{st:.3f}/TB,"
            f"scale=w='max(2,{ICON_SIZE}*({pop}))':h='max(2,{ICON_SIZE}*({pop}))':eval=frame[ic{i}]"
        )
        out = f"vi{i}"
        parts.append(
            f"[{last}][ic{i}]overlay=x='(W-w)/2':"
            f"y='{ICON_CY}-h/2+{bob_amp}*sin({bob_spd}*t)':"
            f"enable='between(t,{st:.3f},{en:.3f})':eof_action=pass[{out}]"
        )
        last = out
    return inputs, ";".join(parts), last


def main():
    images_csv, voice_path, music_path, lines_json, brand_text, out_path = sys.argv[1:7]
    set_mood(sys.argv[7] if len(sys.argv) > 7 else "energetic")
    images = images_csv.split(",")
    lines = json.loads(lines_json)

    voice_dur = ffprobe_duration(voice_path)
    target_total = voice_dur + 1.0

    n = len(images)
    # per-image length so that the slideshow (with crossfades eating into
    # the total) ends up roughly matching the narration length
    per_image_len = (target_total + (n - 1) * TRANSITION) / n

    img_inputs, slideshow_filter, video_label, slideshow_dur = build_slideshow(images, per_image_len)

    ass_path = "/tmp/captions.ass"
    build_ass(lines, voice_dur, ass_path)

    icons = [x for x in (sys.argv[8].split(",") if len(sys.argv) > 8 else [])]
    icon_inputs, icon_filter, video_label = icon_filters(
        icons, n + 2, voice_dur / len(lines), len(lines), video_label)
    if icon_filter:
        slideshow_filter = slideshow_filter + ";" + icon_filter

    final_filter = (
        f"{slideshow_filter};"
        f"[{video_label}]ass={ass_path},"
        f"drawtext=text='{brand_text}':fontcolor=white@0.85:fontsize=42:"
        f"x=40:y=60:box=1:boxcolor=black@0.4:boxborderw=14[vout];"
        f"[{n}:a]volume=1.0,asplit=2[voice][vsc];"
        f"[{n+1}:a]atrim=0:{slideshow_dur},volume={ST['music_vol']}[musicraw];"
        # duck the music under the voice (sidechain) so narration stays clear
        f"[musicraw][vsc]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=350[music];"
        f"[voice][music]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
    )

    cmd = (
        ["ffmpeg", "-y"]
        + img_inputs
        + ["-i", voice_path, "-i", music_path] + icon_inputs
        + ["-filter_complex", final_filter]
        + ["-map", "[vout]", "-map", "[aout]"]
        + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"]
        + ["-t", str(slideshow_dur)]
        + [out_path]
    )
    subprocess.run(cmd, check=True)
    print(f"Saved final slideshow video to {out_path} ({slideshow_dur:.1f}s, {n} images)")


if __name__ == "__main__":
    main()
