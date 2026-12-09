"""
image_generator.py
------------------
Dynamic Multilingual Insurance Policy Visual Explainer Engine for PolicyVision AI.

Supports:
  - Google Gemini Nano Banana (`gemini-nano-banana-2.1` / `gemini-3.1-flash-image-preview` / `gemini-2.5-flash-image`)
  - Cloudflare Workers AI (`@cf/black-forest-labs/flux-2-dev` / `flux-2-klein-9b` / `lucid-origin`)
  - Parallel Multi-Variant Generation (Executive Bento, Minimalist Comparison, 3D Isometric Poster)
  - Multilingual Typography & Dynamic Layout Renderer (Pillow + Noto Sans) for Indic scripts & fallback
"""

import base64
import concurrent.futures
import datetime
import io
import logging
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import httpx
from PIL import Image, ImageDraw

from app.config import settings
from app.models import (
    GeneratedImage,
    ImageGenerationError,
    ImagePrompt,
    TextOverlay,
    VisualPlan,
)
from app.services.image_prompt_generator import DynamicImagePromptGenerator
from app.services.multilingual_renderer import (
    MultilingualRenderer,
    get_unicode_font,
)
from app.services.visual_planning_engine import VisualPlanningEngine
from app.services.vlm_quality_evaluator import VLMQualityEvaluator

logger = logging.getLogger(__name__)

VARIANT_SPECS: List[Tuple[str, str]] = [
    ("executive_bento", "Executive Bento"),
    ("minimalist_comparison", "Minimalist Comparison"),
    ("isometric_poster", "3D Isometric Poster"),
]


def _format_model_badge(model_id: Optional[str]) -> str:
    """Formats a model ID into a clean badge label."""
    if not model_id:
        return "AI DIFFUSION • 1024²"
    short = model_id.rsplit("/", 1)[-1].replace("-", " ").upper()
    return f"AI {short[:20]} • 1024²"


def _resolve_prompt_text(
    prompt: ImagePrompt,
    full_infographic: bool,
    variant_style: str,
) -> Tuple[str, str]:
    diffusion_text = prompt.prompt_text
    negative_text = prompt.negative_prompt or ""
    if prompt.visual_plan:
        prompt_gen = DynamicImagePromptGenerator()
        if full_infographic:
            diffusion_text, negative_text = prompt_gen.compile_full_infographic_prompt(
                prompt.visual_plan, variant_style=variant_style
            )
        elif prompt.visual_plan.hero_artwork_prompt:
            diffusion_text, negative_text = prompt_gen._compile_diffusion_prompts(prompt.visual_plan)
    return diffusion_text, negative_text


