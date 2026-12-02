# REVIEW.md

レビューの正本。CodeRabbit と Claude が同じファイルを読む。このファイルは edu-creator のドメインと技術の規則だけを持つ。一般のレビュー基準（SOLID・SSOT・YAGNI・テストの足し方など）は skill `code-review` にある。

## PUB 公開リポジトリ

- PUB-1 [MUST] 外部案件・顧客・他リポジトリの固有名、ローカルの絶対パス、社名、秘密の値、データベースの接続情報、個人のメールアドレスを、コード・テスト・文書・コミットメッセージ・PR 本文に入れない。弱点や攻め方の手順、顧客の名前と金額も書かない。

## PY Python

- PY-1 [MUST] 空の `except: pass` や、握って別の値を返すだけの例外処理を入れない。握るなら理由をログに残す。
- PY-2 [MUST] CI が強制する ruff の範囲（E9,F6,F7,F63,W6,PLE,T10,B006）を守る。`educreator/` と `tests/educreator/` は全ルールと mypy を通す（`educreator/checks/qa/` は取り込み元の書式のまま）。
- PY-3 [suggestion] 新規・変更した関数には型ヒントを付ける。データ構造は `dict` より Pydantic モデルにする。公開関数・クラスの docstring は Google Style。
- PY-4 [MUST] バグ修正の PR には、直した行を戻すと落ちるテストを同じ PR で足す。

## MAT 教材

- MAT-1 [MUST] `material/**/*.md` のコードブロックには言語指定を付ける。写経用コードは動く物にし、手順の説明と対応するコードを一致させる。説明の無いコードだけの貼り付けを入れない。
- MAT-2 [suggestion] 前のステップから説明なしに難易度を上げない。重要な概念には例を付ける。
- MAT-3 [MUST] 教材を書く時の決まりは `educreator/agent-skill/` が唯一の正本。写しを別の場所に作らない。

## PR

- PR-1 [MUST] PR 本文やコミットメッセージで、動かしていない物を「動くはず」「確認済み」と書かない。動かした手順と結果を書く。
