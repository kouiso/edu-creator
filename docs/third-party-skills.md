# 取り込んだ第三者の skill のライセンス

`.claude/skills/` に、上流の公開リポジトリからそのまま写した skill が15ある（`skills-lock.json` に載る物）。
中身は書き換えない（`skills-lock.json` のハッシュが崩れるため）。更新は、取得元と対象の skill を指定して取り直す。例: `npx skills@latest add bamboo-nova/meiseki --skill meiseki --agent claude-code --copy -y`（取得元は上の表の「上流」、`skills-lock.json` の `source` と同じ。`add` は取得元を省くと動かない）。

この文書は `.claude/skills/` の外に置く。skill のフォルダに足すと、上流のままの写しではなくなるため。
`educreator/agent-skill/` の skill が使う文章術の出典は、別に `educreator/agent-skill/material-writing/reference/attribution.md` にある。

| skill | 写した先 | 上流（コミット） | ライセンス | 表示の置き場 |
|---|---|---|---|---|
| meiseki | `.claude/skills/meiseki/` | https://github.com/bamboo-nova/meiseki（`6ecbea4`） | MIT | 上流の skill フォルダに LICENSE が無いので、下に全文を書く |
| no-ai-slop-ja | `.claude/skills/no-ai-slop-ja/` | https://github.com/53able/no-ai-slop-ja（`1773df9`） | MIT | 上流の skill フォルダに LICENSE が無いので、下に全文を書く |
| yomiyasu | `.claude/skills/yomiyasu/` | https://github.com/nanaism/yomiyasu（`3979c75`） | MIT と、同梱の Unicode データの Unicode License v3 | `.claude/skills/yomiyasu/LICENSE`、`.claude/skills/yomiyasu/UNICODE-LICENSE.txt` |
| prompt-engineer | `.claude/skills/prompt-engineer/` | https://github.com/Jeffallan/claude-skills（`47f0a14`、`plugin/skills/prompt-engineer/`） | MIT | 上流の skill フォルダに LICENSE が無い（SKILL.md の `license: MIT` だけ）。上流の `LICENSE` は著作権者の名前が空（`Copyright (c) 2025`）で、下に全文を書く |
| frontend-design | `.claude/skills/frontend-design/` | https://github.com/anthropics/skills（`e4bb5d9`） | Apache-2.0 | `.claude/skills/frontend-design/LICENSE.txt` |
| pdf | `.claude/skills/pdf/` | https://github.com/anthropics/skills（`e4bb5d9`） | Apache-2.0 | `.claude/skills/pdf/LICENSE.txt` |
| rag-architect・fine-tuning-expert・ml-pipeline・mcp-developer | `.claude/skills/<名前>/` | https://github.com/Jeffallan/claude-skills（`111c923`、`plugin/skills/<名前>/`） | MIT | prompt-engineer と同じ上流。上流の skill フォルダに LICENSE が無く、全文は下の「prompt-engineer のライセンス」 |
| process-debt-audit | `.claude/skills/process-debt-audit/` | https://github.com/solimancifuentes/skills（`fb6c4af`） | MIT | `.claude/skills/process-debt-audit/LICENSE` |
| github-actions-efficiency・github-actions-hardening | `.claude/skills/<名前>/` | https://github.com/github/awesome-copilot（`248b8a4`、`skills/<名前>/`） | MIT | 上流の skill フォルダに LICENSE が無いので、下に全文を書く |
| llm-evaluation・llm-application-architecture | `.claude/skills/<名前>/` | https://github.com/swadhinbiswas/SKILLS（`4498d6d`、`skills/ai/<名前>/`） | MIT | 上流の skill フォルダに LICENSE が無い（リポジトリ直下にある）ので、下に全文を書く。本文が指す `skills/ai/` の他の skill は入れていない |
| llm-as-a-judge | `.claude/skills/llm-as-a-judge/` | https://github.com/maragudk/evals-skills（`cb4ff15`、`skills/llm-as-a-judge/`） | CC0-1.0 | 上流の skill フォルダに LICENSE が無い（リポジトリ直下にある）。CC0 は著作権表示を求めないので全文は写さない。SKILL.md は `references/` と書くが、上流でも同じ階層に置かれている |

このリポジトリ自体のライセンスは `LICENSE`（閲覧のみ・All Rights Reserved）。上の15には当てはまらず、それぞれの上流のライセンスに従う。

## meiseki のライセンス

```text
MIT License

Copyright (c) 2026 bamboo-nova

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## no-ai-slop-ja のライセンス

```text
MIT License

Copyright (c) 2026 Peter Yang
Copyright (c) 2026 53able contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## prompt-engineer のライセンス

上流リポジトリのルートの `LICENSE`（コミット `47f0a14` で確認）をそのまま写す。上流の表記は著作権者の名前が空で、こちらで補っていない。

```text
MIT License

Copyright (c) 2025

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## github/awesome-copilot のライセンス

```text
MIT License

Copyright GitHub, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## swadhinbiswas/SKILLS のライセンス

上流リポジトリのルートの `LICENSE`（コミット `4498d6d` で確認）をそのまま写す。

```text
MIT License

Copyright (c) 2026 Agent Skills contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
