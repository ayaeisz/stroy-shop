"""Download catalogue images, trying alternate sources without disabling TLS."""
import json
from pathlib import Path
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'app' / 'static' / 'photos'
SOURCES = json.loads((ROOT / 'app' / 'photo_sources.json').read_text(encoding='utf-8'))
EXTENSIONS = ('jpg', 'png', 'webp', 'gif')


def image_extension(data):
    if data.startswith(b'\xff\xd8\xff'): return 'jpg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'): return 'png'
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP': return 'webp'
    if data.startswith((b'GIF87a', b'GIF89a')): return 'gif'
    raise ValueError('Not a supported image')


def download(item):
    key, source = item
    for ext in EXTENSIONS:
        cached = DEST / (key + '.' + ext)
        if cached.is_file():
            try:
                with cached.open('rb') as f:
                    if image_extension(f.read(16)) == ext:
                        return key, True, 'cached'
            except (OSError, ValueError):
                pass
    errors = []
    for index, candidate in enumerate([source, *source.get('alternatives', [])], 1):
        try:
            req = Request(candidate['url'], headers={
                'User-Agent': 'Mozilla/5.0', 'Accept': 'image/*',
                'Referer': candidate['source']})
            with urlopen(req, timeout=12) as response:
                data = response.read(15_000_001)
            if len(data) > 15_000_000:
                raise ValueError('Image too large')
            ext = image_extension(data)
            target = DEST / (key + '.' + ext)
            temp = target.with_suffix('.tmp')
            temp.write_bytes(data)
            temp.replace(target)
            return key, True, f'downloaded (source {index})'
        except Exception as exc:
            errors.append(f'source {index}: {exc}')
    return key, False, '; '.join(errors)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(download, SOURCES.items()))
    for key, success, message in results:
        print(f'{key}: {message}')
    count = sum(ok for _, ok, _ in results)
    print(f'Local images: {count}/{len(results)}')
    if count == len(results):
        (DEST / '.attempted').touch()
        print('All images are cached.')
    else:
        (DEST / '.attempted').unlink(missing_ok=True)
        print('Missing: ' + ', '.join(key for key, ok, _ in results if not ok))
        print('Run download_photos.bat again to retry missing images only.')


if __name__ == '__main__':
    main()
