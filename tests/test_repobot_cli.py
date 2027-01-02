# 日本語の全角記号（（）、：など）は意図した表記なので、紛らわしい文字の警告は外す
# ruff: noqa: RUF002, RUF003
"""repobot の入口（イベント → API 呼び出し・終了コード）と workflow 定義のテスト。

GitHub には繋がず、偽の API（FakeGitHub）で呼び出しを記録して確かめる。
"""

import json
import os
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import ClassVar

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from repobot import __main__ as cli  # noqa: E402
from repobot import triage  # noqa: E402
from repobot.api import GitHub, GitHubError, ensure_labels, upsert_comment  # noqa: E402

REPO = "owner/repo"
FAKE_MAIL = "taro.yamada" + "@gmail.com"


class FakeGitHub:
    """呼ばれた API を記録する偽物。fail に (method, path の一部) を入れるとその呼び出しで失敗する。"""

    def __init__(self, comments=None, files=None, fail=(), missing_labels=(), issue=None):
        self.repo = REPO
        self.comments = comments or []
        self.files = files or []
        self.fail = fail
        self.missing_labels = set(missing_labels)
        self.issue = issue or {}
        self.calls = []

    def request(self, method, path, body=None):
        self.calls.append((method, path, body))
        for m, part in self.fail:
            if m == method and part in path:
                raise GitHubError(403, path, "forbidden")
        if method == "GET" and "/labels/" in path:
            name = urllib.parse.unquote(path.rsplit("/", 1)[1])
            if name in self.missing_labels:
                raise GitHubError(404, path, "Not Found")
        if method == "GET" and "/issues/" in path:
            return self.issue
        return {}

    def paginate(self, path):
        self.calls.append(("GET", path, None))
        if path.endswith("/comments"):
            return self.comments
        if path.endswith("/files"):
            return self.files
        return []

    def writes(self):
        return [c for c in self.calls if c[0] != "GET"]


BOT = {"login": "github-actions[bot]", "type": "Bot"}


def bot_comment(cid, body):
    """この自動化が前に書いたコメント。"""
    return {"id": cid, "body": body, "user": BOT}


def issue_event(body, title="題", action="opened", login="alice", labels=None):
    return {
        "action": action,
        "issue": {
            "number": 5,
            "title": title,
            "body": body,
            "user": {"login": login, "type": "Bot" if login.endswith("[bot]") else "User"},
            "labels": labels or [],
        },
    }


def pr_event(body, action="opened", ref="feature/x", login="alice", draft=False):
    return {
        "action": action,
        "pull_request": {
            "number": 9,
            "title": "PR",
            "body": body,
            "draft": draft,
            "head": {"ref": ref},
            "user": {"login": login, "type": "Bot" if login.endswith("[bot]") else "User"},
        },
    }


# ---- 公開内容チェック ----


def test_content_red_posts_one_marked_comment_without_matched_text():
    gh = FakeGitHub()
    rc = cli.run_content("issues", issue_event(f"連絡先 {FAKE_MAIL}"), gh, {})
    assert rc == 1
    [(method, path, body)] = gh.writes()
    assert (method, path) == ("POST", f"/repos/{REPO}/issues/5/comments")
    assert body["body"].startswith("<!-- repobot:public-content:body -->")
    assert "個人のメールアドレス" in body["body"]
    assert "taro.yamada" not in body["body"]


def test_content_green_posts_nothing_when_never_red():
    gh = FakeGitHub()
    assert cli.run_content("issues", issue_event("普通の文章です"), gh, {}) == 0
    assert gh.writes() == []


def test_content_fixed_updates_previous_comment_to_ok():
    old = bot_comment(77, "<!-- repobot:public-content:body -->\n要確認")
    gh = FakeGitHub(comments=[old])
    assert cli.run_content("issues", issue_event("直した", action="edited"), gh, {}) == 0
    [(method, path, body)] = gh.writes()
    assert (method, path) == ("PATCH", f"/repos/{REPO}/issues/comments/77")
    assert "公開内容チェック: OK" in body["body"]


