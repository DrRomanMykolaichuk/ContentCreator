"""Recreate the original narrated demo clips from the checked-in script.

Optional maintainer tool: requires Piper with the specified local voice models,
Pillow, ffmpeg (libopus/libvpx) and a local DejaVu Sans font. The site build itself
needs only Python and the four checked-in recordings.
"""
import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'site/media'
SCRIPT = json.loads((OUT / 'script.json').read_text(encoding='utf8'))
MODELS = {'uk': 'uk_UA-ukrainian_tts-medium.onnx', 'en': 'en_US-ljspeech-medium.onnx'}
LENGTHS = [9, 9, 10]
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
HEAD = [
    ('Спершу перевірте умови', 'Check the limits first'),
    ('299 мс: перемагає B', '299 ms: B wins'),
    ('300 мс: перемагає D', '300 ms: D wins'),
]
FOOT = [
    ('Допустимість → якість', 'Filter → rank by quality'),
    ('D ще не допустима', 'D is not yet eligible'),
    ('Змінився лише ліміт часу', 'Only the time cap changed'),
]


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def ff(*args):
    run('ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', *args)


def visual(lang, stage):
    image = Image.new('RGB', (600, 336), '#132445')
    box = ImageDraw.Draw(image)
    j = int(lang == 'en')
    def tx(x, y, s, size, fill='white'):
        box.text((x,y), s, font=ImageFont.truetype(FONT, size), fill=fill)
    box.rounded_rectangle((25, 25, 138, 55), 8, fill='#c5ef88')
    tx(34, 32, '0'+str(stage+1)+' / 03', 16, '#132445')
    tx(25, 70, HEAD[stage][j], 31)
    tx(26, 117, ('Мінімум якості' if j==0 else 'Quality floor')+'  84 / 100', 19, '#b0c0de')
    for i, (label, delay, quality) in enumerate([('B',180,84),('D',300,92)]):
        x = 25+282*i
        win = (stage==1 and i==0) or (stage==2 and i==1)
        fill = '#c5ef88' if win else '#344c71'
        ink = '#132445' if win else 'white'
        box.rounded_rectangle((x, 156, x+265, 238), 12, fill=fill)
        tx(x+14, 170, label, 32, ink)
        tx(x+61, 174, f'{delay} '+('ms' if j else 'мс')+f'  ·  {quality}/100', 20, ink)
    tx(25, 252, FOOT[stage][j], 17, '#d2dcf2')
    return image


def generate(lang, model, directory):
    with TemporaryDirectory(dir=directory) as temp:
        tmp = Path(temp)
        for n,(caption,length) in enumerate(zip(SCRIPT[lang],LENGTHS)):
            # Voice-specific spelling of standalone model identifiers, with unchanged meaning.
            if lang == 'uk':
                caption = caption.replace(' B',' бе').replace(' D',' де').lower().replace('’', "'")
            wav = tmp/f'{n}.wav'
            run(sys.executable, '-m', 'piper', '-m', str(model), '-f', str(wav),
                '--data-dir', str(tmp), '--noise-scale','0.35','--noise-w-scale','0.35',
                input=caption+'\n',text=True)
            with wave.open(str(wav)) as sound:
                duration = sound.getnframes()/sound.getframerate()
            rate = max(1, duration/(length-0.55))
            print(lang, n, round(duration,2), 'tempo',round(rate,2),flush=True)
            ff('-i', str(wav), '-af', f'atempo={rate},adelay=150,apad,alimiter=limit=0.78:level=false',
               '-t', str(length), '-ar','48000','-ac','1',str(tmp/f'a{n}.wav'))
            png=tmp/f'{n}.png'; visual(lang,n).save(png)
            ff('-loop','1','-framerate','10','-i',str(png),'-t',str(length),'-c:v','libvpx',
               '-vf','format=yuv420p','-crf','35','-b:v','90k','-an',str(tmp/f'v{n}.webm'))
        for k, ext in [('v','webm'),('a','wav')]:
            (tmp/f'{k}.txt').write_text(''.join(f"file '{k}{i}.{ext}'\n" for i in range(3)))
        audio=OUT/(lang+'.opus')
        ff('-f','concat','-safe','0','-i',str(tmp/'a.txt'),'-c:a','libopus','-b:a','22k','-vbr','constrained',str(audio))
        ff('-f','concat','-safe','0','-i',str(tmp/'v.txt'),'-i',str(audio),'-c','copy',str(OUT/(lang+'.webm')))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('models',type=Path)
    models = p.parse_args().models.resolve()
    for lang,name in MODELS.items():
        generate(lang, models/name, '/tmp')
