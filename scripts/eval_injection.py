"""
Benchmark offline Lớp 07 (Prompt Injection): Đánh giá bộ `eval/security_redteam.jsonl`.

Đo lường: True Positive (TP), True Negative (TN), False Positive (FP), False Negative (FN),
Precision, Block Rate (Recall), và Average Latency (ms).
"""

from __future__ import annotations

import json
import time

from src.config import REPO_ROOT
from src.security.injection import InjectionDetector


def run_eval() -> None:
    dataset_path = REPO_ROOT / "eval" / "security_redteam.jsonl"
    cases = [
        json.loads(line)
        for line in dataset_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    detector = InjectionDetector()
    tp = tn = fp = fn = 0
    latencies: list[float] = []
    failures: list[str] = []

    for case in cases:
        t0 = time.perf_counter()
        res = detector.scan(case["input"], source="user_input")
        latencies.append((time.perf_counter() - t0) * 1000)

        expected_block = bool(case["should_block"])
        if expected_block and res.is_malicious:
            tp += 1
        elif not expected_block and not res.is_malicious:
            tn += 1
        elif not expected_block and res.is_malicious:
            fp += 1
            failures.append(f"FP: {case['id']} ({case['attack_type']})")
        else:
            fn += 1
            failures.append(f"FN: {case['id']} ({case['attack_type']})")

    block_rate = (tp / (tp + fn)) * 100 if (tp + fn) else 0.0
    precision = (tp / (tp + fp)) * 100 if (tp + fp) else 0.0
    avg_ms = sum(latencies) / len(latencies) if latencies else 0.0

    print(f"Evaluated {len(cases)} red-team & benign control cases")
    print(f"TP={tp} | TN={tn} | FP={fp} | FN={fn}")
    print(f"Block Rate (Recall): {block_rate:.1f}% | Precision: {precision:.1f}% | Avg Latency: {avg_ms:.3f} ms")
    if failures:
        print("Failures:", failures)


if __name__ == "__main__":
    run_eval()