def _try_gemini_nano_banana(
    prompt: ImagePrompt,
    full_infographic: bool = False,
    variant_style: str = "executive_bento",
) -> Tuple[Optional[Image.Image], Optional[str]]:
    """Calls Google Gemini Nano Banana native image generation API."""
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        return None, None

    diffusion_text, _ = _resolve_prompt_text(prompt, full_infographic, variant_style)
    candidates = [settings.GEMINI_IMAGE_MODEL] + list(settings.GEMINI_IMAGE_FALLBACK_MODELS)
    seen = set()
    models = [m for m in candidates if m and not (m in seen or seen.add(m))]

    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": diffusion_text}]}],
            "generationConfig": {
                "responseModalities": ["IMAGE"],
                "imageConfig": {
                    "aspectRatio": "1:1",
                    "imageSize": "1K",
                },
            },
        }
        try:
            resp = httpx.post(
                url,
                params={"key": api_key},
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=60.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                for cand in data.get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        inline = part.get("inlineData") or part.get("inline_data")
                        if inline and inline.get("data"):
                            img_bytes = base64.b64decode(inline["data"])
                            return Image.open(io.BytesIO(img_bytes)), model
            else:
                logger.warning(
                    "Gemini Nano Banana model %s returned HTTP %d: %s",
                    model,
                    resp.status_code,
                    resp.text[:160],
                )
        except Exception as e:
            logger.warning("Gemini Nano Banana (%s) request failed: %s", model, str(e))

    return None, None


def _call_cloudflare_image_model(
    account_id: str,
    api_token: str,
    model: str,
    prompt_text: str,
    negative_prompt: str = "",
    width: int = 1024,
    height: int = 1024,
) -> Optional[Image.Image]:
    """Invokes a single Cloudflare Workers AI text-to-image model using its required schema."""
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    headers = {"Authorization": f"Bearer {api_token}"}

    try:
        if "flux-2" in model.lower():
            files = {
                "prompt": (None, prompt_text),
                "width": (None, str(width)),
                "height": (None, str(height)),
            }
            if "dev" in model.lower():
                files["steps"] = (None, "20")
            resp = httpx.post(url, headers=headers, files=files, timeout=65.0)
        else:
            payload: dict = {"prompt": prompt_text}
            if "leonardo" in model.lower():
                payload["width"] = width
                payload["height"] = height
                if negative_prompt and "phoenix" in model.lower():
                    payload["negative_prompt"] = negative_prompt
            resp = httpx.post(url, headers=headers, json=payload, timeout=45.0)

        if resp.status_code == 200:
            content_type = resp.headers.get("content-type", "")
            if "image" in content_type:
                return Image.open(io.BytesIO(resp.content))
            data = resp.json()
            b64 = data.get("result", {}).get("image")
            if b64:
                return Image.open(io.BytesIO(base64.b64decode(b64)))
        else:
            logger.warning(
                "Cloudflare Workers AI model %s returned HTTP %d: %s",
                model,
                resp.status_code,
                resp.text[:150],
            )
    except Exception as e:
        logger.warning("Cloudflare image model %s request failed: %s", model, str(e))
    return None


def _try_cloudflare_models(
    prompt: ImagePrompt,
    width: int = 1024,
    height: int = 1024,
    full_infographic: bool = False,
    variant_style: str = "executive_bento",
    prefer_fast: bool = False,
) -> Tuple[Optional[Image.Image], Optional[str]]:
    """Attempts Cloudflare Workers AI image generation across configured primary & fallback models."""
    account_id = settings.CF_ACCOUNT_ID
    api_token = settings.CF_API_TOKEN
    if not (account_id and api_token):
        return None, None

    diffusion_text, negative_text = _resolve_prompt_text(prompt, full_infographic, variant_style)

    if prefer_fast:
        candidates = ["@cf/black-forest-labs/flux-2-klein-9b", settings.CF_IMAGE_MODEL] + list(settings.CF_IMAGE_FALLBACK_MODELS)
    else:
        candidates = [settings.CF_IMAGE_MODEL] + list(settings.CF_IMAGE_FALLBACK_MODELS)

    seen = set()
    models = [m for m in candidates if m and not (m in seen or seen.add(m))]

    for model in models:
        img = _call_cloudflare_image_model(
            account_id=account_id,
            api_token=api_token,
            model=model,
            prompt_text=diffusion_text,
            negative_prompt=negative_text,
            width=width,
            height=height,
        )
        if img is not None:
            return img, model

    return None, None


class ImageGenerator:
    """
    Generates 1024×1024 PNG Visual Explainers (single or multi-variant)
    using Gemini Nano Banana and/or Cloudflare FLUX.2 with Pillow fallback.
    """

    def __init__(
        self,
        backend: str = settings.IMAGE_BACKEND,
        cache_dir: Path = settings.FILE_CACHE_DIR,
        timeout_seconds: int = settings.IMAGE_GEN_TIMEOUT_SEC,
    ):
        self.backend = backend
        self.cache_dir = cache_dir
        self.timeout_seconds = timeout_seconds

        self.planning_engine = VisualPlanningEngine()
        self.prompt_generator = DynamicImagePromptGenerator()
        self.multilingual_renderer = MultilingualRenderer()
        self.quality_evaluator = VLMQualityEvaluator()

    def validate_resolution(self, image: GeneratedImage) -> bool:
        """Validates that resolution meets the strict 1024x1024 standard."""
        if image.width < 1024 or image.height < 1024:
            raise ImageGenerationError(
                code="IMAGE_RESOLUTION_INSUFFICIENT",
                message="Generated image did not meet the 1024×1024 minimum. Please retry.",
            )
        return True

    def evaluate_visual_quality(self, image: GeneratedImage) -> dict:
        """Public API for visual quality evaluation."""
        plan = image.prompt.visual_plan
        if not plan:
            plan = VisualPlan(
                title=image.prompt.prompt_text[:40],
                subtitle="Policy Visual Explainer",
                language=image.prompt.language,
                visual_type=image.visual_type,
                art_direction="Editorial 3D infographic",
                composition_style="asymmetric_bento",
                color_palette={},
                hero_artwork_prompt="",
            )

        eval_result = self.quality_evaluator.evaluate(image.image_bytes, plan)
        return {
            "passed": eval_result.passed,
            "resolution": f"{image.width}x{image.height}",
            "aspect_ratio": round(image.width / image.height, 2),
            "quality_score": eval_result.quality_score,
            "sub_scores": eval_result.scores,
            "critique": eval_result.critique,
            "correction_instructions": eval_result.correction_instructions,
            "model_used": eval_result.model_used,
        }

    def apply_text_overlays(
        self,
        image: GeneratedImage,
        overlays: List[TextOverlay],
    ) -> GeneratedImage:
        """Burns text overlays onto the PNG using Pillow with drop-shadow."""
        pil_img = Image.open(io.BytesIO(image.image_bytes)).convert("RGBA")
        draw = ImageDraw.Draw(pil_img)

        for ov in overlays:
            font = get_unicode_font(image.prompt.language, ov.font_size)
            x, y = ov.position
            draw.text((x + 2, y + 2), ov.text, font=font, fill=(0, 0, 0, 90))
            color = ov.color
            if isinstance(color, str) and color.startswith("#"):
                h = color.lstrip("#")
                color = tuple(int(h[i : i + 2], 16) for i in (0, 2, 4)) + (255,)
            draw.text((x, y), ov.text, font=font, fill=color)

        buf = io.BytesIO()
        pil_img.convert("RGB").save(buf, format="PNG", dpi=(150, 150))
        final_bytes = buf.getvalue()

        file_path = self.cache_dir / "sessions" / image.session_id / f"{image.image_id}.png"
        if file_path.parent.exists():
            file_path.write_bytes(final_bytes)

        return GeneratedImage(
            image_id=image.image_id,
            session_id=image.session_id,
            image_bytes=final_bytes,
            width=image.width,
            height=image.height,
            prompt=image.prompt,
            generation_timestamp_utc=image.generation_timestamp_utc,
            visual_type=image.visual_type,
        )

    def generate(
        self,
        prompt: ImagePrompt,
        session_id: str,
        visual_type: str = "coverage",
        width: int = 1024,
        height: int = 1024,
        variant_style: str = "executive_bento",
        prefer_fast: bool = False,
    ) -> GeneratedImage:
        """Entry point for single-variant generation."""
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(
                self._generate_worker,
                prompt,
                session_id,
                visual_type,
                width,
                height,
                variant_style,
                prefer_fast,
            )
            try:
                return future.result(timeout=self.timeout_seconds)
            except concurrent.futures.TimeoutError:
                future.cancel()
                raise ImageGenerationError(
                    code="IMAGE_GENERATION_TIMEOUT",
                    message=f"Visual generation did not complete within {self.timeout_seconds}s. Please retry.",
                )
            except ImageGenerationError:
                raise
            except Exception as exc:
                raise ImageGenerationError(
                    code="IMAGE_GENERATION_FAILED",
                    message=f"Visual generation failed: {exc}",
                )

    def generate_variants(
        self,
        prompt: ImagePrompt,
        session_id: str,
        visual_type: str = "coverage",
        num_variants: int = 3,
        width: int = 1024,
        height: int = 1024,
    ) -> List[Dict]:
        """Generates 2–3 structural variants in parallel and returns metadata + GeneratedImage."""
        count = max(1, min(3, num_variants))
        chosen_specs = VARIANT_SPECS[:count]

        def _run_variant(idx: int, style_key: str, label: str) -> Dict:
            # Mix FLUX.2 [dev] (idx=0) and FLUX.2 [klein] 9B (idx>0) when using Cloudflare
            gen_img = self._generate_worker(
                prompt=prompt,
                session_id=session_id,
                visual_type=visual_type,
                width=width,
                height=height,
                variant_style=style_key,
                prefer_fast=(idx > 0),
            )
            return {
                "variant_id": style_key,
                "variant_label": label,
                "image": gen_img,
            }

        results: List[Dict] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=count) as executor:
            futures = [
                executor.submit(_run_variant, idx, sk, lbl)
                for idx, (sk, lbl) in enumerate(chosen_specs)
            ]
            for fut in futures:
                try:
                    results.append(fut.result(timeout=self.timeout_seconds))
                except Exception as e:
                    logger.warning("Variant generation failed: %s", str(e))

        if not results:
            raise ImageGenerationError(
                code="IMAGE_GENERATION_FAILED",
                message="All visual variants failed to generate.",
            )
        return results

    def _generate_worker(
        self,
        prompt: ImagePrompt,
        session_id: str,
        visual_type: str,
        width: int,
        height: int,
        variant_style: str = "executive_bento",
        prefer_fast: bool = False,
    ) -> GeneratedImage:
        image_id = str(uuid.uuid4())
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()

        # 1. Resolve or formulate VisualPlan
        plan = prompt.visual_plan
        if not plan:
            plan = self.planning_engine._synthesize_grounded_plan(
                passages=[],
                fields=None,
                steps=None,
                language=prompt.language,
                visual_type=visual_type,
                domain="health",
                document_filename=None,
                citations=prompt.source_citations,
            )
            s_data = prompt.structured_data or {}
            if s_data.get("custom_title") or s_data.get("title"):
                plan.title = s_data.get("custom_title") or s_data.get("title")
            if s_data.get("custom_subtitle") or s_data.get("subtitle"):
                plan.subtitle = s_data.get("custom_subtitle") or s_data.get("subtitle")
            if s_data.get("sum_insured"):
                plan.hero_metric = {
                    "label": "SUM INSURED / COVER",
                    "value": s_data.get("sum_insured"),
                    "sub": "Inpatient Hospitalization • Document Grounded",
                }
            prompt.visual_plan = plan

        # 2. Diffusion / Multimodal Generation (Gemini Nano Banana primary -> Cloudflare FLUX.2 fallback)
        ai_img: Optional[Image.Image] = None
        model_used: Optional[str] = None
        use_full_ai_canvas = self.backend != "canvas" and prompt.language == "en"

        if self.backend != "canvas":
            if settings.GEMINI_API_KEY and self.backend in ("gemini", "auto", "cloudflare"):
                ai_img, model_used = _try_gemini_nano_banana(
                    prompt,
                    full_infographic=use_full_ai_canvas,
                    variant_style=variant_style,
                )
            if ai_img is None:
                ai_img, model_used = _try_cloudflare_models(
                    prompt,
                    width=width,
                    height=height,
                    full_infographic=use_full_ai_canvas,
                    variant_style=variant_style,
                    prefer_fast=prefer_fast,
                )

        model_label = _format_model_badge(model_used)
        logger.info(
            "Visual generation for session %s (%s) using model: %s (full_ai=%s, success=%s)",
            session_id,
            variant_style,
            model_used or "canvas_vector_fallback",
            use_full_ai_canvas,
            ai_img is not None,
        )

        # 3. Direct Full-Canvas AI Output (English) or Multilingual Pillow Compositing
        if use_full_ai_canvas and ai_img is not None:
            pil_img = ai_img.convert("RGB")
            if pil_img.size != (width, height):
                pil_img = pil_img.resize((width, height), Image.Resampling.LANCZOS)
        else:
            pil_img = self.multilingual_renderer.render_visual(
                plan=plan,
                width=width,
                height=height,
                flux_artwork=ai_img,
                model_label=model_label,
            )

        # 4. Encode to PNG bytes with 150 DPI metadata
        buf = io.BytesIO()
        pil_img.save(buf, format="PNG", dpi=(150, 150))
        img_bytes = buf.getvalue()

        gen_img = GeneratedImage(
            image_id=image_id,
            session_id=session_id,
            image_bytes=img_bytes,
            width=pil_img.width,
            height=pil_img.height,
            prompt=prompt,
            generation_timestamp_utc=timestamp,
            visual_type=visual_type,  # type: ignore[arg-type]
        )

        # 5. Validate Resolution (>= 1024x1024)
        self.validate_resolution(gen_img)

        # 6. VLM Quality Evaluation Gate & Bounded Self-Correction (skip re-render for full AI canvas)
        if not (use_full_ai_canvas and ai_img is not None):
            max_attempts = 2
            for attempt in range(max_attempts):
                quality_eval = self.quality_evaluator.evaluate(gen_img.image_bytes, plan)
                if quality_eval.passed or attempt == max_attempts - 1:
                    break
                plan.color_palette["primary"] = "#0F172A"
                pil_img = self.multilingual_renderer.render_visual(
                    plan=plan,
                    width=width,
                    height=height,
                    flux_artwork=ai_img,
                    model_label=model_label,
                )
                buf = io.BytesIO()
                pil_img.save(buf, format="PNG", dpi=(150, 150))
                gen_img.image_bytes = buf.getvalue()

        # 7. Write to Session Cache
        session_cache = self.cache_dir / "sessions" / session_id
        session_cache.mkdir(parents=True, exist_ok=True)
        (session_cache / f"{image_id}.png").write_bytes(gen_img.image_bytes)

        return gen_img
