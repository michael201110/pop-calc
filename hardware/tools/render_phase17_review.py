"""Render the four existing native KiCad copper SVG plots as a review contact sheet."""
from pathlib import Path
import pymupdf
import json
from PIL import Image,ImageDraw

V=Path(__file__).resolve().parents[1]/'rev1/phase17'
layers=json.loads((V/'copper-audit.json').read_text())['planes']
paths=[V/'main-support-routing.svg',*[V/'planes'/('popcalc-'+item['layer'].replace('.','_')+'.svg') for item in layers]]
contact=Image.new('RGB',(1240,1380),'#dddddd')
for i,path in enumerate(paths):
    document=pymupdf.open(path);pix=document[0].get_pixmap(matrix=pymupdf.Matrix(3,3),alpha=False)
    image=Image.frombytes('RGB',[pix.width,pix.height],pix.samples);image.thumbnail((600,650))
    canvas=Image.new('RGB',(620,690),'white');canvas.paste(image,((620-image.width)//2,30))
    ImageDraw.Draw(canvas).text((12,8),path.stem,fill='black')
    contact.paste(canvas,((i%2)*620,(i//2)*690))
contact.save(V/'routing-review.png')
print('Rendered',len(paths),'current native copper plots; this is not an electrical simulation')
