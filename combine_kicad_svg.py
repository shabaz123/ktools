#!/usr/bin/env python3
"""Combine aligned KiCad SVG exports into a monochrome assembly drawing."""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

SVG = 'http://www.w3.org/2000/svg'
INK = 'http://www.inkscape.org/namespaces/inkscape'
ET.register_namespace('', SVG)
ET.register_namespace('inkscape', INK)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
LAYERS = [
    ('F_Cu', '#e5e5e5'),
    ('F_Mask', '#b5b5b5'),
    ('F_Paste', '#cccccc'),
    ('Edge_Cuts', '#666666'),
    ('F_Silkscreen', '#000000'),
]

def recolor(node, color, layer):
    for el in node.iter():
        style = dict(part.split(':', 1) for part in el.get('style', '').split(';') if ':' in part)
        style = {k.strip(): v.strip() for k, v in style.items()}
        for key in ('fill', 'stroke'):
            if key in style and style[key] != 'none':
                style[key] = color
            if key in el.attrib and el.get(key) != 'none':
                el.set(key, color)
        for key in ('fill-opacity', 'stroke-opacity', 'opacity'):
            if key in style: style[key] = '1'
            if key in el.attrib: el.set(key, '1')
        if layer == 'Edge_Cuts' and 'stroke-width' in style:
            style['stroke-width'] = '0.15'
        if style: el.set('style', ';'.join(f'{k}:{v}' for k,v in style.items()))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('prefix', help='Input path prefix, e.g. pico-mainboard')
    p.add_argument('-o', '--output', type=Path)
    p.add_argument('--crop', nargs=4, type=float, metavar=('X','Y','WIDTH','HEIGHT'), help='Optional viewBox crop in KiCad mm coordinates')
    args = p.parse_args()
    root = None
    for layer, color in LAYERS:
        src = ET.parse(f'{args.prefix}-{layer}.svg').getroot()
        geometry = tuple(src.get(k) for k in ('viewBox','width','height'))
        if root is None:
            original = geometry
            root = ET.Element(f'{{{SVG}}}svg', {k:src.get(k) for k in ('viewBox','width','height')})
        elif geometry != original:
            raise ValueError(f'{layer}: SVG dimensions differ; export all layers with identical settings')
        group = ET.SubElement(root, f'{{{SVG}}}g', {'id':layer, f'{{{INK}}}groupmode':'layer', f'{{{INK}}}label':layer})
        for child in src:
            if child.tag in (f'{{{SVG}}}title', f'{{{SVG}}}desc'): continue
            recolor(child, color, layer)
            group.append(child)
    if args.crop:
        x,y,w,h = args.crop
        if w <= 0 or h <= 0: p.error('Crop dimensions must be positive')
        root.set('viewBox', f'{x:g} {y:g} {w:g} {h:g}')
        root.set('width', f'{w:g}mm'); root.set('height', f'{h:g}mm')
    out = args.output or Path(f'{args.prefix}-assembly.svg')
    ET.ElementTree(root).write(out, encoding='utf-8', xml_declaration=True)
    print(out)

if __name__ == '__main__': main()
