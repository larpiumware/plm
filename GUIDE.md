# plm guide

The details behind the [README](README.md).

## The versions

| | what it is | main test | fresh test |
|---|---|---|---|
| plm 1.0 | tiny, trained from scratch, knows a few chats | | |
| plm 2.0 | trained from scratch on stories, code and chats | 27.14% | |
| plm 3.0 | LFM2.5-350M by Liquid AI, trained further to have its own personality | 84.08% | 80.50% |
| plm 3.1 | trained again, with code that was run and facts that were checked | 91.07% | 90.97% |
| plm 3.2 | more code and web practice, and its new name | 90.23% | 87.35% |
| original LFM2.5-350M | for comparison, without the extra training | 91.59% | 91.41% |

None of them beats the original overall yet. The margin of error is about 4 points, so 3.1 is tied with it, and 3.2 is a little behind, mostly on facts.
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

"Sign in with Google" is off until you add your own client ID:

1. In [Google Cloud Console](https://console.cloud.google.com/auth/clients), make a project and create an OAuth client of type **Web application**.
2. Under **Authorized JavaScript origins**, add `http://localhost`, `http://localhost:8000`, and your GitHub Pages address, such as `https://yourname.github.io`.
3. Paste the client ID into `GOOGLE_CLIENT_ID` in `moth.html`. It isn't a secret. Then run `env/bin/python -c "import build_web; build_web.page()"`.
4. Open plm at `http://localhost:8000`. Google sign-in doesn't work in the desktop app, because Google blocks it there.

## Change plm

1. Edit PLM's personality in `voice.py`.
2. `env/bin/python train3.py` trains it. This takes about an hour. (The released 3.2 was called Moth first and got a short extra training to learn its new name, so yours will differ a little.)
3. `env/bin/python eval.py 3.2` tests it.
4. `env/bin/python -m pip install onnx onnxruntime`, then `env/bin/python build_web.py` remakes the browser version in `docs/`.

Training needs `data/dolly.jsonl` and `data/code_alpaca.json`, which `train.py` downloads.

## License

PLM's weights (`moth3_adapter/`, `moth31_adapter/`, `moth32_adapter/` and `docs/model/`) are a modified version of [LFM2.5-350M](https://huggingface.co/LiquidAI/LFM2.5-350M)
by Liquid AI, shared under the LFM Open License v1.0. See `docs/model/moth3/LICENSE` and `NOTICE.txt`.
Companies with $10 million or more in yearly revenue can't use them commercially under that license.

The font is [Iosevka Charon](https://fonts.google.com/specimen/Iosevka+Charon), shared under the SIL Open Font License. See `docs/fonts/OFL.txt`.
