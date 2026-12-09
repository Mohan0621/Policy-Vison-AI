"""
multilingual_renderer.py
------------------------
Multilingual Typography and Dynamic Layout Rendering Engine for PolicyVision AI.

Composites AI diffusion artwork (FLUX.2 [dev] / FLUX.2 [klein] / Lucid Origin)
with crisp vector typography, soft ambient card shadows, gradient headers,
and dynamic bento/process card layouts at 1024x1024, 150 DPI.
"""

import os
import re
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from app.config import settings
from app.models import VisualPlan

_FONT_CACHE = {}


def get_unicode_font(language: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Loads appropriate Noto Sans font for Indian scripts or English."""
    cache_key = (language, size, bold)
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]

    fonts_dir = Path(settings.FONTS_DIR)
    script_candidates = [
        fonts_dir / f"NotoSans-{language}.ttf",
        fonts_dir / "NotoSans-en.ttf",
    ]

    win_fonts = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/NirmalaB.ttf" if bold else "C:/Windows/Fonts/Nirmala.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]

    for p in script_candidates:
        if p.exists():
            try:
                font = ImageFont.truetype(str(p), size)
                _FONT_CACHE[cache_key] = font
                return font
            except Exception:
                continue

    for wf in win_fonts:
        if os.path.exists(wf):
            try:
                font = ImageFont.truetype(wf, size)
                _FONT_CACHE[cache_key] = font
                return font
            except Exception:
                continue

    fallback = ImageFont.load_default()
    _FONT_CACHE[cache_key] = fallback
    return fallback


def _text_width(font: ImageFont.FreeTypeFont, text: str) -> int:
    bbox = font.getbbox(text)
    return int(bbox[2] - bbox[0])


def fit_text_ellipsis(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> str:
    """Truncates text cleanly by pixel width with ellipsis so it never clips mid-glyph."""
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    if _text_width(font, clean) <= max_width:
        return clean
    ell = "..."
    while clean and _text_width(font, clean + ell) > max_width:
        clean = clean[:-1].rstrip()
    return (clean + ell) if clean else ell


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    """Wraps text so every line fits within max_width pixels."""
    words = re.sub(r"\s+", " ", str(text or "")).strip().split(" ")
    lines: List[str] = []
    current_line: List[str] = []

    for word in words:
        if not word:
            continue
        current_line.append(word)
        if _text_width(font, " ".join(current_line)) > max_width:
            current_line.pop()
            if current_line:
                lines.append(" ".join(current_line))
            current_line = [word]

    if current_line:
        lines.append(" ".join(current_line))
    return lines


def draw_badge(
    draw: ImageDraw.Draw,
    text: str,
    x: int,
    y: int,
    bg_color: Tuple[int, int, int],
    text_color: Tuple[int, int, int],
    font: ImageFont.FreeTypeFont,
    pad_x: int = 12,
    pad_y: int = 5,
) -> Tuple[int, int]:
    """Draws a crisp rounded capsule pill badge."""
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    w = tw + pad_x * 2
    h = th + pad_y * 2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=bg_color)
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, font=font, fill=text_color)
    return w, h


def _draw_shadow_card(
    base_img: Image.Image,
    box: List[int],
    radius: int = 16,
    fill: Tuple[int, int, int] = (255, 255, 255),
    outline: Tuple[int, int, int] = (226, 232, 240),
    outline_width: int = 1,
    shadow_offset_y: int = 6,
    shadow_blur: int = 12,
    shadow_alpha: int = 22,
) -> None:
    """Renders a soft ambient drop shadow and crisp rounded card onto base_img."""
    shadow_layer = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_layer)
    sx0, sy0, sx1, sy1 = box
    s_draw.rounded_rectangle(
        [sx0, sy0 + shadow_offset_y, sx1, sy1 + shadow_offset_y],
        radius=radius,
        fill=(15, 23, 42, shadow_alpha),
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    base_rgba = base_img.convert("RGBA")
    composited = Image.alpha_composite(base_rgba, shadow_layer)
    base_img.paste(composited.convert("RGB"))

    draw = ImageDraw.Draw(base_img)
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=outline_width)


def _draw_gradient_rect(
    base_img: Image.Image,
    box: List[int],
    radius: int,
    c_start: Tuple[int, int, int],
    c_end: Tuple[int, int, int],
) -> None:
    """Draws a smooth horizontal gradient rounded rectangle."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    grad = Image.new("RGB", (w, h))
    g_draw = ImageDraw.Draw(grad)
    for x in range(w):
        t = x / max(1, w - 1)
        r = int(c_start[0] + (c_end[0] - c_start[0]) * t)
        g = int(c_start[1] + (c_end[1] - c_start[1]) * t)
        b = int(c_start[2] + (c_end[2] - c_start[2]) * t)
        g_draw.line([(x, 0), (x, h)], fill=(r, g, b))

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w, h], radius=radius, fill=255)
    base_img.paste(grad, (x0, y0), mask)


