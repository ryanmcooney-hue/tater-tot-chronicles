"""Build small, uncropped reading previews; never overwrite publication originals."""
from pathlib import Path
import json, re
from PIL import Image

root = Path(__file__).resolve().parents[1]
data = json.loads(re.search(r'const DATA=(\{.*?\});let n=', (root/'issue.html').read_text(encoding='utf-8')).group(1))
publications = list(data.values()) + json.loads((root/'data/recaps.json').read_text())
(root/'assets/thumbnails').mkdir(exist_ok=True)
sizes = {}
for x in publications:
    with Image.open(root/x['image']) as original:
        sizes[x['image']] = dict(width=original.width, height=original.height)
        thumbnail = original.copy()
        thumbnail.thumbnail((640,640),Image.Resampling.LANCZOS)
        thumbnail.save(root/x['thumbnail'],'WEBP',quality=82,method=6)
        sizes[x['thumbnail']] = dict(width=thumbnail.width, height=thumbnail.height)
(root/'data/publication-images.json').write_text(json.dumps(sizes,indent=2)+'\n')
print(f'Built {len(publications)} uncropped thumbnails.')
