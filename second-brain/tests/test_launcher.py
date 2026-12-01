"""The `ayden` launcher (python -m secondbrain open/stop), without starting real servers."""
import os
import time

from secondbrain import launcher


def make_web(tmp_path, built=True):
    web = tmp_path / "web"
    (web / "src").mkdir(parents=True)
    (web / "src" / "App.tsx").write_text("x")
    if built:
        (web / "dist").mkdir()
        (web / "dist" / "index.html").write_text("built")
    return web


def test_needs_build_when_never_built(tmp_path):
    assert launcher.needs_build(make_web(tmp_path, built=False))


def test_needs_build_only_after_source_changes(tmp_path):
    web = make_web(tmp_path)
    old = time.time() - 100
    os.utime(web / "src" / "App.tsx", (old, old))
    assert not launcher.needs_build(web)
    (web / "src" / "App.tsx").write_text("changed")      # newer than the build
    assert launcher.needs_build(web)


def test_open_when_already_running_just_opens_browser(monkeypatch):
    opened, started = [], []
    monkeypatch.setattr(launcher, "is_running", lambda *a, **k: True)
    monkeypatch.setattr(launcher, "start_server", lambda: started.append(1))
    monkeypatch.setattr(launcher.webbrowser, "open", opened.append)
    assert launcher.open_dashboard() == 0
    assert started == [] and opened == [f"http://127.0.0.1:{launcher.port()}/"]


def test_open_builds_if_needed_starts_server_then_opens(monkeypatch):
    calls = []
    state = {"up": False}
    monkeypatch.setattr(launcher, "is_running", lambda *a, **k: state["up"])
    monkeypatch.setattr(launcher, "needs_build", lambda *a: True)
    monkeypatch.setattr(launcher, "build", lambda *a: calls.append("build") or True)

    def start():
        calls.append("start")
        state["up"] = True
    monkeypatch.setattr(launcher, "start_server", start)
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url: calls.append("open"))
    assert launcher.open_dashboard() == 0
    assert calls == ["build", "start", "open"]


def test_open_reports_when_server_never_comes_up(monkeypatch):
    monkeypatch.setattr(launcher, "is_running", lambda *a, **k: False)
    monkeypatch.setattr(launcher, "needs_build", lambda *a: False)
    monkeypatch.setattr(launcher, "start_server", lambda: None)
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url: (_ for _ in ()).throw(AssertionError("opened")))
    assert launcher.open_dashboard(wait_seconds=0.5) == 1


def test_stop_without_server(monkeypatch, tmp_path):
    monkeypatch.setattr(launcher, "PID_FILE", tmp_path / "server.pid")
    assert launcher.stop() == 0
