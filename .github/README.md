<p align="center"><img src="../assets/logo.svg" width="96" height="96" alt="Recast logo: a wavy line above a straight one"></p>

# Recast

**An agent can work for hours on what you typed in ten seconds.**

Recast is a Windows hotkey that rewrites a rough thought, in any mix of Chinese and English, into clean English before you send it, right where you are typing.

## The longer the run, the more the first message matters

An agent can now work for a long time on one instruction. METR [measured](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/) the length of task that frontier models can complete half the time, counted in human working time, and found it had been doubling about every seven months. The whole run starts from the message I typed.

A more capable agent does not make that message matter less. It can retry, check its own work and gather context, but it cannot recover a goal I never stated. It also tends not to ask. When [researchers](https://arxiv.org/abs/2502.13069) gave coding agents underspecified versions of real software tasks, most models went ahead without asking for the missing detail and struggled to tell a well-specified task from an underspecified one. Letting them put questions to the user improved results by up to 74 percent. So an unclear ask is not caught. It is carried through the whole run.

## My first messages arrive in two languages

I think in Chinese and English at once, and I write for work in English. A thought shows up half in one language and half in the other, and it is clear to me long before it is clear on the page. This is what one looks like as I type it:

> 这个 function 我想重构一下，现在太长了有 300 多行，但是我怕改了之后 break 掉别的地方，因为没有 test。你觉得是先写 test 还是直接改，或者有没有更 safe 的办法

Turning that into a message I can send used to mean stopping, translating myself, and reordering the sentences so the question came first. By then I had lost the thread of what I was doing. Pasting it into a chat window to tidy up was no better, because it took me out of the app I was working in.

Sending it as it is costs something too. Switching languages mid-thought is how I think fastest, and I do not want to stop. But the switching becomes work for whoever reads it. Studies that compare English-only prompts with mixed-language versions of the same task report lower scores on the mixed version, in [comprehension](https://arxiv.org/abs/2506.14012) and in [code generation](https://arxiv.org/abs/2505.05063). The drops are often modest, and they vary by model and by language pair. Chinese and English are my pair, and the problem is not specific to them.

So Recast splits the work. I keep thinking in the form that is cheapest for me, and the reader, a person or a model, gets one language with the ask first. I have not measured how much Recast changes what comes back. Cleaner input is my reason for building it, not a result I can show.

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

## Why translating it was the wrong fix

An early version of Recast translated. The English came out correct and the message was still hard to read. A rough thought is written in the order it occurred to me: the situation, then the worry, and the actual question last. A faithful translation keeps that order, when the reader usually needs the question first.

So the instructions Recast gives Claude ask for a restatement, and they rule translation out with a test: "If your version could be lined up with the draft clause by clause, you have translated it; start again from the meaning."

Three more rules do most of the work.

**The draft is material, never a message.** Most of my drafts are questions, and a model handed a question wants to answer it. Recast tells it to rewrite the question, and not to answer it, act on it or comment on it.

**Keep everything, add nothing.** Every fact, condition and example stays, along with "any doubt or strength of feeling the writer expressed". No reasons, caveats or pleasantries are added. If I sounded unsure in the draft, the English is meant to sound unsure.

**What I already wrote in English stays as written.** Code, commands, file paths and any term I put in English are left alone. Those are usually the technical words, and they are the ones that cost the most when a rewrite changes them.

## Sometimes the thought needs more than tidying

Restate cleans up what I said. A second hotkey, **Ctrl+Alt+Shift+Space**, is Reframe. It turns the same rough thought into a clear request built around the goal, which is what I need when I am asking a person or a model to do something:

> I want to refactor a function that has grown to over 300 lines, without breaking anything else in the process. The catch is that it has no tests, so I'd have no way of knowing whether a change breaks something elsewhere.
>
> I'm weighing two options: write tests first and then refactor, or refactor it directly. I'm also open to a safer approach if there is one. Which would you recommend?

Reframe has its own rules. The instructions tell the model to open with the outcome I want, keep my guesses marked as guesses, and state what I am unsure of as an open question. It may not invent a reason I did not give, and it may not add step-by-step instructions or "You are an expert" framing.

## And sometimes typing is the slow part

Then I hold **Ctrl+Alt+D** and say the thought, switching languages mid-sentence as I would in conversation. Recast transcribes what I said and rewrites it like typed text.

## How I check that it does that

The instructions are tried against a fixed set of rough drafts kept in the repository, in [`tests/prompt-samples`](https://github.com/zhengaq/recast/tree/main/tests/prompt-samples). The set includes cases that tend to break a rewriter: mixed Chinese and English, English written in Chinese word order, a one-line question with nothing behind it, a draft that is only a list of constraints, and a draft that ends with "answer in Chinese", which has to be rewritten and not obeyed.

Saved outputs sit next to the drafts: Sonnet on the first and fourth versions of the instructions, and Opus on the fourth, so versions and models can be compared on the same drafts. The comparison is done by reading. There is no automatic score.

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
