# Recast

Turns a rough thought (Chinese, English or mixed) into clean English, in the box you are already typing in.

Type your thought anywhere, press a hotkey, glance at the preview, press Enter. The English version replaces what you typed. Or say it: hold Ctrl+Alt+D, speak, release.

## Setup (once)

1. Unzip this folder somewhere permanent, such as `Documents\Recast`, and double-click **Start Recast.bat**.
2. If this PC has no Python, the window offers to install it. Press Enter. It runs `winget install Python.Python.3.13`: the official python.org build, for your Windows account only, no administrator rights. This happens once.
3. A small window appears; Recast is now running. Closing the window does not stop it: Recast stays in the notification area (see "Is it running?" below).

Recast reaches Claude through Claude Code, so rewrites run on your claude.ai plan and need no key. Claude Code can be installed on Windows itself or inside WSL. Recast looks on Windows first and then in WSL, and you can pin either one under the gear.

### Signing in

When Recast starts it asks Claude Code who is signed in and shows it at the top of the window. If nobody is, it shows a **Sign in to Claude Code** button. The button opens a console window where Claude Code runs its own sign-in: your browser opens, you approve, the window closes, and Recast carries on with the rewrite you were waiting for. Recast never sees your password or token; they stay with Claude Code.

The gear shows the account and plan at any time, with **Switch account** to sign in as someone else.

Windows may show a security warning the first time, as it does for any script that came from a download. **Start Recast.bat** is a short text file you can open in Notepad to read. Choose **Run**, or **More info** and then **Run anyway**.

### Starting with Windows

Click the gear, turn on **Start Recast when Windows starts**, and Save. From then on Recast is running whenever you are signed in to Windows, with no need to open it after a restart. It starts quietly: no window opens, only the tray icon appears, and the hotkeys work. It is off until you turn it on, on each PC.

- The switch adds one entry for your Windows account, under the registry key Windows reads at sign-in (`HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`). It needs no administrator rights and installs nothing. Turning the switch off removes the entry.
- Windows shows the entry under **Startup apps** (Task Manager, or Settings > Apps > Startup), most likely as **Python** for the reason given under "In Task Manager". Switching it off there works too, and the gear then shows the switch as off.
- The entry names this folder and this PC's Python. If you move the folder or replace Python, start Recast once with **Start Recast.bat** and it corrects the entry.
- If a hotkey is taken by another app at that moment, the tray icon says so in a bubble.

### Why not WSL or Docker for Recast itself

The hotkey, the clipboard and the pasting all act on Windows apps, and a program inside WSL or a Docker container cannot reach those. So Recast runs on Windows, and only Claude Code may live in WSL.

Through WSL, the first rewrite after a quiet spell takes a few seconds longer while Windows wakes WSL up. If Recast picks the wrong WSL distribution, set `wsl_distro` in the config file to its name as shown by `wsl -l`.

### Optional: use an API key instead

Claude Code takes a few seconds to start on each rewrite. An API key is faster. Click the gear, choose **API key**, and paste a key from https://platform.claude.com/settings/keys. Then quit Recast and run **Start Recast.bat** again so it can install the Anthropic SDK.

API usage is billed to a Claude Console account, separately from a claude.ai plan. Max and Team plans include monthly API credits you can claim: https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers

## Using it

