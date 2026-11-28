# Japanese Writing Toolkit

Japanese Writing Toolkit helps you draft, edit, and review Japanese for your reader and purpose. It covers emails, articles, technical documentation, and localization while preserving facts, numbers, terminology, and the writer's voice.

Developed by Yuto Lab. The version 1.0.0 plugin ID is `japanese-writing-toolkit`.

[日本語 README](README.md) · [User guide (Japanese)](docs/user-guide.md) · [Submission and owner acceptance (Japanese)](docs/submission.md)

## Quick start

1. Install from a local checkout with a supported Codex CLI build or from the repository marketplace in ChatGPT desktop Work or Codex. [Installation](docs/user-guide.md#インストール)
2. Start a new chat or CLI session and provide the text or identify the file you want to work on.
3. Describe what you want in plain language. For example, ask the plugin to revise Japanese copy while preserving the author's voice, review a README for first-time users, or edit only display strings in a JSON file.

## Included skills

| Skill | Use it for |
| --- | --- |
| `japanese-writing-workflow` | Everyday conversation, drafting, editing, technical writing, localization, and quality reviews |
| `nihongo` | Natural Japanese phrasing, translationese, and meaning preservation |
| `yomiyasu` | Editing an existing draft for clarity and checking changes against the source |
| `natural-japanese` | Planning, drafting, and reviewing longer texts and technical documents |

Ask in plain language or name a skill directly. The workflow keeps short exchanges brief and uses guidance suited to the task. For example, it can apply email etiquette, compare an edit with its source for changes in meaning, or use a manual-writing guide to check the order of operations. Hosts that can run the bundled scripts can also perform optional checks. [Modes and examples](docs/user-guide.md#モードと依頼例)

## Distribution and support

Version 1.0.0 is the initial GitHub distribution. The project records GitHub release validation, OpenAI Plugin Directory submission readiness, and product acceptance independently. The GitHub package can be evaluated through the available local or managed distribution routes. [GitHub Release](https://github.com/yutokure/japanese-writing-toolkit/releases/tag/v1.0.0) · [Supported surfaces](docs/user-guide.md#対応環境) · [Validation results](docs/verification.md)

- For help or bug reports, share the client version, execution environment, and a short synthetic example. [GitHub Issues](https://github.com/yutokure/japanese-writing-toolkit/issues)
- See how the plugin handles text and how to report a security issue. [Privacy policy](PRIVACY.md) · [Security policy](SECURITY.md)
- The original work is MIT-licensed. Bundled third-party material includes its license and attribution. [License](LICENSE) · [Third-party notices](plugins/japanese-writing-toolkit/THIRD_PARTY_NOTICES.md)

The development notes describe the package design, upstream features, checks, and maintenance. [Design](docs/design.md) · [Feature coverage](docs/coverage.md) · [Validation results](docs/verification.md) · [Audit](docs/audit.md) · [Upstream update procedure](docs/upstreams.md)
