# 設計と公式仕様の確認

確認日 2026-11-28（日本時間）

## 公式仕様

| 確認事項 | 採用した仕様 |
| --- | --- |
| Skills-only | 指示と同梱資料だけで成立するスキルに MCP は不要。公開プラグインは ChatGPT と Codex が共有するディレクトリに一度申請する。 [概要](https://developers.openai.com/plugins) · [スキル開発](https://developers.openai.com/plugins/build/skills) |
| 配布形式 | プラグイン直下の `plugin.json` に Agent Plugins 1.0.0 の `$schema` と `name` を指定。公開用にバージョン、説明、開発元、カテゴリなどを加える。OpenAI 専用設定は `extensions.com.openai` に置く。互換マニフェストは現在の形式に不要で、両形式を置いてもインライン設定とマージされない。 [パッケージ](https://developers.openai.com/plugins/build/plugins#plugin-structure) · [Agent Plugins 仕様](https://agent-plugins.org/specification) · [スキーマ](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) |
| スキル検出 | `skills/` の直下の各ディレクトリに `SKILL.md` を置く。ディレクトリ名と frontmatter の `name` を揃え、`description` に利用条件を書く。補助資料は必要に応じて相対パスで参照する。 [Agent Skills 仕様](https://agentskills.io/specification) · [Agent Plugins のスキル](https://agent-plugins.org/plugin-authors/skills) |
| スキルの連携 | スキルを明示指定できるか、どの形式で指定するかはホストによる。スキルから別のスキルをプログラムとして呼び出せるという保証は確認できなかった。 [スキルの作成と利用](https://learn.chatgpt.com/docs/build-skills) · [Agent Plugins のスキル](https://agent-plugins.org/plugin-authors/skills) |
| 補助スクリプト | 指示に対象、起動条件、出力の用途を記述する。全クライアントに同じシェルや処理系がある保証は確認できなかった。 [スキル開発](https://developers.openai.com/plugins/build/skills#add-supporting-resources) · [Agent Skills の scripts](https://agentskills.io/specification#scripts) |
| オンボーディング | `extensions.com.openai.onboardingSkill` は任意。指定する場合は同梱した `SKILL.md` の相対パスを設定し、ユーザーがインストール後にセットアップを実行すると開始する。設定不要なので、推奨プロンプトとクイックスタートを用意した。 [オンボーディング](https://developers.openai.com/plugins/build/plugins#add-an-onboarding-skill) |
| ローカルおよび GitHub カタログ | リポジトリの `.agents/plugins/marketplace.json` を使用。相対パス、導入・認証ポリシー、カテゴリを指定する。Git ソースは `--ref` で固定できる。クラウドへの配布可否は管理設定と製品面に依存する。 [カタログ仕様](https://developers.openai.com/plugins/build/plugins#marketplace-metadata) · [CLI の設定](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli) |
| 申請 ZIP | ルートは一つ。マニフェストと少なくとも一つの有効なスキルが必要。圧縮100 MB以下、展開512 MiB以下、5,000エントリ以下、パス20階層以下。通常ファイルとディレクトリのみ。スキルのみの ZIP にアプリ設定、MCP、フックは含めない。 [アップロードエラー](https://developers.openai.com/plugins/deploy/submission-errors#zip-upload-errors-and-warnings) |
| 表示とアイコン | 表示名と短い紹介は各30文字以内、長い紹介は4,000文字以内、推奨プロンプトは最大3件で各128文字以内。主アイコンは公開申請に必須。アイコンは48×48以上の正方形で5 MiB以下。英語が基底表示。翻訳を ZIP に含められるが、現時点では翻訳の登録によってディレクトリ表示は変わらない。 [申請メタデータ](https://developers.openai.com/plugins/deploy/submission#automatically-provide-submission-and-review-information) |
| 公開審査 | オーナーまたは Apps Management Write 権限が必要。認証済み開発者名が表示される。提出前に全スキルの検査完了と指摘への対応が必要。MCP 用デモ・テストケースは不要。Skills-only ZIP で URL が任意でも、公開ガイドラインに従ってサポートとプライバシーポリシーを用意する。 [申請手順](https://developers.openai.com/plugins/deploy/submission) · [公開ガイドライン](https://developers.openai.com/plugins/plugin-guidelines) |

Plugin Creator は公式パッケージガイドで確認した。この作業環境のスキル一覧と共有ファイルには実行可能な Plugin Creator が見つからなかったため、同ガイドの手動作成手順を使った。 [公式の案内](https://developers.openai.com/plugins/build/plugins#package-with-plugin-creator)

## 製品面ごとの確認範囲

| 製品面 | 公式資料で確認できた範囲 |
| --- | --- |
| ChatGPT Chat と Work（Web、デスクトップ、モバイル） | アカウントで利用可能な公開プラグインを使用できる。ローカルカタログを使う手動テストは公式ガイドのデスクトップ手順に従う。 |
| Codex デスクトップ、Codex CLI | プラグインブラウザーを利用できる。CLI は利用するカタログを設定し、新しいセッションでスキルを使う。 |
| Codex Cloud | プランや管理者設定の範囲で確認が必要。ローカルのカタログ登録から自動的に利用できるとは扱わない。 |
| Codex IDE 拡張機能 | 公式の Plugins ページではプラグイン未対応。Agent Skills をディレクトリから使う方法は別の機能。 |

インストール、スキル検出、生成品質は別の検証項目とした。検証の実績はテスト結果を参照。 [製品の対応範囲](https://learn.chatgpt.com/docs/plugins) · [Codex のスキル](https://learn.chatgpt.com/docs/build-skills) · [管理下のカタログ](https://developers.openai.com/codex/enterprise/managed-configuration#configure-plugin-marketplaces-and-defaults)

## 実装方針と受入基準

1. 公式スキーマを使うマニフェスト一つとリポジトリカタログ一つを作る。カタログの導入元を `plugins/japanese-writing-toolkit/` に限定する。Codex CLI が導入元のディレクトリ全体をコピーすることを確認し、Git の管理情報や開発専用ファイルを導入元の外に置いた。申請 ZIP の直下には、このプラグインの内容、ライセンス、プライバシーポリシーを置く。
2. 上流3件は最新の安定リリースを採用し、コミットを固定する。配布に必要なコード、執筆資料、ライセンスだけを選ぶ。プロファイル探索、依存関係の自動取得、作業記録の自動保存、外部接続を通常手順から外す。
3. 統合スキルはユーザーの依頼から一つの主モードを選ぶ。個別スキルの手順が必要になる判断を各モードに記述し、同梱の短い資料で統合スキル単体でも作業を完了できるようにする。スキル間の自動委譲は使わない。
4. 校正前に保持対象と編集範囲を確認し、最後に原文と照合する。検査ツールは指摘候補を補う。完全一致や意味の正しさの判断は、検査を実行できる場合も編集工程に含める。
5. 静的検証、オフラインでのスクリプトテスト、ZIP の再生成と安全な展開後の検証、プロジェクト全体の独立レビューまで行う。実製品での品質比較ができない場合は、評価データと手順を用意し、実施状況を記録する。
6. 公式申請、製品での最終受入、公開に先立ってオーナーが確認する項目を申請手順にまとめる。

## スキルの役割

| スキル | 強みと使う場面 |
| --- | --- |
| `nihongo` | Lite の短い会話指針と Full の用途別ガイド。翻訳調、敬語、筆者らしさ、文脈による語感が主題の場合に直接使う。 |
| `yomiyasu` | 主張、強さ、確実さ、文の役割を残す推敲。文書タイプ・読者層に応じた編集と、lint・diff の候補を確認する。 |
| `natural-japanese` | 読者と目的から構成を組み立て、段落ごとに根拠や読み進めやすさを確認する。長文、技術文書、構成からの執筆に適する。 |
| `japanese-writing-workflow` | 依頼の主目的を見分け、本文を守りながら執筆、推敲、構造を保つローカライズ、文章品質レビューを進める。 |

統合スキルはまず本体の共通手順を使う。短い会話では本体で終了する。文書の構造、ローカライズ、レビューの判断が必要な場合に限り、そのモードの参照資料を読む。個別スキルはユーザーが指定した場合にそのホストの手順で起動する。選択したスキルが参照できないときは、統合スキルの資料で続ける。一回の作業で、同じ理由の推敲を繰り返さない。
