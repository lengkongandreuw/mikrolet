"""Generate the fictional MIKROLET brand logos with GPT Images (OpenAI Images API).

Needs OPENAI_API_KEY in the environment; the key is never printed or stored.
  python Tools/Generate-Brand-Logos.py            # all brands
  python Tools/Generate-Brand-Logos.py ENKAY      # one brand
Output: SourceAssets/Brands/<BRAND>.png (transparent, 1024 px) + brands-api-prompts.json
"""
import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'SourceAssets/Brands'
MODEL = 'gpt-image-1'

STYLE = ('Flat vector emblem for a cosy miniature-diorama driving game set in a tropical Indonesian town. '
         'Bold simple silhouette, thick clean outlines, at most three flat colours from this palette: '
         'navy #23344A, cream #F2E6C8, mint #7FCFB4, tomato red #E0563F, mustard #E8B04A. '
         'Must stay readable when printed 3 cm wide on a toy car. Centered, generous padding, transparent background. '
         'Completely original symbol and lettering: do not copy or resemble the logo, emblem shape, colours or '
         'typography of any real company. No mockup, no car, no extra text, no watermark.')

BRANDS = {
    'SUZOOKI': {
        'role': 'vehicle maker (the player\'s mikrolet)',
        'prompt': 'Automotive maker badge for the fictional brand "SUZOOKI". A friendly rounded shield or oval badge '
                  'with a stylised smiling minivan front seen head-on, and the word SUZOOKI in chunky rounded capitals '
                  'underneath. Retro 1980s workshop feel.',
    },
    'ENKAY': {
        'role': 'wheels and rims',
        'prompt': 'Wheel and rim brand logo for the fictional brand "ENKAY". A circular mark built from a five-spoke rim '
                  'shape, with the word ENKAY in wide italic sporty capitals beside or below it.',
    },
    'MUGENG': {
        'role': 'bumpers and body kits',
        'prompt': 'Body-kit and bumper brand logo for the fictional brand "MUGENG". A playful angular wing or arrow '
                  'emblem suggesting speed, with the word MUGENG in heavy condensed capitals. Tuner-shop sticker style.',
    },
}


def generate(name, spec):
    key = os.environ.get('OPENAI_API_KEY')
    if not key:
        sys.exit('OPENAI_API_KEY is not set')
    body = json.dumps({'model': MODEL, 'prompt': spec['prompt'] + ' ' + STYLE, 'size': '1024x1024',
                       'background': 'transparent', 'output_format': 'png', 'quality': 'high', 'n': 1}).encode()
    request = urllib.request.Request('https://api.openai.com/v1/images/generations', data=body,
                                     headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f'{name}: HTTP {error.code} {error.read().decode(errors="replace")[:400]}')
    (OUT / f'{name}.png').write_bytes(base64.b64decode(data['data'][0]['b64_json']))
    print('saved', name, flush=True)


OUT.mkdir(parents=True, exist_ok=True)
wanted = sys.argv[1:] or list(BRANDS)
for brand in wanted:
    generate(brand, BRANDS[brand])
(OUT / 'brands-api-prompts.json').write_text(json.dumps({'model': MODEL, 'style': STYLE, 'brands': BRANDS}, indent=2), encoding='utf-8')
