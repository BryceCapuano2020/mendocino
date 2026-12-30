import runpy
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from area import HOME
from usgs import RAW, SCANS

Image.MAX_IMAGE_PIXELS = None
SRC, WORK = RAW / 'src', RAW / 'work'

def download(job):
    url, dest = job
    if not dest.exists():
        part = dest.with_suffix('.part')
        subprocess.run(['curl', '-sfL', '--retry', '3', '-o', part, url], check=True)
        part.rename(dest)

def unpack(name):
    folder = SRC / name
    if folder.exists():
        return
    download((f'https://archive.org/download/{name}/{name}_jp2.zip', SRC / f'{name}_jp2.zip'))
    folder.mkdir()
    with zipfile.ZipFile(SRC / f'{name}_jp2.zip') as z:
        for item in z.infolist():
            if item.filename.endswith('.jp2'):
                (folder / item.filename.rsplit('/', 1)[-1]).write_bytes(z.read(item))

if __name__ == '__main__':
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(unpack, SCANS['archive']))
        list(pool.map(download, [(url, SRC / name) for name, url in SCANS['files'].items()]))
    for name, (path, factor) in SCANS['images'].items():
        Image.open(SRC / path).convert('RGB').reduce(factor).save(WORK / f'{name}.png', compress_level=1)
    if (HOME / 'scans.py').exists():
        runpy.run_path(str(HOME / 'scans.py'))['adjust'](WORK)