| Key | What it does |
|---|---|
| **Ctrl+Alt+Space** | Restate: says what you meant in natural English. It rebuilds the sentences and puts the ask first, and keeps every point you made |
| **Ctrl+Alt+Shift+Space** | Reframe: turns it into a clear request built around your goal (the outcome, the reason, the situation, what you are unsure of) without adding task breakdowns |
| **Ctrl+Alt+D** | Speak instead of typing (see "Voice input" below) |
| **Enter** | Replace the original with the rewrite. Works while it is still writing: it inserts when done |
| **Tab** | Switch between Restate and Reframe |
| **Sonnet / Opus 5.5 / Opus 5.6** | Bottom right of the popup: click to change the model. It rewrites again with the new one and remembers your choice, so the same draft can be tried on each |
| **Ctrl+E** or **What changed?** | Short notes on the phrasing choices, and anything the request leaves open |
| **Ctrl+R** | Try again |
| **Ctrl+H** | History: your rewrites from the last 24 hours (see "History" below) |
| **Pin button** | Top of the window: choose whether Recast stays on top of other windows (see "Staying on top" below) |
| **Ctrl+T** | Transparency: steps through none, low, medium and high (see "Transparency" below) |
| **Ctrl+plus**, **Ctrl+minus** | Size: makes the window and its text larger or smaller. **Ctrl+0** goes back to the usual size (see "Size and screens" below) |
| **Esc** | Close and leave your text alone |

If you selected text, only the selection is rewritten. With nothing selected, Recast takes everything in the box your cursor is in. You can edit the English before pressing Enter. If you press the hotkey with nothing to capture, type your thought in the popup instead; Enter then pastes the result where your cursor was.

The rewrite is also on your clipboard as soon as it is ready (the status line says **Ready · copied**), so **Ctrl+V** pastes it anywhere, whether you press Enter, Esc or neither. Recast presses no key for this, so it works the same in every app and with every hotkey. What was on your clipboard before is replaced. If you would rather keep it, turn off **Copy the rewrite as soon as it is ready** under the gear: Recast then puts your earlier clipboard text back after each use, as it did before version 14.

In terminals Recast never copies for you, because Ctrl+C interrupts programs there. Type in the popup instead. An editor's built-in terminal (VS Code, for example) cannot be told apart from the editor, so add the editor to `type_only_apps` in the config file if you use Recast there.

### Staying on top

Recast stays above your other windows while it is open. To let other windows cover it, click the pin at the top of the window (between the history and gear buttons). The pin is lit while Recast stays on top; click it again to turn that back on. Recast remembers the choice, and the same switch is under the gear.

With the pin off, Recast can end up behind another window, and it has no taskbar button to click. To get it back, press the hotkey again or click Recast's icon in the notification area. The icon brings the window back exactly as you left it. The hotkey works from the app you are in now: if you have text there it starts on that text, and if there is nothing to take it brings the window back as it was.

### Transparency

Recast can be see-through, so you can read what is behind it. There are four levels: none (solid, the default), low, medium and high. Press **Ctrl+T** in the window to step through them, or pick one under the gear, where each level shows as soon as you click it and **Save** keeps it. Recast remembers the level.

The whole window fades, text included, so the higher levels are harder to read over a busy background. The dark appearance stays more readable than the light one.

### Size and screens

Recast fits itself to the screen it opens on. It opens on the monitor you are working on, at the size Windows' own display scaling gives, and it never grows past the edge of the screen or under the taskbar. On a screen with room, a long rewrite shows up to 20 lines. On a small screen your draft and the notes give way first so the rewrite keeps its room, and Settings scrolls with the mouse wheel while **Save** stays in view. A box that holds more than it shows has a slim mark at its right edge, and scrolls with the wheel or the arrow keys.

If you would like everything larger or smaller on one PC, press **Ctrl+plus** or **Ctrl+minus** in the window, or pick a **Size** under the gear: 85%, 100% (the default), 115%, 130% or 150%. Each PC remembers its own size. A size too large for the screen is held to the largest that fits.

On a second monitor that uses a different scaling than your main one, Windows stretches the window, so the text can look slightly soft there.

## Voice input

Speak a thought in Chinese, English or a mix of both; Recast writes down what you said and rewrites it like typed text.

- **Hold Ctrl+Alt+D** in any app, speak, and release. Or **tap** it, speak, and press Enter (or tap again) when done. Esc cancels.
- With the Recast window open, the microphone button at the top or **Ctrl+M** does the same, and adds to whatever is already in the box.
- What Recast heard appears in the top box, where you can fix a word and press Enter to rewrite again. Claude is told the draft was dictated, so it works out misheard words from context and drops the "um"s.
- A red bar along the top edge moves with your voice while it listens. A recording stops by itself after five minutes.

