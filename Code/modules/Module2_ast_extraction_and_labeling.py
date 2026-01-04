import os
import sys
import json
import ast
from typing import Dict, Any, List, Set, Tuple


# ================== AST ANALYSIS ==================


def _init_ast_info() -> Dict[str, Any]:
    return {
        "num_functions": 0,
        "num_classes": 0,
        "num_loops": 0,
        "num_if": 0,
        "num_try": 0,
        "num_with": 0,
        "num_imports": 0,
        "num_raises": 0,
        "num_returns": 0,
        "max_depth": 0,
        "has_return": False,
        "has_comprehension": False,
    }


def add_difficulty_tags(tags: Set[str], info: Dict[str, Any], num_lines: int) -> None:
    # Điểm phức tạp cơ bản từ control flow
    score = (
        info.get("num_loops", 0) * 2  
        + info.get("num_if", 0) * 2  
        + info.get("num_try", 0) * 3 
        + (1 if info.get("has_comprehension") else 0)
    )

    # Thêm điểm nếu có các pattern nâng cao
    if "oop_example" in tags:
        score += 3
    if "recursion_example" in tags:
        score += 4
    if "exception_handling_example" in tags:
        score += 2
    if "functional_style_example" in tags:
        score += 1

    # Một số luật "bật advanced" gần như chắc chắn
    has_advanced_pattern = (
        "recursion_example" in tags
        or "oop_example" in tags
        or info.get("num_try", 0) > 0
        or info.get("has_comprehension", False)
    )

    # PHÂN LOẠI
    if num_lines <= 6 and score <= 2 and not has_advanced_pattern:
        # Ngắn, ít control flow, không pattern nâng cao → basic
        tags.add("basic_example")
    elif num_lines <= 18 and score <= 7:
        # Vừa phải, có control flow nhưng chưa quá phức tạp → intermediate
        tags.add("intermediate_example")
    else:
        # Dài hoặc/hoặc có nhiều cấu trúc, pattern nâng cao → advanced
        tags.add("advanced_example")


class CodeAnalyzer(ast.NodeVisitor):
    """
    Duyệt AST để thu thập thông tin cấu trúc và gợi ý nhãn sư phạm.
    """

    def __init__(self) -> None:
        self.info: Dict[str, Any] = _init_ast_info()
        self.tags: Set[str] = set()
        self._depth: int = 0
        self._max_depth: int = 0

    # ---- generic depth tracking ----
    def generic_visit(self, node):
        self._depth += 1
        self._max_depth = max(self._max_depth, self._depth)
        super().generic_visit(node)
        self._depth -= 1

    # ---- specific nodes ----
    def visit_FunctionDef(self, node: ast.FunctionDef):
        self.info["num_functions"] += 1
        self.tags.add("function_definition")

        # Đếm return bên trong function
        for sub in ast.walk(node):
            if isinstance(sub, ast.Return):
                self.info["num_returns"] += 1
                self.info["has_return"] = True

        # Phát hiện recursion: hàm gọi lại chính nó
        is_recursive = False
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                if isinstance(sub.func, ast.Name) and sub.func.id == node.name:
                    is_recursive = True
                    break
        if is_recursive:
            self.tags.add("recursion_example")

        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        # Xem async function cũng là function
        self.visit_FunctionDef(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self.info["num_classes"] += 1
        self.tags.add("class_definition")
        self.tags.add("oop_example")
        self.generic_visit(node)

    def visit_For(self, node: ast.For):
        self.info["num_loops"] += 1
        self.tags.add("loop")
        self.generic_visit(node)

    def visit_While(self, node: ast.While):
        self.info["num_loops"] += 1
        self.tags.add("loop")
        self.generic_visit(node)

    def visit_If(self, node: ast.If):
        self.info["num_if"] += 1
        self.tags.add("if_statement")
        self.generic_visit(node)

    def visit_Try(self, node: ast.Try):
        self.info["num_try"] += 1
        self.tags.add("try_except")
        self.tags.add("exception_handling_example")
        self.generic_visit(node)

    def visit_With(self, node: ast.With):
        self.info["num_with"] += 1
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import):
        self.info["num_imports"] += 1
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        self.info["num_imports"] += 1
        self.generic_visit(node)

    def visit_Raise(self, node: ast.Raise):
        self.info["num_raises"] += 1
        self.generic_visit(node)

    def visit_ListComp(self, node: ast.ListComp):
        self.info["has_comprehension"] = True
        self.tags.add("comprehension")
        self.tags.add("comprehension_example")
        self.generic_visit(node)

    def visit_DictComp(self, node: ast.DictComp):
        self.info["has_comprehension"] = True
        self.tags.add("comprehension")
        self.tags.add("comprehension_example")
        self.generic_visit(node)

    def visit_SetComp(self, node: ast.SetComp):
        self.info["has_comprehension"] = True
        self.tags.add("comprehension")
        self.tags.add("comprehension_example")
        self.generic_visit(node)

    def visit_GeneratorExp(self, node: ast.GeneratorExp):
        self.info["has_comprehension"] = True
        self.tags.add("comprehension")
        self.tags.add("comprehension_example")
        self.generic_visit(node)

    def visit_Lambda(self, node: ast.Lambda):
        # Xu hướng functional
        self.tags.add("functional_style_example")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        # Phân tích loại gọi hàm (map/filter, IO, ...)
        func = node.func

        # Gọi qua tên: map, filter, open, print
        if isinstance(func, ast.Name):
            if func.id in {"map", "filter"}:
                self.tags.add("functional_style_example")
            if func.id in {"open", "print"}:
                self.tags.add("io_example")

        # Gọi qua thuộc tính: functools.reduce
        elif isinstance(func, ast.Attribute):
            if isinstance(func.value, ast.Name):
                if func.value.id == "functools" and func.attr == "reduce":
                    self.tags.add("functional_style_example")

        self.generic_visit(node)

    # ---- finalizer ----
    def finalize(self):
        self.info["max_depth"] = self._max_depth


