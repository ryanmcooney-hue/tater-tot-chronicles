"""Permanent PACIFIC master: original Issue 1 `stst box.png`, 550 x 316.

Render clean geometry and native font text directly at 3300 x 1896; no raster
template, image generation, SVG, textures, gradients or logos are used.
Only Issue 22 is supplied here. Future issues may be passed as a JSON object
with issue, weekly, season and through_game keys after design approval.
Run: python tools/render_pacific_stat_box.py [--data approved-values.json]
"""
from pathlib import Path
import argparse
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, DPI, SCALE = 3300, 1896, 600, 6
NAVY, WHITE, DIVIDER = '#00203e', '#ffffff', '#9ca8b3'
FONT_PATH = Path('C:/Windows/Fonts/impact.ttf')
EDGES = [4, 42, 82, 119, 157, 194, 229, 264, 301, 336, 371, 406, 441, 476, 510, 546]
LABELS = ['G', 'AB', 'R', 'H', '2B', '3B', 'HR', 'RBI', 'BB', 'SO', 'SB', 'AVG', 'OBP', 'SLG', 'OPS']
ISSUE_22 = {
    'issue': 22,
    'weekly': ['6','23','2','3','1','0','1','3','1','8','0','.130','.200','.304','.504'],
    'season': ['31','112','11','24','5','0','3','16','10','41','7','.214','.302','.339','.641'],
    'through_game': 31,
}

def render(data, output):
    image = Image.new('RGB', (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(image)
    fonts = {key: ImageFont.truetype(str(FONT_PATH), size * SCALE)
             for key, size in [('title',25), ('label',14), ('value',20), ('subtitle',12)]}
    fonts['value'] = ImageFont.truetype('C:/Windows/Fonts/HATTEN.TTF',23*SCALE)

    def box(x0,y0,x1,y1,fill):
        draw.rectangle((x0*SCALE,y0*SCALE,x1*SCALE-1,y1*SCALE-1),fill=fill)

    def centered(s, x, y, font, fill):
        b = font.getbbox(s)
        draw.text((x*SCALE-(b[0]+b[2])/2,y*SCALE-(b[1]+b[3])/2),s,font=font,fill=fill)

    # Exact original panel extents and internal bands, scaled by six.
    panels = [(0,156,4,39,72,152,data['weekly']),
              (163,316,167,200,232,312,data['season'])]
    for index,(top,bottom,header_top,header_bottom,values_top,values_bottom,values) in enumerate(panels):
        assert len(values)==len(LABELS), 'Exactly 15 supplied values are required.'
        draw.rounded_rectangle((0,top*SCALE,WIDTH-1,bottom*SCALE-1),radius=5*SCALE,fill=NAVY)
        draw.rounded_rectangle((2*SCALE,(top+2)*SCALE,WIDTH-2*SCALE-1,(bottom-2)*SCALE-1),radius=3*SCALE,fill=WHITE)
        draw.rounded_rectangle((3*SCALE,(top+3)*SCALE,WIDTH-3*SCALE-1,(bottom-3)*SCALE-1),radius=2*SCALE,fill=NAVY)
        box(4,header_top,546,values_top,NAVY)
        box(4,values_top,546,values_bottom,WHITE)
        # Empty team and sponsor areas. No logos, labels or placeholder symbols.
        box(4,header_top,86,header_bottom,WHITE)
        box(464,header_top,546,header_bottom,WHITE)
        if index==0:
            centered('THIS WEEK',280,(header_top+header_bottom)/2,fonts['title'],WHITE)
        else:
            title='SEASON TOTALS'
            subtitle=f"(Through Game {data['through_game']})"
            a=fonts['title'].getbbox(title); b=fonts['subtitle'].getbbox(subtitle)
            tw=a[2]-a[0]; sw=b[2]-b[0]; gap=6*SCALE
            left=275*SCALE-(tw+gap+sw)/2
            cy=(header_top+header_bottom)/2
            centered(title,(left+tw/2)/SCALE,cy,fonts['title'],WHITE)
            centered(subtitle,(left+tw+gap+sw/2)/SCALE,cy+1,fonts['subtitle'],WHITE)
        draw.line((4*SCALE,header_bottom*SCALE,546*SCALE,header_bottom*SCALE),fill=DIVIDER,width=3)
        draw.line((4*SCALE,values_top*SCALE,546*SCALE,values_top*SCALE),fill=DIVIDER,width=3)
        for edge in EDGES[1:-1]:
            draw.line((edge*SCALE,header_bottom*SCALE,edge*SCALE,values_bottom*SCALE),fill=DIVIDER,width=3)
        for l,r,label,value in zip(EDGES,EDGES[1:],LABELS,values):
            centered(label,(l+r)/2,(header_bottom+values_top)/2,fonts['label'],WHITE)
            value=str(value)
            b=fonts['value'].getbbox(value)
            assert b[2]-b[0] < (r-l)*SCALE-8, f'Text would clip: {value}'
            centered(value,(l+r)/2,(values_top+values_bottom)/2-5,fonts['value'],'#000000')
    output.parent.mkdir(parents=True,exist_ok=True)
    image.save(output,format='PNG',dpi=(DPI,DPI),compress_level=9)
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    data=json.loads(args.data.read_text(encoding='utf-8')) if args.data else ISSUE_22
    output=args.output or ROOT/'exports/PACIFIC-Original-Master'/f"PACIFIC-Issue-{data['issue']}-Stat-Box.png"
    print(render(data,output))
