# codebruh-kit: cut-open, ink-outlined 3D Shorts from one command
Everything needed to make another video like `films/secret-room` ("If your Mom turns off your Game, build this..."): figures, movement, house set, camera, captions, sounds, voice cloning, render.

**With Claude Code:** open this repository, attach a recording of the narrator's voice, and send:

    Read codebruh-kit/SKILL.md and make a new video. Topic: <your topic>

**By hand** (Linux):

    cd codebruh-kit && ./setup.sh
    ./make.sh ref /path/to/voice.mp3     # your own voice, 15 s or more of clean speech
    ./make.sh all secret-room            # voice, frames, sound, films/secret-room/secret-room.mp4

The voice recording is not in this repository, because the repository is public.

Credits: recorded movement from the Microsoft Rocketbox Avatar Library (MIT, https://github.com/microsoft/Microsoft-Rocketbox). Sound effects CC0 from freesound.org (`fx/credits.json`). Fonts Poppins and Bagel Fat One (SIL OFL). Voice model Qwen3-TTS (Apache 2.0), downloaded on first use. Everything that is drawn is made by the code here.
