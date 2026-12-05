"""FFmpeg assembly, contact sheets, storyboards, and museum-grade archival graphic overlays."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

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
    """Composite high-contrast, mobile-readable museum archival graphics (IBM Plex Mono/Sans + #659F9C)."""
    cfg = load_yaml("config/channel.yaml")
    fonts = cfg["typography"]["font_paths"]
    img = Image.open(image_path).convert("RGBA")
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    mono_tag = _load_font(fonts["mono_medium"], max(18, int(h * 0.0185)))
    sans_title = _load_font(fonts["sans_bold"], max(24, int(h * 0.0255)))
    mono_sub = _load_font(fonts["mono_medium"], max(16, int(h * 0.0168)))
    mono_scale = _load_font(fonts["mono_medium"], max(22, int(h * 0.0225)))

    teal = (101, 159, 156, 255)        # #659F9C
    teal_bright = (128, 196, 192, 255) # high-contrast leader accent
    ivory = (246, 238, 225, 255)       # crisp mobile-readable warm ivory
    amber_soft = (226, 174, 108, 248)  # #D8A05C warm note highlight
    panel_bg = (20, 24, 28, 228)       # high-contrast #191D21 card

    margin_x = int(w * 0.032)
    margin_y = int(h * 0.032)

    dot_r = max(6, int(h * 0.006))
    w_tag = draw.textbbox((0, 0), tag_code, font=mono_tag)[2] + dot_r * 2 + 28
    w_lbl = draw.textbbox((0, 0), primary_label, font=sans_title)[2]
    w_note = draw.textbbox((0, 0), secondary_note, font=mono_sub)[2] if secondary_note else 0
    badge_w = max(w_tag, w_lbl, w_note) + 42
    badge_h = int(h * 0.106) if secondary_note else int(h * 0.078)

    draw.rounded_rectangle(
        [margin_x, margin_y, margin_x + badge_w, margin_y + badge_h],
        radius=8,
        fill=panel_bg,
        outline=(101, 159, 156, 185),
        width=2,
    )
    cx = margin_x + 20
    cy = margin_y + 21
    draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=teal_bright)
    draw.text((cx + 15, margin_y + 10), tag_code, font=mono_tag, fill=teal_bright)
    draw.text((margin_x + 18, margin_y + 36), primary_label, font=sans_title, fill=ivory)
    if secondary_note:
        draw.text((margin_x + 18, margin_y + 72), secondary_note, font=mono_sub, fill=amber_soft)

    # Mobile-legible right-side vertical depth scale & callout pills aligned to cutaway surface (0.092*h) and 85m well (0.952*h)
    if scale_markers:
        ruler_x = int(w * 0.955)
        y_top = int(h * 0.094)
        y_bot = int(h * 0.950)
        draw.line([(ruler_x, y_top), (ruler_x, y_bot)], fill=teal_bright, width=3)

        for frac, label in scale_markers:
            yy = int(y_top + frac * (y_bot - y_top))
            bbox = draw.textbbox((0, 0), label, font=mono_scale)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            pad_x, pad_y = 14, 7
            pill_r = ruler_x - 20
            pill_l = pill_r - tw - pad_x * 2

            leader_start_x = int(w * 0.56) if frac < 0.60 else int(w * 0.545)
            draw.line([(leader_start_x, yy), (pill_l, yy)], fill=(128, 196, 192, 205), width=2)
            draw.ellipse([leader_start_x - 5, yy - 5, leader_start_x + 5, yy + 5], fill=teal_bright)

            draw.line([(pill_r, yy), (ruler_x + 10, yy)], fill=teal_bright, width=3)
            draw.ellipse([ruler_x - 5, yy - 5, ruler_x + 5, yy + 5], fill=ivory)

            draw.rounded_rectangle(
                [pill_l, yy - th // 2 - pad_y, pill_r, yy + th // 2 + pad_y],
                radius=6,
                fill=panel_bg,
                outline=(101, 159, 156, 215),
                width=2,
            )
            draw.text((pill_l + pad_x, yy - th // 2 - 2), label, font=mono_scale, fill=ivory)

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
    draw.text((pad, 20), "HUMANS, APPARENTLY — EP001 DERINKUYU VISUAL SHEET (V2)", font=sans_b, fill=(216, 160, 92))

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
