import os
import subprocess


def run(cmd):
    print(f"\n=== Running: {cmd} ===")
    subprocess.run(cmd, shell=True)


def main():
    topic = input("Nhập tên topic: ").strip()

    json_path = f"data/slide_plans/{topic}.json"
    if not os.path.exists(json_path):
        print(f"JSON không tồn tại: {json_path}")
        return

    print(f"\n>>> Generating baselines for topic: {topic}")

    run(f"python baseline/baseline_rule.py --json {json_path}")
    run(f"python baseline/baseline_template.py --json {json_path}")

    print("\nDONE! Baselines generated.")


if __name__ == "__main__":
    main()
