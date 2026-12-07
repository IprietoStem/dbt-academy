"""Basic checks independent of Zensical; Python 3.11+."""
import re
import tomllib
from pathlib import Path
root = Path(__file__).resolve().parents[1]
docs = root / 'docs'
project = tomllib.loads((root / 'zensical.toml').read_text(encoding='utf-8'))['project']
def paths(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for item in node:
            yield from paths(item)
    elif isinstance(node, dict):
        for item in node.values():
            yield from paths(item)
errors = []
nav = list(paths(project['nav']))
for target in nav:
    if not (docs / target).is_file():
        errors.append(f'Missing navigation target: {target}')
for path in docs.rglob('*.md'):
    rel = path.relative_to(docs).as_posix()
    if rel not in nav:
        errors.append(f'Page not in navigation: {rel}')
    text = path.read_text(encoding='utf-8')
    if not text.startswith('# '):
        errors.append(f'Missing H1: {rel}')
    if len(re.findall(r'^\s*```', text, re.M)) % 2:
        errors.append(f'Unbalanced code fences: {rel}')
    prose = re.sub(r'^\s*```[^\n]*\n.*?^\s*```[^\n]*', '', text, flags=re.M | re.S)
    for link in re.findall(r'\]\(([^)\s]+)\)', prose):
        if '://' in link or link.startswith(('#','mailto:')):
            continue
        target = link.split('#')[0]
        if target and not (path.parent / target).exists():
            errors.append(f'Broken local link: {rel} -> {link}')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'OK: {len(nav)} navigation pages, local links and code fences checked.')
