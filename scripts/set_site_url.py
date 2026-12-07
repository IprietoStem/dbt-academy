"""Set canonical URL for this ephemeral build only."""
import json
import os
from pathlib import Path
from urllib.parse import urlparse
url = os.environ.get('SITE_URL', '').rstrip('/')
if url:
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not parsed.netloc:
        raise SystemExit('Expected an HTTPS Pages URL')
    path = Path('zensical.toml')
    text = path.read_text(encoding='utf-8')
    if '\nsite_url =' in text:
        raise SystemExit('site_url already configured; remove the injection step')
    path.write_text(text.replace('[project]\n', '[project]\nsite_url = ' + json.dumps(url + '/') + '\n', 1), encoding='utf-8')
