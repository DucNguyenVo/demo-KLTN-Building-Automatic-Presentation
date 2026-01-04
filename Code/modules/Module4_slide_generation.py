import os
import re
import json
import datetime
import logging
import math

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

OUT_DIR = "slides/system_generated"
os.makedirs(OUT_DIR, exist_ok=True)

TITLE_FONT = "Segoe UI Semibold"
TEXT_FONT = "Open Sans"
CODE_FONT = "Consolas"

COLOR_TITLE = RGBColor(0, 51, 102)
COLOR_TEXT = RGBColor(20, 20, 20)

MAX_CODE_LINES = 20


def log(msg):
    print(msg)


def sanitize_filename(name: str):
    name = re.sub(r"[^a-zA-Z0-9_\- ]+", "_", name)
    name = name.strip().replace(" ", "_")
    return name


def safe_get(structure, key, default="No data available."):
    val = structure.get(key, None)
    if not val or not isinstance(val, list):
        return [{"summary": default}]
    if len(val) == 0 or not isinstance(val[0], dict) or "summary" not in val[0]:
        return [{"summary": default}]
    return val


def truncate_code(code: str):
    lines = code.splitlines()
    if len(lines) <= MAX_CODE_LINES:
        return code
    return "\n".join(lines[:MAX_CODE_LINES] + ["# ... [Truncated due to length]"])


def style_title(title_shape, text):
    try:
        title_shape.text = text
        p = title_shape.text_frame.paragraphs[0]
        p.font.name = TITLE_FONT
        p.font.size = Pt(36)
        p.font.bold = True
        p.font.color.rgb = COLOR_TITLE
        p.alignment = PP_ALIGN.CENTER
    except Exception:
        try:
            title_shape.text = text
        except Exception:
            pass


def emu_to_points(emu):
    return (emu / 914400.0) * 72.0


def _estimate_fit(
    text: str,
    width_pt: float,
    height_pt: float,
    font_size_pt: float,
    avg_char_width_factor: float,
    line_spacing: float,
):
    if width_pt <= 0 or height_pt <= 0:
        return False
    chars_per_line = max(1, int(width_pt / (font_size_pt * avg_char_width_factor)))
    lines_needed = 0
    for para in text.splitlines():
        if para.strip() == "":
            lines_needed += 1
        else:
            lines_needed += math.ceil(len(para) / chars_per_line)
    line_height = font_size_pt * line_spacing
    total_height = lines_needed * line_height
    return total_height <= (height_pt + 1e-6)


def _apply_font_to_textframe(tf, font_name, font_size_pt):
    try:
        for p in tf.paragraphs:
            for run in p.runs:
                try:
                    run.font.name = font_name
                    run.font.size = Pt(font_size_pt)
                except Exception:
                    try:
                        p.font.name = font_name
                        p.font.size = Pt(font_size_pt)
                    except Exception:
                        pass
    except Exception:
        pass


def fit_text_to_shape(
    shape,
    text,
    font_name=TEXT_FONT,
    is_code=False,
    min_font=8,
    max_font=28,
    line_spacing=1.12,
):
    try:
        try:
            tf = shape.text_frame
        except Exception:
            left = shape.left if hasattr(shape, "left") else Inches(0.5)
            top = shape.top if hasattr(shape, "top") else Inches(1.5)
            width = shape.width if hasattr(shape, "width") else Inches(8)
            height = shape.height if hasattr(shape, "height") else Inches(3)
            slide = shape.part.slide if hasattr(shape, "part") else None
            if slide:
                tb = slide.shapes.add_textbox(left, top, width, height)
                tf = tb.text_frame
            else:
                return
        try:
            tf.clear()
            tf.text = text
        except Exception:
            try:
                tf.text = text
            except Exception:
                return

        width_pt = emu_to_points(shape.width) if hasattr(shape, "width") else 400.0
        height_pt = emu_to_points(shape.height) if hasattr(shape, "height") else 200.0

        avg_char_factor = 0.6 if is_code else 0.5

        lo = min_font
        hi = max_font
        best = min_font
        while lo <= hi:
            mid = (lo + hi) // 2
            if _estimate_fit(
                text, width_pt, height_pt, mid, avg_char_factor, line_spacing
            ):
                best = mid
                lo = mid + 1
            else:
                hi = mid - 1

        _apply_font_to_textframe(tf, font_name, best)
        try:
            for p in tf.paragraphs:
                try:
                    p.line_spacing = None
                except Exception:
                    pass
        except Exception:
            pass
    except Exception as e:
        log(f"[WARN] fit_text_to_shape failed: {e}")


