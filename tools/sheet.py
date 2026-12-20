import sys
from PIL import Image
names = sys.argv[2:]
out = sys.argv[1]
cell = 300
cols = min(6, len(names)); rows = (len(names)+cols-1)//cols
sh = Image.new('RGBA', (cols*cell, rows*cell), (38,30,34,255))
for i,n in enumerate(names):
    im = Image.open(f'art_src/{n}.webp').convert('RGBA')
    im.thumbnail((cell-10, cell-10), Image.LANCZOS)
    x = (i%cols)*cell + (cell-im.size[0])//2; y=(i//cols)*cell + (cell-im.size[1])//2
    sh.alpha_composite(im, (x,y))
sh.convert('RGB').save(out)
print('ok', out)