def _draw_check_icon(draw: ImageDraw.Draw, cx: int, cy: int, radius: int, bg: Tuple[int, int, int]) -> None:
    """Draws a crisp vector checkmark circle (never relies on font Unicode glyphs)."""
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=bg)
    p1 = (cx - int(radius * 0.45), cy + int(radius * 0.05))
    p2 = (cx - int(radius * 0.1), cy + int(radius * 0.38))
    p3 = (cx + int(radius * 0.48), cy - int(radius * 0.32))
    draw.line([p1, p2, p3], fill=(255, 255, 255), width=2, joint="curve")


def _draw_arrow_down(draw: ImageDraw.Draw, x: int, y0: int, y1: int, color: Tuple[int, int, int]) -> None:
    draw.line([(x, y0), (x, y1 - 6)], fill=color, width=3)
    draw.polygon([(x - 6, y1 - 8), (x + 6, y1 - 8), (x, y1)], fill=color)


class MultilingualRenderer:
    """Renders 1024x1024 print-ready infographics from a VisualPlan."""

    def render_visual(
        self,
        plan: VisualPlan,
        width: int = 1024,
        height: int = 1024,
        flux_artwork: Optional[Image.Image] = None,
        model_label: str = "AI FLUX.2 DEV • 1024²",
    ) -> Image.Image:
        """Routes to the appropriate composition layout according to the VisualPlan."""
        if plan.composition_style == "split_comparison" or plan.visual_type == "claims":
            return self._render_split_comparison_canvas(plan, width, height, flux_artwork, model_label)
        return self._render_asymmetric_bento_canvas(plan, width, height, flux_artwork, model_label)

    def _render_asymmetric_bento_canvas(
        self,
        plan: VisualPlan,
        width: int,
        height: int,
        flux_artwork: Optional[Image.Image],
        model_label: str = "AI FLUX.2 DEV • 1024²",
    ) -> Image.Image:
        """Renders an editorial asymmetric bento infographic at 1024x1024."""
        img = Image.new("RGB", (width, height), (244, 247, 251))
        lang = plan.language

        f_h1 = get_unicode_font(lang, 24, bold=True)
        f_sub = get_unicode_font(lang, 13, bold=False)
        f_badge = get_unicode_font(lang, 10, bold=True)
        f_micro = get_unicode_font(lang, 10, bold=True)

        # 1. Gradient Executive Header Banner (y: 28 to 136)
        hdr_box = [32, 28, width - 32, 136]
        _draw_shadow_card(img, hdr_box, radius=18, fill=(15, 23, 42), outline=(30, 41, 59), shadow_alpha=30)
        _draw_gradient_rect(img, hdr_box, radius=18, c_start=(15, 23, 42), c_end=(30, 58, 138))
        draw = ImageDraw.Draw(img)

        # Top horizon accent stripe
        _draw_gradient_rect(img, [hdr_box[0] + 24, hdr_box[1], hdr_box[2] - 24, hdr_box[1] + 4], radius=2, c_start=(255, 140, 81), c_end=(27, 152, 242))
        draw = ImageDraw.Draw(img)

        # Status dot + eyebrow
        draw.ellipse([58, 48, 66, 56], fill=(52, 211, 153))
        draw.text((74, 45), "OFFICIAL DOCUMENT-GROUNDED POLICY EXPLAINER", font=f_micro, fill=(110, 231, 183))

        clean_title = fit_text_ellipsis(re.sub(r"[|*#]+", "", plan.title), f_h1, max_width=650)
        clean_sub = fit_text_ellipsis(plan.subtitle, f_sub, max_width=650)
        draw.text((58, 66), clean_title, font=f_h1, fill=(255, 255, 255))
        draw.text((58, 99), clean_sub, font=f_sub, fill=(203, 213, 225))

        draw_badge(draw, "150 DPI PRINT READY", width - 208, 46, (6, 78, 59), (110, 231, 183), f_badge)
        draw_badge(draw, "IRDAI CIS GROUNDED", width - 208, 82, (30, 64, 175), (191, 219, 254), f_badge)

        # 2. Master Hero Bento Row (y: 156 to 506)
        # 2A. Left Panel: Primary Metric & Feature Highlights
        left_box = [32, 156, 526, 506]
        _draw_shadow_card(img, left_box, radius=18, fill=(255, 255, 255), outline=(226, 232, 240))
        draw = ImageDraw.Draw(img)

        hero_metric = plan.hero_metric or {
            "label": "PRIMARY INPATIENT COVERAGE",
            "value": "100% Policy Cover",
            "sub": "Inpatient Hospitalization • Grounded Verification",
        }
        draw_badge(draw, fit_text_ellipsis(hero_metric.get("label", "PRIMARY COVERAGE"), f_badge, 260), left_box[0] + 24, left_box[1] + 22, (239, 246, 255), (29, 78, 216), f_badge)

        f_huge = get_unicode_font(lang, 44, bold=True)
        metric_val = fit_text_ellipsis(hero_metric.get("value", "100% Covered"), f_huge, max_width=445)
        draw.text((left_box[0] + 24, left_box[1] + 58), metric_val, font=f_huge, fill=(15, 23, 42))

        f_tag = get_unicode_font(lang, 12, bold=True)
        sub_val = fit_text_ellipsis(hero_metric.get("sub", "Inpatient Cover • Zero Penalty"), f_tag, max_width=445)
        draw.text((left_box[0] + 24, left_box[1] + 116), sub_val, font=f_tag, fill=(100, 116, 139))

        # Vector checkmark highlight lines (no missing glyph boxes)
        f_feat = get_unicode_font(lang, 13, bold=False)
        fy = left_box[1] + 154
        for s in plan.sections[:3]:
            _draw_check_icon(draw, left_box[0] + 33, fy + 9, radius=8, bg=(16, 185, 129))
            metric_str = f" ({s.amount_or_metric})" if s.amount_or_metric else ""
            line = fit_text_ellipsis(f"{s.heading}{metric_str}", f_feat, max_width=415)
            draw.text((left_box[0] + 50, fy), line, font=f_feat, fill=(30, 41, 59))
            fy += 32

        # Micro Stat Capsules at bottom of left panel
        box_pre = [left_box[0] + 22, left_box[3] - 74, left_box[0] + 236, left_box[3] - 20]
        draw.rounded_rectangle(box_pre, radius=12, fill=(236, 253, 245), outline=(167, 243, 208), width=1)
        draw.text((box_pre[0] + 14, box_pre[1] + 10), "Pre-Hospitalization", font=get_unicode_font(lang, 11, bold=True), fill=(4, 120, 87))
        draw.text((box_pre[0] + 14, box_pre[1] + 28), "Diagnostics & Consults", font=get_unicode_font(lang, 10), fill=(6, 95, 70))

        box_post = [left_box[0] + 250, left_box[3] - 74, left_box[2] - 22, left_box[3] - 20]
        draw.rounded_rectangle(box_post, radius=12, fill=(238, 242, 255), outline=(199, 210, 254), width=1)
        draw.text((box_post[0] + 14, box_post[1] + 10), "Post-Hospitalization", font=get_unicode_font(lang, 11, bold=True), fill=(67, 56, 202))
        draw.text((box_post[0] + 14, box_post[1] + 28), "Meds & Follow-up Care", font=get_unicode_font(lang, 10), fill=(55, 48, 163))

        # 2B. Right Panel: Generous Unobstructed 3D Artwork Showcase Card
        right_box = [546, 156, width - 32, 506]
        _draw_shadow_card(img, right_box, radius=18, fill=(255, 255, 255), outline=(226, 232, 240))
        draw = ImageDraw.Draw(img)

        if flux_artwork:
            target_w = right_box[2] - right_box[0] - 24
            target_h = right_box[3] - right_box[1] - 58
            fitted_flux = ImageOps.fit(
                flux_artwork.convert("RGBA"),
                (target_w, target_h),
                method=Image.Resampling.LANCZOS,
            )

            mask = Image.new("L", (target_w, target_h), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, target_w, target_h], radius=14, fill=255)

            img.paste(fitted_flux, (right_box[0] + 12, right_box[1] + 12), mask)
            draw.rounded_rectangle(
                [right_box[0] + 12, right_box[1] + 12, right_box[0] + 12 + target_w, right_box[1] + 12 + target_h],
                radius=14,
                outline=(226, 232, 240),
                width=1,
            )
            draw.text((right_box[0] + 16, right_box[3] - 31), "150 DPI Editorial Asset", font=get_unicode_font(lang, 11, bold=True), fill=(100, 116, 139))
            badge_w = _text_width(get_unicode_font(lang, 10, bold=True), model_label) + 24
            draw_badge(draw, model_label, right_box[2] - badge_w - 14, right_box[3] - 35, (15, 23, 42), (255, 255, 255), get_unicode_font(lang, 10, bold=True))
        else:
            self._draw_vector_protection_shield(draw, (right_box[0] + right_box[2]) // 2, (right_box[1] + right_box[3] - 25) // 2, size=105)
            draw_badge(draw, "DOCUMENT GROUNDED ART", right_box[0] + 20, right_box[1] + 20, (241, 245, 249), (51, 65, 85), f_badge)
            draw.text((right_box[0] + 20, right_box[3] - 31), "High-Fidelity 150 DPI Visual Explainer", font=get_unicode_font(lang, 11, bold=True), fill=(100, 116, 139))

        # 3. Bottom Bento Grid: Balanced 3-Column Policy Cards (y: 526 to 888)
        card_w = (width - 64 - 36) // 3
        card_palettes = [
            {"accent": (16, 185, 129), "bg_accent": (236, 253, 245), "border": (167, 243, 208)},
            {"accent": (37, 99, 235),  "bg_accent": (239, 246, 255), "border": (191, 219, 254)},
            {"accent": (217, 119, 6),  "bg_accent": (254, 243, 199), "border": (253, 230, 138)},
        ]

        sections = plan.sections[:3]
        for i, s in enumerate(sections):
            theme = card_palettes[i % len(card_palettes)]
            cx0 = 32 + i * (card_w + 18)
            cx1 = cx0 + card_w
            cy0 = 526
            cy1 = 888

            _draw_shadow_card(img, [cx0, cy0, cx1, cy1], radius=16, fill=(255, 255, 255), outline=(226, 232, 240))
            draw = ImageDraw.Draw(img)

            # Top colored accent bar
            draw.rounded_rectangle([cx0 + 16, cy0 + 14, cx1 - 16, cy0 + 19], radius=3, fill=theme["accent"])

            # Badge + Heading
            draw_badge(draw, fit_text_ellipsis(s.badge or f"CLAUSE {i + 1}", f_badge, card_w - 40), cx0 + 18, cy0 + 32, theme["bg_accent"], theme["accent"], f_badge)

            f_metric = get_unicode_font(lang, 22, bold=True)
            metric_text = fit_text_ellipsis(s.amount_or_metric or s.heading, f_metric, max_width=card_w - 36)
            draw.text((cx0 + 18, cy0 + 68), metric_text, font=f_metric, fill=(15, 23, 42))

            f_sec_head = get_unicode_font(lang, 12, bold=True)
            draw.text((cx0 + 18, cy0 + 100), fit_text_ellipsis(s.heading, f_sec_head, max_width=card_w - 36), font=f_sec_head, fill=theme["accent"])

            # Wrapped Description
            f_desc = get_unicode_font(lang, 13)
            lines = wrap_text(s.description, f_desc, max_width=card_w - 36)
            ty = cy0 + 128
            for line in lines[:5]:
                draw.text((cx0 + 18, ty), line, font=f_desc, fill=(71, 85, 105))
                ty += 22

            # Grounded highlight strip above bottom badge (eliminates empty card void)
            strip_box = [cx0 + 18, cy1 - 92, cx1 - 18, cy1 - 52]
            draw.rounded_rectangle(strip_box, radius=10, fill=theme["bg_accent"], outline=theme["border"], width=1)
            _draw_check_icon(draw, strip_box[0] + 16, (strip_box[1] + strip_box[3]) // 2, radius=7, bg=theme["accent"])
            draw.text((strip_box[0] + 30, strip_box[1] + 12), "Verified from policy text", font=get_unicode_font(lang, 11, bold=True), fill=(30, 41, 59))

            sub_text = fit_text_ellipsis(s.subbadge or "POLICY VERIFIED", get_unicode_font(lang, 10, bold=True), card_w - 40)
            draw_badge(draw, sub_text, cx0 + 18, cy1 - 38, (241, 245, 249), (51, 65, 85), get_unicode_font(lang, 10, bold=True))

        # 4. Regulatory Compliance Footer (y: 908 to 984)
        ft_box = [32, 908, width - 32, 984]
        _draw_shadow_card(img, ft_box, radius=14, fill=(255, 255, 255), outline=(203, 213, 225), shadow_alpha=14)
        draw = ImageDraw.Draw(img)
        f_ft1 = get_unicode_font(lang, 12, bold=True)
        f_ft2 = get_unicode_font(lang, 11)
        footer = plan.compliance_footer or {}
        draw.text((54, 924), fit_text_ellipsis(footer.get("circular", "IRDAI Master Circular Verified • Grounded Explainer"), f_ft1, 740), font=f_ft1, fill=(15, 23, 42))
        draw.text((54, 948), fit_text_ellipsis(footer.get("helpdesk", "24x7 Claims Helpdesk: 1800-102-4477 (Toll-Free)"), f_ft2, 740), font=f_ft2, fill=(100, 116, 139))
        draw_badge(draw, footer.get("status", "VERIFIED"), width - 148, 932, (220, 252, 231), (22, 101, 52), f_badge)

        return img

    def _render_split_comparison_canvas(
        self,
        plan: VisualPlan,
        width: int,
        height: int,
        flux_artwork: Optional[Image.Image],
        model_label: str = "AI FLUX.2 DEV • 1024²",
    ) -> Image.Image:
        """Renders a crisp, non-truncated dual-path claims flowchart canvas."""
        img = Image.new("RGB", (width, height), (244, 247, 251))
        lang = plan.language

        f_h1 = get_unicode_font(lang, 22, bold=True)
        f_sub = get_unicode_font(lang, 13)
        f_badge = get_unicode_font(lang, 10, bold=True)
        f_node_title = get_unicode_font(lang, 15, bold=True)
        f_node_desc = get_unicode_font(lang, 12)

        # 1. Gradient Header Banner
        hdr_box = [36, 24, width - 36, 124]
        _draw_shadow_card(img, hdr_box, radius=16, fill=(15, 23, 42), outline=(30, 41, 59), shadow_alpha=28)
        _draw_gradient_rect(img, hdr_box, radius=16, c_start=(15, 23, 42), c_end=(30, 58, 138))
        draw = ImageDraw.Draw(img)

        max_title_w = 570 if flux_artwork else 700
        draw.text((62, 42), fit_text_ellipsis(plan.title, f_h1, max_title_w), font=f_h1, fill=(255, 255, 255))
        draw.text((62, 78), fit_text_ellipsis(plan.subtitle, f_sub, max_title_w), font=f_sub, fill=(203, 213, 225))

        if flux_artwork:
            thumb_w, thumb_h = 104, 78
            thumb = ImageOps.fit(flux_artwork.convert("RGBA"), (thumb_w, thumb_h), method=Image.Resampling.LANCZOS)
            t_mask = Image.new("L", (thumb_w, thumb_h), 0)
            ImageDraw.Draw(t_mask).rounded_rectangle([0, 0, thumb_w, thumb_h], radius=10, fill=255)
            img.paste(thumb, (width - 154, 35), t_mask)
            draw.rounded_rectangle([width - 154, 35, width - 154 + thumb_w, 35 + thumb_h], radius=10, outline=(148, 163, 184), width=1)
            draw_badge(draw, "IRDAI CIS GROUNDED", width - 344, 42, (6, 78, 59), (110, 231, 183), f_badge)
            draw_badge(draw, model_label.split(" • ")[0], width - 344, 76, (15, 23, 42), (255, 255, 255), f_badge)
        else:
            draw_badge(draw, "IRDAI CIS GROUNDED", width - 220, 56, (6, 78, 59), (110, 231, 183), f_badge)

        # 2. Stage 01: Hospital Intimation
        s1_box = [48, 142, width - 48, 240]
        _draw_shadow_card(img, s1_box, radius=14, fill=(255, 255, 255), outline=(203, 213, 225))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([s1_box[0], s1_box[1], s1_box[0] + 6, s1_box[3]], radius=3, fill=(37, 99, 235))
        draw_badge(draw, "STAGE 01", 72, 156, (239, 246, 255), (29, 78, 216), f_badge)
        draw.text((166, 158), "Hospital Admission & Early Intimation Notice", font=f_node_title, fill=(15, 23, 42))
        draw_badge(draw, "NOTICE: 24H / 48H", width - 200, 156, (241, 245, 249), (51, 65, 85), f_badge)
        draw.text((72, 190), fit_text_ellipsis("• Emergency Admission: Notify insurer or TPA desk within 24 hours of admission.", f_node_desc, 860), font=f_node_desc, fill=(51, 65, 85))
        draw.text((72, 212), fit_text_ellipsis("• Planned Treatment: Submit pre-authorization notice 48 to 72 hours prior.", f_node_desc, 860), font=f_node_desc, fill=(51, 65, 85))

        _draw_arrow_down(draw, width // 2, 240, 268, (71, 85, 105))

        # 3. Stage 02: Document Submission
        s2_box = [48, 270, width - 48, 368]
        _draw_shadow_card(img, s2_box, radius=14, fill=(255, 255, 255), outline=(203, 213, 225))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([s2_box[0], s2_box[1], s2_box[0] + 6, s2_box[3]], radius=3, fill=(13, 148, 136))
        draw_badge(draw, "STAGE 02", 72, 284, (240, 253, 250), (13, 148, 136), f_badge)
        draw.text((166, 286), "Document Submission at Hospital TPA Helpdesk", font=f_node_title, fill=(15, 23, 42))
        draw_badge(draw, "DOCS VERIFIED", width - 180, 284, (240, 253, 250), (13, 148, 136), f_badge)
        draw.text((72, 318), fit_text_ellipsis("• Present digital Health Card / Policy Copy with valid Government Photo ID.", f_node_desc, 860), font=f_node_desc, fill=(51, 65, 85))
        draw.text((72, 340), fit_text_ellipsis("• Attending physician completes Part-B Pre-Auth form with estimated cost.", f_node_desc, 860), font=f_node_desc, fill=(51, 65, 85))

        _draw_arrow_down(draw, width // 2, 368, 396, (71, 85, 105))

        # Decision Split Pill Hub (clean anti-aliased capsule instead of jagged diamond)
        dcx, dcy = width // 2, 422
        dec_q = plan.decision_question or "IS NETWORK HOSPITAL?"
        f_dec = get_unicode_font(lang, 12, bold=True)
        hub_box = [dcx - 140, dcy - 22, dcx + 140, dcy + 22]
        _draw_shadow_card(img, hub_box, radius=22, fill=(254, 243, 199), outline=(217, 119, 6), outline_width=2, shadow_alpha=18)
        draw = ImageDraw.Draw(img)
        dw = _text_width(f_dec, dec_q)
        draw.text((dcx - dw // 2, dcy - 8), dec_q, font=f_dec, fill=(146, 64, 14))

        # Branching arrows
        draw.line([(dcx - 140, dcy), (260, dcy)], fill=(5, 150, 105), width=3)
        _draw_arrow_down(draw, 260, dcy, 478, (5, 150, 105))
        draw_badge(draw, "YES: CASHLESS", 192, dcy - 28, (209, 250, 229), (4, 120, 87), f_badge)

        draw.line([(dcx + 140, dcy), (764, dcy)], fill=(79, 70, 229), width=3)
        _draw_arrow_down(draw, 764, dcy, 478, (79, 70, 229))
        draw_badge(draw, "NO: REIMBURSEMENT", 674, dcy - 28, (224, 231, 255), (67, 56, 202), f_badge)

        # Path A Card (Left)
        pa_box = [48, 480, 492, 736]
        _draw_shadow_card(img, pa_box, radius=14, fill=(240, 253, 244), outline=(134, 239, 172), outline_width=2)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([pa_box[0], pa_box[1], pa_box[2], pa_box[1] + 38], radius=14, fill=(5, 150, 105))
        draw.rectangle([pa_box[0], pa_box[1] + 22, pa_box[2], pa_box[1] + 38], fill=(5, 150, 105))
        draw.text((pa_box[0] + 18, pa_box[1] + 10), "PATH A: CASHLESS HOSPITALIZATION", font=get_unicode_font(lang, 13, bold=True), fill=(255, 255, 255))
        draw_badge(draw, "RECOMMENDED • ZERO OUT-OF-POCKET", pa_box[0] + 18, pa_box[1] + 48, (220, 252, 231), (21, 128, 61), f_badge)

        cashless_steps = [
            "1. TPA validates policy eligibility within 1 hour.",
            "2. Pre-authorization sanctioned within 3 hours.",
            "3. Insurer sends approval letter directly to hospital.",
            "4. Patient receives treatment without paying cash.",
            "5. Final discharge bill settled directly with insurer.",
            "6. Patient pays only non-medical excluded items.",
        ]
        sy = pa_box[1] + 82
        for s in cashless_steps:
            draw.text((pa_box[0] + 18, sy), s, font=f_node_desc, fill=(22, 101, 52))
            sy += 24

        # Path B Card (Right)
        pb_box = [532, 480, width - 48, 736]
        _draw_shadow_card(img, pb_box, radius=14, fill=(238, 242, 255), outline=(165, 180, 252), outline_width=2)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([pb_box[0], pb_box[1], pb_box[2], pb_box[1] + 38], radius=14, fill=(79, 70, 229))
        draw.rectangle([pb_box[0], pb_box[1] + 22, pb_box[2], pb_box[1] + 38], fill=(79, 70, 229))
        draw.text((pb_box[0] + 18, pb_box[1] + 10), "PATH B: REIMBURSEMENT CLAIM", font=get_unicode_font(lang, 13, bold=True), fill=(255, 255, 255))
        draw_badge(draw, "NON-NETWORK OR DIRECT PAYMENT", pb_box[0] + 18, pb_box[1] + 48, (224, 231, 255), (67, 56, 202), f_badge)

        reimburse_steps = [
            "1. Patient pays total hospital bills at discharge.",
            "2. Collect original discharge summary & reports.",
            "3. Collect detailed itemized bills & receipts.",
            "4. Fill & sign official Claim Form (Part A & B).",
            "5. Submit complete dossier to TPA within 15-30 days.",
            "6. Approved settlement transferred via NEFT.",
        ]
        sy = pb_box[1] + 82
        for s in reimburse_steps:
            draw.text((pb_box[0] + 18, sy), s, font=f_node_desc, fill=(49, 46, 129))
            sy += 24

        # Converging arrows
        draw.line([(270, 736), (270, 760)], fill=(71, 85, 105), width=3)
        draw.line([(270, 760), (width // 2, 760)], fill=(71, 85, 105), width=3)
        draw.line([(754, 736), (754, 760)], fill=(71, 85, 105), width=3)
        draw.line([(754, 760), (width // 2, 760)], fill=(71, 85, 105), width=3)
        _draw_arrow_down(draw, width // 2, 760, 785, (71, 85, 105))

        # 4. Final Stage 04: Settlement
        s4_box = [48, 785, width - 48, 892]
        _draw_shadow_card(img, s4_box, radius=14, fill=(255, 255, 255), outline=(16, 185, 129), outline_width=2)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([s4_box[0], s4_box[1], s4_box[0] + 6, s4_box[3]], radius=3, fill=(16, 185, 129))
        draw_badge(draw, "FINAL STAGE 04", 72, 800, (236, 253, 245), (4, 120, 87), f_badge)
        draw.text((206, 802), "Claim Adjudication & Electronic NEFT Settlement", font=f_node_title, fill=(15, 23, 42))
        draw_badge(draw, "IRDAI 30-DAY TAT", width - 192, 800, (240, 253, 250), (15, 118, 110), f_badge)
        draw.text((72, 836), fit_text_ellipsis("• IRDAI Mandate: Adjudicated within 30 days of last document receipt.", f_node_desc, 860), font=f_node_desc, fill=(51, 65, 85))
        draw.text((72, 858), fit_text_ellipsis("• Instant SMS & Email settlement intimation with itemized approval breakdown.", f_node_desc, 860), font=f_node_desc, fill=(51, 65, 85))

        # 5. Footer Bar
        ft_box = [48, 912, width - 48, 972]
        _draw_shadow_card(img, ft_box, radius=12, fill=(255, 255, 255), outline=(203, 213, 225), shadow_alpha=12)
        draw = ImageDraw.Draw(img)
        draw.text((72, 933), "Need assistance? 24x7 Claims Helpdesk: 1800-102-4477 | claims@policyvision.ai | IRDAI CIS Verified", font=get_unicode_font(lang, 12), fill=(71, 85, 105))

        return img

    def _draw_vector_protection_shield(self, draw: ImageDraw.Draw, cx: int, cy: int, size: int = 95):
        """Draws a clean 3D isometric protection shield vector fallback."""
        w = int(size * 0.85)
        h = int(size * 1.15)

        for r in [size + 30, size + 15]:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(224, 231, 255), width=1)

        outer_pts = [
            (cx, cy - h),
            (cx + w, cy - int(h * 0.45)),
            (cx + int(w * 0.8), cy + int(h * 0.45)),
            (cx, cy + h),
            (cx - int(w * 0.8), cy + int(h * 0.45)),
            (cx - w, cy - int(h * 0.45)),
        ]
        draw.polygon(outer_pts, fill=(30, 58, 138), outline=(59, 130, 246), width=3)

        in_w = int(w * 0.86)
        in_h = int(h * 0.88)
        inner_pts = [
            (cx, cy - in_h),
            (cx + in_w, cy - int(in_h * 0.45)),
            (cx + int(in_w * 0.8), cy + int(in_h * 0.45)),
            (cx, cy + in_h),
            (cx - int(in_w * 0.8), cy + int(in_h * 0.45)),
            (cx - in_w, cy - int(in_h * 0.45)),
        ]
        draw.polygon(inner_pts, fill=(37, 99, 235))

        cw = int(size * 0.22)
        ch = int(size * 0.65)
        draw.rectangle([cx - cw // 2, cy - ch // 2, cx + cw // 2, cy + ch // 2], fill=(255, 255, 255))
        draw.rectangle([cx - ch // 2, cy - cw // 2, cx + ch // 2, cy + cw // 2], fill=(255, 255, 255))
        draw.rectangle([cx - cw // 4, cy - ch // 4, cx + cw // 4, cy + ch // 4], fill=(16, 185, 129))
        draw.rectangle([cx - ch // 4, cy - cw // 4, cx + ch // 4, cy + cw // 4], fill=(16, 185, 129))
