"""Build a local, deterministic 9:16 annual recap with no network access."""
import argparse
import json
import multiprocessing
from pathlib import Path
import os
import shutil
import subprocess as sp
import sys
import tempfile

from license import obtain_code, verify

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent / 'assets/example.json'

def validate(data, shape, key='story'):
    if isinstance(shape, dict):
        if not isinstance(data, dict) or set(data) != set(shape):
            raise ValueError(f'{key}: expected keys {list(shape)}')
        for name in shape:
            validate(data[name], shape[name], name)
    elif isinstance(shape, list):
        if not isinstance(data,list) or len(shape) != len(data):
            raise ValueError(f'{key}: expected {len(shape)} items')
        for i, item in enumerate(shape):
            validate(data[i], item, f'{key}[{i}]')
    else:
        if not isinstance(data,str) or not data.strip() or not data.isprintable() or not all(ch.isascii() or 0x3000<=ord(ch)<=0x303f or 0x3400<=ord(ch)<=0x9fff or 0xff01<=ord(ch)<=0xff5e or ch in '“”‘’—…·' for ch in data):
            raise ValueError(f'{key}: use printable English or Chinese text without emoji')
        limit = 18
        if key=='brand': limit=17
        if key=='title': limit=7
        if key.startswith(('keywords','theme','mix')): limit=11
        if key.startswith('next') or key=='statement[0]' or key.startswith('reflection'): limit=28
        if key.startswith('identity') and int(key[-2])>4: limit=33
        if (key.startswith('features') and key.endswith('[3]')) or key=='transformation[2]': limit=46
        if len(data)>limit:
            raise ValueError(f'{key}: shorten to {limit} characters')
        if key=='year' and not (len(data)==4 and data.isascii() and data.isdigit() and 1000<=int(data)<=9998):
            raise ValueError('year: expected four digits from 1000 to 9998')
        if key=='mark' and data not in ('flower','knot','spark','chatgpt','claude','gemini','doubao','kimi','deepseek'):
            raise ValueError('mark: choose knot, chatgpt, claude, gemini, doubao, kimi, deepseek, spark or flower')

def sheet(path):
    import film as f
    f.start()
    result=f.ca.ImageSurface(f.ca.FORMAT_RGB24,1350,2400)
    ctx=f.ca.Context(result)
    for i,beat in enumerate([1,13,20,30,34,38,42,46,51,57,63,69,76,85,94,103,106,112,125,136,142,147,157,162,166]):
        f.draw(beat*14)
        ctx.save()
        ctx.translate((i%5)*270,(i//5)*480)
        ctx.scale(.25,.25)
        ctx.set_source_surface(f.sf)
        ctx.get_source().set_filter(f.ca.FILTER_BEST)
        ctx.paint()
        ctx.restore()
    result.write_to_png(str(path))

def segment(index):
    import film as f
    f.start()
    command=['ffmpeg','-loglevel','error','-nostdin','-f','rawvideo','-pix_fmt','bgr0','-s','1080x1920','-r','30','-i','-',
             '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-color_primaries','bt709','-color_trc','bt709',
             '-colorspace','bt709','-c:v','libx264','-preset','veryfast','-crf','18','-threads','2','-an',f'{index}.mp4']
    with sp.Popen(command,stdin=sp.PIPE) as encoder:
        for n in range(index*168,(index+1)*168):
            f.draw(n)
            f.sf.flush()
            encoder.stdin.write(f.sf.get_data())
    if encoder.returncode:
        raise RuntimeError('Encoding failed')
    print('Rendered segment',index+1,'of 14',flush=True)

def build(args):
    Path('story.json').write_text(json.dumps(args.story))
    sp.run(['g++','-std=c++17','-ffast-math','-O3','-fPIC','-shared',str(HERE/'prism.cpp'),'-o','prism.so'],check=True)
    sp.run([sys.executable,str(HERE/'score.py')],check=True)
    if args.preview:
        sheet(args.preview)
    if args.output:
        with multiprocessing.get_context('spawn').Pool(args.jobs) as pool:
            pool.map(segment,range(14))
        Path('parts.txt').write_text(''.join(f'file {n}.mp4\n' for n in range(14)))
        sp.run(['ffmpeg','-loglevel','error','-nostdin','-f','concat','-i','parts.txt','-i','score.wav',
                '-map','0:v','-map','1:a','-c:v','copy','-af','volume=-2.6dB','-c:a','aac','-b:a','256k',
                '-movflags','+faststart','film.mp4'],check=True)
        info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json','film.mp4']))
        video,audio=info['streams']
        if (video['width'],video['height'],int(video['nb_frames']),audio['codec_name'])!=(1080,1920,2352,'aac') or any(abs(float(v['duration'])-78.4)>.04 for v in (video,audio)):
            raise RuntimeError('Unexpected video or audio stream')
        shutil.copyfile('film.mp4',args.output)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path,help='English or Chinese story JSON')
    parser.add_argument('--output',type=Path,help='New MP4 file')
    parser.add_argument('--preview',type=Path,help='New 25-frame PNG sheet')
    parser.add_argument('--jobs',type=int,default=3,choices=range(1,9))
    parser.add_argument('--license',help='6-digit license code (or set the RECAP_LICENSE environment variable)')
    args=parser.parse_args()
    if not verify(obtain_code(args.license)):
        parser.error('Invalid license code. Enter the 6-digit code from the seller.')
    try:
        args.story=json.loads(args.input.read_text(encoding='utf-8'))
        validate(args.story,json.loads(SAMPLE.read_text(encoding='utf-8')))
    except (OSError,ValueError) as err:
        parser.error(str(err))
    if not (args.output or args.preview):
        parser.error('Pass --output and/or --preview')
    for attr,ext in [('output','.mp4'),('preview','.png')]:
        path=getattr(args,attr)
        if path:
            if path.suffix.lower()!=ext or path.exists() or path.is_symlink():
                parser.error('Choose an unused '+ext+' file')
            path.parent.mkdir(parents=True,exist_ok=True)
            setattr(args,attr,path.absolute())
    for tool in ['g++','ffmpeg','ffprobe','fc-match']:
        if not shutil.which(tool):
            parser.error('Missing dependency: '+tool)
    if any(ord(ch) >= 0x3000 for ch in json.dumps(args.story,ensure_ascii=False)):
        match=sp.check_output(['fc-match','Noto Sans CJK SC','-f','%{family}'],text=True)
        if 'Noto Sans CJK SC' not in match:
            parser.error('Install Noto Sans CJK SC (fonts-noto-cjk) to render Chinese text')
    cwd=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            build(args)
        finally:
            os.chdir(cwd)

if __name__=='__main__':
    main()
