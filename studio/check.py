"""Check generated files against the pending inventory and lesson timeline."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np
from audio import measure, silence, SR
from proof import draw
from rig import read, sheet


def inventory():
    expected = {}
    with ZipFile('docs/matrix/GapGiay-Matrix-100-TaiSan.xlsx') as z:
        strings = [''.join(s.itertext()) for s in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        for i in (3, 4):
            rows = ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('.//{*}row')
            for row in rows[3:]:
                values = [strings[int(c.findtext('{*}v'))] if c.get('t') == 's'
                          else c.findtext('{*}v') for c in row]
                if '01–20' in values and 'Cần làm' in values:
                    assert values[0] not in expected
                    expected[values[0]] = values[1] if i == 4 else values[2]
    return expected


def distances(p):
    return np.linalg.norm(p[:, None] - p[None, :], axis=-1)


def check_lesson(row):
    i = row['id']
    duration = row['seconds']
    assert 50 <= duration < 60
    for code in ('AM', 'VO'):
        path = Path(f'out/kit/{i:03}/{code}-{i:03}.flac')
        wave = np.frombuffer(subprocess.check_output(
            ['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-']), dtype='<f4')
        assert len(wave) == duration * SR and np.isfinite(wave).all() and wave.std() > 0
        if code == 'AM':
            loud, peak = measure(path)
            assert (loud, peak) == (row['LUFS'], row['dBTP'])
            assert -15 <= loud <= -13 and peak <= -1 and silence(wave) <= .30
    steps = read(i, 'GP')['steps']
    segments = read(i, 'TY')['segments']
    overlay = read(i, 'HD')
    assert overlay['duration'] == duration
    for step, seg, guide in zip(steps, segments, overlay['guides'], strict=True):
        for key in ('cue', 'op', 'start', 'stop'):
            assert step[key] == seg[key] == guide[key]
        assert [step['pick'], step['place']] == guide['arrow'][::2]
        keys = np.asarray(seg['keys'])
        assert 0 <= step['start'] == keys[0, 0] < keys[-1, 0] == step['stop'] <= duration
        assert np.isfinite(keys).all() and np.all(np.diff(keys[:, 0]) > 0)
        assert np.allclose(keys[0, 1:3], step['pick'])
        assert np.all((keys[:, 4] >= 0) & (keys[:, 4] <= 1))
    reference = None
    for key in segments[0]['keys']:
        panels = [distances(p) for p in sheet(i, steps[0], np.array(key[1:4]))]
        if reference is None:
            reference = panels
        for before, after in zip(reference, panels, strict=True):
            np.testing.assert_allclose(before, after, atol=.001)
    for phase in (0, .5, 1):
        draw(i, 200, phase)
    return len(steps)


def main():
    expected = inventory()
    files = sorted(p for p in Path('out/kit').rglob('*') if p.is_file())
    ids = {p.stem for p in files}
    assert len(files) == len(ids) == len(expected) == 139 and ids == expected.keys(), ids ^ expected.keys()
    rows = json.loads(Path('out/audio.json').read_text())
    assert [r['id'] for r in rows] == list(range(1, 21))
    print('Segments', sum(check_lesson(r) for r in rows))
    with open('out/index.csv', 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ID', 'Chủ đề / dùng chung', 'Tệp', 'QA', 'Bytes', 'SHA256'])
        for path in files:
            data = path.read_bytes()
            assert data
            qa = 'Đã giải mã và kiểm tra thời lượng'
            if path.suffix == '.json':
                assert json.loads(data)
                qa = 'Bản dựng thử • cần kiểm tra trong cảnh'
            elif path.stem.startswith('AM'):
                qa = 'Đã đo LUFS, true peak và khoảng lặng'
            writer.writerow([path.stem, expected[path.stem], str(path.relative_to('out')),
                             qa, len(data), hashlib.sha256(data).hexdigest()])
    for k in rows[0]:
        values = [r[k] for r in rows]
        print(k, min(values), max(values), sum(values))


if __name__ == '__main__':
    main()
