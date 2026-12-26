# Running this on a Mac (Apple Silicon)

One time, from the repository folder (use a path without spaces):
```
bash geoshorts/tools/setup_mac.sh
```
It installs Node, ffmpeg and Python 3.13 with Homebrew, one Python environment (`geoshorts/.venv`), Chromium, the map data
and the Mixkit sounds. About 2-3 GB. Then add the two things that are never stored in the repository:

| What | Where |
|---|---|
| Your voice sample `fish_ref.wav` | `geoshorts/assets/voice/fish_ref.wav` |
| Your Fish Audio API key | `~/.secrets/fish_key` (type it yourself; never paste it in a chat) |

To save the key: run `mkdir -p ~/.secrets && nano ~/.secrets/fish_key`, paste, then Ctrl+O, Enter, Ctrl+X.

In every new terminal: `cd geoshorts && source .venv/bin/activate`. `python3` in the docs means this environment.

**Test:** `bash tools/render_final.sh namewrong` must give the 61 s video `deliver/namewrong_small.mp4`. It needs no key and no voice sample.

**Notes for the agent**
- The older docs mention `/home/user/cbenv`, `/home/user/ttsenv` and `/home/user/rembgenv`. The current style does not need the
  first two (old voice engines); prop clean-up runs in `.venv`.
- macOS has no `setsid` or `timeout`; use plain background jobs.
- Rendering uses the CPU. Fewer parts if the Mac gets hot or runs out of memory: `JOBS=2 bash tools/render_final.sh P`.
  `GS_ANGLE=metal` uses the GPU and may be faster, but it is untested: compare a few stills with the default first.
- This setup was tested on Linux in a fresh clone, not on a Mac. Fix Mac-only problems in the scripts, then commit.
