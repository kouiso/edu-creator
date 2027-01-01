---
name: create-pr
description: 今のブランチから PR を作る・PR 本文を書く・PR を Ready にする時に使う。PR テンプレの全見出しを順に埋め、実際に動かした証跡を貼り、手元で検査を通してから出す。「PR を作って」「PR 出して」「本文を書いて」と言われた時に読む。マージはしない。
---

# create-pr

今のブランチから `develop` 向けの PR を作る。マージはしない。

## 手順

1. **対象を固定する**: `gh` には `-R kouiso/edu-creator` を必ず付ける。ブランチ名が `develop` なら止める。
2. **最新化する**: `git fetch origin --prune`。`git rev-list --count HEAD..origin/develop` が 0 でなければ `origin/develop` を `git merge` で取り込む。rebase と force push はしない。証跡は取り込んだ後のコードで撮る。上流が遅れていれば上流も取り込む。
3. **材料を集める**（並列でよい）: `git log origin/develop..HEAD --oneline`、`git diff origin/develop..HEAD --stat`、`.github/pull_request_template.md`（無ければ 概要・変更内容・テスト・検証・関連 Issue の見出しを使う）。
4. **Issue と繋ぐ**: 番号はブランチ名の `#<番号>` と依頼元から取る。SBI を片付ける PR は `Closes #<SBI>`。PBI は PR で閉じず `Refs #<番号>`。別リポジトリは `owner/repo#番号`。閉じない宣言は書かない。SBI を閉じられない事情があるなら、SBI の切り方か PR の中身が足りない合図なので、確かめも同じ PR の中で済ませる。1つの SBI が PR 1本に収まらない時は、SBI を分け直して PR ごとに `Closes` を付ける。番号が決まらなければ空の `Closes #` のまま出さず、依頼者に聞く。公開リポジトリなので、本文に秘密・顧客名・個人のメールアドレスを書かない。
5. **本文を書く**: テンプレの見出しを全部、順番どおりに使う。勝手な見出しを足さない。書くことが無い見出しは消さず「なし」と書く。各見出しの下のコメントが求める物だけを書く。結論を先に、1 行に 1 つ。見える本文は 700 字以内に収め、詳細は `<details>` に入れる。
6. **証跡を貼る**: 実際に動かした手順・結果・出力（コマンドの出力・スクショ・動画）を貼る。見た目や出力が変わる変更は Before と After を並べる。動かしていない物を「確認済み」と書かない。動かせなかった物は、理由と回収する Issue を本文に書く。
7. **手元で検査する**: `task ci`（禁止語・gitleaks・lint・pytest。手元の速い版は `task ci:fast`） を PR の head で回し、数字を本文に書く。失敗したまま出さない。変えた経路のテストを足した・直したかを確かめる。
8. **出す**: 要るなら push する（force push はしない）。題は Conventional Commits の頭と日本語の要約（`fix(console): 〜を直す`）。本文は作業ツリーの外の一時ファイルに書き、`--body-file` で渡す。`gh pr create --draft -R kouiso/edu-creator --base develop --title "..." --body-file <ファイル>`。
9. **Ready にする前**: skill `pr-self-comment` で、意図が読みにくい行に理由を1行ずつ付ける。`code-review-auto` をこの PR に流すか依頼者に勧める。流して push が入ると head が動くので、本文の head と証跡はその後の物に直す。テンプレのチェック欄は、やった物にだけ印を付ける。全部済んでから `gh pr ready <番号> -R kouiso/edu-creator`。
10. **返す物**: PR の URL と、繋いだ Issue（一言の説明つき）。

