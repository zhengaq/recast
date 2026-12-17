# Security

## Reporting a problem

Please do not open a public issue for a security problem. Use **Report a vulnerability** on this repository's **Security** tab, which sends a private report to the maintainer.

Say which version you run (the tray icon's menu shows it), what you did and what happened. Leave out your own drafts, API key and update token: none of them is needed to look into a report.

Only the latest version is supported. Fixes are released as a new version, never as a patch to an old one.

## Where to get Recast

Only from `github.com/zhengaq/recast`. A copy from anywhere else, including a fork, has not been checked by anyone here, and a changed copy can do anything your Windows account can do.

## What Recast trusts

- **Updates.** Recast reads new versions from the `main` branch of this repository, through `api.github.com` and nowhere else. Every downloaded file is checked against the SHA-256 in that release, but the release description comes from the same branch. So whoever controls that branch controls what an update contains: that is the maintainer, through their GitHub account and the Claude coding assistant they work with, and other people's changes only get in by a pull request the maintainer merges. By default Recast asks before it installs a new version. Under the gear, **Updates** can also be set to **Automatic** or **Off**.
- **Claude.** Your draft is sent to Anthropic to be rewritten, through Claude Code on your PC or through your API key. Recast starts Claude Code with its tools turned off, so text inside a draft cannot make it run commands or read files.
- **The clipboard.** Drafts and rewrites pass through the Windows clipboard. Recast marks what it pastes as not to be kept in clipboard history or synced, but it cannot mark the copy the other app makes. The user manual says more under "Good to know".
- **Voice input.** Speech is transcribed on your PC. The first use downloads a speech library from PyPI and a speech model from the sherpa-onnx project's GitHub releases; the model is checked against a SHA-256 written in `recast.py`.

## What Recast stores on your PC

Everything is in `%APPDATA%\Recast` and `%LOCALAPPDATA%\Recast`, in plain text that any program running under your Windows account can read: settings (including an API key or update token if you entered one), the history of rewrites for the time you chose, and an error log. The user manual, `README.md`, says how to turn the history off and how to remove everything.
