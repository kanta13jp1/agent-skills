# Video Delivery QC Reference & Checklist

## 1. Standard Profiles

| Profile | Width x Height | Recommended Use | Audio Requirement |
|---|---|---|---|
| `landscape_1080p` | `1920x1080` (16:9) | YouTube, product demos, documentation embeds | AAC, >= 44.1 kHz, `-14.0 LUFS ± 2.5 LU` |
| `vertical_shorts` | `1080x1920` (9:16) | YouTube Shorts, TikTok, Instagram Reels | AAC, >= 44.1 kHz, `-14.0 LUFS ± 2.5 LU` |
| `any` | Any even dimensions > 0 | Custom aspect ratios / quick sanity check | AAC (unless `--allow-silent`) |

## 2. Audio & Loudness Targets (ITU-R BS.1770 / EBU R128)

- **Codec**: `aac` (broadest compatibility across iOS Safari, Android, and desktop browsers; avoids silent playback bugs from Opus/Vorbis inside MP4).
- **Integrated Loudness (`I`)**: Target **`-14.0 LUFS`** (typical acceptance tolerance: `-16.5` to `-11.5 LUFS`, i.e., `± 2.5 LU`) to align with YouTube and social feed normalization without pumping.
- **True Peak (`dBTP`)**: **`<= -1.0 dBTP`** to prevent inter-sample clipping after AAC lossy encoding.
- **Silent Videos**: Pass `--allow-silent` explicitly only when an intentionally mute loop/GIF-replacement is expected.

## 3. File Size & Mobile Share Budget

- **Mobile-ready limit**: Aim for **`<= 30 MB`** (`--max-size-mb 30`) for messaging apps, mobile review links, and fast social uploads.
- **Duration sanity**: Verify `duration >= 0.5s` (`--min-duration`) to catch truncated or failed mux outputs.

## 4. Visual Contact-Sheet Red Flags

Inspect the generated contact sheet for:
- Leading or trailing black/blank frames exceeding 0.5 seconds.
- Identical consecutive tiles indicating a frozen render or stalled frame loop.
- UI overlays, captions, or subtitles clipped at 16:9 or 9:16 safe-zone edges.
- Stretched or squashed aspect ratios.
- Severe compression blocking or banding in dark gradients.

## 5. Provenance & Licensing Gate

Before publishing externally:
- Confirm all fonts, BGM tracks, sound effects, and B-roll clips are either procedurally generated or properly licensed for commercial/OSS distribution.
- Keep raw third-party copyrighted clips out of public repositories.
