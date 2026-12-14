"""Check dataset hashes, paired labels, normalized OBB geometry, and source mapping."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--decode-images', action='store_true', help='Requires Pillow')
    parser.add_argument('--strict-geometry', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / 'dataset_manifest.json').read_text(encoding='utf-8'))
    for item in manifest['files']:
        assert sha(root / item['file']) == item['sha256'], item['file']
    if args.decode_images:
        from PIL import Image
    result = {'verified_data_files': len(manifest['files']), 'splits': {}}
    hashes = {}
    geometry_warnings = []
    for split in ['train', 'val', 'test']:
        images = sorted((root / 'images' / split).glob('*.jpg'))
        labels = sorted((root / 'labels' / split).glob('*.txt'))
        counts = Counter()
        hashes[split] = {sha(p) for p in images}
        if args.decode_images:
            for image in images:
                with Image.open(image) as im:
                    im.verify()
        if split == 'test':
            assert not labels, 'The source test split has no annotations'
        else:
            assert {p.stem for p in images} == {p.stem for p in labels}, split
            assert {p.stem for p in (root / 'raw_annotations' / split).glob('*.txt')} == {p.stem for p in images}
            assert {p.stem for p in (root / 'xml' / split).glob('*.xml')} == {p.stem for p in images}
            for label in labels:
                for line_number, line in enumerate(label.read_text(encoding='utf-8-sig').splitlines(), 1):
                    if not line.strip():
                        continue
                    fields = line.split()
                    assert len(fields) == 9, label.name
                    cls = int(fields[0])
                    points = [float(value) for value in fields[1:]]
                    assert cls in range(3), label.name
                    assert all(math.isfinite(v) and 0 <= v <= 1 for v in points), label.name
                    corners = list(zip(points[::2], points[1::2]))
                    area = abs(sum(corners[i][0]*corners[(i+1)%4][1]
                                   - corners[(i+1)%4][0]*corners[i][1] for i in range(4))) / 2
                    if area == 0:
                        geometry_warnings.append({'file': label.relative_to(root).as_posix(),
                                                  'line': line_number, 'class_id': cls,
                                                  'issue': 'zero-area quadrilateral'})
                    counts[cls] += 1
                annotation = ET.parse(root / 'xml' / split / (label.stem + '.xml')).getroot()
                assert ':' not in annotation.findtext('path', ''), label.name
        result['splits'][split] = {'images': len(images), 'labels': len(labels),
                                   'instances': dict(sorted(counts.items()))}
    result['exact_image_overlap'] = {a+'_'+b: len(hashes[a] & hashes[b])
                                     for a,b in [('train','val'),('train','test'),('val','test')]}
    rows = list(csv.DictReader((root / 'image_source_map.csv').open(encoding='utf-8')))
    assert len(rows) == sum(v['images'] for v in result['splits'].values())
    for row in rows:
        assert sha(root / row['image']) == row['sha256']
        assert Path(row['image']).parts[1] == row['source_split']
    result['source_mapping_rows'] = len(rows)
    result['images_decoded'] = args.decode_images
    result['integrity_and_format_passed'] = True
    result['geometry_warnings'] = geometry_warnings
    result['status'] = 'passed_with_geometry_warning' if geometry_warnings else 'passed'
    (root / 'dataset_audit.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))
    if args.strict_geometry and geometry_warnings:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
