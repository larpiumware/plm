# plm guide

The details behind the [README](README.md).

## The versions

| | what it is | main test | fresh test |
|---|---|---|---|
| plm 1.0 | tiny, trained from scratch, knows a few chats | | |
| plm 2.0 | trained from scratch on stories, code and chats | 27.14% | |
| plm 3.0 | LFM2.5-350M by Liquid AI, trained further to have its own personality | 84.08% | 80.50% |
| plm 3.1 | trained again, with code that was run and facts that were checked | 91.07% | 90.97% |
| plm 3.2 | 3.1 with more practice, and its new name | 92.92% | 89.68% |
| original LFM2.5-350M | for comparison, without the extra training | 91.59% | 91.41% |

None of them clearly beats the original yet. The margin of error is about 4 points, so 3.1 and 3.2 are both about level with it.
Scores are from `eval.py`: every question is asked 8 times and each answer gets 0% to 100%.
The fresh test has questions that were never used to choose or train a PLM. PLM is small and still gets things wrong.

## Run it on a Mac

Needs Apple silicon.

```bash
python3 -m venv env
env/bin/python -m pip install torch mlx-lm
env/bin/python chat.py
```

This adds thinking (PLM writes several answers and picks one), running Python code, and teaching PLM with feedback.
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

## Sound and web pages

Attach an MP3 or another recording and plm writes down what is said in it, up to 10 minutes. It hears words, not music, and expects your computer's language.

When you ask for a web page, plm writes the words and the app adds the design. There are ten styles, and recent ones aren't repeated. Pages that come with their own style are left alone. "save" keeps the page with its design.

## Change plm

1. Edit PLM's personality in `voice.py`.
2. `env/bin/python train3.py` trains it. This takes about an hour. (The released 3.2 is 3.1 trained further in several rounds and averaged, with extra lessons from `lessons.py`, so yours will differ.)
3. `env/bin/python eval.py 3.2` tests it.
4. `env/bin/python -m pip install onnx onnxruntime`, then `env/bin/python build_web.py` remakes the browser version in `docs/`.

Training needs `data/dolly.jsonl` and `data/code_alpaca.json`, which `train.py` downloads.

## License

PLM's weights (`moth3_adapter/`, `moth31_adapter/`, `moth32_adapter/` and `docs/model/`) are a modified version of [LFM2.5-350M](https://huggingface.co/LiquidAI/LFM2.5-350M)
by Liquid AI, shared under the LFM Open License v1.0. See `docs/model/moth3/LICENSE` and `NOTICE.txt`.
Companies with $10 million or more in yearly revenue can't use them commercially under that license.

The font is [Iosevka Charon](https://fonts.google.com/specimen/Iosevka+Charon), shared under the SIL Open Font License. See `docs/fonts/OFL.txt`.
