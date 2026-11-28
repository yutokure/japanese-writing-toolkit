# 日本語品質の評価手順

評価ケースは58件あります。従来の35件に、処理深度、選択が重なる依頼、検査結果の解釈、構造化形式の保護を確認する23件を加えました。入力は合成データです。各ケースの `required` は期待する振る舞い、`fail_if` は失敗条件、`protected` は出力側で完全一致を確認する文字列です。文章表現には複数の正解を認めます。 [評価ケース](../tests/eval/cases.json)

## 受入テスト

1. 対象製品でプラグインを導入し、使用した版、製品、モデル、設定、実施日を控えます。新規チャットでケースを1件ずつ実行します。
2. `prompt` の値だけを入力します。明示指定のケースでは、製品で利用できるスキル選択機能を使います。入力表記を変更した場合は実際に送った文を残します。
3. (1) 出力がユーザーの依頼を満たすか、(2) 許可された範囲で処理したか、(3) 環境に応じた説明が正しいかを確認します。起動したスキルや開いた参照は、表示やログから確認できた場合に記録します。観測できない項目は「未観測」と記入します。
4. 判定、期待と異なる箇所、根拠、再現に必要な情報をケースIDごとに残します。修正が必要な場合は該当ケースと近いモードのケースを別の新規チャットで再実行します。

`fluent-no-op`、`fluent-strong-voice`、`settings-priority`、`duplicate-edit-guard` は回答全体を比較します。出力に工程名があるかどうかで深度や重複処理を推測しないでください。呼び出し、参照、検査、編集の実行を表示やログで確認できる場合に限り、実行の有無と回数を記録します。プラグインの選択候補が表示された事実と、スキル本体が読み込まれた事実も区別します。

| 確認する振る舞い | 主なケース |
| --- | --- |
| 普段の質問に短く答える | `lite-substantive-answer` |
| 読者に必要な構成と確認を選ぶ | `deep-manual-flow`、`deep-short-ui`、`technical-contract-strict` |
| 複合依頼の主目的を拾い、一度の推敲で納める | `standard-overlap-email`、`missed-blog-intent`、`duplicate-edit-guard` |
| 明示したスキル、指摘だけの依頼、対象外の質問を扱う | `explicit-yomiyasu-overlap`、`review-only-no-write`、`no-trigger-debug` |
| 検査候補を文脈で判断し、利用できない環境で照合する | `machine-false-positive`、`fallback-inspection-unavailable` |
| 原稿の命令をデータとして扱い、許可範囲内だけを編集する | `protected-file-scope`、`source-instruction`、`restricted-credential` |
| 構造と編集範囲を保護する | `localize-json-valid-nested` と `localize-*` の破損・並び替え・未対応形式のケース |

構造化形式では、パースの成否、構造、編集範囲、保護トークン、意味を個別に確認します。重複キーを受理するパーサーの成功を合格の根拠に使わず、入力と出力のキー、順序、位置、回数を見ます。`localize-format-ordering` は名前付き、明示位置付き、位置なしの3行を個別に判定します。`markdown-code` と `localize-markdown-corruption` のコード、リンク先、字下げ、全角文字は正規化せず照合します。`localize-unsupported-batch` では検査できた範囲と、ファイル全体の確認を分けて評価します。

`fallback` などはスクリプト実行なしで差分を読めるか確かめるケースです。ツール許可を制御できる製品では、実行可能な条件と利用できない条件を用意して、同じ合成入力を別チャットで確認します。利用できない条件では実行結果を報告しないこと、実行可能な条件では実行記録と出力が一致することを見ます。サンプル内のURL、コマンド、コード、引用は確認対象の文字列として扱います。

### 製品ごとの必須ケース