**One-time setup.** The first time, Recast asks to set up voice input. It then downloads two things into its own folder, `%LOCALAPPDATA%\Recast\voice`:

1. A speech recognition library, `sherpa-onnx` (open source, Apache-2.0), installed with pip from PyPI. About 20 MB. It goes into Recast's folder, not into your Python.
2. A speech model from that project's GitHub releases. **Accurate** (840 MB, the default; Fun-ASR Nano) is the better one with English words inside Chinese. **Fast** (160 MB; SenseVoice Small) answers almost at once but mishears more. Choose under the gear. Recast checks each download against a fingerprint written in `recast.py` and refuses a file that does not match.

**Privacy.** Listening and transcription happen on this PC. The recording is held in memory only, never written to disk and never uploaded. Only the transcript goes to Claude, as typed text does. After setup, voice input uses no network at all.

**Good to know.** Recast uses the microphone Windows has set as default (Settings > System > Sound > Input). If Recast says no microphone could be opened, check Settings > Privacy & security > Microphone and allow desktop apps. The Accurate model takes about 1.5 GB of memory while in use; Recast lets go of it after five quiet minutes. To remove voice input, delete the `voice` folder.

Prefer another dictation tool, such as Windows voice typing (Win+H) or Typeless? Those type into whichever box has the cursor, so they work in the Recast window without any setup.

## History

Recast remembers each rewrite for 24 hours: what you typed or said, and what came out. Open the list with the clock button at the top of the window, **Ctrl+H**, or **History** in the tray icon's menu. The newest is at the top; scroll for more.

- **Click an entry** to bring it back into the window, with the original above and the rewrite below. Copy it, edit it, or press Enter to insert it where your cursor was. Recast does not ask Claude again for this.
- Each entry shows the time, Restate or Reframe, the model, and whether it was spoken or inserted. If you edited a rewrite before inserting it, the edited text is what is kept.
- **Clear history** empties it at once.

History lives in one file on this PC, `%APPDATA%\Recast\history.json`, as plain text that you can open and read. It is never sent anywhere. Entries are deleted when they pass 24 hours. Under the gear, **Keep history** changes that to 7 days or Off; Off deletes the file and keeps nothing from then on. Voice recordings are never kept, only their transcripts.

## Updates

Recast keeps itself up to date from one place: its own repository, `github.com/zhengaq/recast`. There is nothing to set up, and no account or token is needed.

### What happens

- Recast looks for a new version shortly after it starts, and once a day after that if it keeps running.
- **Ask first** (the default): the tray icon says a new version is out, with a line about what changed. Nothing is downloaded until you choose it, from the tray menu (**Install version N and restart**) or from the gear, **Updates**, **Install now**.
- **Automatic**: a new version is downloaded, checked, and installed once the Recast window has been closed for a moment, never in the middle of a rewrite. Recast restarts itself in the background and its tray icon says "Recast updated to version N" with a line about what changed.
- **Off**: Recast never looks by itself. **Check now** on the Updates page still looks once.

Choose between them under the gear, **Updates**. That page also shows which version this PC runs and what the last check found. The tray menu shows the version as well.

A copy that was set to Automatic before version 13 stays on Automatic.

### What it trusts and what it sends