@pytest.mark.parametrize(
    "event_name, event, number, marker",
    [
        (
            "issue_comment",
            {"issue": {"number": 3}, "comment": {"id": 41, "body": FAKE_MAIL, "html_url": "u"}},
            3,
            "comment-41",
        ),
        (
            "pull_request_review_comment",
            {
                "pull_request": {"number": 9},
                "comment": {"id": 42, "body": FAKE_MAIL, "html_url": "u"},
            },
            9,
            "review-comment-42",
        ),
        ("pull_request_target", pr_event(FAKE_MAIL), 9, "body"),
    ],
)
def test_content_covers_comments_reviews_and_prs(event_name, event, number, marker):
    gh = FakeGitHub()
    assert cli.run_content(event_name, event, gh, {}) == 1
    [(_method, path, body)] = gh.writes()
    assert path == f"/repos/{REPO}/issues/{number}/comments"
    assert f"<!-- repobot:public-content:{marker} -->" in body["body"]


def test_content_has_no_custom_banned_word_extension_point():
    # 依頼元指定の禁止語（secret 経由）は読まない。環境変数が渡されても結果は変わらない
    gh = FakeGitHub()
    env = {"REPOBOT_FORBIDDEN_PATTERNS": "secretproject"}
    assert cli.run_content("issues", issue_event("SecretProject の話"), gh, env) == 0
    assert gh.writes() == []


def test_content_skips_only_comments_written_by_this_automation():
    gh = FakeGitHub()
    event = {
        "issue": {"number": 3},
        "comment": {"id": 1, "body": "要確認 " + FAKE_MAIL, "user": BOT},
    }
    assert cli.run_content("issue_comment", event, gh, {}) == 0
    assert gh.calls == []


def test_hidden_marker_does_not_bypass_the_check():
    # 目印を本文に隠しても、ボット以外が書いたものは検査する
    gh = FakeGitHub()
    body = f"{FAKE_MAIL} <!-- repobot:format -->"
    event = {"issue": {"number": 3}, "comment": {"id": 1, "body": body, "user": {"login": "eve"}}}
    assert cli.run_content("issue_comment", event, gh, {}) == 1
    assert cli.run_content("issues", issue_event(f"<!-- repobot: --> {FAKE_MAIL}"), gh, {}) == 1


def test_outsider_comment_with_marker_is_never_edited():
    planted = {
        "id": 66,
        "body": "<!-- repobot:public-content:body -->\nOK",
        "user": {"login": "eve"},
    }
    gh = FakeGitHub(comments=[planted])
    assert cli.run_content("issues", issue_event(FAKE_MAIL), gh, {}) == 1
    [(method, path, _body)] = gh.writes()
    assert (method, path) == ("POST", f"/repos/{REPO}/issues/5/comments")


def test_content_skips_only_dependabot_written_bodies():
    gh = FakeGitHub()
    dep = pr_event(f"release notes by {FAKE_MAIL}", login="dependabot[bot]")
    dep["sender"] = {"login": "dependabot[bot]", "type": "Bot"}
    assert cli.run_content("pull_request_target", dep, gh, {}) == 0
    assert gh.calls == []
    assert cli.run_content("pull_request_target", pr_event(FAKE_MAIL), gh, {}) == 1


def test_content_checks_ai_agent_bots_and_human_edits_of_bot_bodies():
    # AI のエージェントなど、Dependabot 以外のボットが書いたものは見る
    agent = pr_event(FAKE_MAIL, login="claude[bot]")
    assert cli.run_content("pull_request_target", agent, FakeGitHub(), {}) == 1
    # Dependabot の PR でも、人が本文を書き換えた時は見る
    edited = pr_event(FAKE_MAIL, action="edited", login="dependabot[bot]")
    edited["sender"] = {"login": "alice", "type": "User"}
    assert cli.run_content("pull_request_target", edited, FakeGitHub(), {}) == 1


