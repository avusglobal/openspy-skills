#!/usr/bin/env python3
"""Transcribes one audio or video file on this machine (faster-whisper) and
prints the transcript in the shape the UltraSpy save tool accepts (ULT-574).
Nothing is sent anywhere."""

import argparse
import json
import sys


def build_transcript(segments, language, model, video_url, ad_id=None):
    """Turns timed segments into the saved transcript shape. `segments` has
    `.start`, `.end` and `.text` (what faster-whisper yields)."""
    lines = [
        {
            "startSeconds": round(float(segment.start), 2),
            "endSeconds": round(float(segment.end), 2),
            "text": segment.text.strip(),
        }
        for segment in segments
        if segment.text.strip()
    ]
    transcript = {
        "kind": "transcript",
        "videoUrl": video_url,
        "language": language,
        "segments": lines,
        "text": " ".join(line["text"] for line in lines),
        "model": model,
        "source": "skill",
    }
    if ad_id:
        transcript["adId"] = ad_id
    return transcript


def timed_text(transcript):
    """One `[m:ss] line` per segment, the same text the site's transcript file has."""
    rows = []
    for line in transcript["segments"]:
        whole = max(0, int(line["startSeconds"]))
        rows.append(f"[{whole // 60}:{whole % 60:02d}] {line['text']}")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="audio or video file on this machine")
    parser.add_argument("--video-url", required=True, help="the video's public address, saved with the transcript")
    parser.add_argument("--ad-id", default=None)
    parser.add_argument("--model", default="base", choices=["tiny", "base", "small"])
    parser.add_argument("--threads", type=int, default=0, help="CPU threads (0 = the library's choice)")
    parser.add_argument("--timed-text", action="store_true", help="print [m:ss] lines instead of JSON")
    arguments = parser.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is missing: see SKILL.md, step 2 (install it in a private virtual environment)")

    model = WhisperModel(arguments.model, device="auto", compute_type="auto", cpu_threads=arguments.threads)
    segments, info = model.transcribe(arguments.file, vad_filter=True)
    transcript = build_transcript(
        list(segments),
        info.language,
        f"faster-whisper-{arguments.model}",
        arguments.video_url,
        arguments.ad_id,
    )
    if arguments.timed_text:
        print(timed_text(transcript))
    else:
        print(json.dumps(transcript, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
