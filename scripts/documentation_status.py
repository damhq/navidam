"""Propose documentation statuses for method pages changed by a merged PR."""
import csv
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TSV = Path("_data/DetectionAttribution methods - Method Assessment.tsv")


def parse_tsv(text):
    lines = text.splitlines(keepends=True)
    if len(lines) < 4:
        raise ValueError("Method assessment TSV is missing its header")
    reader = csv.DictReader(lines[3:], delimiter="\t")
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("Method assessment TSV has invalid or duplicate headers")
    for column in ("Method", "Doc status", "Assessment status"):
        if column not in reader.fieldnames:
            raise ValueError(f"Method assessment TSV is missing {column!r}")
    rows = list(reader)
    if any(None in row for row in rows):
        raise ValueError("Method assessment TSV has rows wider than its header")
    return lines[:3], reader.fieldnames, rows


def index_methods(rows):
    methods = {}
    for row in rows:
        name = (row.get("Method") or "").strip()
        if not name:
            continue
        key = name.casefold()
        if key in methods:
            raise ValueError(f"Duplicate method name in assessment TSV: {name}")
        methods[key] = row
    return methods


def independent_approval(pr):
    excluded = {pr["author"].casefold()}
    if pr.get("submitter"):
        excluded.add(pr["submitter"].casefold())
    latest = {}
    for review in pr["reviews"]:
        login = review["login"].casefold()
        if review["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            latest[login] = review
    return any(
        login not in excluded
        and review["state"] == "APPROVED"
        and review["commit_id"] == pr["head_sha"]
        and review["type"] != "Bot"
        for login, review in latest.items()
    )


def method_title(text, label):
    match = re.match(r"\A---\r?\n(.*?)^---[ \t]*\r?$", text, re.MULTILINE | re.DOTALL)
    if not match:
        return None
    metadata = yaml.safe_load(match.group(1))
    if not isinstance(metadata, dict) or metadata.get("layout") != "method":
        return None
    title = metadata.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError(f"Method page {label} has no title")
    return title.strip()


def update_statuses(pr, root=ROOT):
    if pr["assessment_generated"]:
        print("Assessment-generated placeholder pages are not documentation submissions.")
        return False

    path = root / TSV
    original = path.read_bytes().decode("utf-8")
    prefix, fields, rows = parse_tsv(original)
    methods = index_methods(rows)
    merge_sha = pr["merge_sha"]
    merged_text = subprocess.run(
        ["git", "show", f"{merge_sha}:{TSV.as_posix()}"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout
    merged_methods = index_methods(parse_tsv(merged_text)[2])
    status = "Reviewed" if independent_approval(pr) else "To review"
    changed = False

    for item in pr["files"]:
        filename = item["filename"]
        if item["status"] == "removed" or not filename.startswith("contents/methods/") or not filename.endswith(".md"):
            continue
        page = root / filename
        if not page.is_file():
            raise ValueError(f"Changed method page is missing: {filename}")
        diff = subprocess.run(
            ["git", "diff", "--quiet", merge_sha, "HEAD", "--", filename],
            cwd=root, check=False,
        )
        if diff.returncode != 0:
            raise ValueError(f"Method page changed again after the merge; review status manually: {filename}")
        title = method_title(page.read_text(encoding="utf-8"), filename)
        if title is None:
            continue
        if item["status"] != "added":
            old_path = item.get("previous_filename") or filename
            old_text = subprocess.run(
                ["git", "show", f"{pr['base_sha']}:{old_path}"],
                cwd=root, check=True, capture_output=True, text=True,
            ).stdout
            old_title = method_title(old_text, old_path)
            if old_title and old_title.casefold() != title.casefold():
                raise ValueError(f"Method title changed from {old_title} to {title}; update the tracking row manually")
        key = title.casefold()
        row = methods.get(key)
        merged_row = merged_methods.get(key)
        old_status = (row.get("Doc status") or "").strip() if row else None
        merged_status = (merged_row.get("Doc status") or "").strip() if merged_row else None
        if old_status != merged_status:
            raise ValueError(f"Documentation status changed after the merge for {title}; review it manually")
        if row is None:
            row = {field: "" for field in fields}
            row["Method"] = title
            rows.append(row)
            methods[key] = row
        if old_status != status:
            row["Doc status"] = status
            changed = True
            print(f"{title}: {old_status or '(not tracked)'} -> {status}")

    if changed:
        output = io.StringIO(newline="")
        output.writelines(prefix)
        writer = csv.DictWriter(output, fieldnames=fields, delimiter="\t", lineterminator="\r\n", restval="")
        writer.writeheader()
        writer.writerows(rows)
        path.write_bytes(output.getvalue().encode("utf-8"))
    return changed


def main():
    with open(os.environ["DOCUMENTATION_PR_DATA"], encoding="utf-8") as file:
        pr = json.load(file)
    update_statuses(pr)


if __name__ == "__main__":
    main()
