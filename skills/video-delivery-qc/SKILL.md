---
name: video-delivery-qc
description: >-
  Use when preparing, auditing, or shipping AI-generated, Remotion, Three.js,
  Blender, or screen-recorded videos (16:9 landscape or 9:16 vertical Shorts/Reels/TikTok)
  to run a deterministic media QC gate (ffprobe stream validation, ITU-R BS.1770 /
  EBU R128 loudness check, mobile file-size budget, and visual contact-sheet generation)
  before delivery.
---

# Video Delivery QC Gate

Run this deterministic quality gate before shipping or publishing any generated, rendered, or edited video. Never rely solely on "render exited 0" or prompt quality—verify streams, audio loudness, file-size budget, and rendered frames.

## 4-Stage Delivery Workflow

### Stage 1: 3-Frame Look-Dev Pre-Flight (Before Full Renders)
Before spending GPU minutes or full render cycles on a long sequence:
1. Render 3 representative frames (opening hook, mid-action peak, final CTA/climax) at target resolution.
2. Inspect those frames visually for contrast, text safe-areas, aspect ratio distortion, and clipping.
3. Only proceed to the full-length render once the 3 Look-Dev frames pass visual review.

### Stage 2: Deterministic CLI QC (`scripts/video_qc.py`)
Run [video_qc.py](./scripts/video_qc.py) against the rendered artifact:

```bash
# Landscape 1080p master + contact sheet
python -B scripts/video_qc.py output.mp4 \
  --profile landscape_1080p \
  --contact-sheet contact_sheet.png \
  --json

# Vertical 9:16 Shorts / Reels / TikTok with 30 MB mobile cap
python -B scripts/video_qc.py output_vertical.mp4 \
  --profile vertical_shorts \
  --max-size-mb 30 \
  --contact-sheet contact_sheet_vertical.png \
  --json
```

Exit codes:
- `0`: All deterministic checks passed (`"status": "pass"`).
- `1`: One or more QC checks failed (`"status": "fail"`). Fix the reported `failures` before shipping.
- `2`: Missing `ffmpeg`/`ffprobe` binary or unreadable input path.

### Stage 3: Visual Contact-Sheet Inspection
Generating a contact sheet is **not** passing visual QA.
1. Open and inspect the generated `contact_sheet.png` directly (e.g., via image viewer or agent file read).
2. Check for black/frozen frames, text cutoffs, subtitle collisions, flickering artifacts, and abrupt cuts.
3. If you could not inspect the rendered image directly, mark visual QA as `not-run`—never report it as passed.

### Stage 4: Provenance & Asset-Rights Checklist
Verify audio/visual provenance, platform aspect ratios, and mobile delivery targets against [delivery-checklist.md](./references/delivery-checklist.md).