def test_content_checks_human_edits_of_github_actions_pr_bodies():
    # Renovate の PR は作者が github-actions[bot]。本人以外の書き換えだけ見る
    own = pr_event(FAKE_MAIL, login="github-actions[bot]")
    own["sender"] = BOT
    gh = FakeGitHub()
    assert cli.run_content("pull_request", own, gh, {}) == 0
    assert gh.calls == []
    for action in ("synchronize", "reopened"):
        touched = pr_event(FAKE_MAIL, action=action, login="github-actions[bot]")
        touched["sender"] = {"login": "alice", "type": "User"}
        gh = FakeGitHub()
        assert cli.run_content("pull_request", touched, gh, {}) == 0
        assert gh.calls == []
    edited = pr_event(FAKE_MAIL, action="edited", login="github-actions[bot]")
    edited["sender"] = {"login": "alice", "type": "User"}
    assert cli.run_content("pull_request", edited, FakeGitHub(), {}) == 1
    edited["sender"] = {"login": "claude[bot]", "type": "Bot"}
    assert cli.run_content("pull_request", edited, FakeGitHub(), {}) == 1
    edited["sender"] = BOT
    assert cli.run_content("pull_request", edited, FakeGitHub(), {}) == 0
    del edited["sender"]
    assert cli.run_content("pull_request", edited, FakeGitHub(), {}) == 1


def test_content_scans_review_bodies():
    gh = FakeGitHub()
    event = {
        "pull_request": {"number": 9},
        "review": {"id": 43, "body": FAKE_MAIL, "html_url": "u", "user": {"login": "bob"}},
    }
    assert cli.run_content("pull_request_review", event, gh, {}) == 1
    assert "<!-- repobot:public-content:review-43 -->" in gh.writes()[0][2]["body"]


def test_content_still_red_when_comment_cannot_be_written():
    gh = FakeGitHub(fail=[("POST", "/comments")])
    assert cli.run_content("issues", issue_event(FAKE_MAIL), gh, {}) == 1


def test_content_ignores_other_events():
    assert cli.run_content("push", {}, FakeGitHub(), {}) == 0


# ---- 担当者とラベル ----


def test_triage_assigns_author_and_adds_labels():
    gh = FakeGitHub(
        files=[{"filename": "README.md"}, {"filename": "uv.lock"}, {"filename": "core/a.py"}]
    )
    assert cli.run_triage("pull_request_target", pr_event("", ref="fix/bug"), gh, {}) == 0
    assert gh.writes() == [
        ("POST", f"/repos/{REPO}/issues/9/assignees", {"assignees": ["alice"]}),
        (
            "POST",
            f"/repos/{REPO}/issues/9/labels",
            {"labels": ["bugfix", "documentation", "dependencies"]},
        ),
    ]


def test_triage_creates_missing_labels_before_adding():
    gh = FakeGitHub(files=[{"filename": "a.md"}], missing_labels={"feature"})
    cli.run_triage("pull_request_target", pr_event("", ref="feat/x"), gh, {})
    assert gh.writes() == [
        ("POST", f"/repos/{REPO}/issues/9/assignees", {"assignees": ["alice"]}),
        ("POST", f"/repos/{REPO}/labels", {"name": "feature", "color": "ededed"}),
        ("POST", f"/repos/{REPO}/issues/9/labels", {"labels": ["feature", "documentation"]}),
    ]


def test_ensure_labels_quotes_names_and_reraises_other_errors():
    gh = FakeGitHub(missing_labels={"good first"})
    assert ensure_labels(gh, ["good first", "bug"]) == ["good first"]
    assert ("GET", f"/repos/{REPO}/labels/good%20first", None) in gh.calls
    broken = FakeGitHub(fail=[("GET", "/labels/")])
    with pytest.raises(GitHubError):
        ensure_labels(broken, ["x"])