def analyze_code_ast(code: str) -> Dict[str, Any]:
    """
    Phân tích AST để trích thông tin cấu trúc và gán nhãn cơ bản + nâng cao.
    Trả về:
    {
      "parse_failed": bool,
      "error": Optional[str],
      "ast_info": {...},
      "pedagogical_tags": [...],
      "num_lines": int
    }
    """
    info = _init_ast_info()
    tags: Set[str] = set()

    # Đếm số dòng có nội dung
    num_lines = sum(1 for line in code.splitlines() if line.strip())

    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        # Code sai cú pháp, vẫn rất hữu ích cho slide "Lỗi thường gặp"
        return {
            "parse_failed": True,
            "error": f"{e.__class__.__name__}: {e}",
            "ast_info": info,
            "pedagogical_tags": ["syntax_error", "error_example"],
            "num_lines": num_lines,
        }

    analyzer = CodeAnalyzer()
    analyzer.visit(tree)
    analyzer.finalize()

    info = analyzer.info
    tags |= analyzer.tags

    # Gán mức độ dựa trên ast_info + tags
    add_difficulty_tags(tags, info, num_lines)

    return {
        "parse_failed": False,
        "error": None,
        "ast_info": info,
        "pedagogical_tags": sorted(tags),
        "num_lines": num_lines,
    }


# ================== IO & ANNOTATION ==================


def load_preprocessed(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def annotate_segments(preprocessed: Dict[str, Any]) -> Dict[str, Any]:
    topic = preprocessed.get("topic", "Unknown Topic")
    segments = preprocessed.get("segments", [])

    code_segments: List[Dict[str, Any]] = []
    text_segments: List[Dict[str, Any]] = []

    for idx, seg in enumerate(segments):
        seg_type = seg.get("type", "text")
        if seg_type == "code":
            code = seg.get("content", "") or ""
            analysis = analyze_code_ast(code)

            annotated_seg = dict(seg)  # clone
            annotated_seg["ast_info"] = analysis["ast_info"]
            annotated_seg["pedagogical_tags"] = analysis["pedagogical_tags"]
            annotated_seg["parse_failed"] = analysis["parse_failed"]
            annotated_seg["num_lines"] = analysis["num_lines"]
            if analysis["error"]:
                annotated_seg["parse_error"] = analysis["error"]

            # Đảm bảo có id duy nhất (nếu chưa có)
            if "id" not in annotated_seg:
                annotated_seg["id"] = f"code_{idx}"

            code_segments.append(annotated_seg)
        else:
            text_segments.append(seg)

    return {
        "topic": topic,
        "segments": code_segments,
        "text_segments": text_segments,
    }


def save_annotated(data: Dict[str, Any], out_path: str) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ================== CLI ==================


def parse_args(argv: List[str]) -> Tuple[str, str]:
    if len(argv) < 5:
        print(
            "Usage: python Module3_ast_extraction_and_labeling.py "
            "--input <preprocessed_path> --output <annotated_path>"
        )
        sys.exit(1)

    in_path = None
    out_path = None

    i = 1
    while i < len(argv):
        if argv[i] == "--input" and i + 1 < len(argv):
            in_path = argv[i + 1]
            i += 2
        elif argv[i] == "--output" and i + 1 < len(argv):
            out_path = argv[i + 1]
            i += 2
        else:
            i += 1

    if not in_path or not out_path:
        print("Thiếu --input hoặc --output")
        sys.exit(1)

    return in_path, out_path


def main():
    in_path, out_path = parse_args(sys.argv)
    print(f"[Module2] Đang đọc preprocessed JSON: {in_path}")
    pre = load_preprocessed(in_path)
    annotated = annotate_segments(pre)
    save_annotated(annotated, out_path)
    print(f"Đã ghi AST-labeled data ra: {out_path}")


if __name__ == "__main__":
    main()
