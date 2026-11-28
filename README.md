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

統合スキルには普段の言葉で依頼できます。特定の方法を使いたい場合は、個別のスキル名を指定してください。文章の執筆やレビューには、同梱の手順と参照資料を使います。機械検査は、実行環境と対象文書の条件がそろうときに利用できます。 [使い分けと例文](docs/user-guide.md#モードと依頼例)

## 配布とサポート

OpenAI 公式ディレクトリへの申請はオーナー確認後の工程です。製品ごとの利用経路と確認状況は、利用ガイドから確認できます。 [対応環境](docs/user-guide.md#対応環境)

- 不具合や使い方の相談は、再現できる短いサンプルと環境の情報を添えてお寄せください。 [GitHub Issues](https://github.com/yutokure/japanese-writing-toolkit/issues)
- データの取り扱いと脆弱性の報告方法はこちらをご覧ください。 [プライバシー](PRIVACY.md) · [セキュリティ](SECURITY.md)
- 独自実装には MIT が適用されます。上流のスキルやデータの出典、著作権表示、適用ライセンスもご確認いただけます。 [ライセンス](LICENSE) · [第三者ソフトウェアの表示](plugins/japanese-writing-toolkit/THIRD_PARTY_NOTICES.md)

開発や配布に携わる方は、[設計](docs/design.md)、[検証結果](docs/verification.md)、[監査結果](docs/audit.md)、[上流の更新手順](docs/upstreams.md)を参照してください。
