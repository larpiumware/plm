# plm

A small AI by RiggPlop Labs (not an actual company) that runs in your browser using WebGPU.

It chats, writes code, and looks at pictures and files.

## Try it

Open the website in Chrome or Edge. The first visit downloads about 670 MB.

## Run it on a Mac (Apple silicon)

```bash
python3 -m venv env
env/bin/python -m pip install torch mlx-lm
env/bin/python chat.py
```

More in the [guide](GUIDE.md).

## Credits

The code is under the MIT License. PLM 3.3's model files are under the [Apache License](licenses/qwen/LICENSE), and the older ones are under Liquid AI's [license](licenses/lfm/LICENSE).
