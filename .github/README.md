# Recast

**Think in any mix of Chinese and English. Send clean English.**

Recast is a Windows hotkey tool. Type a rough thought in whatever app you are in and press a hotkey, or hold a hotkey and say it. Claude's rewrite replaces it in the same box.

```mermaid
flowchart LR
    A["Rough thought<br/>typed or spoken<br/>Chinese, English or mixed"] --> B(["Hotkey<br/>Ctrl+Alt+Space to rewrite<br/>Ctrl+Alt+D to speak"])
    B --> C["Claude rewrites it"]
    C --> D["Preview<br/>edit, retry or accept"]
    D --> E["Clean English replaces<br/>the original, in place"]
```

## One thought, two rewrites

What you type, in whatever mix comes naturally:

> 这个 function 我想重构一下，现在太长了有 300 多行，但是我怕改了之后 break 掉别的地方，因为没有 test。你觉得是先写 test 还是直接改，或者有没有更 safe 的办法

**Restate** (Ctrl+Alt+Space) says what you meant, with the question first:

> Should I write tests before refactoring this function, or just go ahead and change it? It's over 300 lines and badly needs breaking up, but there are no tests, so I'm worried a refactor will break something elsewhere. Or is there a safer approach altogether?

<details>
<summary><b>Reframe</b> (Ctrl+Alt+Shift+Space) rebuilds the same thought as a request around your goal</summary>

> I want to refactor a function that has grown to over 300 lines, without breaking anything else in the process. The catch is that it has no tests, so I'd have no way of knowing whether a change breaks something elsewhere.
>
> I'm weighing two options: write tests first and then refactor, or refactor it directly. I'm also open to a safer approach if there is one. Which would you recommend?

</details>

The input and both rewrites are real output from the tool's prompt tests.

## What it does

| Claim | How |
|---|---|
| **Works where you already type** | A global hotkey captures the selection or the whole box, and Enter pastes the rewrite back. No copy and paste between windows. |
| **Your voice stays on your PC** | Hold Ctrl+Alt+D and talk. Transcription runs locally; the recording is never saved or uploaded. Only the transcript goes to Claude. |
| **No API key needed** | Rewrites run through Claude Code on your own Claude plan. An API key is optional, for speed. |
| **One file, no extra Python packages** | A single Python file with no third-party Python dependencies by default. The start script offers to install Python if the PC has none. Voice input is an optional download. |
| **Updates itself, safely** | Each release is checked against SHA-256 checksums and test-started before it replaces anything. If the new version fails to come up, the old one is restored. |
| **Tested on 17 screen sizes** | Automated tests run the Windows code under Wine, a Windows compatibility layer for Linux, and check that nothing leaves the screen from 1024x768 to 4K. |

## Get started

You need Windows and either a Claude plan, used through Claude Code, or an API key.

1. [Download this repository](https://github.com/zhengaq/recast/archive/refs/heads/main.zip) and unzip it somewhere permanent.
2. Double-click **Start Recast.bat**.
3. Press **Ctrl+Alt+Space** in any text box.

The full guide, with every hotkey and setting, is in the [user manual](https://github.com/zhengaq/recast/blob/main/README.md).

## About

Version 11. Designed and directed by Anqing Zheng; code written with Claude Code. MIT licensed.