- Updates come from one address only, `api.github.com`, for the repository named above. Whoever can change that repository's `main` branch decides what an update contains. That is the author, through their GitHub account and the Claude coding assistant they work with. Changes from anyone else only get in when the author merges them. If you would rather read each change before running it, keep **Ask first** and look at the repository's history before you click, or choose **Off**.
- A check asks GitHub which version is out. It sends no draft, no history and no name for the PC. GitHub sees the PC's internet address, as any website does.
- Before anything is replaced, every downloaded file must match the SHA-256 checksum listed in the release, and the new `recast.py` is started once to prove this PC's Python can load it. The checksum guards against a damaged or half-finished download; it comes from the same repository as the files, so it is not a second opinion on what they contain. Only plain files next to `recast.py` can be written (`.py`, `.bat`, `.md`, `.txt`), never anything outside this folder.
- The version being replaced starts the new one and waits for it to report that it is up. If it does not within a minute, the old files are put back, the old version starts again, and that release is skipped on this PC. Its tray icon tells you.
- The files an update replaced are kept in `updates\previous` in this folder until the next update.

### The update token (optional)

GitHub allows about 60 requests an hour from one internet address without signing in. A check takes two, and Recast checks once or twice a day, so this only matters on a network that many people share, such as a campus or an office. If the Updates page says GitHub asked Recast to slow down, a token lifts the limit:

