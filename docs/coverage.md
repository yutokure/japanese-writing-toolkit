# 上流スキルの機能カバレッジ

PR #1 の基準コミット `25a6dde` と、各スキルの固定版の実ファイルを照合しました。基準コミットに同梱した全ファイルについて、上流の Git blob、配布ファイル、ロックに記録した SHA-256 と変更状態が一致しました。以下は、統合ワークフローから利用できる技法と、個別指定で使える機能の対応です。ケース ID は評価対象を示します。モデル出力の実施状況は検証結果に記録します。 [上流ロック](../plugins/japanese-writing-toolkit/upstream-lock.json) · [評価ケース](../tests/eval/cases.json) · [検証結果](verification.md)

統合側で使う上流資料は、配布版の参照資料から生成し、同じスキルの `references/upstream/` 以下に収めます。実行時には関係する節だけを参照します。統合側で補助資料を読めない場合は、ワークフロー本体の編集・照合手順に戻ります。個別に指定されたスキルは、ホストの選択機能から使います。 [設計](design.md#参照資料の配置)

## nihongo

v3.1.1 の Lite、Full、分野別資料、意味ずれ検査を調べました。 [固定版のスキルディレクトリ](https://github.com/AnIT012/nihongo/tree/eccf51724ef2feef9fb8a96cd7a64d298c7715d7/nihongo)

| 技法と上流の元資料 | 個別指定 | 統合で使う場面と条件 | 参照や実行が難しい場合 | 評価ケース |
| --- | --- | --- | --- | --- |
| 身近な言葉で短く答える Lite（`ALWAYS.md`） | Lite として可 | 日常会話と軽い修正では、簡潔さ、距離感、作り話を避ける考え方を本体で使う | 本体の短い手順で、用件から答える | `lite-substantive-answer`、`direct-nihongo-lite` |
| 媒体と相手に応じた硬さ・敬語（`SKILL.md`、`references/{business-email,keigo,messaging}.md`） | Full の用途別資料として可 | 社外メール、依頼の敬語、身近なメッセージから、該当するガイドを選ぶ | 明示された関係と文体に沿い、約束、役職、日時を確認して書く | `standard-overlap-email`、`business-mail` |
| 翻訳調の見直しと UI 文言（`references/{translation,ui-copy}.md`） | 可 | 翻訳調や UI が主題のときに、自然な動詞、操作と結果、原文の条件の見方を参照する | 表示箇所、操作、結果、保護する文字列を原文と照らす | `literal-translation`、`deep-short-ui`、`direct-workflow` |
| 技術用語・条件・操作の保持（`references/technical-writing.md`） | 可 | 技術文書で、仕様の強さ、責任主体、前提、例外、手順が重要なときに使う | 数字、対象、動作、条件、否定を対応づけて読む | `technical-contract-strict`、`direct-nihongo-full` |
| エッセイ、紹介文の語り口（`references/essays-and-promotion.md`） | 可 | 書き手の余韻や媒体の調子が依頼を左右するときに使う | 原文の語り口と書き手が示した出来事を基準に読み比べる | `essay-voice`、`missed-blog-intent` |
| 定型的な書き癖と品質レビュー（`references/{ai-patterns,review}.md`） | 可 | 反復、抽象的な言い回し、原文とのずれが品質を下げている箇所を評価する | 実際に読者の理解を妨げる箇所と理由を挙げる | `slop-redundancy`、`slop-context-control` |
| 意味の変化を示す `scripts/check_meaning.py` | 承認済みの実行環境で可 | 元の文と修正文がそろい、数値、否定、限定、程度などの変化を絞りたいとき | 文ごとに元と案を読み比べる。候補検出には正規化とヒューリスティックがあり、保護文字列の完全一致は別に照合する | `fallback`、`technical-contract-strict` |
| 文体メモ、表記、分野別 Full ガイド（`references/{personal-profile,make-profile,orthography}.md` ほか） | 文体メモは提供された内容から作成。分野別資料は必要に応じて参照 | 提供された文体と表記の指定を本体で使う。文体メモの作成、応募書類、スピーチなどに固有の詳しい手順は個別スキルに置く | 依頼で示された文体の特徴、用語、出力形式を優先する | `settings-priority`、`fluent-strong-voice` |
| 共有プロフィールの MCP、受信箱、フック、原稿の自動書き戻し（`scripts/{mcp_server,inbox,cli,revert_broken,trim_commas}.py` とセットアップ例） | 配布対象外 | Skills-only 構成と明示された編集範囲を守るため、外部連携や自動書き戻しを外した | 好みや文体メモは会話で渡せる。意味と表記は元の文との照合で確かめる | `source-instruction`、`protected-file-scope` |

## yomiyasu

v3.4.1 は原稿の主張、重み、確かさ、文の働きを保つ推敲を中心としています。同梱した Unicode 由来のデータには Unicode License V3 が適用されます。 [固定版のスキルディレクトリ](https://github.com/nanaism/yomiyasu/tree/3979c750b5e1fe9892bd47bb354f0fb51d534ff2/skills/yomiyasu)

| 技法と上流の元資料 | 個別指定 | 統合で使う場面と条件 | 参照や実行が難しい場合 | 評価ケース |
| --- | --- | --- | --- | --- |
| 言い直しテストと文の働き（`SKILL.md`、`references/rephrase-test.md`） | 可 | 推敲案を元の文と比べ、主題、肯否、誰が誰に何をするか、範囲と条件、断定の強さ、数値などを確かめる | 本体の保持条件を該当箇所に当て、意味が動く案は原文に戻す | `direct-yomiyasu`、`fluent-no-op`、`duplicate-edit-guard` |
| 直訳語の型と語の使われ方（`references/calques.md`） | 可 | 翻訳調の修正で、動作主と動作、分野で定着した呼び方を判断するときに使う | 文脈から実際の動作を確認し、曖昧な案を採らない | `literal-translation`、`machine-false-positive` |
| 文書タイプ13件、読者層3段階、関係による敬語（`references/doc-types/`、`references/audience.md`、`references/persona.md`） | 該当する種類・読み手の資料を参照して可 | マニュアルの推敲では専用資料を使う。13種類を同じ頻度で読み込む必要がないため、その他の細かな分類、例外、話者の関係は個別経路に置く | 明示された読者、媒体、専門用語、条件を基準に修正する | `deep-manual-flow`、`manual-stop`、`explicit-yomiyasu-overlap` |
| 文脈に沿う見直し、書き癖の候補（`references/review-points.md`、`references/slop-catalog.md`） | 可 | 推敲やレビューで、差分や反復が実際に読みにくさや意味のずれを生んでいるかを確かめる。詳細な語彙カタログは個別経路に置く | 語を一律に置換せず、元の文と読者への影響を確認する | `slop-context-control`、`machine-false-positive`、`review-only-no-write` |
| 原文との差分と表面上の特徴（`scripts/{yomiyasu_check,yomiyasu_lint,yomiyasu_diff,markdown_visibility}.py`、配布版の `scripts/check_text.py`） | 入口の `check_text.py` から可 | 推敲比較では原文と案を渡す。案だけが対象の場合は表現・書式の候補を調べる | 六点と文の働き、文書固有の通常表現を目視で確かめる。機械検査の候補は合否の根拠の一部として扱う | `machine-false-positive`、`fallback-inspection-unavailable` |
| 指定資料との事実の照合（`references/fact-recovery*.md`） | 事実照合の明示依頼と利用可能な指定資料があれば可 | 統合側では依頼で指定された根拠と照合する。編集と事実訂正の範囲を取り違えないよう、詳細な事実訂正の手順は個別経路に置く | 断定できない点や資料の食い違いを原稿外で示す | `long-status`、`quality-targeted` |
| Claude 用のフック、作業記録、ロゴ（`scripts/yomiyasu_hook.py`、チェック CLI の記録機能、`assets/`） | フック・ロゴ・永続記録は配布経路の対象外 | ホスト依存の起動条件、未確認の素材利用条件、文章を含む永続記録を避ける | 選んだ入力で一時的に検査し、利用できない場合は本文を読んで点検する | `protected-file-scope`、`fallback-inspection-unavailable` |

## natural-japanese

v2.0.0 は、素材、読者、文書の目的を決めてから、構造と段落を設計するスキルです。文書の診断には、読み手として点検する手順と、利用環境に応じた機械検査があります。 [固定版のスキルディレクトリ](https://github.com/coji/natural-japanese/tree/1fb57128a2f0d160e61320154226fdc86343ee2a/skills/natural-japanese)

| 技法と上流の元資料 | 個別指定 | 統合で使う場面と条件 | 参照や実行が難しい場合 | 評価ケース |
| --- | --- | --- | --- | --- |
| 主メッセージ、文書の構造、執筆の12原則（上流 `SKILL.md`、配布版 `references/writing-principles.md`） | 可 | 長文、重要文書、技術文書で、読者の疑問、章の役割、根拠の強さに沿って構成する | 見出しを順に読み、段落に主張と根拠があるか確認する | `long-status`、`deep-manual-flow`、`direct-natural` |
| ガイドの導線と操作の再現性（`references/doctypes/guide.md`） | 可 | マニュアル、チュートリアルで、前提、参照先、1手順1動作、完了の見方が必要なときに使う | 利用者の操作を最初から追い、分岐と完了条件を照合する | `readme-procedure`、`game-tutorial`、`deep-manual-flow` |
| 段落の推敲、診断、読み手のつまずき（上流 `SKILL.md`、`references/{diagnose,manual-checklist}.md`、配布版 `references/revision-guide.md`） | 可。実測の採点には条件を満たした lint が必要 | 改稿や総合レビューでは語の曖昧さ、説明の不足、段落の役割を見る。目的に沿う具体的な修正・診断に集中するため、独自の点数は個別経路で扱う | 該当箇所、読者への影響、求める修正を具体的に示す | `review-only-no-write`、`quality-redesign`、`fallback-inspection-unavailable` |
| 段落と見出しの抽出（`scripts/{paragraphs,outline}.py`） | 可。outline には既存の SudachiPy と辞書が必要 | 長文で本文の見出し、箇条書き、各段落の位置を特定する。概観には outline、段落の位置や種類の確認には paragraphs を使う。統合側では件数や位置を受け取り、内容は本文で確認する | 見出しを目でたどり、各段落の役割を一文で確認する | `deep-manual-flow`、`long-status` |
| 用語候補と初出（`scripts/terms.py`） | 既存の SudachiPy と辞書が使えるとき可 | 技術文書でカタカナ複合語、英略語、固有名詞の候補を初出順に拾う。説明済みかどうかと用語集への適合は本文や指定資料を読んで判断する | 用語集と本文を読み比べ、初出と説明を確認する | `technical-contract-strict`、`direct-natural` |
| 語句・文構造の候補（`scripts/{lint,calques}.py`） | 既存の SudachiPy と辞書が使えるとき可 | 反復や読みづらい構文は lint、機械の処理を人や物の動詞で表した語や仕組みを場所にたとえた名詞は calques を検討する。引用や定着した表現は文脈で判断する | 反復、比喩、翻訳調の具体的な箇所を本文から拾って判断する | `machine-false-positive`、`slop-context-control` |
| 改稿にだけ現れる数値・固有名詞・英字の語（`scripts/newfacts.py`） | 条件を満たす2文書と既存の SudachiPy・辞書で可 | 長文の改稿で新しい数値や語が混じっていないかを補助的に見る。一般名詞で表した追加情報、確信の度合い、発言者は本文を読む | 修正後に加わった主張を、元の文と提供された情報で照合する | `long-status`、`quality-targeted` |
| 文書タイプ別の構成、個人の文体テンプレート（`references/doctypes/`、`assets/style-profile-template.md`） | レポート、議事録、メモ、スライドなどと文体テンプレートを参照可 | ガイドと汎用の執筆原則を優先し、専門の文書形式や文体テンプレートによる分析は個別スキルに置く | ユーザーの構成指定、文体見本、既存の素材に合わせる | `settings-priority`、`long-status` |
| 外部モデルによる実験、上流コーパスの校正、別スキルへの委譲（`scripts/{semantic,calibrate}.py`、上流 `SKILL.md`） | 配布対象外 | モデルや資料の取得、リポジトリ探索、付属しない別スキルに依存する機能を外した | 手動チェックと、利用可能な同梱の読み取り検査を使う | `fallback-inspection-unavailable`、`protected-file-scope` |

## ローカライズの確認

形式の構文、編集範囲外の字面、保護トークンの照合には、統合スキルの手順と比較スクリプトを使います。語感の改善は、対応する上流ガイドも参照できます。スクリプトが対応する構文と、対象形式のパーサーや目視で追加確認する範囲は、利用ガイドを参照してください。 [ローカライズの確認](user-guide.md#ローカライズと検査)

HTML 文字参照は終端記号付きの記法と、境界を確認できる一部の省略形を字面で比較します。アンパサンドが付いた文字列の解釈や、タグの属性、独自の変数記法が曖昧な場合は、該当する記法の仕様を使って確認します。通常の文章で使われるアンパサンドと URL のクエリは、文字参照と区別します。 [実装の検査範囲](../plugins/japanese-writing-toolkit/skills/japanese-writing-workflow/references/localization.md)

該当する評価ケースは `localize-json-valid-nested`、`localize-json-corruption`、`localize-yaml-corruption`、`localize-po-corruption`、`localize-markdown-corruption`、`localize-icu-branches`、`localize-format-ordering`、`localize-unsupported-batch`、`localize-game-tags` です。

### 長文の検査ケース

`deep-manual-flow` では手順と成功の確認、`technical-contract-strict` では仕様と操作条件、`long-status` では全文の時系列と数値を確かめます。章・節を分けた検査の結果と、全文または対応するパーサーを必要とした確認は別に記録します。 [長文の設計](design.md#長文の検査範囲)
