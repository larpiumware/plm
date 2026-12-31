# plm guide

The details behind the [README](README.md).

## The versions

| | what it is | main test | fresh test |
|---|---|---|---|
| plm 1.0 | tiny, trained from scratch, knows a few chats | | |
| plm 2.0 | trained from scratch on stories, code and chats | 27.14% | |
| plm 3.0 | trajned a lot idk | 84.08% | 80.50% |
| plm 3.1 | trained again, with code that was run and facts that were checked | 91.07% | 90.97% |
| plm 3.2 | 3.1 with more practice, and its new name | 92.92% | 89.68% |
| plm 3.3 | a new, bigger base model, trained on checked lessons | 93.80% | 89.16% |
| original LFM2.5-350M (under 3.0 to 3.2) | for comparison, without the extra training | 91.59% | 91.41% |
| original Qwen3.5-0.8B (under 3.3) | for comparison, without the extra training | 91.77% | 88.28% |

None of them clearly beats its original yet. The margin of error is about 4 points, so 3.1, 3.2 and 3.3 are all about level.
Scores are from `eval.py`: every question is asked 8 times and each answer gets 0% to 100%.
The fresh test has questions that were never used to train a PLM. For 3.3, two training strengths took both tests, and this is the second. PLM is small and still gets things wrong.

## Run it on a Mac

Needs Apple silicon.

```bash
python3 -m venv env
env/bin/python -m pip install torch mlx-lm
env/bin/python chat.py
```

This adds thinking (PLM writes several answers and picks one) and teaching PLM with feedback.
PLM 2.0 is too big to include here; `mini.py`, `teach.py` and `train.py` make it.

## Desktop app (Mac)

Set plm up as above first: the app runs it from this folder, so keep the folder where it is.

```bash
cd desktop
npm install && npm run build
```

This makes `desktop/dist/plm-darwin-arm64/plm.app`. It only works on the Mac that built it. Voice typing in the app happens on your Mac.
Chats in the app are separate from chats in the browser.

## Signing in

Accounts, passwords (scrambled, never as text) and chats are only saved on your device. Signing out hides your chats but doesn't encrypt them.

## Plugins and MCP servers

Both are in the sidebar, and in Settings. They work with plm 3.0 and newer.

A plugin is a JSON file. It can't run code. Everything except the name is optional, but it needs at least one of the other three:

```json
{
  "name": "Study buddy",
  "description": "Explains things simply",
  "instructions": "Explain things in simple words.",
  "commands": {"quiz": "Write three quiz questions about {input}."},
  "mcpServers": {"docs": {"url": "https://example.com/mcp"}}
}
```

Typing `/quiz planets` sends the command with `planets` in place of `{input}`.

MCP servers need a web address (the "Streamable HTTP" kind). Servers that start with a command, and ones that need you to sign in on their website, don't work yet. A key you add is saved on your device as plain text.
plm asks before it uses a tool. On the website, a server also has to allow web pages to connect (CORS). The Mac version doesn't need that.

The 5-hour limit in the sidebar counts your messages, but it's just for show: plm never stops you.

## Testing its own code

After plm writes Python or JavaScript, it runs the code, tries an example, and shows what came out. If there's an error, it reads it and tries to fix the code, up to two times. This shows that the code runs, not that every answer is right. For web pages it only checks that the scripts can be read.

The code runs sealed off from your files, your chats and the internet. On the website, Python comes from [Pyodide](https://pyodide.org), about 12 MB the first time. Turn testing off in Settings, under Tools.

## Sound and web pages

Attach an MP3 or another recording and plm writes down what is said in it, up to 10 minutes. It hears words, not music, and expects your computer's language.

When you ask for a web page, plm writes the words and the app adds the design. There are ten styles, and recent ones aren't repeated. Pages that come with their own style are left alone. "save" keeps the page with its design.

## The website

`docs/index.html` is the main page; edit it directly. The chat is at `docs/chat/`, and is made from `moth.html`, so edit that and then run `env/bin/python -c "import build_web; build_web.page()"`.

The website can run 3.3, 3.2 and 3.1. 3.3 is in `docs/model/`. To keep the site under GitHub's 1 GB limit, 3.2 is read from an older commit and 3.1 from the `models` branch, so don't delete that branch or rewrite the history. The addresses are at the top of `docs/brain.js`.

## Change plm

1. Edit PLM's personality in `voice.py`.
2. `env/bin/python train33.py` trains it. This takes about an hour on an M4. It stops by itself if it uses too much memory. (`train3.py` makes the older 3.2.)
3. `env/bin/python eval.py 3.3` tests it.
4. `env/bin/python -m pip install onnx onnxruntime`, then `env/bin/python build_web.py` remakes the browser version in `docs/`.

The lessons for 3.3 are in `data/plm33`, one chat per line. That folder isn't on GitHub. `train3.py` needs `data/dolly.jsonl` and `data/code_alpaca.json`, which `train.py` downloads.

## License

PLM 3.3's weights (`moth33_adapter/` and `docs/model/`) are a modified version of [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) by the Qwen team, shared under the [Apache License 2.0](licenses/qwen/LICENSE).

The older weights (`moth3_adapter/`, `moth31_adapter/` and `moth32_adapter/`) are a modified version of [LFM2.5-350M](https://huggingface.co/LiquidAI/LFM2.5-350M) by Liquid AI, shared under the [LFM Open License v1.0](licenses/lfm/LICENSE).
Companies with $10 million or more in yearly revenue can't use the older ones commercially under that license.

The font is [Iosevka Charon](https://fonts.google.com/specimen/Iosevka+Charon), shared under the SIL Open Font License. See `docs/fonts/OFL.txt`.
