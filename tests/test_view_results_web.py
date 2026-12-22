import pytest

import view_results
from backend.api import routes


def test_prebuilt_frontend_skips_pnpm_and_starts_server(tmp_path, monkeypatch):
    frontend_dist = tmp_path / "frontend" / "dist"
    frontend_dist.mkdir(parents=True)
    (frontend_dist / "index.html").write_text("ready")
    monkeypatch.setattr(view_results, "__file__", str(tmp_path / "view_results.py"))
    monkeypatch.setattr(
        view_results.subprocess,
        "run",
        lambda *args, **kwargs: pytest.fail("pnpm was called for a prebuilt frontend"),
    )
    calls = []
    monkeypatch.setattr(routes, "run_server", lambda **kwargs: calls.append(kwargs))

    view_results.start_web_interface(":memory:", str(tmp_path), [], skip_frontend_build=True)

    assert len(calls) == 1
    assert calls[0]["db_path"] == ":memory:"


def test_prebuilt_frontend_must_exist(tmp_path, monkeypatch):
    monkeypatch.setattr(view_results, "__file__", str(tmp_path / "view_results.py"))

    with pytest.raises(FileNotFoundError, match="frontend/dist/index.html"):
        view_results.start_web_interface(":memory:", str(tmp_path), [], skip_frontend_build=True)
