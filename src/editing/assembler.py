"""FFmpeg assembly, contact sheets, storyboards, and archival graphic overlays."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from src.config_loader import PROJECT_ROOT, load_yaml


def _load_font(path_str: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = Path(path_str)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    if p.exists():
        return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def apply_archival_overlay(
    image_path: Path,
    dst_path: Path,
    tag_code: str,
    primary_label: str,
    secondary_note: Optional[str] = None,
    scale_markers: Optional[List[Tuple[float, str]]] = None,
) -> Path:
    """Composite restrained archival interface graphics (IBM Plex Mono/Sans + muted teal #659F9C)."""
    cfg = load_yaml("config/channel.yaml")
    fonts = cfg["typography"]["font_paths"]
    img = Image.open(image_path).convert("RGBA")
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    mono_sm = _load_font(fonts["mono_medium"], max(16, int(h * 0.017)))
    sans_md = _load_font(fonts["sans_medium"], max(20, int(h * 0.022)))
    mono_xs = _load_font(fonts["mono_regular"], max(14, int(h * 0.015)))

    teal = (101, 159, 156, 235)       # #659F9C
    sand = (232, 220, 204, 240)       # readable warm sand
    muted = (182, 161, 138, 210)      # #B6A18A
    panel_bg = (25, 29, 33, 196)      # #191D21 translucent

    margin_x = int(w * 0.06)
    margin_y = int(h * 0.065)

    # Restrained top-left archival badge with single muted-teal optical dot (auto-sized width)
    dot_r = max(5, int(h * 0.006))
    w_tag = draw.textbbox((0, 0), tag_code, font=mono_sm)[2] + dot_r * 2 + 24
    w_lbl = draw.textbbox((0, 0), primary_label, font=sans_md)[2]
    w_note = draw.textbbox((0, 0), secondary_note, font=mono_xs)[2] if secondary_note else 0
    badge_w = max(w_tag, w_lbl, w_note) + 40
    badge_h = int(h * 0.096) if secondary_note else int(h * 0.072)
    draw.rounded_rectangle(
        [margin_x, margin_y, margin_x + badge_w, margin_y + badge_h],
        radius=6,
        fill=panel_bg,
        outline=(101, 159, 156, 110),
        width=1,
    )
    cx = margin_x + 18
    cy = margin_y + 20
    draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=teal)
    draw.text((cx + 14, margin_y + 10), tag_code, font=mono_sm, fill=teal)
    draw.text((margin_x + 16, margin_y + 34), primary_label, font=sans_md, fill=sand)
    if secondary_note:
        draw.text((margin_x + 16, margin_y + 64), secondary_note, font=mono_xs, fill=muted)

    # Optional right-side vertical depth scale markers for cutaway scenes
    if scale_markers:
        ruler_x = int(w * 0.88)
        y_top = int(h * 0.16)
        y_bot = int(h * 0.87)
        draw.line([(ruler_x, y_top), (ruler_x, y_bot)], fill=(101, 159, 156, 165), width=2)
        for frac, label in scale_markers:
            yy = int(y_top + frac * (y_bot - y_top))
            draw.line([(ruler_x - 12, yy), (ruler_x + 8, yy)], fill=teal, width=2)
            bbox = draw.textbbox((0, 0), label, font=mono_xs)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            pad = 5
            draw.rounded_rectangle(
                [ruler_x - tw - 22 - pad, yy - th // 2 - pad, ruler_x - 16 + pad, yy + th // 2 + pad],
                radius=4,
                fill=panel_bg,
            )
            draw.text((ruler_x - tw - 20, yy - th // 2 - 1), label, font=mono_xs, fill=sand)

    out = Image.alpha_composite(img, overlay).convert("RGB")
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst_path, quality=95)
    return dst_path


def build_contact_sheet(
    images_with_captions: List[Tuple[Path, str]],
    dst_jpg: Path,
    cols: int = 3,
    tile_w: int = 600,
    tile_h: int = 338,
) -> Path:
    cfg = load_yaml("config/channel.yaml")
    fonts = cfg["typography"]["font_paths"]
    mono = _load_font(fonts["mono_regular"], 15)
    sans_b = _load_font(fonts["sans_bold"], 22)

    rows = max(1, (len(images_with_captions) + cols - 1) // cols)
    pad = 24
    cap_h = 38
    header_h = 64
    sheet_w = pad + cols * (tile_w + pad)
    sheet_h = header_h + pad + rows * (tile_h + cap_h + pad)

    sheet = Image.new("RGB", (sheet_w, sheet_h), (25, 29, 33))
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 20), "HUMANS, APPARENTLY — EP001 DERINKUYU VISUAL SHEET", font=sans_b, fill=(216, 160, 92))

    for idx, (img_path, caption) in enumerate(images_with_captions):
        r = idx // cols
        c = idx % cols
        x = pad + c * (tile_w + pad)
        y = header_h + pad + r * (tile_h + cap_h + pad)
        if img_path.exists():
            im = Image.open(img_path).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + tile_w, y + tile_h], outline=(101, 159, 156), width=1)
        draw.text((x + 4, y + tile_h + 8), caption[:56], font=mono, fill=(182, 161, 138))

    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dst_jpg, "JPEG", quality=92)
    return dst_jpg


def assemble_mp4_from_frames_and_audio(
    frames_glob_dir: Path,
    audio_wav: Path,
    dst_mp4: Path,
    fps: int = 30,
    crf: int = 18,
    preset: str = "medium",
    audio_bitrate: str = "192k",
) -> Path:
    dst_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(fps),
        "-pattern_type", "glob",
        "-i", str(frames_glob_dir / "*.png"),
        "-i", str(audio_wav),
        "-c:v", "libx264",
        "-crf", str(crf),
        "-preset", preset,
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", audio_bitrate,
        "-ar", "48000",
        "-ac", "2",
        "-movflags", "+faststart",
        "-shortest",
        str(dst_mp4),
    ]
    subprocess.run(cmd, check=True)
    return dst_mp4
