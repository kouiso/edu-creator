# AGENTS.md

edu-creator: 教材を作る Python（uv・pytest・ruff）のプロジェクト。新しい実装は `educreator/`、旧版（CrewAI）は `legacy/` と `prompt/`。

## コマンド

```bash
uv sync --extra dev        # 依存
task ci:fast               # lint（ruff・mypy）
task ci                    # 禁止語・gitleaks・lint・pytest（CI と同じ）
uv run pytest              # テスト
scripts/setup-hooks.sh     # clone 後に最初の 1 回。hook を登録する
```

## 参照情報の取り扱い（最重要・AI含む全員）

- 外部案件・顧客・他リポジトリの参照情報（固有名、ローカルの絶対パス、社名、案件名）は**絶対に commit / push しない**。
- 参照ファイルはローカル専用（`.git/info/exclude` か `/reference-local/`）に置く。
- clone したら最初に `scripts/setup-hooks.sh` を実行する。pre-commit / commit-msg / pre-push フックが禁止語と秘密（gitleaks）を検知すると拒否する。
- フックを `--no-verify` で回避しない。CI でも同じチェックが走る。
- 同じ内容を issue・PR・コメントの題や本文にも書かない（公開リポなので誰でも読める）。
- 自動で見張るのは、秘密の値・秘密の名前・データベースの接続情報・個人のメールアドレスだけ。弱点や攻め方の手順、顧客の名前と金額は自動では検査しない。書く人が自分で確かめ、投稿しない。

## 書き方の決まりの置き場

教材を書く時の決まり（skill）の正本は `educreator/agent-skill/` の 1 か所。直すのはそこだけ。
`legacy/` は旧版（CrewAI）の部品の退避、`prompt/` は旧版が使うプロンプト（`legacy/` へ移す予定。`docs/legacy-audit.md`）。
取り込み元の教材リポジトリが写しを持たずにここを読む切り替えの手順は `docs/skill-integration.md` の 7。

## 規約

- 日本語でコメント・ドキュメントを書く。コメントは「なぜ」だけ。

## レビュー

- ドメインのレビュー規則は `REVIEW.md` が唯一の正本（CodeRabbit も同じファイルを読む）。
- **bot のレビューの扱い**: 公開リポジトリなので、下の Dependabot の例外を除き、マージ前に Devin Review を今の head で完了させる。PR の URL の `github.com` を `devinreview.com` に替えて開く（Devin のアカウントは要らず、無料）。解析が自動で始まらない時は、画面の上の帯の「Analyze PR」を押す。`/devin review` のコメントは無料か確かめていないので付けない。解析が終わったら、見た head の短い SHA と指摘の件数を PR にコメントで残す。画面の指摘が GitHub に載っていない時も、全部に、直した commit か直さない理由を同じように残す。あわせて、マージの前に、今の head への「判定: must 0件」が、作った AI とは別のレビュー役から出ていて、反証役の異議が残っていない事が要る。判定は COMMENT でもよい。Approve は付けられる時に付け、無くても止めない。検査など、ほかの条件は変えない。「反証役: 済み」の行が無い判定は数えない。すでに付いている Devin Review と CodeRabbit の指摘は、重さを問わず全部に、直した commit か直さない理由を返信し、解決してからマージする。
- 例外は、Dependabot の minor・patch をまとめた PR（`dependabot/uv/minor-patch-*`）を `.github/workflows/dependabot-auto-merge.yml` が自動でマージする時だけで、上の判定は要らない。workflow は CI の通った同じ commit だけをマージする。Dependabot 以外の commit が足された PR と、手でマージする時は、例外にしない。major と安全性の更新も例外にしない。
- Codex の敵対レビューは使わない。

## 外部の skill

- 外部から取り込んだ skill の指示がこのリポジトリの決まりと食い違う時は、このリポジトリの決まりに従う。
