# 日本語の全角記号（（）、：など）は意図した表記なので、紛らわしい文字の警告は外す
# ruff: noqa: RUF001, RUF002, RUF003
"""workflow からの入口: `PYTHONPATH=scripts python3 -m repobot <content|triage>`。

GitHub が渡すイベント（GITHUB_EVENT_NAME / GITHUB_EVENT_PATH）を読む。
PR の外から来たコードは取り出さず、イベントの JSON と API だけを使う。
戻り値 1 = 検査を赤にする。
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

from repobot import content, triage
from repobot.api import (
    GitHub,
    GitHubError,
    ensure_labels,
    is_bot,
    upsert_comment,
)

CONTENT_MARKER = "<!-- repobot:public-content:{key} -->"


def _log(msg: str) -> None:
    print(msg, file=sys.stderr)


def _target(
    event_name: str, event: dict[str, Any]
) -> tuple[int, str, str | None, str | None, str] | None:
    """(issue/PR 番号, 目印の鍵, 題, 本文, 報告で使う呼び名) を返す。対象外なら None。"""
    if event_name == "issues":
        issue = event["issue"]
        return (
            issue["number"],
            "body",
            issue.get("title"),
            issue.get("body"),
            "この issue の題か本文",
        )
    if event_name in ("pull_request", "pull_request_target"):
        pr = event["pull_request"]
        return (
            pr["number"],
            "body",
            pr.get("title"),
            pr.get("body"),
            "この PR の題か本文",
        )
    if event_name == "issue_comment":
        c = event["comment"]
        return (
            event["issue"]["number"],
            f"comment-{c['id']}",
            None,
            c.get("body"),
            f"[このコメント]({c.get('html_url', '')})",
        )
    if event_name == "pull_request_review_comment":
        c = event["comment"]
        return (
            event["pull_request"]["number"],
            f"review-comment-{c['id']}",
            None,
            c.get("body"),
            f"[このレビューコメント]({c.get('html_url', '')})",
        )
    if event_name == "pull_request_review":
        r = event["review"]
        return (
            event["pull_request"]["number"],
            f"review-{r['id']}",
            None,
            r.get("body"),
            f"[このレビュー]({r.get('html_url', '')})",
        )
    return None


def run_content(event_name: str, event: dict[str, Any], client: Any, env: dict[str, str]) -> int:
    target = _target(event_name, event)
    if target is None:
        _log(f"対象外のイベント: {event_name}")
        return 0
    # 書いた人やきっかけで飛ばさない。後の回が前の回を取り消すので、どの回も今の題と本文を見る
    number, key, title, body, name = target
    public = content.public_names(env.get("GITHUB_WORKSPACE", "."))
    hits = content.scan(title, body, public)
    marker = CONTENT_MARKER.format(key=key)
    try:
        # 当たりが無い時は新しく投稿しない。前に「要確認」を出していれば OK に書き換える
        action = upsert_comment(
            client, number, marker, content.report(name, hits), create_if_missing=bool(hits)
        )
        _log(f"コメント: {action}")
    except GitHubError as e:
        _log(f"::warning::コメントを書けませんでした（{e.status}）。検査結果は下の通り")
    for label, places, count in content.summarize(hits):
        _log(f"::error::公開内容チェック: {label} が {count} 件（場所: {', '.join(places)}）")
    return 1 if hits else 0


def run_triage(event_name: str, event: dict[str, Any], client: Any, env: dict[str, str]) -> int:
    if event_name not in ("pull_request", "pull_request_target"):
        return 0
    pr = event["pull_request"]
    number = pr["number"]
    user = pr.get("user") or {}
    if event.get("action") in ("opened", "reopened") and not is_bot(user):
        try:
            client.request(
                "POST",
                f"/repos/{client.repo}/issues/{number}/assignees",
                {"assignees": [user["login"]]},
            )
            _log(f"担当者を {user['login']} にしました")
        except GitHubError as e:
            # 担当者の付け外しに失敗しても、ラベル付けは続ける
            _log(f"::warning::担当者を付けられませんでした（{e.status}）。ラベル付けは続けます")
    files = client.paginate(f"/repos/{client.repo}/pulls/{number}/files")
    labels = triage.labels_for((pr.get("head") or {}).get("ref"), [f["filename"] for f in files])
    if labels:
        made = ensure_labels(client, labels)
        if made:
            _log(f"無かったラベルを作りました: {', '.join(made)}")
        # 追加だけ。既にあるラベルは消さない
        client.request("POST", f"/repos/{client.repo}/issues/{number}/labels", {"labels": labels})
        _log(f"ラベル: {', '.join(labels)}")
    return 0


COMMANDS = {"content": run_content, "triage": run_triage}


def main(argv: list[str], env: dict[str, str] | None = None, client: Any = None) -> int:
    env = dict(os.environ) if env is None else env
    if len(argv) != 1 or argv[0] not in COMMANDS:
        _log(f"使い方: python3 -m repobot <{'|'.join(COMMANDS)}>")
        return 2
    with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        event = json.load(f)
    if client is None:
        client = GitHub(env.get("GITHUB_TOKEN", ""), env["GITHUB_REPOSITORY"])
    return COMMANDS[argv[0]](env.get("GITHUB_EVENT_NAME", ""), event, client, env)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
