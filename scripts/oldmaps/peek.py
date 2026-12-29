import sys, json
from PIL import Image, ImageDraw
from usgs import RAW

Image.MAX_IMAGE_PIXELS = None

def peek(name, points, size=400, out=400, cols=4):
    im = Image.open(RAW / f'work/{name}.png').convert('RGB')
    sheet = Image.new('RGB', (cols * out, -(-len(points) // cols) * out), 'white')
    for i, (label, x, y) in enumerate(points):
        part = im.crop((int(x) - size // 2, int(y) - size // 2, int(x) + size // 2, int(y) + size // 2)).resize((out, out), Image.LANCZOS)
        d = ImageDraw.Draw(part)
        c = out // 2
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            d.line((c + dx * 6, c + dy * 6, c + dx * 14, c + dy * 14), fill=(0, 90, 255), width=1)
        for k in range(0, out + 1, 50):
            d.line((k, 0, k, 6), fill=(0, 90, 255))
            d.line((0, k, 6, k), fill=(0, 90, 255))
        d.rectangle((0, out - 14, 160, out), fill='white')
        d.text((3, out - 13), f'{label} @{int(x)},{int(y)}', fill='black')
        d.rectangle((0, 0, out - 1, out - 1), outline='black')
        sheet.paste(part, (i % cols * out, i // cols * out))
    sheet.save(RAW / 'work/peek.png')

if __name__ == '__main__':
    peek(sys.argv[1], [(a.split(':')[0], *map(float, a.split(':')[1].split(','))) for a in sys.argv[2:]])
