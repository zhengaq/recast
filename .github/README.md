# Recast

**For the thought that arrives in two languages and has to leave in one.**

A Windows hotkey that turns a rough thought in mixed Chinese and English into clean English, right where you are typing.

## The thought arrives before the English does

I think in Chinese and English at once, and I write for work in English. A thought shows up half in one language and half in the other, and it is clear to me long before it is clear on the page. This is what one looks like as I type it:

> 这个 function 我想重构一下，现在太长了有 300 多行，但是我怕改了之后 break 掉别的地方，因为没有 test。你觉得是先写 test 还是直接改，或者有没有更 safe 的办法

Turning that into a message I can send used to mean stopping, translating myself, and reordering the sentences so the question came first. By then I had lost the thread of what I was doing. Pasting it into a chat window to tidy up was no better, because it took me out of the app I was working in.

## So the rewrite happens in the box you are typing in

Recast is a small Windows tool that waits for a hotkey. I type the thought wherever I am, in an email, a chat box or an editor, and press **Ctrl+Alt+Space**. I call this one Restate. Claude's rewrite appears in a preview, and Enter puts it where the rough version was:

> Should I write tests before refactoring this function, or just go ahead and change it? It's over 300 lines and badly needs breaking up, but there are no tests, so I'm worried a refactor will break something elsewhere. Or is there a safer approach altogether?

The question moved to the front, and every point I made is still there. Recast did not answer the question or add points of its own. That rewrite was not tidied for this page. It is real output from the tool's prompt tests.

```mermaid
flowchart LR
    A["Rough thought<br/>typed or spoken<br/>Chinese, English or mixed"] --> B(["Hotkey"])
    B --> C["Claude rewrites it"]
    C --> D["Preview<br/>edit, retry or accept"]
    D --> E["Clean English replaces<br/>the original, in place"]
```

## Sometimes the thought needs more than tidying

Restate cleans up what I said. A second hotkey, **Ctrl+Alt+Shift+Space**, is Reframe. It turns the same rough thought into a clear request built around the goal, which is what I need when I am asking a person or a model to do something:

> I want to refactor a function that has grown to over 300 lines, without breaking anything else in the process. The catch is that it has no tests, so I'd have no way of knowing whether a change breaks something elsewhere.
>
> I'm weighing two options: write tests first and then refactor, or refactor it directly. I'm also open to a safer approach if there is one. Which would you recommend?

## And sometimes typing is the slow part

Then I hold **Ctrl+Alt+D** and say the thought, switching languages mid-sentence as I would in conversation. Recast transcribes what I said and rewrites it like typed text.

## The rules I set for it

If a tool is going to sit on my PCs and touch what I write, there are a few rules it has to follow.

**I see the rewrite before anyone else does.** It opens as a preview. I can edit it, ask for another try, or press Esc and leave my text exactly as it was.

**My audio never leaves the PC.** Speech is transcribed locally. The recording is held in memory, never written to disk and never uploaded. Only the transcript goes to Claude, the same as typed text.

**It stays small.** The whole tool is one Python file with no third-party packages by default, and voice input is an optional download. It runs on a Claude plan through Claude Code, or on an API key.

**A bad update should not leave me without the tool.** Recast updates itself. Each release is checked against SHA-256 checksums and test-started before it replaces anything. If the new version fails to come up, the old one is put back.

**It has to stay on the screen.** Automated tests run the Windows code under Wine, which runs Windows programs on Linux, across 17 screen setups from 1024x768 to 4K, and fail if any view runs off the edge.

## Try it

You need Windows and either a Claude plan, used through Claude Code, or an API key.

1. [Download this repository](https://github.com/zhengaq/recast/archive/refs/heads/main.zip) and unzip it somewhere permanent.
2. Double-click **Start Recast.bat**.
3. Type a thought in a text box and press **Ctrl+Alt+Space**.

Every hotkey and setting is in the [user manual](https://github.com/zhengaq/recast/blob/main/README.md).

## About

Version 11. Designed and directed by Anqing Zheng. The code was written with Claude Code. MIT licensed.
