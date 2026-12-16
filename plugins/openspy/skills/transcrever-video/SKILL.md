---
name: transcrever-video
description: Transcribes a sales video (VSL) or an ad's audio on the user's own computer, for free, and returns timed text. Use when the user asks to transcribe a video or to know what an ad says, and the UltraSpy base has no transcript for it yet.
metadata:
  version: "1.0.1"
---

# Transcribe a video on this computer

Always answer the person in their own language, in plain words. The transcription runs **on the person's machine**, never on UltraSpy's server, and it is free. The person never opens a terminal: **you** install what is missing and run the script.

## When to use

1. First check whether the base already has the transcript (UltraSpy tools). If it does, use that one and stop.
2. If it does not, and you can run programs on the person's machine (Claude Code, Claude Desktop with code execution), follow the steps below.
3. If you cannot run programs (Claude on the web), say in one line that this chat cannot transcribe, and that only transcripts already in the base can be shown.

## Steps

1. Check Python: `python3 --version` (3.9 or newer). If missing, install it with the system's package manager.
2. Install the library **in its own environment**, once (it brings its own audio reader; no ffmpeg needed). Do not use `pip install --user`: many systems refuse it.
   - With `uv`: `uv venv ~/.openspy-transcribe && uv pip install --python ~/.openspy-transcribe/bin/python faster-whisper`
   - Without `uv`: `python3 -m venv ~/.openspy-transcribe && ~/.openspy-transcribe/bin/python -m pip install faster-whisper`
   - On Windows the program is `~\.openspy-transcribe\Scripts\python.exe`.
3. Get the video or audio as a local file: `curl -L -o video.mp4 "<link>"`. The reader also opens direct links and `.m3u8` lists, but only a local file is guaranteed; if a link fails, download it first.
4. Run it, from this skill's folder (`--video-url` is required: the video's public address, saved with the text):

   ```
   ~/.openspy-transcribe/bin/python scripts/transcribe.py video.mp4 --video-url "<video link>" [--ad-id "<ad id>"] [--model tiny|base|small]
   ```

   - The model downloads the first time (75 MB to 500 MB) and is kept.
   - Use `tiny` on a weak machine or a long video, `base` normally, `small` when the person wants more quality and the machine is good.
   - Without a graphics card, a 1-hour video can take several minutes: tell the person.
5. The script prints JSON in the shape UltraSpy's save tool accepts:
   `{ kind: "transcript", videoUrl, adId?, language, segments: [{ startSeconds, endSeconds, text }], text, model, source: "skill" }`.
   With `--timed-text` it prints only the timed text (`[m:ss] line`), the same format as the site.
6. Show the text to the person. Save it to their account only if they ask. Saving needs the OpenSpy subscription: if the save answers with `code: "paid_item"`, say so in one line and keep the text here.
