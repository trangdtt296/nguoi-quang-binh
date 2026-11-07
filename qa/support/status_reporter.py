"""
Ghi kết quả từng test case vào qa/results/<mã chức năng>.json rồi dựng lại trang báo cáo
(node scripts/build-report.mjs).

Case được nhận ra qua mã ở đầu tên hàm test, dấu "-" viết thành "_":
    def test_AD_AUTH_001_dang_nhap_thanh_cong(...)   →   AD-AUTH-001
Test không có mã thì bỏ qua (không thuộc bộ test case nào).

Trạng thái:
    passed  : chạy xong, mọi kỳ vọng đúng
    failed  : kỳ vọng sai, lỗi hoặc quá thời gian
    blocked : pytest.skip với lý do bắt đầu bằng "BLOCKED:" (hàm blocked())
    pending : skip khác (case kiểm tra tay, tạm hoãn)
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from support.env import QA_DIR

RESULTS_DIR = QA_DIR / "results"
CASE_ID = re.compile(r"^test_([A-Z]+(?:_[A-Z]+)*)_(\d{3})(?:_|$)")
ANSI = re.compile(r"\x1b\[[0-9;]*m")

_runs: dict[str, dict] = {}          # nodeid → thông tin lần chạy
_output_dirs: dict[str, Path] = {}   # nodeid → thư mục ảnh chụp / trace của case


def case_id(name: str) -> tuple[str, str] | None:
    match = CASE_ID.match(name)
    if not match:
        return None
    feature = match.group(1).replace("_", "-")
    return f"{feature}-{match.group(2)}", feature


@pytest.fixture(autouse=True)
def _remember_output_dir(request, output_path):
    """pytest-playwright lưu ảnh chụp và trace của case vào output_path."""
    _output_dirs[request.node.nodeid] = Path(output_path)
    yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Case fail: chụp ảnh mọi tab đang mở ngay lúc đó (trước khi trình duyệt đóng)."""
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    page = item.funcargs.get("page") or item.funcargs.get("admin_page")
    folder = _output_dirs.get(item.nodeid)
    if page is None or folder is None:
        return
    folder.mkdir(parents=True, exist_ok=True)
    for index, tab in enumerate(page.context.pages, start=1):
        try:
            tab.screenshot(path=str(folder / f"failed-tab-{index}.png"), timeout=5000)
        except Exception:
            pass


def _error_text(report) -> str:
    """Phần đầu của lỗi (câu kỳ vọng, giá trị thực tế), bỏ cây phần tử trang Playwright in kèm."""
    text = ANSI.sub("", report.longreprtext)
    text = text.split("Aria snapshot:")[0].split("Call log:")[0]
    lines = [line for line in text.splitlines() if line.startswith("E ") or "test_" in line]
    return "\n".join(lines).strip()[:2000] or text[:2000]


def _skip_reason(report) -> str:
    longrepr = report.longrepr
    reason = longrepr[2] if isinstance(longrepr, tuple) else str(longrepr)
    return re.sub(r"^Skipped:\s*", "", reason)


@pytest.hookimpl(trylast=True)
def pytest_runtest_logreport(report):
    ids = case_id(report.nodeid.split("::")[-1].split("[")[0])
    if not ids:
        return
    run = _runs.setdefault(report.nodeid, {"id": ids[0], "feature": ids[1], "duration": 0.0, "status": None})
    run["duration"] += report.duration
    run.setdefault("start", report.start)

    if report.skipped and run["status"] is None:
        reason = _skip_reason(report)
        if reason.startswith("BLOCKED:"):
            run.update(status="blocked", reason=reason.removeprefix("BLOCKED:").strip())
        else:
            run.update(status="pending", reason=reason.removeprefix("PENDING:").strip())
    elif report.failed and run["status"] in (None, "passed"):
        run.update(status="failed", error=_error_text(report))
    elif report.when == "call" and report.passed and run["status"] is None:
        run["status"] = "passed"


def pytest_sessionfinish(session):
    if not _runs:
        return
    by_feature: dict[str, dict] = {}
    for nodeid, run in _runs.items():
        if run["status"] is None:
            continue
        entry = {
            "status": run["status"],
            "durationMs": round(run["duration"] * 1000),
            "runAt": datetime.fromtimestamp(run["start"], timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        if run.get("reason"):
            entry["reason"] = run["reason"]
        if run["status"] == "failed" and run.get("error"):
            entry["error"] = run["error"]
        files = _attachments(nodeid) if run["status"] == "failed" else []
        if files:
            entry["attachments"] = files
        cases = by_feature.setdefault(run["feature"], {})
        cases[run["id"]] = _merge(cases.get(run["id"]), entry)

    RESULTS_DIR.mkdir(exist_ok=True)
    for feature, cases in by_feature.items():
        file = RESULTS_DIR / f"{feature}.json"
        previous = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {"cases": {}}
        # Giữ kết quả của case không chạy lần này (chạy lẻ một case không xóa kết quả case khác).
        merged = {**previous.get("cases", {}), **cases}
        merged = dict(sorted(merged.items()))
        payload = {
            "code": feature,
            "updatedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "cases": merged,
        }
        file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    session.config._qa_features = sorted(by_feature)


_SEVERITY = {"failed": 3, "blocked": 2, "pending": 1, "passed": 0}


def _merge(previous: dict | None, entry: dict) -> dict:
    """
    Một case có thể chạy nhiều lần trong một lượt (parametrize, ví dụ thử 99/100/101 ký tự).
    Gộp lại: trạng thái nặng nhất thắng (fail > blocked > pending > pass), cộng dồn thời gian.
    """
    if previous is None:
        return entry
    worse = entry if _SEVERITY[entry["status"]] > _SEVERITY[previous["status"]] else previous
    merged = {**worse, "durationMs": previous["durationMs"] + entry["durationMs"]}
    merged["runAt"] = min(previous["runAt"], entry["runAt"])
    files = previous.get("attachments", []) + entry.get("attachments", [])
    if files:
        merged["attachments"] = files
    return merged


def _attachments(nodeid: str) -> list[str]:
    folder = _output_dirs.get(nodeid)
    if not folder or not folder.exists():
        return []
    files = sorted(p for p in folder.rglob("*") if p.suffix in {".png", ".jpg", ".zip"})
    return [p.relative_to(QA_DIR).as_posix() for p in files]


def pytest_terminal_summary(terminalreporter, config):
    features = getattr(config, "_qa_features", [])
    if not features:
        return
    terminalreporter.section("Kết quả theo bộ test case")
    for feature in features:
        result = subprocess.run(
            ["node", "scripts/build-report.mjs", feature],
            cwd=QA_DIR, capture_output=True, text=True, encoding="utf-8",
        )
        terminalreporter.write(result.stdout)
        if result.stderr.strip():
            terminalreporter.write(result.stderr)
