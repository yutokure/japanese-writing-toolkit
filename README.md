# Japanese Writing Toolkit

Japanese Writing Toolkit は、読み手と目的に合わせて日本語の文章を書き、推敲し、改善点を確かめるためのプラグインです。メールや記事から README、マニュアル、ゲームの UI 文言まで、事実や数字、用語、書き手の持ち味を保ちながら表現を整えます。

開発元は Yuto Lab、バージョンは 1.0.0 です。プラグイン識別子は `japanese-writing-toolkit` です。

[English README](README.en.md) · [使い方](docs/user-guide.md) · [公開申請と受入テスト](docs/submission.md)

## はじめに

1. 評価用のチェックアウトを用意し、対応する Codex CLI または ChatGPT デスクトップの Work／Codex からインストールします。 [インストール手順](docs/user-guide.md#インストール)
2. 新しいチャットまたはセッションを開き、文章や対象のファイルを指定します。
3. 何を変えたいかを、普段の言葉で伝えます。次の依頼をそのまま試せます。

> 意味と書き手の個性を残して、この文章を自然な日本語に整えてください。

> このREADMEを初心者向けにレビューし、手順や用語で迷いそうな箇所を教えてください。

> このJSONの表示文言だけを推敲し、キーとプレースホルダーはそのまま残してください。

## 同梱スキル

| スキル | 得意な作業 |
| --- | --- |
| `japanese-writing-workflow` | 会話、執筆、推敲、技術文書、ローカライズ、AIスロップレビュー、総合レビューの使い分け |
| `nihongo` | 会話や執筆での自然な表現、翻訳調の調整、原文の意味の確認 |
| `yomiyasu` | 下書きの推敲、読みやすさの改善、変更箇所の確認 |
| `natural-japanese` | 読者と目的に合う構成、長文や技術文書の執筆と診断 |

統合スキルには普段の言葉で依頼できます。短いやり取りには手短に答え、執筆やレビューでは用途に合う上流の技法を使います。たとえば、メールの敬語、推敲前後の意味の照合、マニュアルの構成をそれぞれのガイドから確認できます。個別のスキル名での指定や、対応環境での機械検査も利用できます。 [使い分けと例文](docs/user-guide.md#モードと依頼例)

## 配布とサポート

v1.0.0 は GitHub での初回配布版（Pre-release）です。GitHub 配布用の検証、OpenAI 公式ディレクトリへの申請準備、主要な製品での受入は、それぞれの結果を記載しています。公式ディレクトリの掲載前は、対応するローカルカタログや管理下の配布経路を使って評価できます。 [GitHub Release](https://github.com/yutokure/japanese-writing-toolkit/releases/tag/v1.0.0) · [対応環境](docs/user-guide.md#対応環境) · [検証結果](docs/verification.md)

- 不具合や使い方の相談は、再現できる短いサンプルと環境の情報を添えてお寄せください。 [GitHub Issues](https://github.com/yutokure/japanese-writing-toolkit/issues)
- データの取り扱いと脆弱性の報告方法はこちらをご覧ください。 [プライバシー](PRIVACY.md) · [セキュリティ](SECURITY.md)
- 独自実装には MIT が適用されます。上流のスキルやデータの出典、著作権表示、適用ライセンスもご確認いただけます。 [ライセンス](LICENSE) · [第三者ソフトウェアの表示](plugins/japanese-writing-toolkit/THIRD_PARTY_NOTICES.md)

開発や配布に携わる方は、設計、機能の対応関係、検証と監査の結果、上流の取込手順を参照してください。 [設計](docs/design.md) · [機能カバレッジ](docs/coverage.md) · [検証結果](docs/verification.md) · [監査結果](docs/audit.md) · [上流の更新手順](docs/upstreams.md)
