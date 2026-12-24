"""Re-qualify repaired exact-product artwork without loading video or audio."""
from image_decode_qa import decode_primary_images
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json, os, shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
receipt = json.loads((ROOT / 'data/party-media-receipt.json').read_text(encoding='utf-8'))
repairs = receipt['imageRepairs']
platformer_repairs = json.loads((ROOT / 'data/platformers-image-repair-receipt.json').read_text(encoding='utf-8'))['imageRepairs']
assert not (set(repairs) & set(platformer_repairs)), 'Duplicate artwork receipts'
repairs = {**repairs, **platformer_repairs}
catalog = json.loads((ROOT / 'data/catalog.json').read_text(encoding='utf-8'))
games = {g['id']: g for g in catalog['items']}
assert repairs, 'No repaired artwork receipts'
rows = []
for ident, proof in repairs.items():
    game = games[ident]
    assert game['primaryUrl'] == proof['sourceUrl'], ident
    assert game['image'] == proof['image'], ident
    assert any(t.get('poster') == proof['image'] for t in game.get('trailers', [])), ident
    assert game['image'] != proof['previousImage'], ident
    rows.append({'id': ident, 'image': proof['image']})
    if ident in platformer_repairs:
        # This receipt has two curated gallery references to the replaced hero.
        # Check the exact indexed references and decode both unique transforms.
        assert len(proof['urls']) == 3 and proof['urls'][0]['current'] == proof['image'], ident
        for index, url_proof in zip((0, 7), proof['urls'][1:]):
            screenshot = game['screenshots'][index]
            assert screenshot['sourceUrl'] == proof['sourceUrl'], ident
            assert screenshot['src'] == screenshot['thumbnail'] == url_proof['current'], ident
            assert screenshot['src'] != url_proof['previous'], ident
            rows.append({'id': f'{ident}:gallery-{index}', 'image': url_proof['current']})

class ImageOnlyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b'<!doctype html><title>Image-only provider decode fixture</title>'
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

with ThreadingHTTPServer(('127.0.0.1', 0), ImageOnlyHandler) as server:
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('google-chrome') or shutil.which('chromium'),
                headless=True, args=['--no-sandbox'])
            try:
                page = browser.new_page()
                page.goto(f'http://127.0.0.1:{server.server_port}/', wait_until='domcontentloaded')
                images = decode_primary_images(page, rows, timeout_ms=25000)
                print(json.dumps({'images': images, 'mediaScope': 'artwork only; no trailer or audio requests'}, indent=2))
                assert len(images) == len(rows) and all(i['ok'] for i in images), 'Repaired primary artwork did not decode'
            finally:
                browser.close()
    finally:
        server.shutdown()
        thread.join()
