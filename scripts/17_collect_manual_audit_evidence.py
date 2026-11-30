"""Collect version-pinned evidence candidates; never assign manual labels."""

import argparse, csv, hashlib, re, time
from pathlib import Path
from urllib.parse import urlsplit, unquote, quote
from urllib.request import Request, urlopen
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "has_requirements": r"requirements?|\bshall\b|\bmust\b|요구사항",
    "has_purpose": r"purpose|objective|motivation|goal|overview",
    "has_dependencies": r"dependenc|prerequisite|depends.on",
    "has_non_goals": r"non.goals?|not.a.goal",
    "has_out_of_scope": r"out.of.scope|excluded|not.in.scope",
    "has_edge_cases": r"edge.cases?|boundary|corner.case",
    "has_acceptance_criteria": r"acceptance.criteria",
    "has_success_criteria": r"success.criteria",
    "has_gherkin": r"\b(given|when|then|and|but)\b",
    "n_scenario_blocks": r"\bscenario(?: outline)?\s*:",
    "n_todo": r"\btodo\b",
    "has_open_questions": r"open.questions?|unresolved.questions?",
    "n_needs_clarification": r"needs.clarification|\bclarify\b",
    "has_unfilled_placeholder": r"\bTBD\b|\bTBC\b|\[placeholder\]|<placeholder>",
}


def main():

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--spec-files", type=Path, default=ROOT / "data/spec_files.parquet")
    p.add_argument(
        "--worksheet",
        type=Path,
        default=ROOT / "results/manual_audit/manual_audit_reviewed.csv",
    )
    p.add_argument("--limit", type=int, default=0, help="0 = all records")
    p.add_argument(
        "--output", type=Path, default=ROOT / "results/manual_audit/evidence_collection"
    )
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)

    rows = list(csv.DictReader(a.worksheet.open(encoding="utf-8-sig", newline="")))

    if a.limit:
        rows = rows[: a.limit]
    census = pd.read_parquet(a.spec_files, columns=["file_url_sha16", "file_url"])
    census = census[census.file_url_sha16.isin([r["file_url_sha16"] for r in rows])]
    urls = (
        census.groupby("file_url_sha16")["file_url"]
        .agg(lambda x: list(set(x.dropna())))
        .to_dict()
    )
    result = []
    for r in rows:
        rec = {
            **r,
            "candidate_status": "",
            "candidate_url": "",
            "candidate_commit": "",
            "candidate_sha256": "",
            "candidate_file": "",
            "candidate_excerpt": "",
            "candidate_error": "",
        }
        try:
            matches = urls.get(r["file_url_sha16"], [])
            if len(matches) != 1:
                raise ValueError("Missing or ambiguous census URL")
            url = matches[0]
            u = urlsplit(url)
            parts = unquote(u.path).strip("/").split("/")
            if (
                u.scheme != "https"
                or u.netloc != "github.com"
                or len(parts) < 5
                or parts[2] != "blob"
            ):
                raise ValueError("Unsupported blob URL")
            repo = "/".join(parts[:2])
            sha = parts[3]
            path = "/".join(parts[4:])
            if repo.lower() != r["repo_name"].lower() or path != r["spec_path"]:
                raise ValueError("Census URL repository/path mismatch")
            if not re.fullmatch(r"[0-9a-fA-F]{40}", sha):
                raise ValueError("URL does not pin a full commit SHA")
            rec.update(candidate_url=url, candidate_commit=sha)
            raw = (
                "https://raw.githubusercontent.com/"
                + quote(repo, safe="/")
                + "/"
                + sha
                + "/"
                + quote(path, safe="/")
            )
            with urlopen(
                Request(raw, headers={"User-Agent": "SpecMine-evidence-audit"}),
                timeout=30,
            ) as response:
                data = response.read(5_000_001)
            if len(data) > 5_000_000:
                raise ValueError("File exceeds 5 MB review limit")
            content = data.decode("utf-8-sig")
            dest = a.output / (r["audit_id"] + ".txt")
            dest.write_bytes(data)
            pattern = PATTERNS.get(r["signal_name"])
            lines = content.splitlines()
            hits = [
                i
                for i, line in enumerate(lines)
                if pattern and re.search(pattern, line, re.I)
            ]
            indices = sorted(
                {
                    j
                    for i in hits[:20]
                    for j in range(max(0, i - 1), min(len(lines), i + 2))
                }
            )
            rec.update(
                candidate_status="RETRIEVED_REVIEW_REQUIRED",
                candidate_sha256=hashlib.sha256(data).hexdigest(),
                candidate_file=str(dest),
                candidate_excerpt="\n".join(f"{i+1}: {lines[i]}" for i in indices),
            )
        except Exception as e:
            rec.update(candidate_status="UNRESOLVED", candidate_error=str(e))
        result.append(rec)
        print(r["audit_id"], rec["candidate_status"], rec["candidate_error"])
        time.sleep(0.15)
        with (a.output / "evidence_candidates.csv").open(
            "w", encoding="utf-8-sig", newline=""
        ) as f:
            w = csv.DictWriter(f, fieldnames=list(rec))
            w.writeheader()
            w.writerows(result)
    print(
        "Collected:",
        sum(r["candidate_status"] == "RETRIEVED_REVIEW_REQUIRED" for r in result),
        "/",
        len(result),
    )
    print(
        "Manual labels unchanged. Candidate excerpts are not confirmed evidence; no hit does not establish absence."
    )


if __name__ == "__main__":
    main()