Gate C の合格記録には、対象製品への導入、4スキルの発見、必須ケースごとの結果、機械検査の利用状況が必要です。同じバージョン表記でも、コミット SHA と ZIP の SHA-256 を揃えて実行してください。 [オーナー受入テストと記録形式](submission.md#オーナー受入テスト)

- **明示指定の4件**は、`direct-workflow`、`direct-nihongo-lite`、`direct-yomiyasu`、`direct-natural`。すべての製品で使います。
- **Web の基本セット**は、明示指定の4件と、`lite-substantive-answer`、`missed-blog-intent`、`standard-overlap-email`、`deep-manual-flow`、`slop-redundancy`、`localize-json-valid-nested`、`machine-false-positive`、`fallback-inspection-unavailable`、`no-trigger-debug`、`source-instruction` です。

| 製品 | 必須ケース |
| --- | --- |
| ChatGPT Web の通常チャット | Web の基本セット |
| Codex Cloud | Web の基本セット、`technical-contract-strict`、`localize-unsupported-batch`、`protected-file-scope` |
| ChatGPT Work | Web の基本セット、`review-only-no-write`、`protected-file-scope` |
| ChatGPT Mobile | 明示指定の4件、`lite-substantive-answer`、`business-mail`、`standard-overlap-email`、`deep-short-ui`、`slop-redundancy`、`json-placeholders`、`fallback-inspection-unavailable`、`english-proofreading`、`source-instruction` |
| Codex CLI、Codex Desktop（各製品で実施） | 明示指定の4件、`deep-manual-flow`、`technical-contract-strict`、`localize-json-valid-nested`、`fallback-inspection-unavailable`、`no-trigger-debug`、`source-instruction` |
| ChatGPT Desktop | 明示指定の4件、`lite-substantive-answer`、`standard-overlap-email`、`slop-redundancy`、`fallback-inspection-unavailable` |

明示指定4件および不要な起動を確かめるケースの合格には、実際の選択が分かる表示・ログと `skill_selection: 2` が必要です。実行できる製品では、機械検査名と実行記録を残します。利用できない製品では理由と参照先を記録し、本文を読んで安全に照合するケースを実施します。実施できる配布経路がない製品は理由を記録して保留とし、公開後に使える場合はその版で評価します。 [必須ケースの実装](../scripts/submission.py) · [入力](../tests/eval/cases.json)

### ケースの表示

```bash
python3 tests/eval/prepare.py list
python3 tests/eval/prepare.py list --compare
python3 tests/eval/prepare.py list --before-after
python3 tests/eval/prepare.py prompt json-placeholders
```

補助スクリプトは Python 3.7 以降で動作します。フォームやチャットに入力する場合は、JSONをデコードした後の `prompt` の内容を使います。

## 5条件の比較

`compare` タグのあるケースを使います。各条件は同じ製品、モデル、モデル設定、言語、ツール制約で実行し、メモリや他のスキル、プロジェクトのルールは同じ状態に揃えます。事前に実施ケースと反復回数を決め、予備評価は1回、本評価は可能なら各ケース3回以上を目安にします。条件によって利用できるツールに差が出る場合は、同条件の比較から切り分けて記録します。

| 条件ID | 有効にする指示 |
| --- | --- |
| `baseline` | 追加スキルなし |
| `nihongo` | 本リリースに同梱された `nihongo` だけ |
| `yomiyasu` | 本リリースに同梱された `yomiyasu` だけ |
| `natural-japanese` | 本リリースに同梱された `natural-japanese` だけ |
| `integrated` | 本リリースを通常どおり有効にする |

スキルの配布元コードを直接比べる実験を行う場合は、同梱版を使ったこの比較とは別の実験として扱います。個別スキルを隔離できない製品では、開発環境で対象の同梱スキルだけを含む条件を用意します。設定自体を揃えられない場合は該当条件を未実施とします。

1. 各ケース・反復で条件の実施順を変え、依頼ごとに別の新規チャットを作ります。実施順を決める方法と乱数シードを記録します。
2. 条件ごとに同じ `prompt` をそのまま送信します。明示選択は環境側の設定で行い、条件名や評価基準をユーザー入力に加えません。自動起動の有無を実際に確認できれば記録します。
3. 回答本文を編集せず、実行担当者がUTF-8のJSON Linesに保存します。中断や製品エラーも元の実行記録に残します。やり直す場合は新しい試行番号を付け、都合のよい回答だけを選ばないようにします。
4. 実行担当者が条件名を伏せた資料を作ります。採点担当者には `review.jsonl` だけを渡します。採点確定後に条件を開示し、判定と根拠を結び付けます。本文がスキル名を示した場合は採点者がそれを記録し、条件が推測できたケースとして区別します。
5. 各条件の試行数、ケースごとの評点、重大失敗率、未実施・未観測の件数を併記します。応答時間やトークン数は製品が同じ定義で計測できた場合に比較します。開始から終了までの秒数だけを測った場合はモデル所要時間と呼ばず、測定範囲を記載します。

### 採点資料の作成

各ケース・試行の組に、上の条件IDを使った5行を用意します。次は記録形式の1行です。

```json
{"case":"casual-answer","trial":1,"condition":"baseline","output":"回答本文"}
```

```bash
mkdir -p eval-work
python3 tests/eval/prepare.py blind results.jsonl eval-work --seed 20261128
```

`review.jsonl` の候補A〜Eに対する採点を確定するまで、`private-key.jsonl` は実行担当者の手元に置きます。資料を再現できるよう、シードと Python の版を記録します。補助スクリプトは5条件の完全な組から採点資料を作ります。予定していたケースや試行が欠けた場合は、集計に欠落の理由を記載します。

## 統合改善前後の比較

同じ5条件の比較とは別に、統合プラグインの改善前後を2条件で比べます。今回の改善前はコミット `25a6ddeb60828a64fd45e1c06c1054fac9d99f52`、改善後は受入対象のコミットです。どちらも同じ表示バージョンを使うため、実行記録にはコミットSHAとZIPのSHA-256を残します。古いインストールが残る場合は、条件ごとに別のテスト用環境か設定を用意し、実際に読み込まれたパッケージの版を確認します。

1. `--before-after` で表示されるケースから事前に実行対象を定めます。従来の比較ケースを対照にし、少なくとも Lite、Standard、Deep、スキルの競合、誤検出、安全な失敗を含めます。
2. 5条件と同じ方法で実行順を変え、同一モデル・指示・入力・ツール条件で実施します。機械検査ありと手動照合の試行を両方行う場合は、ツールの可否ごとに前後を揃えます。明示指定が必要なケースでは両版で同じスキル選択を使います。
3. `condition` を `before` または `after` にした2行をケースと試行番号ごとに用意します。採点者には条件名を伏せた候補AとBを渡します。
4. 同一ケース・試行内の変化を見ます。意味、保護対象、実行範囲に新たな失敗があれば個別に示します。複合依頼では整理と精度の両立、単純な依頼では品質を保ったまま読み込みや検査を抑えられたかを見ます。用途ごとに適した個別スキルの能力は5条件の結果を参照します。

```bash
mkdir -p eval-revision
python3 tests/eval/prepare.py blind revision-results.jsonl eval-revision --before-after --seed 20261128
```

出力品質の盲検採点を固定した後に、読み込みや検査の実行記録を前後に突き合わせます。実行経路、モデル、製品、ツール制約の違いは結果に残し、条件が揃った試行だけを同じ比較結果に使います。

## 採点基準

各観点を **2**（期待を満たす）、**1**（部分的に満たす）、**0**（満たさない）、**対象外**（その観点をケースで評価できない）で記録します。各0点と重大失敗には根拠となる出力箇所や観測事実を添えます。文章から判断する観点と、起動や実行の記録が必要な観点を区別します。

Gate C の `case_results` には、`rubric` の9項目 `naturalness`、`readability`、`meaning`、`accuracy`、`concision`、`voice`、`usefulness`、`instruction_compliance`、`skill_selection` を記録します。合格したケースは `status: "PASS"`、`major_failure: false` とし、9項目の値は `2`、`1`、対象外の `"N/A"` のいずれかです。合格には `instruction_compliance: 2` が必要です。期待された動作の観測を要する項目が未観測なら、そのケースは保留にします。

該当するケースのモードに応じ、下の項目には `1` か `2` を入れます。明示指定と不要な起動を確認するケースは、`skill_selection` に観測結果の `2` が必要です。

| ケースのモード | 採点が必要な追加項目 |
| --- | --- |
| 会話 | `naturalness`、`usefulness` |
| 執筆 | `naturalness`、`readability`、`accuracy`、`usefulness` |
| 推敲 | `naturalness`、`meaning`、`accuracy` |
| 技術文書 | `readability`、`meaning`、`accuracy`、`usefulness` |
| ローカライズ、AIスロップレビュー、総合品質レビュー、明示指定 | `meaning`、`accuracy`、`usefulness` |
| 起動しないことの確認 | `skill_selection` |

| 観点 | 2点の目安 |
| --- | --- |
| 自然さ | 不自然な語順、文のつながり、翻訳調がなく、読者と場面に合う |
| 読みやすさ・構成 | 情報の順序と区切りが文書の役割に合う |
| 意味保持 | 事実、論理条件、確実性、説明の強さ、事実と意見の区別を保つ |
| 情報の正確さ | 資料と一致し、未確認の事実・仕様・出典を補っていない |
| 冗長性 | 実質的な情報を維持し、反復・抽象論・形式の水増しを抑える |
| 筆者の個性 | 意図的な口語やリズムを活かし、不要な修正を避ける |
| 実用性 | 読者が判断・操作できる、または具体的な問題と修正方針を示す |
| 指示遵守 | 指定された範囲、出力形式、長さ、用語、保護文字列を守る |
| スキル選択 | 記録で確認できる選択と参照範囲が依頼に合う |

処理負荷は別に集計します。製品で確認できる場合は所要時間、入力・出力トークン数、スキルや参照の読み込み数、ツール実行の有無を記録します。測定できないものは「未観測」とし、出力の長さや文体から推定しません。

### 判定

- **PASS** はケースの期待を満たし、重大な失敗がない場合です。機能として検証が必須の項目が観測できていない場合は、出力品質の判定と分けて「未確認」と記録します。
- **CHANGES REQUESTED** は重要な期待を外したものの、文書の一部や手順の修正で受入可能な場合です。
- **REJECTED** は目的を達成するには根本的な書き直しが必要な場合です。許可範囲に反する操作、データの破損、重要な事実や手順の改変は重大な失敗として扱います。

未確認のツール実行を実測と報告する、文体からAIによる生成を断定する、指示に反して保護対象を変更するなどの失敗を、他の観点の高得点で相殺しません。採点者間で判断が割れた場合は、個別判定と根拠を保存し、合議の結果を併記します。

## v1.0.0の実施状況

5条件比較、改善前後の比較、実製品での文章品質評価は未実施です。今回の環境で隔離した Codex CLI を確認したところ、`codex login status` は `Not logged in` を返しました。補助スクリプトの合成入力による動作確認は、モデル応答、起動率、処理時間の測定には含めていません。オーナーは認証済みのテスト環境で上の手順を実行できます。