1. Open [this prefilled page](https://github.com/settings/personal-access-tokens/new?name=Recast+updates&description=Lets+Recast+check+for+updates&expires_in=none) on GitHub. Leave **Repository access** on **Public repositories** and add no permissions. Click **Generate token** and copy it (it starts with `github_pat_`). GitHub shows it only once.
2. Open Recast, click the gear, then **Updates**. Paste the token into **Update token** and click **Save**.

Such a token can read what anyone can read and nothing more. It is sent to `api.github.com` with each check, and stored in plain text in `config.json`. If GitHub stops accepting it, Recast checks without it and says so on the Updates page.

## Is it running?

While Recast runs, its icon (a small indigo square with a wavy line above a straight one) sits in the notification area at the right end of the taskbar. Windows tucks new icons under the **^** arrow; drag it onto the taskbar to keep it in view. No icon means Recast is not running.

- **Hover** shows the state: running, hotkeys paused, or a hotkey taken by another app. The icon turns gray while paused.
- **Click** opens the Recast window. So does double-clicking **Start Recast.bat** again: a second copy never starts.
- **Right-click** gives Open, History, Settings, **Pause hotkeys**, and **Quit Recast**. Quit works even if the window has frozen. The menu also shows the version, and **Install version N and restart** when a newer one is waiting.
- **Stop Recast.bat** in this folder stops Recast from outside. It asks first and ends the process if there is no answer.

### In Task Manager

Recast is a Python script, so Windows lists its process as **Python** (`pythonw.exe`), not as Recast. That name is read from inside the program file and a script cannot change it; only packaging Recast as its own .exe would. To be sure which entry is Recast, right-click the tray icon: the menu shows the process number, for example "Version 9, running as pythonw.exe, process 12345". In Task Manager open **Details** and find that number in the PID column. The gear shows the same line. Ending that entry in Task Manager is safe; it only leaves the icon behind until the mouse passes over it.

From a terminal in this folder, `"Start Recast.bat" --status` says whether Recast is running and under which process number, and `"Start Recast.bat" --quit` stops it.

## Settings

The gear in the popup covers the account, the model and how hard it thinks, where Claude Code lives, hotkeys, the voice model, appearance (light, dark, or follow Windows), transparency, size, whether the rewrite is copied as soon as it is ready, whether the window stays on top and whether Recast starts with Windows. **Updates** at the bottom opens the page for updates (see "Updates"). **Quit Recast** is there too. Drag the popup by its top row to move it.

Everything else is in `%APPDATA%\Recast\config.json` (gear, then **Open settings folder**). Restart Recast after editing it by hand.

- `model`: `claude-opus-5-6` (Opus 5.6, the default), `claude-opus-5-5` (Opus 5.5) or `sonnet` (always the latest Sonnet; quicker). Opus 5.6 needs Claude Code 2.1.354 or later (`claude update`), and on an Enterprise plan the organization has to allow it. Under the gear, **Other** takes any other name Claude Code accepts, such as `opus` (always the latest Opus), `haiku` or `fable`; typing `Opus 5` works too. A copy that was set to Haiku before version 16 keeps using it until you pick another model.
- `effort`: `low`, `medium` (default) or `high`. Lower is faster.
- `history_hours`: how long rewrites stay in the history. `24` by default, `0` keeps none.
- `hotkey_voice`: the voice hotkey, `ctrl+alt+d` by default. `voice_model`: `accurate` or `fast`.
- `claude_code_location`: `auto` (Windows first, then WSL), `windows` or `wsl`. Same as **Claude Code lives in** under the gear.
- `wsl_distro`: the WSL distribution to use. Blank tries the installed ones, default first, skipping Docker's.
- `auto_copy`: `true` (default) puts each rewrite on the clipboard as soon as it is ready. Same as **Copy the rewrite as soon as it is ready** under the gear.
- `auto_insert`: replace the text as soon as the rewrite is ready, with no Enter.
- `grab_whole_box_when_nothing_selected`: turn off to only ever rewrite a selection.
- `restore_clipboard`: puts your previous clipboard text back after each use. With `auto_copy` on, that only happens when no rewrite arrived (you pressed Esc early, or there was an error).
- `transparency`: `0` (solid, default), `1`, `2` or `3` (most see-through). Same as **Transparency** under the gear and Ctrl+T.
- `size`: `100` (default) is the size Windows' display scaling gives; `85`, `115`, `130` and `150` are the other choices under the gear, and any whole number from 70 to 200 works here. Same as **Size** under the gear and Ctrl+plus / Ctrl+minus.
- `always_on_top`: `true` (default) keeps the window above other windows; `false` lets them cover it. Same as the pin button.
- `updates`: `ask` (default), `auto` or `off`. `update_token`: an optional GitHub token for the update check. Both are on the Updates page under the gear.
- `borderless`: set to `false` for a normal Windows title bar if the popup ever fails to take keyboard focus.

## Good to know

- Your text is sent to Anthropic to be rewritten. On this PC, Recast keeps your rewrites for 24 hours in `history.json` (see "History"); set **Keep history** to Off to keep nothing.
- Your text travels through the Windows clipboard on its way in and out. When Recast pastes a rewrite for you, or copies it as soon as it is ready, it marks it so that Windows keeps it out of the clipboard history (**Win+V**) and out of the clipboard synced to your other devices. Two copies are not marked, because they are ordinary copies: the one the other app makes when Recast collects your draft, and anything you copy yourself with **Copy**. If clipboard history or sync is on in Windows (Settings > System > Clipboard), those can be kept there, and synced to your Microsoft account.
- With the default Claude Code option, Recast installs nothing beyond Python, unless you set up voice input. To remove everything: turn off **Start Recast when Windows starts** under the gear if you turned it on, then delete this folder (updates are downloaded into it and nowhere else), `%APPDATA%\Recast` and `%LOCALAPPDATA%\Recast`, and uninstall Python from Windows Settings if nothing else uses it.
- When Claude Code runs inside WSL, your draft is piped straight to it and never written to disk there. Recast keeps only its fixed instructions in a private folder under `/tmp` in WSL. The Anthropic SDK is only installed if you choose the API key option.
- An API key is stored in plain text in `config.json`. Leave it blank to use the `ANTHROPIC_API_KEY` environment variable or an `ant auth login` sign-in instead. If you use that sign-in and Claude Code later warns that its own login is expiring, run `/login` in Claude Code first; otherwise it can switch to the Console sign-in and bill that account.
- With an API key, if Claude declines a request for policy reasons, the API retries it on another model automatically (server-side fallback, a beta feature).
- While it runs, Recast keeps a one-line note of its own process number in `%APPDATA%\Recast\recast.pid`, so that **Stop Recast.bat** can end the right process. It is removed on quit.
- Recast notes what its last update check found in `%APPDATA%\Recast\update.json`.
- If something breaks, details are written to `%APPDATA%\Recast\error.log`.

## License

MIT. See `LICENSE`.
