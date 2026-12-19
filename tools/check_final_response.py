"""Offline R4/Q3 checks with SCORM attempt-state and read-only review fixtures."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from check_site import BASE, MOCK


def button(page, ident):
    return page.locator(f'[data-do="{ident}"]')


def enter_term(page, term):
    page.locator('#typed-response').fill(term)
    button(page, 'typed-check').click()


def term_case(page, lang):
    for bad in ('not Pareto dominance', 'не домінування', 'домінуваня',
                'Pareto dominance is the answer', 'Pareto optimality', 'фронт Парето'):
        enter_term(page, bad)
        assert not page.locator('.finish').count(), (lang,bad)
        assert page.locator('.warn').count(), (lang,bad)
        if bad=='Pareto optimality':
            assert page.get_by_text('інше поняття' if lang=='uk' else 'a different concept', exact=False).count()
    assert page.evaluate("document.activeElement.id")=='typed-response'
    enter_term(page,'  ПАРЕТО \u2011  ДОМІНУВАННЯ. ' if lang=='uk' else '  PARÉTO\u2011DOMINANCE! ')
    assert page.locator('.finish').count()
    assert '/100' not in page.locator('.finish').inner_text()


def assert_completed(data):
    assert data['cmi.core.lesson_status']=='completed'
    assert not any(key.startswith('cmi.core.score.') for key in data)


def load_sco(context, uri, data):
    page=context.new_page()
    page.set_default_timeout(9000)
    page.add_init_script(MOCK.replace('STATE',json.dumps(data)))
    page.goto(uri)
    page.locator('#run .activity').wait_for()
    return page


def assert_ungraded(page):
    assert page.locator('.finish').count()
    assert '/100' not in page.locator('.finish').inner_text()


def run(browser, temp):
    context=browser.new_context(offline=True,accept_downloads=True,viewport={'width':360,'height':850})
    outbound=[]
    context.route('**/*',lambda route:(outbound.append(route.request.url),route.abort())
                  if route.request.url.startswith(('http:','https:')) else route.continue_())
    for lang in ('uk','en'):
        for case in ('shortresponse','questionnaire'):
            site=context.new_page();site.set_default_timeout(9000)
            delim='&' if '?' in BASE else '?'
            site.goto(BASE+delim+'lang='+lang+'#'+case)
            assert site.locator('html').get_attribute('lang')==lang
            assert site.evaluate('document.documentElement.scrollWidth <= innerWidth')
            files={}
            for fmt in ('html','scorm'):
                with site.expect_download() as dl:
                    site.locator(f'[data-file="{fmt}"]').click()
                files[fmt]=temp/dl.value.suggested_filename
                dl.value.save_as(files[fmt])
            if case=='shortresponse':
                term_case(site,lang)
            else:
                panel=site.locator('#run .activity')
                assert panel.locator('.notice').first.evaluate("(n)=>Boolean(n.compareDocumentPosition(document.querySelector('#run fieldset')) & Node.DOCUMENT_POSITION_FOLLOWING)")
                text=panel.locator('.notice').first.inner_text().lower()
                assert ('часткові' if lang=='uk' else 'partial') in text
                assert ('до завершення' if lang=='uk' else 'before you finish') in text
                assert ('не передає бала' if lang=='uk' else 'does not assess knowledge or send a score') in text
                assert not panel.locator('input, textarea').count()
            site.close()
            folder=temp/f'{case}-{lang}'
            with ZipFile(files['scorm']) as z:z.extractall(folder)
            uri=(folder/'index.html').as_uri()
            html=context.new_page();html.goto(files['html'].as_uri())
            if case=='shortresponse':
                enter_term(html,'домінування за Парето' if lang=='uk' else 'dominance')
            else:
                button(html,'survey-decline-all').click()
                assert html.locator('#run dd').all_inner_texts()==(['Не бажаю відповідати']*2 if lang=='uk' else ['Prefer not to answer']*2)
            assert_ungraded(html);html.close()
            sco=load_sco(context,uri,{})
            if case=='shortresponse':
                enter_term(sco,'not Pareto dominance')
                data=sco.evaluate('db')
                assert 'not Pareto dominance' not in data['cmi.suspend_data']
                enter_term(sco,'Pareto dominance')
                assert json.loads(sco.evaluate('db')['cmi.suspend_data'])['s']['first']=='other'
                assert_completed(sco.evaluate('db'))
            else:
                button(sco,'survey0-clear').click()
                button(sco,'survey1-video').click()
                button(sco,'survey-skip1').click()
                state=sco.evaluate('db')
                assert state['cmi.core.lesson_status']=='incomplete'
                assert json.loads(state['cmi.suspend_data'])['s']['responses']=={'clarity':'clear'}
                sco.locator('#exit').click()
                state=sco.evaluate('db')
                assert state['cmi.core.exit']=='suspend'
                sco.close()
                state['cmi.core.entry']='resume'
                sco=load_sco(context,uri,state)
                assert button(sco,'survey0-clear').get_attribute('aria-pressed')=='true'
                assert button(sco,'survey1-video').get_attribute('aria-pressed')=='false'
                assert button(sco,'survey1-decline').get_attribute('aria-pressed')=='false'
                button(sco,'survey-finish').click()
                completed=sco.evaluate('db')
                assert_completed(completed)
                assert json.loads(completed['cmi.suspend_data'])['s']['responses']=={'clarity':'clear'}
                review=load_sco(context,uri,dict(completed,**{'cmi.core.lesson_mode':'review'}))
                assert not button(review,'survey-finish').count()
                assert review.evaluate("calls.filter(x=>x==='commit').length")==0
                assert review.locator('#run dd').last.inner_text()==('Залишено без відповіді' if lang=='uk' else 'Left unanswered')
                review.locator('#exit').click()
                assert review.evaluate('db')==dict(completed,**{'cmi.core.lesson_mode':'review'})
                review.close()
                decline=load_sco(context,uri,{})
                button(decline,'survey-decline-all').click()
                declined=decline.evaluate('db')
                assert_completed(declined)
                assert json.loads(declined['cmi.suspend_data'])['s']['responses']=={'clarity':'decline','preference':'decline'}
                decline.close()
            sco.close()
            print(lang,case,'site, offline HTML and mocked LMS: passed',flush=True)
    assert not outbound,outbound
    print('No HTTP requests; Q3 blank ≠ explicit decline; no score writes.')
    context.close()


if __name__=='__main__':
    with TemporaryDirectory() as tmp,sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        run(browser,Path(tmp))
        browser.close()
