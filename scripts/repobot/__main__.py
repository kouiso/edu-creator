# 日本語の全角記号（（）、：など）は意図した表記なので、紛らわしい文字の警告は外す
# ruff: noqa: RUF001, RUF002, RUF003
"""workflow からの入口: `PYTHONPATH=scripts python3 -m repobot <content|triage>`。

GitHub が渡すイベント（GITHUB_EVENT_NAME / GITHUB_EVENT_PATH）で対象を知り、題と本文は API で今の物を取る。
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
PR_EVENTS = ("pull_request", "pull_request_target")


def _log(msg: str) -> None:
    print(msg, file=sys.stderr)


def _target(event_name: str, event: dict[str, Any]) -> tuple[int, str, str, str] | None:
    """(issue/PR 番号, 目印の鍵, 今の題と本文を取る API の場所, 報告で使う呼び名) を返す。

    対象外なら None。
    """
    if event_name == "issues":
        number = event["issue"]["number"]
        return (number, "body", f"issues/{number}", "この issue の題か本文")
    if event_name in PR_EVENTS:
        number = event["pull_request"]["number"]
        return (number, "body", f"pulls/{number}", "この PR の題か本文")
    if event_name == "issue_comment":
        c = event["comment"]
        return (
            event["issue"]["number"],
            f"comment-{c['id']}",
            f"issues/comments/{c['id']}",
            f"[このコメント]({c.get('html_url', '')})",
        )
    if event_name == "pull_request_review_comment":
        c = event["comment"]
        return (
            event["pull_request"]["number"],
            f"review-comment-{c['id']}",
            f"pulls/comments/{c['id']}",
            f"[このレビューコメント]({c.get('html_url', '')})",
        )
    if event_name == "pull_request_review":
        r = event["review"]
        number = event["pull_request"]["number"]
        return (
            number,
            f"review-{r['id']}",
            f"pulls/{number}/reviews/{r['id']}",
            f"[このレビュー]({r.get('html_url', '')})",
        )
    return None


def run_content(event_name: str, event: dict[str, Any], client: Any, env: dict[str, str]) -> int:
    target = _target(event_name, event)
    if target is None:
        _log(f"対象外のイベント: {event_name}")
        return 0
    number, key, path, name = target
    # イベントの本文は起きた時の写し。後から承認や再実行した回が古い本文で OK にしないよう、今の物を取る。
    # 書いた人やきっかけでも飛ばさない（後の回が前の回を取り消すため）
    try:
        current = client.request("GET", f"/repos/{client.repo}/{path}")
    except GitHubError as e:
        # 消された issue やコメントは公開されていない。赤にすると直す手段が無いので通す。
        # PR は消せないので、取れなければ赤にする
        if e.status in (404, 410) and event_name not in PR_EVENTS:
            _log("::notice::対象が消されているので検査しない")
            return 0
        _log(f"::error::公開内容チェック: 今の題と本文を取れませんでした（{e.status}）")
        return 1
    title, body = current.get("title"), current["body"]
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