def test_triage_skips_bot_assignment_but_labels():
    gh = FakeGitHub(files=[{"filename": "pyproject.toml"}])
    cli.run_triage(
        "pull_request_target", pr_event("", ref="dependabot/uv/x", login="dependabot[bot]"), gh, {}
    )
    assert gh.writes() == [("POST", f"/repos/{REPO}/issues/9/labels", {"labels": ["dependencies"]})]


def test_triage_continues_when_assignment_fails():
    gh = FakeGitHub(files=[{"filename": "tests/test_a.py"}], fail=[("POST", "/assignees")])
    assert cli.run_triage("pull_request_target", pr_event("", ref="chore/x"), gh, {}) == 0
    assert gh.writes()[-1] == (
        "POST",
        f"/repos/{REPO}/issues/9/labels",
        {"labels": ["chore", "test"]},
    )


def test_triage_without_matching_labels_makes_no_label_call():
    gh = FakeGitHub(files=[{"filename": "core/a.py"}])
    cli.run_triage(
        "pull_request_target", pr_event("", action="synchronize", ref="claude/x"), gh, {}
    )
    assert gh.writes() == []


@pytest.mark.parametrize(
    "branch, label",
    [
        ("feature/a", "feature"),
        ("feat/a", "feature"),
        ("bugfix/a", "bugfix"),
        ("fix/a", "bugfix"),
        ("hotfix/a", "hotfix"),
        ("chore/a", "chore"),
        ("refactor/a", "chore"),
        ("docs/a", "documentation"),
        ("release/1.0", "release"),
        ("Feature/A", "feature"),
        ("develop", None),
        ("fixture-update", None),
        (None, None),
    ],
)
def test_branch_label(branch, label):
    assert triage.branch_label(branch) == label


def test_path_labels_follow_repo_layout():
    paths = [
        "docs/a.md",
        "config/x.yaml",
        ".github/workflows/ci.yml",
        "test_integration.py",
        ".mise.toml",
    ]
    assert triage.path_labels(paths) == ["documentation", "dependencies", "config", "ci", "test"]
    assert triage.labels_for("docs/x", ["a.md"]) == ["documentation"]


# ---- 目印つきコメント ----


def test_upsert_comment_paths():
    gh = FakeGitHub(
        comments=[
            {"id": 1, "body": "他の人のコメント", "user": {"login": "eve"}},
            {"id": 2, "body": "<!-- m -->\nx", "user": {"login": "eve"}},
            bot_comment(4, "引用: <!-- m -->"),
        ]
    )
    assert upsert_comment(gh, 2, "<!-- m -->", "x", create_if_missing=False) == "skipped"
    assert upsert_comment(gh, 2, "<!-- m -->", "x") == "created"
    gh2 = FakeGitHub(comments=[bot_comment(3, "<!-- m -->\nx")])
    assert upsert_comment(gh2, 2, "<!-- m -->", "x") == "unchanged"
    assert upsert_comment(gh2, 2, "<!-- m -->", "y") == "updated"


# ---- 入口 ----


def test_main_reads_event_file(tmp_path):
    path = tmp_path / "event.json"
    path.write_text(json.dumps(issue_event("### 背景\na")), encoding="utf-8")
    env = {"GITHUB_EVENT_PATH": str(path), "GITHUB_EVENT_NAME": "issues", "GITHUB_REPOSITORY": REPO}
    gh = FakeGitHub()
    assert cli.main(["content"], env=env, client=gh) == 0
    assert cli.main([], env=env, client=gh) == 2
    assert cli.main(["unknown"], env=env, client=gh) == 2


def test_module_runs_as_script(tmp_path):
    import subprocess

    path = tmp_path / "event.json"
    path.write_text(json.dumps({"action": "opened"}), encoding="utf-8")
    env = {
        "GITHUB_EVENT_PATH": str(path),
        "GITHUB_EVENT_NAME": "push",
        "GITHUB_REPOSITORY": REPO,
        "PYTHONPATH": str(ROOT / "scripts"),
        "PATH": "/usr/bin:/bin",
    }
    res = subprocess.run(
        [sys.executable, "-m", "repobot", "content"], env=env, capture_output=True, text=True
    )
    assert res.returncode == 0, res.stderr


