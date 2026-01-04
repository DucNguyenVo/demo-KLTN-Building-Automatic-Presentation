import os
import sys
import subprocess

DATA_DIR = "data"


def run(cmd: str):
    print(f"\n=== Running: {cmd} ===")
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print(f"\n Command failed: {cmd}")
        sys.exit(1)


def build_paths(topic: str):
    raw_path        = os.path.join(DATA_DIR, "raw",        f"{topic}_raw.json")
    cleaned_path    = os.path.join(DATA_DIR, "cleaned",    f"{topic}_preprocessed.json")
    annotated_path  = os.path.join(DATA_DIR, "annotated",  f"{topic}_ast_labeled.json")
    slide_plan_path = os.path.join(DATA_DIR, "slide_plans", f"{topic}.json")
    return raw_path, cleaned_path, annotated_path, slide_plan_path


def main():
    if len(sys.argv) < 2:
        print("Usage: python run_pipeline.py <topic>")
        print("Ví dụ: python run_pipeline.py functions")
        sys.exit(1)

    topic = sys.argv[1].strip()
    raw_path, cleaned_path, annotated_path, slide_plan_path = build_paths(topic)

    print("\n==============================")
    print(f"RUN PIPELINE FOR TOPIC: {topic}")
    print("==============================")

    if not os.path.exists(raw_path):
        print(f"\nKhông tìm thấy file raw input cho topic '{topic}': {raw_path}")
        print("Hãy tạo file data/raw/{topic}_raw.json trước.")
        sys.exit(1)

    print(f"\nTìm thấy raw input: {raw_path}")

    # MODULE 1
    print("\n[MODULE 1] Preprocessing & segmentation...")
    os.makedirs(os.path.dirname(cleaned_path), exist_ok=True)
    run(
        f"python modules/Module1_preprocessing_and_normalization.py "
        f"--input {raw_path} --output {cleaned_path}"
    )

    # MODULE 2
    print("\n[MODULE 2] AST extraction & pedagogical labeling...")
    os.makedirs(os.path.dirname(annotated_path), exist_ok=True)
    run(
        f"python modules/Module2_ast_extraction_and_labeling.py "
        f"--input {cleaned_path} --output {annotated_path}"
    )

    # MODULE 3
    print("\n[MODULE 3] Pedagogical summarization (slide plan)...")
    os.makedirs(os.path.dirname(slide_plan_path), exist_ok=True)
    run(
        f"python modules/Module3_pedagogical_summarization.py "
        f"--input {annotated_path} --output {slide_plan_path}"
    )
    # MODULE 4
    print("\n[MODULE 4] Slide generation (PowerPoint)...")
    run(
        f"python modules/Module4_slide_generation.py "
        f"--json {slide_plan_path}"
    )

    print("\nDONE! System-generated slide created successfully.")
    print("Kiểm tra thư mục 'slides/system_generated/' để xem kết quả.\n")


if __name__ == "__main__":
    main()
