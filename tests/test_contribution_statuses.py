import csv
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_coverage_statuses as checks
import documentation_status as docs
import process_method_assessment_issue as assessments


def test_method_page_generation_preserves_reconciled_pages(tmp_path):
    scripts = tmp_path / "scripts"
    data = tmp_path / "_data"
    scripts.mkdir()
    data.mkdir()
    for name in ("generate_method_pages.py", "tsv_clean.py"):
        shutil.copy2(ROOT / "scripts" / name, scripts / name)
    shutil.copy2(ROOT / "_data/cat_dicts.json", data / "cat_dicts.json")
    tsv = ROOT / "_data/DetectionAttribution methods - Method Assessment.tsv"
    lines = tsv.read_text(encoding="utf-8").splitlines(keepends=True)
    paths = {
        "Generalized Dissimilarity Models (GDMs)": "ecology-guided/linear_regressions/generalized-dissimilarity-models-gdms.md",
        "Modified Treatment Policies": "alternative/intermediate_confounding/modified-treatment-policies.md",
        "Autoregressive state-space models": "detection/linear_regressions/autoregressive-state-space-models.md",
    }
    rows = [line for line in lines[4:] if len(line.split("\t")) > 4 and line.split("\t")[4] in paths]
    assert len(rows) == len(paths)
    (data / tsv.name).write_text("".join(lines[:4] + rows), encoding="utf-8")
    pages = tmp_path / "contents/methods"
    original = {}
    for title, relative in paths.items():
        src = ROOT / "contents/methods" / relative
        dest = pages / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        original[title] = dest.read_text(encoding="utf-8")

    for _ in range(2):
        subprocess.run([sys.executable, str(scripts / "generate_method_pages.py")], cwd=tmp_path, check=True)
        for title, relative in paths.items():
            matches = [p for p in pages.rglob("*.md") if f'title: "{title}"' in p.read_text(encoding="utf-8")]
            assert matches == [pages / relative]
            assert matches[0].read_text(encoding="utf-8") == original[title]


@pytest.mark.parametrize("existing", [None, "To review", "Complete"])
def test_assessment_submission_sets_complete_without_losing_provenance(monkeypatch, tmp_path, existing):
    row = None if existing is None else {
        "Method": "Example", "Assessment status": existing,
        "Objective": "Detection", "AI-assisted": "Yes", "AI flag": "Check assumptions",
    }
    rows = [] if row is None else [row]
    saved = []
    monkeypatch.setattr(assessments, "load_issue_fields", lambda: {"method_name": "Example", "author": "Alex"})
    monkeypatch.setattr(assessments, "read_raw_tsv", lambda: ([], rows))
    monkeypatch.setattr(assessments, "write_raw_tsv", lambda _headers, result: saved.extend(result))
    monkeypatch.setattr(assessments.consensus, "votes_path", lambda _method: tmp_path / "votes.json")
    monkeypatch.setattr(assessments.consensus, "load_votes", lambda _method: [])
    monkeypatch.setattr(assessments.consensus, "save_votes", lambda *_args: None)
    monkeypatch.setattr(assessments, "find_existing_file", lambda _method: ROOT / "existing.md")
    assessments.main()
    assert saved[0]["Assessment status"] == "Complete"
    if existing is not None:
        assert saved[0]["AI-assisted"] == "Yes"
        assert saved[0]["AI flag"] == "Check assumptions"


def test_unchanged_vote_still_proposes_complete_for_automatic_assessment(monkeypatch, tmp_path):
    row = {"Method": "Example", "Assessment status": "To review", "Objective": "Detection"}
    saved = []
    output = []
    monkeypatch.setattr(assessments, "load_issue_fields", lambda: {"method_name": "Example", "author": "Alex"})
    monkeypatch.setattr(assessments, "read_raw_tsv", lambda: ([], [row]))
    monkeypatch.setattr(assessments, "write_raw_tsv", lambda _headers, rows: saved.extend(rows))
    monkeypatch.setattr(assessments, "write_github_output", lambda *args: output.append(args))
    monkeypatch.setattr(assessments.consensus, "votes_path", lambda _method: tmp_path / "votes.json")
    monkeypatch.setattr(assessments.consensus, "load_votes", lambda _method: [])
    monkeypatch.setattr(assessments.consensus, "votes_text", lambda *_args: "")
    monkeypatch.setattr(assessments.consensus, "save_votes", lambda *_args: None)
    monkeypatch.setattr(assessments, "compute_changes", lambda *_args: [])
    monkeypatch.setattr(assessments, "find_existing_file", lambda _method: ROOT / "existing.md")
    assessments.main()
    assert saved[0]["Assessment status"] == "Complete"
    assert output[0][0] == "vote-recorded"


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def doc_repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.invalid")
    git(tmp_path, "config", "user.name", "Test")
    tsv = tmp_path / docs.TSV
    tsv.parent.mkdir(parents=True)
    tsv.write_text("meta\nmeta\nmeta\nMethod\tDoc status\tAssessment status\nExample\tPlanned\tComplete\n", encoding="utf-8")
    page = tmp_path / "contents/methods/example.md"
    page.parent.mkdir(parents=True)
    page.write_text("---\nlayout: method\ntitle: Example\n---\nOriginal\n", encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "Initial")
    base = git(tmp_path, "rev-parse", "HEAD")
    page.write_text("---\nlayout: method\ntitle: Example\n---\nChanged\n", encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "Merged contribution")
    sha = git(tmp_path, "rev-parse", "HEAD")
    pr = {
        "author": "author", "head_sha": "head", "base_sha": base, "merge_sha": sha,
        "branch": "docs", "assessment_generated": False,
        "files": [{"filename": "contents/methods/example.md", "status": "modified"}],
    }
    return tmp_path, tsv, page, pr