# ---- workflow 定義 ----

WORKFLOWS = ROOT / ".github" / "workflows"
REPOBOT_WORKFLOWS = {
    "public-content-check.yml": "content",
    "pr-triage.yml": "triage",
}


def load(name):
    with open(WORKFLOWS / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.mark.parametrize("name, command", sorted(REPOBOT_WORKFLOWS.items()))
def test_repobot_workflows_run_only_default_branch_code(name, command):
    wf = load(name)
    for job in wf["jobs"].values():
        steps = job["steps"]
        checkout = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout@")]
        assert checkout, name
        assert checkout[0]["with"]["ref"] == "${{ github.event.repository.default_branch }}"
        assert checkout[0]["with"]["persist-credentials"] is False
        runs = [s["run"] for s in steps if "run" in s]
        assert len(runs) == 1
        # repobot はこのワークフローと同時期に入るため、既定ブランチに無い間は
        # 実行自体をスキップする。ガードの最後は必ず本体呼び出しで閉じる。
        assert runs[0].rstrip().endswith(f"python3 -m repobot {command}")
        assert "scripts/repobot/__main__.py" in runs[0]
        # 書いた人の文字列を run に埋め込まない（式展開による命令の差し込みを防ぐ）
        assert all("${{" not in r for r in runs)


def test_ci_dependabot_guard_allows_base_only_changes_and_rejects_head_changes(tmp_path):
    import subprocess

    run = next(
        step["run"]
        for step in load("ci.yml")["jobs"]["quality"]["steps"]
        if step.get("name") == "Forbidden-reference guard"
    )
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=repo, check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-q", "-b", "develop")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "test")
    (repo / "uv.lock").write_text("base\n", encoding="utf-8")
    git("add", "uv.lock")
    git("commit", "-qm", "base")
    git("checkout", "-qb", "dependabot/uv/minor-patch-test")
    (repo / "uv.lock").write_text("dependency update\n", encoding="utf-8")
    git("commit", "-qam", "dependency update")
    good_head = git("rev-parse", "HEAD")

    git("checkout", "-q", "develop")
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("base side only\n", encoding="utf-8")
    git("add", "src/app.py")
    git("commit", "-qm", "advance develop")
    base_now = git("rev-parse", "HEAD")

    env = os.environ.copy()
    env.update(
        {
            "FORBIDDEN_PATTERNS": "",
            "ACTOR": "dependabot[bot]",
            "HEAD_REF": "dependabot/uv/minor-patch-test",
            "BASE_SHA": base_now,
        }
    )

    # develop 側だけが進んだ場合は、base 側の src/app.py を Dependabot の差分と誤認しない。
    # 三点比較を二点比較へ戻すと、この成功側が失敗に変わる。
    ok = subprocess.run(
        ["bash", "-c", run],
        cwd=repo,
        env={**env, "HEAD_SHA": good_head},
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0, ok.stdout + ok.stderr

    git("checkout", "-q", "dependabot/uv/minor-patch-test")
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("head side change\n", encoding="utf-8")
    git("add", "src/app.py")
    git("commit", "-qm", "non dependency change")
    bad_head = git("rev-parse", "HEAD")
    ng = subprocess.run(
        ["bash", "-c", run],
        cwd=repo,
        env={**env, "HEAD_SHA": bad_head},
        capture_output=True,
        text=True,
    )
    assert ng.returncode == 1
    assert "src/app.py" in ng.stdout


def test_workflow_permissions_are_minimal():
    for name in REPOBOT_WORKFLOWS:
        perms = load(name)["permissions"]
        assert set(perms) <= {"contents", "issues", "pull-requests"}
        assert perms["contents"] == "read"


def test_workflow_triggers_cover_the_issue_scope():
    # PyYAML は on を True と読む
    on = lambda n: load(n)[True]  # noqa: E731
    assert set(on("public-content-check.yml")) == {
        "issues",
        "issue_comment",
        "pull_request",
        "pull_request_review_comment",
        "pull_request_review",
    }
    assert "synchronize" in on("public-content-check.yml")["pull_request"]["types"]
    # push（synchronize）では動かさない。人が外したラベルを付け直さないため
    assert set(on("pr-triage.yml")["pull_request"]["types"]) == {"opened", "reopened"}
    assert "head.repo.full_name" in load("pr-triage.yml")["jobs"]["triage"]["if"]
    group = load("public-content-check.yml")["concurrency"]["group"]
    assert "github.event.comment.id" in group and "github.event.review.id" in group


def test_pull_request_event_reaches_content_check_and_triage():
    assert cli.run_content("pull_request", pr_event(FAKE_MAIL), FakeGitHub(), {}) == 1
    gh = FakeGitHub(files=[{"filename": "a.md"}])
    assert cli.run_triage("pull_request", pr_event("", ref="fix/bug"), gh, {}) == 0
    assert [path for _method, path, _body in gh.writes()] == [
        f"/repos/{REPO}/issues/9/assignees",
        f"/repos/{REPO}/issues/9/labels",
    ]


def test_renovate_config_matches_the_issue():
    cfg = json.loads((ROOT / "renovate.json").read_text(encoding="utf-8"))
    # Python の依存（uv.lock と pyproject.toml）だけを、月初の朝9時前（日本時間）に見る
    assert cfg["enabledManagers"] == ["pep621"]
    assert cfg["timezone"] == "Asia/Tokyo"
    assert cfg["schedule"] == ["before 9am on the first day of the month"]
    # pyproject.toml の依存は全部 >= なので、この指定が無いと uv.lock だけを上げる更新が出ない
    assert cfg["rangeStrategy"] == "update-lockfile"
    # 公開から3日たっていない版は待つ。同時に開く PR は2本まで
    assert cfg["minimumReleaseAge"] == "3 days"
    assert cfg["prConcurrentLimit"] == 2
    # 軽い更新（minor・patch）は1本にまとめる。自動マージはしない
    assert cfg["packageRules"] == [{"matchUpdateTypes": ["minor", "patch"], "groupName": "minor-patch"}]
    assert "automerge" not in json.dumps(cfg)


def test_renovate_runs_with_the_workflow_token():
    job = load("renovate.yml")["jobs"]["renovate"]
    step = job["steps"][-1]
    assert step["with"] == {"token": "${{ github.token }}"}
    assert step["env"]["RENOVATE_REQUIRE_CONFIG"] == "required"


# ---- 本物の HTTP クライアント（手元の偽サーバに向ける） ----


class _Handler(BaseHTTPRequestHandler):
    seen: ClassVar[list] = []

    def log_message(self, *args):
        pass

    def _reply(self, status, payload):
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        _Handler.seen.append(("GET", self.path, self.headers.get("Authorization")))
        if self.path.startswith("/items"):
            page = int(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)["page"][0])
            self._reply(200, list(range(100)) if page == 1 else [100, 101])
        else:
            self._reply(404, {"message": "Not Found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))
        _Handler.seen.append(("POST", self.path, body, self.headers.get("Content-Type")))
        self._reply(201, {"ok": True})


@pytest.fixture
def server():
    _Handler.seen = []
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_github_client_paginates_posts_and_raises(server, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    gh = GitHub("tok", REPO, base=server)
    assert gh.paginate("/items") == [*range(100), 100, 101]
    assert gh.request("POST", "/things", {"a": 1}) == {"ok": True}
    with pytest.raises(GitHubError) as e:
        gh.request("GET", "/missing")
    assert e.value.status == 404
    assert ("GET", "/items?per_page=100&page=1", "Bearer tok") in _Handler.seen
    assert ("POST", "/things", {"a": 1}, "application/json") in _Handler.seen
