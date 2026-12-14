"""Generate a machine-local Ultralytics dataset config without publishing local paths."""
import argparse
import json
import shutil
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='.runtime/dataset.yaml')
    parser.add_argument('--filter-degenerate', action='store_true',
                        help='Prepare a local training copy without zero-area OBBs')
    args = parser.parse_args()
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output
    output.parent.mkdir(parents=True, exist_ok=True)
    dataset_root = root
    removed = []
    if args.filter_degenerate:
        dataset_root = root / '.runtime/clean_dataset'
        for source in (root / 'images').rglob('*.jpg'):
            destination = dataset_root / source.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        for source in (root / 'labels').rglob('*.txt'):
            destination = dataset_root / source.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            kept = []
            for number, line in enumerate(source.read_text(encoding='utf-8').splitlines(), 1):
                fields = line.split()
                if not fields:
                    continue
                values = list(map(float, fields[1:]))
                points = list(zip(values[::2], values[1::2]))
                area = abs(sum(points[i][0]*points[(i+1)%4][1]
                               - points[(i+1)%4][0]*points[i][1] for i in range(4))) / 2
                if area == 0:
                    removed.append({'file': source.relative_to(root).as_posix(), 'line': number})
                else:
                    kept.append(line)
            destination.write_text('\n'.join(kept) + ('\n' if kept else ''), encoding='utf-8')
        (root / '.runtime/filter_report.json').write_text(json.dumps(removed, indent=2), encoding='utf-8')
    content = 'path: ' + json.dumps(dataset_root.as_posix(), ensure_ascii=False) + '\n'
    content += (root / 'data.yaml').read_text(encoding='utf-8')
    output.write_text(content, encoding='utf-8')
    print('Dataset configuration prepared. Default output: .runtime/dataset.yaml')
    if args.filter_degenerate:
        print('Zero-area annotations excluded from local training copy:', len(removed))


if __name__ == '__main__':
    main()
