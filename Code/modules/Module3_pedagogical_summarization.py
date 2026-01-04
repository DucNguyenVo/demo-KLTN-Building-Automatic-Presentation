import os
import sys
import json
import logging
import re
from typing import List, Dict, Any

logging.basicConfig(level=logging.INFO, format="[Module3] %(levelname)s: %(message)s")


# ================== CONCEPT EXPLANATIONS ==================


def build_concept_explanations(
    text_segments: List[Dict[str, Any]], max_items: int = 3
) -> List[Dict[str, str]]:
    """
    Lấy 1–3 đoạn text đầu tiên làm phần giải thích khái niệm.
    """
    items: List[Dict[str, str]] = []
    for seg in text_segments:
        if len(items) >= max_items:
            break
        content = (seg.get("content") or "").strip()
        if content:
            items.append({"summary": content})

    if not items:
        items = [
            {
                "summary": "Chủ đề giới thiệu các khái niệm và ví dụ minh họa trong Python."
            }
        ]
    return items


# ================== CODE EXAMPLES ==================


def summarize_code_example(seg: Dict[str, Any]) -> str:
    tags = set(seg.get("pedagogical_tags", []))

    parts: List[str] = []

    # ---- Mức độ ----
    if "basic_example" in tags:
        parts.append("Ví dụ cơ bản minh họa khái niệm chính trong chủ đề.")
    elif "intermediate_example" in tags:
        parts.append("Ví dụ trung cấp, kết hợp một số cấu trúc trong Python.")
    elif "advanced_example" in tags:
        parts.append("Ví dụ nâng cao dành cho người học đã có nền tảng vững.")
    else:
        parts.append("Ví dụ minh họa cách sử dụng đoạn mã Python.")

    # ---- Cấu trúc / phong cách ----
    if "function_definition" in tags:
        parts.append("Đoạn code định nghĩa một hàm với tham số và thân hàm.")
    if "loop" in tags:
        parts.append("Trong ví dụ có sử dụng vòng lặp để lặp lại thao tác.")
    if "if_statement" in tags:
        parts.append("Trong ví dụ có sử dụng cấu trúc rẽ nhánh if/else.")
    if "try_except" in tags or "exception_handling_example" in tags:
        parts.append("Ví dụ minh họa cách xử lý ngoại lệ với khối try/except.")
    if "comprehension" in tags or "comprehension_example" in tags:
        parts.append("Ví dụ sử dụng comprehension để viết code ngắn gọn hơn.")
    if "recursion_example" in tags:
        parts.append("Đoạn mã thể hiện kỹ thuật đệ quy (hàm tự gọi lại chính nó).")
    if "oop_example" in tags:
        parts.append(
            "Ví dụ liên quan đến lập trình hướng đối tượng với class và method."
        )
    if "functional_style_example" in tags:
        parts.append("Ví dụ áp dụng phong cách lập trình hàm, như map/filter/lambda.")
    if "io_example" in tags:
        parts.append("Đoạn code có thao tác nhập/xuất dữ liệu.")
    if "syntax_error" in tags:
        parts.append(
            "Đoạn code này cố tình sai cú pháp, phù hợp minh họa lỗi thường gặp."
        )

    # Giới hạn số ý để tránh quá dài
    max_parts = 3 if "advanced_example" in tags else 2
    parts = parts[:max_parts]

    text = " ".join(parts)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        text = "Ví dụ minh họa cho khái niệm trong chủ đề."
    return text


def _make_example_from_seg(seg: Dict[str, Any]) -> Dict[str, Any]:
    code_text = (seg.get("content") or "").strip()
    if not code_text:
        code_text = "print('Hello, world!')"
    summary = summarize_code_example(seg)
    return {
        "code": code_text,
        "chosen_code": {"normalized": code_text},
        "summary": summary,
        "pedagogical_tags": seg.get("pedagogical_tags", []),
    }


def choose_code_examples(
    code_segments: List[Dict[str, Any]], max_items: int = 3
) -> List[Dict[str, Any]]:
    if not code_segments:
        return [
            {
                "code": "print('Hello, world!')",
                "chosen_code": {"normalized": "print('Hello, world!')"},
                "summary": "Ví dụ tối giản in ra màn hình.",
            }
        ]

    basic_pool: List[Dict[str, Any]] = []
    inter_pool: List[Dict[str, Any]] = []
    adv_pool: List[Dict[str, Any]] = []

    for seg in code_segments:
        tags = set(seg.get("pedagogical_tags", []))
        if "basic_example" in tags:
            basic_pool.append(seg)
        if "intermediate_example" in tags:
            inter_pool.append(seg)
        if "advanced_example" in tags:
            adv_pool.append(seg)

    chosen: List[Dict[str, Any]] = []

    def pick_one(pool: List[Dict[str, Any]]) -> Dict[str, Any]:
        for s in pool:
            if s not in chosen:
                return s
        return None

    # Example 1 → basic
    s1 = pick_one(basic_pool)
    if s1:
        chosen.append(s1)

    # Example 2 → intermediate
    s2 = pick_one(inter_pool)
    if s2:
        chosen.append(s2)

    # Example 3 → advanced
    s3 = pick_one(adv_pool)
    if s3:
        chosen.append(s3)

    # Bù nếu thiếu
    if len(chosen) < max_items:
        for seg in code_segments:
            if len(chosen) >= max_items:
                break
            if seg not in chosen:
                chosen.append(seg)

    examples: List[Dict[str, Any]] = []
    for seg in chosen[:max_items]:
        examples.append(_make_example_from_seg(seg))

    # Fallback an toàn
    if not examples:
        examples = [
            {
                "code": "print('Hello, world!')",
                "chosen_code": {"normalized": "print('Hello, world!')"},
                "summary": "Ví dụ tối giản in ra màn hình.",
            }
        ]
    return examples


