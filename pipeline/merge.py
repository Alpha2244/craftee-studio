"""Join rendered chunks + voice into the final mp4. Usage: python pipeline/merge.py out/ chunks_dir final.mp4"""
from __future__ import annotations
import glob, json, os, subprocess, sys


def run(*c):
    subprocess.run(list(c), check=True)


def main():
    d, cd, final = sys.argv[1:4]
    timing = json.load(open(os.path.join(d, "timing.json"))); chunks = sorted(glob.glob(os.path.join(cd, "**", "chunk_*.mp4"), recursive=True))
    if not chunks:
        raise SystemExit("no chunks found")
    lst = os.path.join(d, "chunks.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in chunks))
    silent = os.path.join(d, "silent.mp4"); run("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent)
    ins, filt = [], []
    for i, l in enumerate(timing["lines"]):
        ins += ["-i", l["file"]]; filt.append(f"[{i}:a]adelay={int(l['start'] * 1000)}|{int(l['start'] * 1000)}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(timing["lines"]))) + f"amix=inputs={len(timing['lines'])}:normalize=0,apad[aout]"
    audio = os.path.join(d, "voice.m4a")
    run("ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(filt + [mix]), "-map", "[aout]", "-t", str(timing["total"]), "-c:a", "aac", "-b:a", "160k", audio)
    run("ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", audio, "-c:v", "copy", "-c:a", "copy", "-shortest", final)
    print("final:", final, f"({len(chunks)} chunks)")


if __name__ == "__main__":
    main()
