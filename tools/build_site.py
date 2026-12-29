"""Build a standalone, bilingual GitHub Pages entry point using only Python 3.9+."""
from pathlib import Path
import json
from base64 import b64encode

root = Path(__file__).resolve().parents[1]
src = root / 'site'


def read(path):
    return path.read_text(encoding='utf-8')


def js(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def studio_labs():
    """Bundle the Studio player without its editor UI or a second copy of media."""
    web = root / 'studio/web'

    def source(name):
        return read(web / (name + '.js'))

    # Only the field descriptions are shared with the editor's UI.
    author = source('author')
    guidance = author[author.index('function guidance('):author.index('function mediaField(')]
    shared = [
        'const readerCSS=' + js(read(web / 'reader.css')),
        'const labCSS=' + js(read(web / 'lab.css')),
        guidance,
        *(source(name) for name in (
            'base', 'research', 'presets', 'validate', 'lab', 'research-player',
            'package', 'skills', 'catalog', 'situations', 'audit')),
    ]
    return (read(src / 'studio-labs.js')
            .replace('/* STUDIO_SHARED */', '\n'.join(shared))
            .replace('/* STUDIO_RUNTIME */', source('runtime')))


def build():
    registry = json.loads(read(root / 'catalog/content-types.json'))
    en = json.loads(read(src / 'catalog-en.json'))
    families = []
    for cl in registry['classes']:
        for f in cl['families']:
            # Decision Lab hosts the original topic. Studio-native formats use a separate player.
            f = {**f, 'types': [i for i in f['types'] if i.get('player') != 'studio']}
            key = f['id']
            titles = en[key]
            if len(titles) != len(f['types']) + 1:
                raise ValueError(key)
            items = [{'id': t['id'], 'names': [t['name'], titles[int(t['id'][len(key):])]]} for t in f['types']]
            families.append({'code': key, 'names': [f['name'], titles[0]], 'items': items})
    schemas = {f.name:read(f) for f in sorted((src/'schemas').glob('*.xsd'))}
    script = 'const schemas=' + js(schemas) + '\nconst families=' + js(families) + '\n'
    native = {t['id']: t['name'] for c in registry['classes'] for f in c['families']
              for t in f['types'] if t.get('player') == 'studio'}
    family = {t['id']: f['id'] for c in registry['classes'] for f in c['families']
              for t in f['types']}
    items = json.loads(read(root/'studio/web/items.json'))
    extra = [dict(row, family=family[row['code']]) for row in items if row['code'] in native]
    if ({row['code']: row['names'][0] for row in extra} != native
            or len(set(row['id'] for row in items)) != len(family) or len(items) != len(family)):
        raise ValueError('Studio entries do not match the catalogue')
    script += 'const studioNative=' + js(extra) + '\n'
    media = {
        kind: [f'data:{mime};base64,' + b64encode((src / 'media' / (lang + suffix)).read_bytes()).decode('ascii')
               for lang in ('uk', 'en')]
        for kind, suffix, mime in [('audio', '.opus', 'audio/ogg'), ('video', '.webm', 'video/webm')]
    }
    script += 'const clipAssets=' + js(media) + '\n'
    script += 'const spec=' + js(json.loads(read(src / 'spec.json'))) + '\n'
    profiles = json.loads(read(src/'author.json'))
    profiles.update(json.loads(read(src/'content-batch2-author.json')))
    profiles.update(json.loads(read(src/'content-batch3-author.json')))
    profiles.update(json.loads(read(src/'content-final-author.json')))
    script += 'const authorProfiles=' + js(profiles) + '\n'
    script += 'const authorCheck=' + js(read(src/'author.py')) + '\n'
    script += 'const verifySource=' + js(read(src / 'verify.py')) + '\n'
    script += 'const buildSource=' + js(read(src / 'rebuild.cjs')) + '\n'
    script += '\n'.join(read(src / (name+'.js')) for name in ['model', 'engine', 'activities', 'practice', 'advanced', 'studio', 'starter', 'content-batch2', 'content-batch2-meta', 'content-batch3-media', 'content-batch3-reading', 'content-batch3-meta', 'content-final-visual', 'content-final-response', 'content-final-sim', 'content-final-project', 'content-final-group', 'content-final-meta', 'metadata', 'export'])
    script += '\n' + studio_labs() + '\n' + read(src / 'shell.js')
    if '</script' in script.lower():
        raise ValueError('Unescaped script end tag')
    return """<!doctype html>
<html lang="uk"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="ContentCreator — інтерактивні вправи з вибору моделей, програмування та досліджень. Interactive activities for decision making, coding and research.">
<title>ContentCreator · Decision Lab</title>
<style id="theme">""" + read(src/'style.css') + """</style>
</head><body>
<a class="skip" id="skip" href="#main">До змісту</a>
<header><div class="bar"><a class="logo" href="#home"><svg viewBox="0 0 36 36" aria-hidden="true"><path d="M1 23 18 15 35 23 18 32Z" fill="#172249"/><path d="M1 17 18 9 35 17 18 26Z" fill="#a7baff"/><path d="M1 11 18 3 35 11 18 20Z" fill="#304be0"/></svg>ContentCreator</a><nav id="nav"></nav><div class="langs"><button data-lang="uk" lang="uk" aria-label="Українська">UK</button><button data-lang="en" lang="en" aria-label="English">EN</button></div></div></header>
<div class="wrap"><main id="main" tabindex="-1"></main><footer id="footer"></footer></div>
<noscript>Для демонстрацій увімкніть JavaScript. Enable JavaScript for the demonstrations.</noscript>
<script>
""" + script + """
</script></body></html>
"""


if __name__ == '__main__':
    target = root / 'index.html'
    target.write_text(build(), encoding='utf-8')
    print('Built', target.name, target.stat().st_size, 'bytes')

