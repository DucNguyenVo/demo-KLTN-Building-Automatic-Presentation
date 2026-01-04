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


def main(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    topic = data["topic"]
    concept = data["structure"]["2-3. Concept Explanation"]
    examples = data["structure"]["4-6. Code Examples"]
    best = data["structure"]["7. Best Practices"][0]["summary"]
    pitfalls = data["structure"]["8. Common Pitfalls"][0]["summary"]
    summary = data["structure"]["9. Summary"][0]["summary"]

    prs = Presentation()

    # Slide 1: Title
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = topic
    try:
        slide.placeholders[1].text = "Baseline Template-based"
    except Exception:
        pass

    # Slide 2: What is <topic>?
    concept_text = ""
    if concept:
        concept_text = concept[0]["summary"]
    if len(concept) > 1:
        concept_text += "\n\n" + concept[1]["summary"]
    add_slide(prs, f"What is {topic}?", concept_text)

    # Slide 3: Examples (merged explanations)
    ex_text = ""
    for ex in examples:
        ex_text += ex["summary"].strip() + "\n\n"
    add_slide(prs, "Examples", ex_text.strip())

    # Slide 4: Code snippets (all code merged)
    code_text = ""
    for ex in examples:
        code_text += ex["code"].rstrip() + "\n\n"
    add_slide(prs, "Code Snippets", code_text.strip())

    # Slide 5: Notes (Best + Pitfalls)
    notes = "Best Practices:\n" + best.strip() + "\n\nCommon Pitfalls:\n" + pitfalls.strip()
    add_slide(prs, "Notes", notes)

    # Slide 6: Summary
    add_slide(prs, "Summary", summary)

    # Đặt tên output
    base_name = os.path.splitext(os.path.basename(json_path))[0]
    out_dir = os.path.join("slides", "baseline", "template")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{base_name}_baseline_template.pptx")

    prs.save(out_path)
    print("Saved:", out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", required=True, help="Path to slide_plan JSON")
    args = parser.parse_args()
    main(args.json)
