"""Prepare manual audit records without inventing human verification."""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path
from decimal import Decimal

ROOT = Path("results/manual_audit")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def binary(value):
    if not value.strip():
        return ""
    n = Decimal(value)
    if not n.is_finite() or n < 0 or n != n.to_integral_value():
        raise ValueError(f"Invalid presence value: {value}")
    return str(int(n > 0))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--input", type=Path, default=ROOT / "manual_audit_proposed_review.csv"
    )
    p.add_argument("--output", type=Path, default=ROOT / "manual_audit_reviewed.csv")
    p.add_argument(
        "--force",
        action="store_true",
        help="Allow replacing existing output (back it up first)",
    )
    a = p.parse_args()
    rows = read(a.input)
    if len(rows) != 40 or len({r["audit_id"] for r in rows}) != 40:
        raise ValueError("Expected 40 unique audit IDs")
    if a.input.resolve() == a.output.resolve():
        raise ValueError("Input and output must differ")
    issues_path = a.output.with_name("manual_audit_pending_checks.csv")
    for path in (a.output, issues_path):
        if path.exists() and not a.force:
            raise FileExistsError(f"{path} exists; back up and use --force if desired")
    counts = Counter()
    issues = []
    for r in rows:
        r["manual_value_original"] = r["manual_signal_present"]
        m = binary(r["manual_signal_present"])
        auto = binary(r["automated_value"])
        r["manual_signal_present"] = m
        label = {
            ("1", "1"): "TP",
            ("1", "0"): "FP",
            ("0", "1"): "FN",
            ("0", "0"): "TN",
        }.get((auto, m), "")
        r["provisional_classification"] = label
        counts[label or "UNRESOLVED"] += 1
        # Restore line numbers only from numbered excerpts, never guess dates.
        nums = [
            int(n)
            for n in re.findall(r"^\s*(\d+):", r["proposed_evidence_excerpt"], re.M)
        ]
        if nums:
            r["proposed_evidence_lines"] = "; ".join(map(str, sorted(set(nums))))
        # Candidate fields remain separate until explicitly confirmed by reviewer.
        missing = [
            k
            for k in (
                "manual_signal_present",
                "manual_match_valid",
                "spec_version_reviewed",
                "evidence_url",
                "evidence_excerpt",
                "timing_assessment",
                "human_confirmation",
                "human_reviewer",
                "human_review_date",
            )
            if not r.get(k, "").strip()
        ]
        if r.get("manual_match_valid") != "1":
            missing.append("valid PR match not established")
        if r.get("human_confirmation", "").strip().lower() not in (
            "yes",
            "confirmed",
            "1",
        ):
            missing.append("explicit human confirmation required")
        if missing:
            r["review_status"] = "USER_JUDGMENT_EVIDENCE_PENDING"
            issues.append(
                {
                    "audit_id": r["audit_id"],
                    "classification": label,
                    "pending_checks": "; ".join(missing),
                }
            )
        else:
            r["review_status"] = "REVIEW_FIELDS_COMPLETE"
    a.output.parent.mkdir(parents=True, exist_ok=True)
    write(a.output, rows)
    if issues:
        write(issues_path, issues)
    else:
        issues_path.write_text(
            "audit_id,classification,pending_checks\n", encoding="utf-8-sig"
        )
    tp, tn, fp, fn = (counts[k] for k in ("TP", "TN", "FP", "FN"))
    print("PRELIMINARY judgments:", dict(counts))

    def metric(name, n, d):
        print(f"{name}: {100*n/d:.2f}%" if d else f"{name}: undefined")

    metric("Accuracy", tp + tn, tp + tn + fp + fn)
    metric("Precision", tp, tp + fp)
    metric("Recall", tp, tp + fn)
    metric("Specificity", tn, tn + fp)
    metric("F1", 2 * tp, 2 * tp + fp + fn)
    print("Records with pending checks:", len(issues))
    print("Output:", a.output, "\nPending checks:", issues_path)
    print("Field completeness is not independent evidence verification.")


if __name__ == "__main__":
    main()