# ================== BEST PRACTICES & PITFALLS ==================


def extract_manual_pitfalls(
    text_segments: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """
    Ưu tiên dùng các đoạn text thuộc section có 'pitfall' trong id.
    """
    items: List[Dict[str, str]] = []
    for seg in text_segments:
        src = (seg.get("source_section") or "").lower()
        content = (seg.get("content") or "").strip()
        if content and "pitfall" in src:
            items.append({"summary": content})
    return items


def extract_manual_best_practices(
    text_segments: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """
    Nếu có section kiểu 'best_practices' trong text thì ưu tiên dùng.
    """
    items: List[Dict[str, str]] = []
    for seg in text_segments:
        src = (seg.get("source_section") or "").lower()
        content = (seg.get("content") or "").strip()
        if content and ("best" in src or "practice" in src):
            items.append({"summary": content})
    return items


def fallback_best_practices(
    topic: str, code_segments: List[Dict[str, Any]]
) -> List[Dict[str, str]]:
    """
    Rule-based best practices dựa trên tag tổng hợp.
    """
    tags_all = set(
        tag for seg in code_segments for tag in seg.get("pedagogical_tags", [])
    )
    summaries: List[str] = []

    if "function_definition" in tags_all:
        summaries.append(
            "Đặt tên hàm rõ nghĩa và để mỗi hàm chỉ làm một nhiệm vụ cụ thể."
        )
    if "loop" in tags_all:
        summaries.append("Sử dụng vòng lặp để tránh lặp lại code thủ công.")
    if "comprehension" in tags_all or "comprehension_example" in tags_all:
        summaries.append(
            "Dùng comprehension cho các phép biến đổi đơn giản, tránh lồng quá sâu."
        )
    if "exception_handling_example" in tags_all or "try_except" in tags_all:
        summaries.append(
            "Chỉ bắt các ngoại lệ cần thiết, tránh dùng except trống bắt mọi lỗi."
        )

    if not summaries:
        summaries.append("Viết code rõ ràng, dễ đọc, có cấu trúc để dễ bảo trì.")

    return [{"summary": s} for s in summaries]


def fallback_common_pitfalls(
    topic: str, code_segments: List[Dict[str, Any]]
) -> List[Dict[str, str]]:
    """
    Rule-based common pitfalls chung chung.
    """
    return [
        {
            "summary": "Quên xử lý các trường hợp đầu vào không hợp lệ có thể gây lỗi runtime."
        },
        {
            "summary": "Dồn quá nhiều logic vào một hàm khiến code khó hiểu và khó kiểm thử."
        },
    ]


def build_best_practices(
    topic: str,
    code_segments: List[Dict[str, Any]],
    text_segments: List[Dict[str, Any]],
    max_items: int = 3,
) -> List[Dict[str, str]]:
    manual = extract_manual_best_practices(text_segments)
    if manual:
        return manual
    return fallback_best_practices(topic, code_segments)


def build_common_pitfalls(
    topic: str,
    code_segments: List[Dict[str, Any]],
    text_segments: List[Dict[str, Any]],
    max_items: int = 3,
) -> List[Dict[str, str]]:
    manual = extract_manual_pitfalls(text_segments)
    if manual:
        return manual
    return fallback_common_pitfalls(topic, code_segments)


# ================== SUMMARY SLIDE ==================


def build_summary(text_segments: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    if not text_segments:
        return [
            {
                "summary": "Chủ đề trình bày các khái niệm và ví dụ minh họa quan trọng trong Python."
            }
        ]
    first = (text_segments[0].get("content") or "").strip()
    if not first:
        first = (
            "Chủ đề trình bày các khái niệm và ví dụ minh họa quan trọng trong Python."
        )
    return [{"summary": first}]


# ================== MAIN ==================


def main():
    if len(sys.argv) < 5:
        print(
            "Usage: python Module3_pedagogical_summarization.py --input <annotated_path> --output <slide_plan_path>"
        )
        sys.exit(1)

    try:
        in_path = sys.argv[sys.argv.index("--input") + 1]
        out_path = sys.argv[sys.argv.index("--output") + 1]
    except (ValueError, IndexError):
        print("Thiếu tham số --input hoặc --output")
        sys.exit(1)

    if not os.path.exists(in_path):
        logging.error(f"Không tìm thấy file input: {in_path}")
        sys.exit(1)

    with open(in_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    topic = data.get("topic", "Unknown Topic")
    code_segments = data.get("segments", [])
    text_segments = data.get("text_segments", [])

    logging.info(f"Tóm tắt sư phạm cho topic: {topic}")
    logging.info(
        f"Số code segments: {len(code_segments)}, text segments: {len(text_segments)}"
    )

    concept_explanations = build_concept_explanations(text_segments)
    code_examples = choose_code_examples(code_segments)
    best_practices = build_best_practices(topic, code_segments, text_segments)
    common_pitfalls = build_common_pitfalls(topic, code_segments, text_segments)
    summary = build_summary(text_segments)

    slide_plan = {
        "topic": topic,
        "structure": {
            "2-3. Concept Explanation": concept_explanations,
            "4-6. Code Examples": code_examples,
            "7. Best Practices": best_practices,
            "8. Common Pitfalls": common_pitfalls,
            "9. Summary": summary,
            "10. Further Reading": [
                {
                    "summary": "Có thể tham khảo thêm tài liệu Python chính thức và các hướng dẫn nâng cao."
                }
            ],
        },
        "metadata": {"source_urls": []},
    }

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(slide_plan, f, ensure_ascii=False, indent=2)

    logging.info(f"Đã ghi slide plan ra: {out_path}")


if __name__ == "__main__":
    main()
