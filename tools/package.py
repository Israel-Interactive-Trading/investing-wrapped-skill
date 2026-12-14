"""Build the files clients download: investing-wrapped.zip (Claude, ChatGPT), the same archive
as investing-wrapped.skill, and SHA256SUMS.txt so anyone can check a download.

    python3 tools/package.py            # writes dist/
"""
import hashlib, json, os, re, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, 'skills', 'investing-wrapped')
DIST = os.path.join(ROOT, 'dist')
SKIP = ('__pycache__', '.DS_Store', '.pyc')

def check_frontmatter():
    head = open(os.path.join(SKILL, 'SKILL.md'), encoding='utf-8').read().split('---')[1]
    name = re.search(r'^name:\s*(\S+)', head, re.M).group(1); desc = re.search(r'^description:\s*(.+)$', head, re.M).group(1)
    assert name == 'investing-wrapped', name
    assert len(desc) <= 1024 and '<' not in desc and '>' not in desc, 'description must be under 1024 characters, no angle brackets'

def build():
    check_frontmatter(); os.makedirs(DIST, exist_ok=True)
    z = os.path.join(DIST, 'investing-wrapped.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for base, dirs, files in os.walk(SKILL):
            dirs[:] = sorted(d for d in dirs if d not in SKIP)
            for f in sorted(files):
                if f.endswith(SKIP) or f in SKIP: continue
                p = os.path.join(base, f); arc = os.path.join('investing-wrapped', os.path.relpath(p, SKILL))
                zi = zipfile.ZipInfo(arc, date_time=(2026, 12, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                with open(p, 'rb') as fh: zf.writestr(zi, fh.read())
    s = os.path.join(DIST, 'investing-wrapped.skill')
    with open(z, 'rb') as a, open(s, 'wb') as b: b.write(a.read())
    sums = []
    for f in ('investing-wrapped.zip', 'investing-wrapped.skill'):
        h = hashlib.sha256(open(os.path.join(DIST, f), 'rb').read()).hexdigest(); sums.append(f'{h}  {f}')
    open(os.path.join(DIST, 'SHA256SUMS.txt'), 'w').write('\n'.join(sums) + '\n')
    print(json.dumps(dict(zip=z, bytes=os.path.getsize(z), sha256=sums), indent=1))

if __name__ == '__main__':
    build()
