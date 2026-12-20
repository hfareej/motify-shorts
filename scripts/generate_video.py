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
import re
import subprocess
import sys

TRANSITION = 1.0  # seconds of crossfade between images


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
    return PALETTE[idx % 6]  # cycles 6 bright colours; neighbours never match


def word_run(word, emphasized, idx):
    size = EMPH_FS if emphasized else BASE_FS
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
            pop_dur = min(150, max(60, seg_dur_ms // 3))

            built = " ".join(word_run(w, e, gidx + j) for j, (w, e) in enumerate(words[:wi]))
            new_word, new_emph = words[wi]
            size = EMPH_FS if new_emph else BASE_FS
            prefix = f"{built} " if built else ""
            pop_tag = (
                f"{{\\fs{size}\\c{word_color(gidx + wi, new_emph)}\\fscx40\\fscy40\\alpha&HFF&"
                f"\\t(0,{pop_dur},\\fscx128\\fscy128\\alpha&H00&)"
                f"\\t({pop_dur},{pop_dur+110},\\fscx100\\fscy100)}}"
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
                f"eq=brightness=-0.07:saturation=1.1,setpts=PTS-STARTPTS[v{i}]"
            )
            continue
        inputs += ["-loop", "1", "-t", str(per_image_len), "-i", img]
        zoom_dir = "zoom+0.0008" if i % 2 == 0 else "zoom-0.0008"
        # keep zoom within a sane range either way
        zexpr = f"min({zoom_dir},1.18)" if i % 2 == 0 else f"max({zoom_dir},1.0)"
        scale_filters.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1,"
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


def main():
    images_csv, voice_path, music_path, lines_json, brand_text, out_path = sys.argv[1:7]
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

    final_filter = (
        f"{slideshow_filter};"
        f"[{video_label}]ass={ass_path},"
        f"drawtext=text='{brand_text}':fontcolor=white@0.85:fontsize=42:"
        f"x=40:y=60:box=1:boxcolor=black@0.4:boxborderw=14[vout];"
        f"[{n}:a]volume=1.0[voice];"
        f"[{n+1}:a]atrim=0:{slideshow_dur},volume=0.22[music];"
        f"[voice][music]amix=inputs=2:duration=first:dropout_transition=2[aout]"
    )

    cmd = (
        ["ffmpeg", "-y"]
        + img_inputs
        + ["-i", voice_path, "-i", music_path]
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
