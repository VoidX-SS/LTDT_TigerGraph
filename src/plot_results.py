"""Generate report PNGs from a Q4 JSON and a local benchmark CSV (requires Pillow)."""
import argparse
import csv
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from check_savanna import extract_flow_matrix
from tg_client import result_items

ROOT = Path(__file__).resolve().parents[1]
DARK = '#182637'
MUTED = '#506174'


def font(size):
    try:
        return ImageFont.truetype('arial.ttf', size)
    except OSError:
        return ImageFont.load_default(size=size)


def heatmap(path, output):
    items = result_items(json.loads(path.read_text(encoding='utf-8-sig')))
    fields = next(item for item in items if 'dept_flow_matrix' in item or 'flows' in item)
    values = extract_flow_matrix(fields)
    sides = 42
    cell = 17
    left, top = 124, 122
    maximum = max(values.values())
    colors = ((244, 247, 251), (16, 68, 128))

    def shade(count):
        fraction = math.log1p(count) / math.log1p(maximum)
        return tuple(round(a + (b - a) * fraction) for a, b in zip(*colors))

    image = Image.new('RGB', (1030, 910), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((55, 30), 'Luồng liên hệ giữa 42 phòng ban', font=font(31), fill=DARK)
    draw.text((55, 72), 'Mỗi ô đếm số cặp gửi có hướng trên dữ liệu email-Eu-core.', font=font(19), fill=MUTED)
    for src in range(sides):
        for dst in range(sides):
            x, y = left + dst * cell, top + src * cell
            draw.rectangle((x, y, x + cell - 1, y + cell - 1), fill=shade(values.get((src, dst), 0)))
    for index in [*range(0, sides, 5), 41]:
        draw.text((left - 10, top + (index + 0.5) * cell), str(index), anchor='rm', font=font(15), fill=DARK)
        draw.text((left + (index + 0.5) * cell, top + sides * cell + 8), str(index),
                  anchor='mt', font=font(15), fill=DARK)
    draw.text((left, top - 27), 'Hàng = phòng gửi', font=font(16), fill=MUTED)
    draw.text((left + sides * cell / 2, 875), 'Cột = phòng nhận', anchor='mt', font=font(17), fill=DARK)
    bar_x = left + sides * cell + 33
    for offset in range(300):
        count = math.expm1(math.log1p(maximum) * (1 - offset / 299))
        draw.line((bar_x, top + offset, bar_x + 19, top + offset), fill=shade(count))
    for count in [0, 10, 100, maximum]:
        offset = 299 * (1 - math.log1p(count) / math.log1p(maximum))
        draw.text((bar_x + 27, top + offset), str(count), anchor='lm', font=font(15), fill=DARK)
    draw.text((bar_x, top + 320), 'Thang log', font=font(15), fill=MUTED)
    image.save(output)


def latency(path, output):
    with path.open(encoding='utf-8-sig', newline='') as file:
        data = list(csv.DictReader(file))
    scopes = {(row['dataset'], row['source']) for row in data}
    if len(scopes) != 1:
        raise ValueError('A latency chart requires one dataset and one source PID.')
    dataset, source = scopes.pop()
    hops = sorted({int(row['hops']) for row in data})
    values = {(row['engine'], int(row['hops'])): float(row['median_ms']) for row in data}
    series = [('python', 'Python', '#2163a4'), ('sqlite_indexed', 'SQLite có chỉ mục', '#0b7f6e'),
              ('sqlite_scan', 'SQLite không chỉ mục', '#a65c19')]
    # Readable axis for multiple orders of magnitude and zero-rounded samples.
    transformed = {key: math.log10(1 + value * 1000) for key, value in values.items()}
    upper = max(1, math.ceil(max(transformed.values())))
    image = Image.new('RGB', (1050, 645), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((65, 30), 'Trung vị thời gian BFS cục bộ', font=font(31), fill=DARK)
    dataset_label = 'email-Eu-core' if dataset == 'real' else 'đồ thị mẫu'
    draw.text((65, 71), f'Dữ liệu {dataset_label} | PID nguồn {source} | ms, trục đứng log(1 + µs)',
              font=font(18), fill=MUTED)
    left, right, top, bottom = 122, 1002, 132, 516
    first_exponent = -3 if upper <= 2 else -2
    ticks = [0, *(10**exponent for exponent in range(first_exponent, upper - 2))]
    for value in ticks:
        y = bottom - (bottom - top) * math.log10(1 + value * 1000) / upper
        if y < top - 1:
            continue
        draw.line((left, y, right, y), fill='#d9e1ea', width=1)
        draw.text((left - 12, y), f'{value:g}'.replace('.', ','), anchor='rm', font=font(15), fill=DARK)
    for index, k in enumerate(hops):
        x = left + (index + 0.5) * (right - left) / len(hops)
        draw.text((x, bottom + 14), f'k = {k}', anchor='mt', font=font(17), fill=DARK)
    for index, (key, name, color) in enumerate(series):
        points = [
            (left + (i + 0.5) * (right - left) / len(hops),
             bottom - (bottom - top) * transformed[key, k] / upper)
            for i, k in enumerate(hops)
        ]
        if len(points) > 1:
            draw.line(points, fill=color, width=4)
        for x, y in points:
            draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=color)
        x = left + index * 280
        draw.line((x, 593, x + 29, 593), fill=color, width=4)
        draw.text((x + 39, 593), name, anchor='lm', font=font(17), fill=DARK)
    image.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--q4', type=Path)
    parser.add_argument('--benchmark', type=Path)
    parser.add_argument('--out', type=Path, default=ROOT / 'figures')
    args = parser.parse_args()
    if not (args.q4 or args.benchmark):
        parser.error('Pass --q4, --benchmark, or both.')
    args.out.mkdir(parents=True, exist_ok=True)
    if args.q4:
        heatmap(args.q4, args.out / 'department_flow_42.png')
    if args.benchmark:
        latency(args.benchmark, args.out / 'latency_comparison.png')


if __name__ == '__main__':
    main()
