# plm

A small AI by RiggPlop Labs (not an actual company that runs in your browser using WebGPU.

It chats, writes code, and looks at pictures and files.

## Try it

Open the website in Chrome or Edge. The first visit downloads about 300 MB.

## Run it on a Mac (Apple silicon)

```bash
python3 -m venv env
env/bin/python -m pip install torch mlx-lm
env/bin/python chat.py
```

More in the [guide](GUIDE.md).

## Credits

The code is under the MIT License. The model files (`moth3*_adapter/` and `docs/model/`) are under Liquid AI's [license](docs/model/moth3/LICENSE).