def test_merged_page_proposes_to_review_even_when_approved(doc_repo):
    root, tsv, _page, pr = doc_repo
    pr["reviews"] = [{"login": "reviewer", "type": "User", "state": "APPROVED", "commit_id": "head"}]
    assert docs.update_statuses(pr, root)
    row = docs.parse_tsv(tsv.read_text(encoding="utf-8"))[2][0]
    assert row["Doc status"] == "To review"
    assert row["Assessment status"] == "Complete"


def test_existing_reviewed_status_is_left_for_maintainers(doc_repo):
    root, tsv, _page, pr = doc_repo
    tsv.write_text(tsv.read_text(encoding="utf-8").replace("Planned", "Reviewed"), encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Manual review")
    pr["merge_sha"] = git(root, "rev-parse", "HEAD")
    assert not docs.update_statuses(pr, root)
    assert docs.parse_tsv(tsv.read_text(encoding="utf-8"))[2][0]["Doc status"] == "Reviewed"


def test_changed_page_since_merge_fails_instead_of_setting_stale_status(doc_repo):
    root, tsv, page, pr = doc_repo
    page.write_text(page.read_text(encoding="utf-8") + "Later change\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Later change")
    with pytest.raises(ValueError, match="changed again"):
        docs.update_statuses(pr, root)
    assert docs.parse_tsv(tsv.read_text(encoding="utf-8"))[2][0]["Doc status"] == "Planned"


def test_changed_status_since_merge_fails_instead_of_overwriting_it(doc_repo):
    root, tsv, _page, pr = doc_repo
    tsv.write_text(tsv.read_text(encoding="utf-8").replace("Planned", "Reviewed"), encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Manual status change")
    with pytest.raises(ValueError, match="status changed after the merge"):
        docs.update_statuses(pr, root)
    assert docs.parse_tsv(tsv.read_text(encoding="utf-8"))[2][0]["Doc status"] == "Reviewed"


def test_new_method_page_gets_a_tracking_row(doc_repo):
    root, tsv, _page, pr = doc_repo
    page = root / "contents/methods/new.md"
    page.write_text("---\nlayout: method\ntitle: New method\n---\nContent\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Add page")
    pr["merge_sha"] = git(root, "rev-parse", "HEAD")
    pr["files"] = [{"filename": "contents/methods/new.md", "status": "added"}]
    assert docs.update_statuses(pr, root)
    row = docs.index_methods(docs.parse_tsv(tsv.read_text(encoding="utf-8"))[2])["new method"]
    assert row["Doc status"] == "To review"
    assert not row["Assessment status"]


def test_assessment_generated_pages_do_not_change_documentation_status(doc_repo):
    root, tsv, _page, pr = doc_repo
    pr["assessment_generated"] = True
    assert not docs.update_statuses(pr, root)
    assert docs.parse_tsv(tsv.read_text(encoding="utf-8"))[2][0]["Doc status"] == "Planned"


def test_method_title_changes_require_manual_reconciliation(doc_repo):
    root, tsv, page, pr = doc_repo
    page.write_text(page.read_text(encoding="utf-8").replace("title: Example", "title: Renamed"), encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Rename method")
    pr["merge_sha"] = git(root, "rev-parse", "HEAD")
    with pytest.raises(ValueError, match="title changed"):
        docs.update_statuses(pr, root)
    assert len(docs.parse_tsv(tsv.read_text(encoding="utf-8"))[2]) == 1


def test_status_checks_reject_invalid_values(tmp_path):
    tsv = tmp_path / docs.TSV
    tsv.parent.mkdir(parents=True)
    tsv.write_text("meta\nmeta\nmeta\nMethod\tDoc status\tAssessment status\nExample\tInvited\tComplete\n", encoding="utf-8")
    panels = tmp_path / checks.PANELS
    with panels.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t")
        writer.writerows([["title"], ["header"], ["Practice", "", "Assigned", "", "", "", "", "Example", "", "Invited"]])
    assert len(checks.validate(tmp_path)) == 3
