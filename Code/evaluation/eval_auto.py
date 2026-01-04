import os
import json
import ast
from pptx import Presentation
from rouge_score import rouge_scorer
import csv

TOPICS = [
    "functions",
    "lists_and_tuples",
    "exception_handling",
    "list_comprehensions",
]


def load_text_from_pptx(path):
    prs = Presentation(path)
    texts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text:
                texts.append(shape.text)
    return "\n".join(texts)

def compute_rouge(ref, hyp):
    scorer = rouge_scorer.RougeScorer(["rouge1", "rougeL"], use_stemmer=True)
    scores = scorer.score(ref, hyp)
    return scores["rouge1"].fmeasure, scores["rougeL"].fmeasure

def extract_code_from_pptx(path):
    prs = Presentation(path)
    codes = []
    for slide in prs.slides:
        title = ""
        if slide.shapes.title and slide.shapes.title.text:
            title = slide.shapes.title.text.lower()

        # chỉ lấy các slide Example (Code)
        if "example" in title and "code" in title:
            body = None
            for shape in slide.shapes:
                if shape.is_placeholder and shape.placeholder_format.idx == 1:
                    body = shape
                    break
            if body and hasattr(body, "text"):
                codes.append(body.text)
    return codes

def ast_parse_ok(code):
    try:
        ast.parse(code)
        return True
    except Exception:
        return False

def main():
    # paths bạn cần chỉnh cho đúng GT / System / Baseline
    def gt_ppt(topic):       return f"slides/ground_truth/{topic}.pptx"
    def sys_ppt(topic):      return f"slides/system_generated/{topic}.pptx"
    def base_rule_ppt(topic):    return f"slides/baseline/rule/{topic}_baseline_rule.pptx"
    def base_tmpl_ppt(topic):    return f"slides/baseline/template/{topic}_baseline_template.pptx"

    os.makedirs("evaluation/metrics", exist_ok=True)

    # 1) ROUGE (GT vs System/Baseline)
    with open("evaluation/metrics/automatic_metrics.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["topic", "system", "rouge1_f", "rougeL_f"])

        for topic in TOPICS:
            ref_path = gt_ppt(topic)
            if not os.path.exists(ref_path):
                print(f"[WARN] GT PPT not found for {topic}: {ref_path}")
                continue
            ref_text = load_text_from_pptx(ref_path)

            systems = [
                ("System", sys_ppt(topic)),
                ("Baseline_Rule", base_rule_ppt(topic)),
                ("Baseline_Template", base_tmpl_ppt(topic)),
            ]

            for name, path in systems:
                if not os.path.exists(path):
                    print(f"[WARN] PPT not found for {topic} {name}: {path}")
                    continue
                hyp_text = load_text_from_pptx(path)
                r1, rL = compute_rouge(ref_text, hyp_text)
                writer.writerow([topic, name, r1, rL])

    # 2) Code validity
    with open("evaluation/metrics/code_validity.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["topic", "system", "example_index", "ast_parse_ok"])

        systems = [
            ("System", sys_ppt),
            ("Baseline_Rule", base_rule_ppt),
            ("Baseline_Template", base_tmpl_ppt),
        ]

        for topic in TOPICS:
            for name, fn in systems:
                path = fn(topic)
                if not os.path.exists(path):
                    print(f"[WARN] PPT not found for {topic} {name}: {path}")
                    continue
                codes = extract_code_from_pptx(path)
                for i, code in enumerate(codes, start=1):
                    ok = ast_parse_ok(code)
                    writer.writerow([topic, name, i, "yes" if ok else "no"])

    print("✅ Evaluation metrics saved in evaluation/metrics/")

if __name__ == "__main__":
    main()
