import os
import sys
import json
from typing import Dict, Any


def load_raw(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_text(text: str) -> str:
    if not text:
        return ""
    # Gộp khoảng trắng thừa, bỏ dòng trống
    return " ".join(text.strip().split())


def clean_code_text(code: str) -> str:
    """
    Chuẩn hóa code:
    - Bỏ '>>>', '...' từ REPL
    - Giữ nguyên indentation
    """
    if not code:
        return ""
    lines = []
    for line in code.splitlines():
        original = line.rstrip("\n")
        stripped = original

        if stripped.startswith(">>> "):
            stripped = stripped[4:]
        elif stripped.startswith("... "):
            stripped = stripped[4:]
        elif stripped.strip() in (">>>", "..."):
            continue

        lines.append(stripped.rstrip())

    return "\n".join(lines).strip()


def preprocess(raw: Dict[str, Any]) -> Dict[str, Any]:
    topic = raw.get("topic", "Unknown Topic")
    sections = raw.get("sections", [])

    segments = []
    seg_id = 1

    for sec in sections:
        sec_id = sec.get("id", f"sec_{seg_id}")
        text = sec.get("text", "")
        code_blocks = sec.get("code_blocks", [])

        # segment text
        norm_text = normalize_text(text)
        if norm_text:
            segments.append(
                {
                    "id": f"seg_{seg_id}",
                    "type": "text",
                    "source_section": sec_id,
                    "content": norm_text,
                }
            )
            seg_id += 1

        # segment code
        for code in code_blocks:
            norm_code = clean_code_text(code)
            if not norm_code:
                continue
            segments.append(
                {
                    "id": f"seg_{seg_id}",
                    "type": "code",
                    "source_section": sec_id,
                    "content": norm_code,
                }
            )
            seg_id += 1

    return {"topic": topic, "segments": segments}


def main():
    if len(sys.argv) < 5:
        print(
            "Usage: python Module1_preprocessing_and_normalization.py --input <raw_path> --output <preprocessed_path>"
        )
        sys.exit(1)

    try:
        in_path = sys.argv[sys.argv.index("--input") + 1]
        out_path = sys.argv[sys.argv.index("--output") + 1]
    except (ValueError, IndexError):
        print("Thiếu tham số --input hoặc --output")
        sys.exit(1)

    if not os.path.exists(in_path):
        print(f"Không tìm thấy file input: {in_path}")
        sys.exit(1)

    raw = load_raw(in_path)
    preprocessed = preprocess(raw)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(preprocessed, f, ensure_ascii=False, indent=2)

    print(f"Đã ghi preprocessed segments ra: {out_path}")


if __name__ == "__main__":
    main()
