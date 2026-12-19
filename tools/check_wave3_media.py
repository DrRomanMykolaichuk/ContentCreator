"""Exercise actual offline media, captions, prediction gate and mocked LMS resume."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
from check_site import BASE, MOCK

NAMES = ('audiolecture', 'videolecture', 'interactivevideo')

def click(page, code):
    page.locator(f'[data-do="{code}"]').click()

def captions(page, count):
    page.wait_for_function(
        "n=>document.querySelector('video').textTracks[0]?.cues?.length===n", arg=count
    )
    return page.locator('video').evaluate(
        'p=>[...p.textTracks[0].cues].map(x=>[x.startTime,x.endTime,x.text])'
    )

def ready(page, kind):
    page.wait_for_function(
        "kind=>{const p=document.querySelector(kind);return p?.duration>27&&p?.readyState>=2&&"
        "(kind==='audio'||p.videoWidth>0)}", arg=kind
    )

def correct(page):
    click(page, 'media-transferB')
    assert page.locator('.warn').count() and not page.locator('.finish').count()
    click(page, 'media-transfernone')
    assert page.locator('.finish').count()
    assert '/100' not in page.locator('.finish').inner_text()

def prediction(page):
    choice=page.locator('[data-do="p4-reveal"]')
    assert choice.is_disabled()
    click(page, 'media-predictB')
    assert not page.locator('[data-do="p4-clip"]').count()
    choice.click()
    assert page.locator('[data-do="p4-clip"]').count()
    click(page, 'p4-clip')
    assert [row[:2] for row in captions(page, 1)] == [[18,28]]

def run(browser, temp):
    net=[]
    ctx=browser.new_context(offline=True,accept_downloads=True,viewport={'width':360,'height':820})
    ctx.route('**/*',lambda route:(net.append(route.request.url),route.abort())
              if route.request.url.startswith(('http:','https:')) else route.continue_())
    for lang in ('uk','en'):
        separator='&' if '?' in BASE else '?'
        for name in NAMES:
            site=ctx.new_page(); site.set_default_timeout(12000)
            site.goto(BASE+separator+'lang='+lang+'#'+name)
            assert site.locator('html').get_attribute('lang')==lang
            files={}
            for fmt in ('html','scorm'):
                with site.expect_download() as download:
                    site.locator(f'[data-file="{fmt}"]').click()
                files[fmt]=temp/download.value.suggested_filename
                download.value.save_as(files[fmt])
            if name=='interactivevideo':
                ready(site,'video')
                # Simulate a jump past the pre-gate model-specific stop. It must open
                # the question, never the app's gated result.
                site.locator('video').evaluate('p=>{p.currentTime=24}')
                site.wait_for_selector('[data-do="p4-reveal"]',timeout=7000)
                assert site.locator('[data-do="p4-reveal"]').is_disabled()
                assert not site.locator('[data-do="p4-clip"], video').count()
            site.close()
            with ZipFile(files['scorm']) as z:
                folder=temp/(name+'-'+lang); z.extractall(folder)
            page=ctx.new_page(); page.set_default_timeout(12000)
            page.goto(files['html'].as_uri())
            if name=='audiolecture':
                ready(page,'audio')
                audio=page.locator('audio')
                audio.evaluate("a=>a.play()")
                page.wait_for_function("document.querySelector('audio').currentTime>.15")
                audio.evaluate("a=>a.pause()")
                for i,pos in enumerate([0,9,18]):
                    click(page,'audio-ch'+str(i))
                    page.wait_for_function("t=>Math.abs(document.querySelector('audio').currentTime-t)<.21",arg=pos)
                click(page,'audio-finish')
            elif name=='videolecture':
                ready(page,'video')
                assert page.locator('track').get_attribute('srclang')==lang
                track=captions(page,3)
                assert [c[:2] for c in track]==[[0,9],[9,18],[18,28]]
                assert all(c[2] in page.locator('#run section').inner_text() for c in track)
                click(page,'video-finish')
            else:
                ready(page,'video')
                assert not page.locator('video').evaluate('p=>p.controls')
                assert [c[:2] for c in captions(page,2)]==[[0,9],[9,18]]
                assert not page.locator('[data-do="p4-clip"],[data-do="p4-reveal"]').count()
                page.locator('video').evaluate('p=>{p.currentTime=16.5}')
                click(page,'p4-play')
                page.wait_for_selector('[data-do="p4-reveal"]',timeout=7000)
                prediction(page)
                correct(page)
            assert page.locator('.finish').count() and '/100' not in page.locator('.finish').inner_text()
            page.close()
            sco=ctx.new_page(); sco.set_default_timeout(12000)
            sco.add_init_script(MOCK.replace('STATE','{}')); uri=(folder/'index.html').as_uri(); sco.goto(uri)
            ready(sco,'audio' if name=='audiolecture' else 'video')
            if name=='interactivevideo':
                click(sco,'p4-text'); click(sco,'media-predictB'); click(sco,'p4-reveal')
                sco.click('#exit'); state=sco.evaluate('db')
                assert state['cmi.core.exit']=='suspend'
                assert json.loads(state['cmi.suspend_data'])['s']['first']=='B'
                sco.close()
                sco=ctx.new_page(); sco.set_default_timeout(12000)
                state['cmi.core.entry']='resume'; sco.add_init_script(MOCK.replace('STATE',json.dumps(state))); sco.goto(uri)
                assert not sco.locator('[data-do="media-predictB"]').count()
                assert 'B' in sco.locator('.notice').first.inner_text()
                correct(sco)
            else:
                click(sco,'audio-finish' if name=='audiolecture' else 'video-finish')
            state=sco.evaluate('db')
            assert state['cmi.core.lesson_status']=='completed' and 'cmi.core.score.raw' not in state
            sco.close()
            print(lang,name,'offline media and ungraded mocked LMS tracking verified',flush=True)
    assert not net, net
    ctx.close()

if __name__=='__main__':
    with TemporaryDirectory() as tmp,sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        run(browser,Path(tmp));browser.close()
