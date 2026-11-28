# 公開申請とオーナー受入

対象は Yuto Lab の Japanese Writing Toolkit 1.0.0 です。GitHub での配布、OpenAI への申請、製品ごとの利用確認には、それぞれ異なる証跡が必要です。ここでは各工程の開始条件と、オーナーが行う確認を示します。

公式資料の確認日は2026年11月28日です。提出時に申請画面とその時点のガイドラインを照合してください。 [公式アップロード・審査手順](https://developers.openai.com/plugins/deploy/submission) · [プラグインガイドライン](https://developers.openai.com/plugins/plugin-guidelines)

## 公開用メタデータ

[プラグインマニフェスト](../plugins/japanese-writing-toolkit/plugin.json) に、表示名 **Japanese Writing Toolkit**、識別子 `japanese-writing-toolkit`、版 `1.0.0`、開発元 **Yuto Lab**、カテゴリ **Productivity**、同梱アイコンへのパスを定義します。ディレクトリに表示される開発元名は、ポータルで選んだ確認済みの開発者情報に従います。

### English listing

**Subtitle**

Write and edit Japanese

**Description**

Draft, edit, and review Japanese for the reader and purpose. Refine wording while preserving facts, numbers, terminology, and voice. Use focused guidance for emails, articles, technical documentation, and localization.

### 日本語掲載文

**短い紹介**

日本語の執筆・推敲・品質レビュー

**詳しい紹介**

読み手と目的に合わせて、日本語の文章を書き、推敲し、改善点を確認できます。事実や数字、用語、書き手の持ち味を保ちながら、メール、記事、技術文書、ローカライズ文言の表現を整えます。

基本の掲載項目には英語を使い、日本語は `ja-JP` の翻訳メタデータに含めます。公式仕様では、インポートした翻訳はアップロードしたパッケージに保存されます。ディレクトリと掲載 API は現在、基本の掲載文を表示します。 [掲載言語の仕様](https://developers.openai.com/plugins/deploy/submission#translate-listing-text)

### 推奨プロンプト

1. 意味と書き手の個性を残して、この文章を自然な日本語に整えてください。
2. このREADMEを初心者向けにレビューし、手順や用語で迷いそうな箇所を教えてください。
3. このJSONの表示文言だけを推敲し、キーとプレースホルダーはそのまま残してください。

## 3種類の受入条件

| ゲート | 判定する内容 | 記録するもの |
| --- | --- | --- |
| Gate A | 開発・GitHub リリース受入 | 公式仕様への静的適合、4スキルと資料の完全性、上流ロックとライセンス、ハードニング、実行可能な回帰テスト、ソースと ZIP の一致、独立レビュー、未検証事項 |
| Gate B | OpenAI 公式ディレクトリへの申請・公開準備 | 下書きのアップロード前、アップロード後、審査提出前、承認後の各段階の結果 |
| Gate C | 主要な利用環境の実動作受入 | ChatGPT Web の通常チャット、Codex Cloud、ChatGPT Mobile、ChatGPT Work の実際の導入、スキル選択と出力。CLI やデスクトップの結果も製品別に記録 |

Gate A の判定でソースのマージと GitHub リリースを決めます。Gate B と Gate C には、別途オーナーや OpenAI が確認する項目があります。主要環境の受入または実際の文章品質比較が未完了の版は GitHub で Pre-release として配布します。 [検証結果](verification.md) · [設計と公式仕様](design.md)

## ZIP の取得と検証

公開された ZIP と `SHA256SUMS.txt` は、GitHub リリースの **Assets** から取得します。2つのファイルを同じディレクトリに置き、Linux では `sha256sum -c SHA256SUMS.txt`、macOS では `shasum -a 256 -c SHA256SUMS.txt` を実行します。 [GitHub Release v1.0.0](https://github.com/yutokure/japanese-writing-toolkit/releases/tag/v1.0.0)

申請する ZIP は、確認したコミットから生成したものを使います。マニフェストの変更が必要な場合は変更をコミットし、その版の ZIP と SHA-256 を作り直してください。アップロード済みのパッケージや GitHub の配布物は、変更後の ZIP とは別の成果物です。

Python 3.12 で、リポジトリのルートから開発用の検証を実行できます。

```sh
python3 -m pip install -r requirements-dev.txt
python3 -B -m unittest discover -s tests
python3 -B scripts/release.py validate
python3 -B scripts/release.py build
python3 -B scripts/release.py verify dist/japanese-writing-toolkit-1.0.0.zip
```

Gate A では、展開内容とソースが一致し、独立レビューに重大な未解決事項がないことも確認します。利用できなかった製品やプラットフォームは未検証として記録します。 [検証と独立レビュー](verification.md) · [監査結果](audit.md)

## 提出前チェック

`preflight` は ZIP の内容を現在の Git コミットと照合し、各段階の記録を確認します。申請前に一度実行し、記録を増やすたびに同じ ZIP で実行します。

```sh
python3 -B scripts/release.py preflight dist/japanese-writing-toolkit-1.0.0.zip
python3 -B scripts/release.py preflight dist/japanese-writing-toolkit-1.0.0.zip --evidence /path/to/owner-evidence.json
```

`VALIDATED` はバイト照合などをローカルで検証した項目です。`RECORDED` は日付、参照先、必要なフィールドが揃ったオーナー記録です。`BLOCKED` は記録不足、未合格、利用できない環境などを示します。終了コードは、`0` が Gate B の審査提出までの記録が揃った状態、`2` が提出条件の保留、`1` が ZIP などの検証エラーです。Gate C と審査承認後の公開条件は、各項目の表示を確認します。URL の公開状態、証跡の内容、OpenAI の承認は、該当する製品やポータルで確認してください。

| 段階 | 公式要件とオーナー作業 | 事前確認で扱うもの |
| --- | --- | --- |
| 下書きアップロード前 | 対象の組織とプロジェクト、確認済みの個人または事業者としての開発者情報、組織オーナーまたは **Apps Management Write** を確認。公開できるプライバシーポリシーとサポート連絡先を用意。 | 静的検証済みの ZIP、現行要件の確認、開発者名・権限・HTTPS の公開確認記録。 |
| 下書きアップロード後 | **Upload new or existing plugin** でアップロード済みの版を確認。**Metadata & Skills** のパッケージ検証と安全性スキャンを確認し、指摘を修正。 | パッケージ検証と4スキルそれぞれの結果。修正で ZIP が変われば新しい ZIP と結果を照合。 |
| 審査提出前 | 必須スキャンの成功を確認し、公式ガイドラインとポータルの確認事項を読んで **Submit for review** を選ぶ。 | スキャン結果とオーナーのポリシー確認事項の記録。 |
| 審査承認後 | **Review status** を確認。承認されたパッケージの **Publish plugin** はオーナーが公開を決めた時点で選ぶ。 | 対象版の審査承認の記録。 |

[公式アップロード・審査手順](https://developers.openai.com/plugins/deploy/submission) · [公式ガイドライン](https://developers.openai.com/plugins/plugin-guidelines) · [Plugins ダッシュボード](https://platform.openai.com/plugins)

公式ガイドラインでは公開プライバシーポリシーとサポート窓口が求められます。Skills-only の ZIP アップロードでは掲載 URL の一部を省略できます。このプロジェクトでは下書きの準備段階から、プライバシーとサポートの URL がマニフェストにあり、ログインせずに HTTPS で閲覧でき、オーナーが管理していることを記録します。利用規約 URL は、提出先が求める場合またはマニフェストに記載する場合に確認します。MCP 向けのデモ録画、接続テスト、デモ認証情報は Skills-only の審査要件には含まれません。 [掲載 URL と審査資料の仕様](https://developers.openai.com/plugins/deploy/submission#listing-metadata) · [申請エラーの一覧](https://developers.openai.com/plugins/deploy/submission-errors)

サポート先は公開の GitHub Issues です。プライバシーポリシーを既定ブランチで公開する場合は、`https://github.com/yutokure/japanese-writing-toolkit/blob/main/PRIVACY.md` が候補です。両方の URL の閲覧と管理を確認し、申請する版の `extensions.com.openai.interface.privacyPolicyURL` に公開 URL を設定してください。マニフェストが変わった版はコミット、ビルド、検証を行います。 [プライバシーポリシー](../PRIVACY.md) · [GitHub Issues](https://github.com/yutokure/japanese-writing-toolkit/issues)

### オーナーの記録ファイル

ZIP と別に、最大128 KiB の UTF-8 JSON を用意します。ルートには整数の `schema_version`（`1`）、プラグインの `version`（`"1.0.0"`）、完全な `source_commit`、`archive_sha256`、以下の各項目を持つ `checks` を記録します。証跡の対象は同じコミットと ZIP に揃えます。

各項目には `status`、確認日の `date`（`YYYY-MM-DD`）、証跡を探せる `reference` を記録します。参照には保管先の実行 ID、公開 HTTPS URL、または `sha256:` に証跡ファイルの64桁の SHA-256 を続けた値を使えます。記録ファイルと証跡は ZIP の外に、内容に合ったアクセス権で保管します。

| `checks` のキー | 確認結果と追加フィールド |
| --- | --- |
| `privacy`、`support`、該当時の `terms` | マニフェストと一致する `url`、ログインなしで HTTPS 閲覧できた場合の `public_https: true` と実測した `http_status`、オーナーが管理できる場合の `owner_control: true` |
| `official_requirements` | 現行の公式資料と提出先を確認し、利用規約 URL の要否を真偽値の `terms_required` に記録 |
| `developer_identity` | 認証済みの `developer_name` と申請権限 `role`（`"owner"` または `"Apps Management Write"`） |
| `portal_scans` | 下書きの `package_validation` と、4スキル名をキー、`"PASS"` 等の判定を値とする `skill_scans` |
| `policy_attestations` | オーナーが提出時の確認事項を確認した記録 |
| `portal_approval` | 承認を確認した記録。承認されたときは `decision: "APPROVED"` |
| `independent_review` | 対象のコミットと ZIP を確認した独立レビューと、未解決の重大な指摘数 `unresolved_major_findings`。Gate A の受入は `0` が条件 |
| `publication_limits` | 未検証の製品を `unverified_surfaces` に `surface` と `reason` の組で列挙し、既知の制約を `known_constraints` に文字列で列挙。確認の結果、該当項目がなければ空の配列 |

[事前確認の実装](../scripts/submission.py)

## オーナー受入テスト

各製品で使える配布経路を確認して導入し、新しいセッションで試します。通常チャットの ChatGPT Web と Codex Cloud を優先し、ChatGPT Mobile と ChatGPT Work を続けて確認します。オーナーが承認したテスト配布経路が使える場合は公開前に実施できます。利用経路が公開後に限られる場合は、その理由と予定を記録し、公開後に該当製品を確認します。 [公式の対応環境](https://learn.chatgpt.com/docs/plugins) · [公式ワークスペース配布](https://learn.chatgpt.com/docs/enterprise/plugin-management) · [Codex Cloud](https://learn.chatgpt.com/docs/cloud)

| 優先度 | `checks` のキーと `surface` | 利用経路の確認 |
| --- | --- | --- |
| 最優先 | `chatgpt_web` / `chatgpt-web` | 通常の Chat で、アカウントに許可されたディレクトリやワークスペース配布を確認 |
| 最優先 | `codex_cloud` / `codex-cloud` | 対象のクラウド実行環境で利用できる配布経路とプラグインの有効化を確認 |
| 高 | `chatgpt_mobile` / `chatgpt-mobile` | モバイルで、対象アカウントに配布されたプラグインを確認 |
| 高 | `chatgpt_work` / `chatgpt-work` | Work の製品設定と、ローカルまたはワークスペースで認められた配布経路を確認 |
| 補助 | `codex_cli` / `codex-cli` | 対応 CLI のローカルまたは Git カタログで導入 |
| 補助 | `codex_desktop` / `codex-desktop` | デスクトップの Codex で、利用可能なカタログと新規セッションを確認 |
| 補助 | `chatgpt_desktop` / `chatgpt-desktop` | デスクトップの ChatGPT で、利用可能なカタログと新規会話を確認 |

CLI やデスクトップの結果はその製品の記録に残します。主要環境の各ケースと、必須ケースの合否の付け方は評価手順を参照してください。 [製品別の必須評価](evaluation.md#製品ごとの必須ケース) · [インストール手順](user-guide.md#インストール) · [公式のインストール後テスト](https://developers.openai.com/plugins/deploy/connect-chatgpt#test-the-complete-plugin)

製品記録で `status: "PASS"` を付けるときは、日付と参照先に加えて、以下を同じ `checks` の製品キーの下に記録します。

- `surface`、製品のバージョンと利用した実行環境の `environment`、`distribution_route`（`"workspace"`、`"public-directory"`、`"authorized-test"`。Work と補助環境では `"local-marketplace"` も可）。
- 導入の `installation` と、検出の `discovery`。両方に `status: "PASS"` と証跡への `reference` を入れ、`discovery.skills` に発見した `japanese-writing-workflow`、`nihongo`、`yomiyasu`、`natural-japanese` を列挙する。
- `machine_check`。可能な環境では `availability: "AVAILABLE"`、`status: "PASS"`、実行ログの `reference`、実行したツール名 `tool` を記録する。実行できない場合は `availability: "UNAVAILABLE"`、`status: "BLOCKED"`、`reason` と `reference` を記録し、フォールバックの必須ケースを確認する。
- `case_results`。評価ケース ID ごとに `status`、`reference`、`rubric`、`major_failure` を記録する。必須ケースではすべての合格結果と、それを確かめられる参照先が必要。

未検証の製品は `status: "BLOCKED"`、`surface`、理由 `reason`、日付、参照先を記録できます。公開後のみ確認できることが分かっている場合は、`distribution_route: "post-publication-only"` も記録します。試せない製品や機能は `publication_limits` にも記載します。ローカルの `preflight` は記録の形式と評価ケースの充足を確かめ、製品での動作自体は証跡を確認した人が判断します。
