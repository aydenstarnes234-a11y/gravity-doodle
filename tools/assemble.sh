#!/usr/bin/env bash
# Stitch screen-recording clips into a 1080x1920 TikTok MP4 with burned-in captions.
#
# Usage:
#   tools/assemble.sh -s content/scripts/02-csv-weekly-report.md -o out/02.mp4 [options] CLIP... | CLIP_DIR
#
# Clips go in script order: one clip per script section (HOOK, BEAT 1..4, ENDING).
# Pass a directory to use every .mp4/.mov/.mkv/.webm in it, sorted by name
# (name them 1-hook.mov, 2-beat1.mov, ... as the shot lists say).
#
# Options:
#   -s SCRIPT    script .md: trims or freezes each clip to its section length, and builds captions
#   -o OUT       output file (default: out/<script name>.mp4, or out/video.mp4)
#   -a AUDIO     voiceover audio file (otherwise the video is silent; add music/VO in TikTok)
#   -S SRT       use this SRT instead of generating one from the script
#   -f MODE      how landscape clips fill the 9:16 frame:
#                  blur (default) clip fits the width, blurred copy fills the background
#                  crop           clip fills the frame, sides cut off (good for phone recordings)
#                  pad            clip fits the width, black bars
#   -d           draft: allow [placeholders] in the script (for test cuts only, never for posting)
#   -n           no captions
#   -k           keep the temp folder (for debugging)
#
# Env: FONT (caption font, default "Arial"), FONT_SIZE (default 11; ~73px at 1920 tall).
#
# Requires: ffmpeg with libass (the "subtitles" filter), python3 (only with -s).

set -euo pipefail

W=1080
H=1920
FPS=30
HERE="$(cd "$(dirname "$0")" && pwd)"

usage() { sed -n '2,27p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
die() { echo "assemble.sh: $*" >&2; exit 1; }

SCRIPT="" OUT="" AUDIO="" SRT="" FIT="blur" DRAFT=0 NOCAPS=0 KEEP=0
while getopts ":s:o:a:S:f:dnkh" opt; do
  case "$opt" in
    s) SCRIPT="$OPTARG" ;;
    o) OUT="$OPTARG" ;;
    a) AUDIO="$OPTARG" ;;
    S) SRT="$OPTARG" ;;
    f) FIT="$OPTARG" ;;
    d) DRAFT=1 ;;
    n) NOCAPS=1 ;;
    k) KEEP=1 ;;
    h) usage 0 ;;
    :) die "-$OPTARG needs a value" ;;
    *) usage 1 ;;
  esac
done
shift $((OPTIND - 1))

