# セキュリティ

## 対象

Version 1.0.0 の配布パッケージと、同梱したスキルの指示、参照資料、機械検査を対象とします。依頼した文章やファイルの取り扱いについては、プライバシーポリシーをご覧ください。 [プライバシーポリシー](PRIVACY.md)

## 検査の実行範囲

機械検査が必要な場合は、指定した原稿や構造化データだけを入力に使います。実行環境のサンドボックスと、検査側の入力・出力・時間の制限を併用します。ローカライズで解釈が曖昧な記法に当たった場合や、入力の上限を超えた場合は、検査範囲を伝え、手動の照合または変更候補の提示に切り替えます。 [検査の実行条件](docs/checker-safety.md) · [監査記録](docs/audit.md)

GitHub のリリースでは、ZIP とチェックサムを同じリリースから取得し、ZIP の SHA-256 を照合できます。オーナーの証跡は、配布物の外でアクセス権を確認して扱います。 [ZIP の取得と検証](docs/submission.md#zip-の取得と検証)

## 報告方法

利用者データの開示や意図しないファイル操作など、未公表の問題は、GitHub の Security タブに **Report a vulnerability** が表示される場合はそのフォームを使ってください。このフォームを使えない場合は、公開 Issue に「非公開で連絡する方法を案内してほしい」とだけ記載してください。文章、認証情報、再現手順の詳細は、管理者と非公開の連絡経路を確認してから共有してください。 [Security](https://github.com/yutokure/japanese-writing-toolkit/security) · [GitHub Issues](https://github.com/yutokure/japanese-writing-toolkit/issues)

連絡経路を確認したら、使用した版またはコミット SHA、製品と実行環境、影響、架空のデータで再現する方法を添えてください。通常の不具合や使い方の相談には GitHub Issues を利用できます。 [GitHub Issues](https://github.com/yutokure/japanese-writing-toolkit/issues)
