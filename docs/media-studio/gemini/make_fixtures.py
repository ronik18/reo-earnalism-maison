"""Harmless synthetic fixtures for the Gemini smoke tests. Deterministic; no network."""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def card(text, size, bg, fg, px):
    im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, px)
    box = d.textbbox((0, 0), text, font=f)
    d.text(((size[0] - box[2] - box[0]) / 2, (size[1] - box[3] - box[1]) / 2), text, font=f, fill=fg)
    return im
# image: a black digit 8 on a yellow card
card("8", (256, 256), (255, 221, 0), (0, 0, 0), 200).save(out / "image.png", optimize=True)
# audio: synthetic speech (flite), mono 16 kHz WAV
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                "flite=text='The code word is pineapple.':voice=slt", "-ac", "1", "-ar", "16000",
                "-c:a", "pcm_s16le", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(out / "audio.wav")], check=True)
# video: 4 s, no sound: the word CAT for 2 s, then the word DOG for 2 s
card("CAT", (320, 240), (255, 255, 255), (0, 0, 0), 110).save(out / "f1.png")
card("DOG", (320, 240), (255, 255, 255), (0, 0, 0), 110).save(out / "f2.png")
(out / "list.txt").write_text("file 'f1.png'\nduration 2\nfile 'f2.png'\nduration 2\nfile 'f2.png'\n")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(out / "list.txt"),
                "-vf", "fps=5,format=yuv420p", "-an", "-c:v", "libx264", "-preset", "veryslow", "-crf", "30",
                "-movflags", "+faststart", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-t", "4",
                str(out / "video.mp4")], check=True)
