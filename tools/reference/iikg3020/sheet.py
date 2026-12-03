import sys, subprocess, os
from PIL import Image
# args: out.png cols spec... where spec = lecturefile:page
out, cols = sys.argv[1], int(sys.argv[2])
L = '/home/claude/zip/x/Modules/Forelesninger/'
ims = []
for i, spec in enumerate(sys.argv[3:]):
    f, p = spec.rsplit(':', 1)
    tmp = f'/tmp/sh{i}'
    subprocess.run(['pdftoppm', '-r', '70', '-png', '-singlefile', '-f', p, '-l', p, L + f + '.pdf', tmp], check=True)
    ims.append(Image.open(tmp + '.png').convert('RGB'))
w = max(i.width for i in ims); h = max(i.height for i in ims)
rows = (len(ims) + cols - 1) // cols
o = Image.new('RGB', (w * cols, h * rows), 'white')
for k, im in enumerate(ims):
    o.paste(im, ((k % cols) * w, (k // cols) * h))
o.save(out); print(o.size)
