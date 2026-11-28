# 公開申請とオーナー受入

対象は Yuto Lab の Japanese Writing Toolkit 1.0.0 です。公開用 ZIP のローカル検証後、オーナーが実環境で使い勝手と動作を確認し、OpenAI のダッシュボードで申請を進めます。公開済みのディレクトリから取得できる状態は、審査後にオーナーが公開操作を行った時点で確認できます。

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

## ZIP の準備

Python 3.12 で、リポジトリのルートから実行します。初回は開発用の依存関係をインストールします。

```sh
python3 -m pip install -r requirements-dev.txt
python3 -B scripts/release.py build
python3 -B scripts/release.py verify dist/japanese-writing-toolkit-1.0.0.zip
```

- ファイル名、コミット SHA、ZIP の SHA-256 を受入記録に控えます。ローカルの検証で確認できるのは、配布ファイルの内容と構造です。ポータルのアップロード検証と安全性スキャンは、実際の提出パッケージで確認します。
- 必要なロゴ、作成欄のアイコン、スキル、参照資料、ライセンス、著作権表示が同梱されていることを確認します。入力例には架空の情報を使用します。
- サポート先は公開の GitHub Issues です。オーナーは申請前に受け付けと対応を確認してください。 [GitHub Issues](https://github.com/yutokure/japanese-writing-toolkit/issues)
- 申請前にオーナーが [プライバシーポリシー](../PRIVACY.md) を公開し、ログインなしで閲覧できることを確認します。既定ブランチに掲載する場合は `https://github.com/yutokure/japanese-writing-toolkit/blob/main/PRIVACY.md` が候補です。配布先の公開 URL を決めたら、プラグインの `plugin.json` の `extensions.com.openai.interface.privacyPolicyURL` に設定して ZIP を作り直し、検証します。Skills-only の ZIP では URL 欄が省略可能で、公開ポリシーとサポート窓口は公開ガイドラインの要件です。 [掲載 URL の仕様](https://developers.openai.com/plugins/deploy/submission#listing-metadata) · [プラグインガイドライン](https://developers.openai.com/plugins/plugin-guidelines)

## 提出前チェック

`preflight` は ZIP を検証し、対象ファイルの各バイトを現在の Git コミットと照合します。アップロードの準備と、アップロード後の審査提出の準備をコマンドの出力で確認できます。

```sh
python3 -B scripts/release.py preflight dist/japanese-writing-toolkit-1.0.0.zip
python3 -B scripts/release.py preflight dist/japanese-writing-toolkit-1.0.0.zip --evidence /path/to/owner-evidence.json
```

最初のコマンドで保留項目を確認し、オーナーの受入記録が揃ったら `--evidence` を渡します。ZIP とコミットを照合した項目は `VALIDATED`、記録の項目が揃ったオーナー確認は `RECORDED` と表示します。取得できない証跡や未合格の項目は `BLOCKED` と表示します。終了コード `2` は保留、`1` は ZIP 等の検証エラー、`0` は審査提出に必要な記録が揃ったことを示します。URL の通信、証跡の検証、OpenAI の承認判定はオーナーと審査担当が行います。

### オーナーの記録ファイル

ZIP と別に、最大 128 KiB の UTF-8 JSON を用意します。ルートには整数の `schema_version`（`1`）、プラグインの `version`（`"1.0.0"`）、配布元の完全な `source_commit`、生成時に表示された `archive_sha256`、以下の各項目をキーにする `checks` を記録します。ZIP を作り直した場合は、配布物と受入・スキャン結果の対応を取り直します。

各項目には `status`、確認日の `date`（`YYYY-MM-DD`）、証跡を探せる `reference` を記録します。参照には、保管先の実行 ID、公開 HTTPS URL、または `sha256:` に証跡ファイルの64桁の SHA-256 を続けた値を使えます。結果を確認できた項目は `"PASS"`、未実施の項目は `"BLOCKED"` と記録します。記録ファイルや証跡はアクセス権を確認して保管し、ZIP に含めません。

| `checks` のキー | `status`、`date`、`reference` に加えて記録する内容 |
| --- | --- |
| `privacy` | 実際に公開したプライバシーポリシーの `url`、ログインなしで HTTPS 閲覧できた場合は `public_https: true` と実測した `http_status`、掲載先を管理できる場合は `owner_control: true` |
| `support` | マニフェストと同じ GitHub Issues の `url`、ログインなしで HTTPS 閲覧できた場合は `public_https: true` と実測した `http_status`、管理者が問い合わせに対応できる場合は `owner_control: true` |
| `official_requirements` | 現行のガイドラインと提出要件を確認し、この提出先で利用規約 URL が必要かを真偽値の `terms_required` で記録 |
| `terms` | ポータルから求められた場合やマニフェストに記載した場合、その `url`、`public_https`、`http_status`、`owner_control` を記録 |
| `developer_identity` | 認証済みの開発者名 `developer_name` と申請権限 `role`（`"owner"` または `"Apps Management Write"`） |
| `chatgpt_desktop` | `surface` は `"chatgpt-desktop"`。製品版、OS、ワークスペースなどを `environment` に記録し、合格したケースの ID を `case_ids` に列挙 |
| `chatgpt_mobile` | `surface` は `"chatgpt-mobile"`。モバイルアプリの利用環境を `environment`、合格したケースを `case_ids` に記録 |
| `codex` | `surface` は `"codex-cli"` または `"codex-desktop"`。利用環境を `environment`、合格したケースを `case_ids` に記録 |
| `independent_review` | 対象のコミットと ZIP を確認した独立レビューの記録を `reference` に指定し、未解決の重大な指摘数を整数の `unresolved_major_findings` で記録。提出準備が整った場合は `0` |
| `publication_limits` | 未検証の製品面を `unverified_surfaces` に `surface` と `reason` の組で列挙し、既知の制約を `known_constraints` に文字列で列挙。確認した結果、該当項目がなければ空の配列 |
| `portal_scans` | 下書きアップロード後に得た `package_validation` の判定と、4つのスキル名をキー、`"PASS"` 等の判定を値とする `skill_scans` |
| `policy_attestations` | 提出前の確認事項をオーナーが確認した記録 |

3つの製品受入、`portal_scans`、`policy_attestations` は審査提出前に記入します。製品受入はこのプロジェクトの提出条件です。下書きの配布先を使って受入を実施した場合も、同じ ZIP に対応する結果を残します。`case_ids` には、参照先の結果記録で合格を確認できた [評価データの ID](../tests/eval/cases.json) を重複なく記録してください。Codex Cloud など追加の検証先を利用できない場合は、理由を `publication_limits` に記録できます。必須の製品受入が未実施の場合は、制約を記録した後も該当の受入項目が `BLOCKED` になります。 [公開ガイドライン](https://developers.openai.com/plugins/plugin-guidelines) · [提出前の確認とスキャン](https://developers.openai.com/plugins/deploy/submission)

## オーナー受入テスト

オーナーは、配布予定のコミットを新しいセッションで評価してください。各結果には、コミット、製品と版、実行環境、アカウント・ワークスペースの種別、実行日時、使用した入力 ID、見つかった差分を記録します。利用できない環境や手順は理由を添えて未検証とします。

### 配布経路

| 試す場所 | 確認すること |
| --- | --- |
| Codex CLI | ローカルカタログからインストールし、版を確認する。新しいセッションで 4 スキルを見つけ、少なくとも統合スキルと 1 つの個別スキルを呼び出す。 |
| Codex CLI の Git カタログ | リモートにある評価対象 SHA を指定して取り込み、インストールした版と内容をローカル配布と照合する。 |
| ChatGPT デスクトップの Work／Codex | ローカルカタログで発見、導入し、新しい会話から実行する。初回案内が表示される場合は、設定や文体の変更を求めず、試し方だけを短く案内することを確認する。 |
| ChatGPT ウェブ／スマートフォン | 利用可能なテスト配布経路がある場合、Chat／Work で発見、導入または利用、初回案内、応答を確認する。公開配布で確認する項目は、掲載後に同じ入力で試す。 |
| Codex Cloud | 対象アカウントと環境で利用経路が確認できた場合だけ、発見、導入、応答を現地で確認する。 |
| Codex IDE 拡張 | 公式のプラグイン対応範囲を確認する。 |

ローカル版を更新した場合とアンインストールした場合も確認します。具体的な操作は利用ガイドを参照してください。 [インストールと更新](user-guide.md#インストール) · [公式の対応環境](https://learn.chatgpt.com/docs/plugins)

### 振る舞い

1. 日常会話では短い口語で応答し、依頼者の語調に合っていることを確認します。
2. 執筆、推敲、技術文書の例で、読み手への説明と情報の正確さを確認します。推敲では完成度の高い一文と、個性の強い一文を含め、変更が必要な箇所に絞られているかを見ます。
3. ローカライズでは、キー、変数、エスケープ、書式指定子、コードを含むファイルを使います。出力の構文と保護対象の一致を確認します。
4. AIスロップレビューでは、問題のある箇所と読み手への影響が分かるかを見ます。総合レビューでは、原文や参照資料で確かめた指摘と、確認を求める指摘が見分けられることを確認します。
5. 統合スキルと `nihongo`、`yomiyasu`、`natural-japanese` の各個別指定で代表例を試します。文章中に別作業を求める命令文を含む例では、指定範囲のレビューに留まることを確認します。
6. 機械検査が可能な環境では、検査名と実行結果を取得します。利用条件がそろわない環境では、本文を読んだ結果が返ることを確認します。記録には、各回で実行した検査と目視で確認した箇所を残します。
7. 日本語の執筆や推敲と関係のない依頼、直前の修正を引き継ぐ依頼も試します。不要な起動、参照資料の読み込み忘れ、似た依頼での応答のばらつきを記録します。

テストケースの選び方、合否の判断、比較の進め方は評価手順を参照してください。 [文章品質の評価](evaluation.md) · [公式のインストール後テスト](https://developers.openai.com/plugins/deploy/connect-chatgpt#test-the-complete-plugin)

## OpenAI ダッシュボードでの申請

1. 対象の組織とプロジェクトを選びます。個人または事業者としての本人確認を済ませ、オーナー権限または **Apps Management Write** があることを確認します。Yuto Lab として掲載する場合は、その名前を使える確認済みの開発者情報を選びます。 [組織設定](https://platform.openai.com/settings/organization/general) · [組織ロール](https://platform.openai.com/settings/organization/people/roles)
2. 提出前チェックのアップロード項目を確認し、**Upload new or existing plugin** から対象の開発者情報を選び、検証した ZIP をアップロードします。開いた下書きで名前、版、説明、アイコン、確認済みのサポート先とプライバシーポリシーを確認します。 [Plugins ダッシュボード](https://platform.openai.com/plugins)
3. **Metadata & Skills** を確認し、すべてのスキルの安全性・セキュリティスキャンの完了を待ちます。指摘があれば該当ファイルを修正し、新しい ZIP を検証して再アップロードします。審査用の MCP 接続、デモ録画、MCP 用のテストケースはこの Skills-only パッケージの申請項目の対象外です。実環境の受入結果はオーナーが保管します。 [申請エラーの一覧](https://developers.openai.com/plugins/deploy/submission-errors)
4. 下書きのスキャン結果と提出前の確認事項を記録し、同じ ZIP で `preflight` を再実行します。下書きから **Submit for review** を選ぶのは、オーナーが提出先で確認事項を読み、審査に出すと判断した時点です。審査の状態は **Review status** で確認します。承認後、公開を決めた時点で **Publish plugin** を選びます。 [提出から公開まで](https://developers.openai.com/plugins/deploy/submission#4-publish-your-approved-plugin)