command -v ffmpeg >/dev/null || die "ffmpeg not found (macOS: brew install ffmpeg)"
[ $# -gt 0 ] || die "no clips given (see -h)"

# ---- collect clips ----
CLIPS=()
if [ $# -eq 1 ] && [ -d "$1" ]; then
  while IFS= read -r f; do CLIPS+=("$f"); done < <(
    find "$1" -maxdepth 1 -type f \( -iname '*.mp4' -o -iname '*.mov' -o -iname '*.mkv' -o -iname '*.webm' \) | LC_ALL=C sort)
  [ ${#CLIPS[@]} -gt 0 ] || die "no video files in $1"
else
  for f in "$@"; do [ -f "$f" ] || die "clip not found: $f"; CLIPS+=("$f"); done
fi

# ---- section durations from the script ----
DURS=()
if [ -n "$SCRIPT" ]; then
  [ -f "$SCRIPT" ] || die "script not found: $SCRIPT"
  while IFS= read -r d; do DURS+=("$d"); done < <(python3 "$HERE/caption.py" "$SCRIPT" --durations)
  if [ ${#DURS[@]} -ne ${#CLIPS[@]} ]; then
    die "script has ${#DURS[@]} sections but ${#CLIPS[@]} clips were given; give one clip per section"
  fi
fi

AUDIO_ABS=""
if [ -n "$AUDIO" ]; then
  [ -f "$AUDIO" ] || die "audio not found: $AUDIO"
  AUDIO_ABS="$(cd "$(dirname "$AUDIO")" && pwd)/$(basename "$AUDIO")"
fi

case "$FIT" in
  blur) VF="split[a][b];[a]scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},boxblur=30:5,eq=brightness=-0.15[bg];[b]scale=${W}:${H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2" ;;
  crop) VF="scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H}" ;;
  pad)  VF="scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2:black" ;;
  *) die "unknown fit mode: $FIT (blur, crop, pad)" ;;
esac

if [ -z "$OUT" ]; then
  if [ -n "$SCRIPT" ]; then OUT="out/$(basename "${SCRIPT%.*}").mp4"; else OUT="out/video.mp4"; fi
fi
mkdir -p "$(dirname "$OUT")"
OUT_ABS="$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/assemble.XXXXXX")"
if [ "$KEEP" -eq 0 ]; then trap 'rm -rf "$TMP"' EXIT; else echo "temp files kept in $TMP" >&2; fi

# ---- captions (checked before any slow encoding) ----
CAPS=0
if [ "$NOCAPS" -eq 0 ]; then
  if [ -n "$SRT" ]; then
    [ -f "$SRT" ] || die "SRT not found: $SRT"
    cp "$SRT" "$TMP/captions.srt"; CAPS=1
  elif [ -n "$SCRIPT" ]; then
    extra=(); [ "$DRAFT" -eq 1 ] && extra=(--allow-brackets)
    python3 "$HERE/caption.py" "$SCRIPT" -o "$TMP/captions.srt" ${extra[@]+"${extra[@]}"} \
      || die "script failed its checks (fix it, or use -d for a draft cut)"
    CAPS=1
  else
    echo "no -s or -S given: exporting without captions" >&2
  fi
fi

FF=(ffmpeg -hide_banner -loglevel error -y)
ENC=(-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r "$FPS")

# ---- 1. normalize each clip to 1080x1920, fixed fps, exact section length ----
: > "$TMP/list.txt"
for i in "${!CLIPS[@]}"; do
  clip="${CLIPS[$i]}"
  seg="$TMP/seg$(printf '%02d' "$i").mp4"
  if [ ${#DURS[@]} -gt 0 ]; then
    d="${DURS[$i]}"
    echo "clip $((i + 1))/${#CLIPS[@]}: $(basename "$clip") -> ${d}s" >&2
    # tpad freezes the last frame if the clip is shorter than its section; -t cuts it if longer.
    "${FF[@]}" -i "$clip" -an -vf "fps=${FPS},${VF},setsar=1,tpad=stop_mode=clone:stop_duration=${d}" \
      -t "$d" "${ENC[@]}" "$seg"
  else
    echo "clip $((i + 1))/${#CLIPS[@]}: $(basename "$clip")" >&2
    "${FF[@]}" -i "$clip" -an -vf "fps=${FPS},${VF},setsar=1" "${ENC[@]}" "$seg"
  fi
  echo "file '$(basename "$seg")'" >> "$TMP/list.txt"
done

# ---- 2. join ----
"${FF[@]}" -f concat -safe 0 -i "$TMP/list.txt" -c copy "$TMP/joined.mp4"

# White bold text, black outline, centered, sitting above TikTok's bottom UI.
# Sizes are in libass's 384x288 reference space and scale with the video height.
STYLE="FontName=${FONT:-Arial},FontSize=${FONT_SIZE:-11},Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.2,Shadow=0,Alignment=2,MarginV=75,MarginL=20,MarginR=20"

# ---- 3. final export ----
cd "$TMP"   # relative paths keep the subtitles filter away from quoting trouble
VFINAL="null"
[ "$CAPS" -eq 1 ] && VFINAL="subtitles=captions.srt:force_style='${STYLE}'"

if [ -n "$AUDIO_ABS" ]; then
  # Audio is padded with silence or cut so it matches the video length exactly.
  "${FF[@]}" -i joined.mp4 -i "$AUDIO_ABS" -vf "$VFINAL" -af apad -map 0:v -map 1:a -shortest \
    "${ENC[@]}" -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$OUT_ABS"
else
  # Silent AAC track: some apps reject video files with no audio stream at all.
  "${FF[@]}" -i joined.mp4 -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=48000 -vf "$VFINAL" \
    -map 0:v -map 1:a -shortest "${ENC[@]}" -c:a aac -b:a 128k -movflags +faststart "$OUT_ABS"
fi

echo "done: $OUT" >&2
if command -v ffprobe >/dev/null; then
  ffprobe -v error -select_streams v:0 -show_entries stream=width,height:format=duration \
    -of default=nw=1 "$OUT_ABS" | tr '\n' ' ' >&2; echo >&2
fi