def style_textframe(tf, font_name=TEXT_FONT, size=26):
    try:
        for p in tf.paragraphs:
            p.font.name = font_name
            p.font.size = Pt(size)
            p.font.color.rgb = COLOR_TEXT
    except Exception:
        pass


def validate_json(data):
    required_top = ["topic", "structure", "metadata"]
    for key in required_top:
        if key not in data:
            log(
                f"[WARN] Missing top key: {key} → will attempt to continue with defaults"
            )
    struct = data.get("structure", {})
    required_sections = [
        "2-3. Concept Explanation",
        "4-6. Code Examples",
        "7. Best Practices",
        "8. Common Pitfalls",
        "9. Summary",
        "10. Further Reading",
    ]
    for sec in required_sections:
        if sec not in struct:
            log(f"[WARN] Missing section: {sec} → auto fallback will be used")
    return True


def _get_placeholder_safe(slide, idx):
    try:
        return slide.placeholders[idx]
    except Exception:
        left = Inches(0.5)
        top = Inches(1.5)
        width = Inches(8)
        height = Inches(3)
        return slide.shapes.add_textbox(left, top, width, height)


def build_ppt_from_json(path):
    log(f"[START] Loading JSON: {path}")
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        log(f"[FATAL] Cannot read JSON: {e}")
        return None
    validate_json(data)
    topic = data.get("topic", "Unknown Topic")
    struct = data.get("structure", {})
    metadata = data.get("metadata", {}) or {}
    source_urls = metadata.get("source_urls", []) or []
    prs = Presentation()
    concept = safe_get(struct, "2-3. Concept Explanation")
    examples = struct.get("4-6. Code Examples", [])
    best_practices = safe_get(struct, "7. Best Practices")
    pitfalls = safe_get(struct, "8. Common Pitfalls")
    summary = safe_get(struct, "9. Summary")
    further_struct = safe_get(struct, "10. Further Reading")

    try:
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        style_title(slide.shapes.title, topic)
    except Exception:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        try:
            slide.shapes.title.text = topic
        except Exception:
            pass

    try:
        if concept and len(concept) > 0:
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            style_title(slide.shapes.title, "Concept Explanation")
            content = _get_placeholder_safe(slide, 1)
            text_1 = (
                concept[0].get("summary", "")
                if isinstance(concept[0], dict)
                else str(concept[0])
            )
            try:
                fit_text_to_shape(
                    content,
                    text_1,
                    font_name=TEXT_FONT,
                    is_code=False,
                    min_font=12,
                    max_font=28,
                )
            except Exception:
                try:
                    content.text = text_1
                    style_textframe(content.text_frame)
                except Exception:
                    pass

        if concept and len(concept) > 1:
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            style_title(slide.shapes.title, "Concept Explanation (2)")
            content = _get_placeholder_safe(slide, 1)
            text_2 = (
                concept[1].get("summary", "")
                if isinstance(concept[1], dict)
                else str(concept[1])
            )
            try:
                fit_text_to_shape(
                    content,
                    text_2,
                    font_name=TEXT_FONT,
                    is_code=False,
                    min_font=12,
                    max_font=28,
                )
            except Exception:
                try:
                    content.text = text_2
                    style_textframe(content.text_frame)
                except Exception:
                    pass

    except Exception as e:
        log(f"[WARN] Cannot add concept slides: {e}")

    for i in range(3):
        try:
            slide = prs.slides.add_slide(prs.slide_layouts[3])
        except Exception:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
        try:
            style_title(slide.shapes.title, f"Example {i+1}")
        except Exception:
            pass

        left_box = _get_placeholder_safe(slide, 1)
        right_box = _get_placeholder_safe(slide, 2)

        if i < len(examples):
            ex = examples[i]
            code = ex.get("chosen_code", {}).get(
                "normalized", ex.get("code", "print('Hello')")
            )
            summary_text = ex.get("summary", "Example explanation missing.")
        else:
            code = "print('Hello, World!')"
            summary_text = "Fallback example."

        code_safe = truncate_code(code)

        try:
            fit_text_to_shape(
                left_box,
                code_safe,
                font_name=CODE_FONT,
                is_code=True,
                min_font=8,
                max_font=20,
            )
        except Exception:
            try:
                left_box.text = code_safe
                tf = left_box.text_frame
                for p in tf.paragraphs:
                    for run in p.runs:
                        run.font.name = CODE_FONT
                        run.font.size = Pt(18)
            except Exception:
                pass

        try:
            fit_text_to_shape(
                right_box,
                summary_text,
                font_name=TEXT_FONT,
                is_code=False,
                min_font=10,
                max_font=24,
            )
        except Exception:
            try:
                right_box.text = summary_text
                style_textframe(right_box.text_frame)
            except Exception:
                pass

    def add_simple_slide(title, content_text):
        try:
            slide = prs.slides.add_slide(prs.slide_layouts[1])
        except Exception:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
        try:
            style_title(slide.shapes.title, title)
        except Exception:
            pass
        try:
            ph = _get_placeholder_safe(slide, 1)
            try:
                fit_text_to_shape(
                    ph,
                    content_text,
                    font_name=TEXT_FONT,
                    is_code=False,
                    min_font=10,
                    max_font=26,
                )
            except Exception:
                try:
                    ph.text = content_text
                    style_textframe(ph.text_frame)
                except Exception:
                    pass
        except Exception:
            pass

    add_simple_slide("Best Practices", best_practices[0]["summary"])
    add_simple_slide("Common Pitfalls", pitfalls[0]["summary"])
    add_simple_slide("Summary", summary[0]["summary"])

    try:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
    except Exception:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
    try:
        style_title(slide.shapes.title, "Further Reading")
    except Exception:
        pass

    tf = _get_placeholder_safe(slide, 1).text_frame

    try:
        try:
            tf.clear()
        except Exception:
            try:
                tf.text = ""
            except Exception:
                pass

        if source_urls:
            for url in source_urls:
                try:
                    p = tf.add_paragraph()
                    p.text = url
                except Exception:
                    try:
                        tf.add_paragraph().text = url
                    except Exception:
                        continue
            _apply_font_to_textframe(tf, TEXT_FONT, 26)
            for p_idx, p in enumerate(tf.paragraphs):
                try:
                    if not p.runs:
                        continue
                    run = p.runs[0]
                    run.font.color.rgb = RGBColor(0, 0, 200)
                    try:
                        run.hyperlink.address = source_urls[p_idx]
                    except Exception:
                        pass
                except Exception:
                    pass
        else:
            fallback_summary = (
                further_struct[0]["summary"]
                if further_struct
                and isinstance(further_struct, list)
                and len(further_struct) > 0
                else "No references provided."
            )
            try:
                tf.text = fallback_summary
                _apply_font_to_textframe(tf, TEXT_FONT, 26)
            except Exception:
                pass
    except Exception:
        pass

    try:
        notes = slide.notes_slide.notes_text_frame
        try:
            notes.text = (
                "Sources:\n" + "\n".join(source_urls)
                if source_urls
                else "Sources:\n"
                + (
                    further_struct[0]["summary"]
                    if further_struct and len(further_struct) > 0
                    else "None"
                )
            )
        except Exception:
            try:
                notes.text = "Sources:\n" + "\n".join(source_urls)
            except Exception:
                pass
    except Exception:
        pass

    safe_topic = sanitize_filename(topic)
    out_path = os.path.join(OUT_DIR, f"{safe_topic}_auto.pptx")

    try:
        prs.save(out_path)
    except Exception as e:
        log(f"[ERROR] Cannot save PPTX: {e}")
        return None
    log(f"[DONE] Saved file: {out_path}")
    return out_path


if __name__ == "__main__":
    print("\n=== Module 4 — Auto-generate all slide plans ===")

    SLIDE_PLAN_DIR = "data/slide_plans"

    for fname in os.listdir(SLIDE_PLAN_DIR):
        if fname.endswith(".json"):
            json_path = os.path.join(SLIDE_PLAN_DIR, fname)
            print(f"\n[PROCESS] {json_path}")
            build_ppt_from_json(json_path)

    print("\n=== DONE: all PPTX files generated ===")
