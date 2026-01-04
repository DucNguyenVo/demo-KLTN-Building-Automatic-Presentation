import json
import argparse
from pptx import Presentation
from pptx.util import Pt
import os


def add_slide(prs, title, content):
    """Add a simple title + bullet-text slide."""
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    body = slide.shapes.placeholders[1].text_frame
    body.clear()

    for i, line in enumerate(content.split("\n")):
        if not line.strip():
            continue
        if i == 0:
            p = body.paragraphs[0]
        else:
            p = body.add_paragraph()
        p.text = line
        p.font.size = Pt(18)
    return slide


def main(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    topic = data["topic"]
    concept = data["structure"]["2-3. Concept Explanation"]
    examples = data["structure"]["4-6. Code Examples"]
    summary = data["structure"]["9. Summary"][0]["summary"]

    prs = Presentation()

    # Slide 1 – Title
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = topic
    try:
        slide.placeholders[1].text = "Baseline Rule-based"
    except Exception:
        pass

    # Slide 2 – Concept 1
    if concept:
        add_slide(prs, "Concept Explanation (1)", concept[0]["summary"])

    # Slide 3 – Concept 2 (nếu có)
    if len(concept) > 1:
        add_slide(prs, "Concept Explanation (2)", concept[1]["summary"])

    # Slide 4–9 – Raw Examples: code + explanation tách riêng
    for idx, ex in enumerate(examples):
        code_title = f"Example {idx + 1} (Code)"
        exp_title = f"Example {idx + 1} (Explanation)"
        add_slide(prs, code_title, ex["code"])
        add_slide(prs, exp_title, ex["summary"])

    # Slide 10 – Summary
    add_slide(prs, "Summary", summary)

    # Đặt tên output
    base_name = os.path.splitext(os.path.basename(json_path))[0]
    out_dir = os.path.join("slides", "baseline", "rule")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{base_name}_baseline_rule.pptx")

    prs.save(out_path)
    print("Saved:", out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", required=True, help="Path to slide_plan JSON")
    args = parser.parse_args()
    main(args.json)
