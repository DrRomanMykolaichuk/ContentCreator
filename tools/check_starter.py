"""Counterexamples for the four catalogue-starter activities, in both languages."""
import os
from playwright.sync_api import sync_playwright
from check_site import BASE, apply


def check(page, lang):
    base = BASE + ('&lang=' if '?' in BASE else '?lang=') + lang

    def go(key):
        page.goto(base + '#' + key)
        page.locator('#run h2').wait_for()
        assert page.evaluate('document.documentElement.lang') == lang
        assert page.evaluate('document.body.scrollWidth <= innerWidth'), key

    def state(key, predicate):
        assert page.evaluate(f'Boolean(session.{key}.{predicate})'), (lang, key, predicate)

    go('article')
    assert page.evaluate('''() => {
        const catalogue = new Set(families.flatMap(f => f.items.map(i => i.id)));
        const starters = ['B1', 'V2', 'P2', 'A2', 'R1', 'W1', 'D1', 'E1'];
        return codes.every(c => catalogue.has(c)) &&
               starters.every(c => codes.includes(c)) &&
               new Set(codes).size === codes.length &&
               new Set(ids).size === ids.length;
    }''')
    assert page.locator('#run article section').count() == 3
    apply(page, ['read', 'applyB'])
    assert page.locator('#run [role=status].warn').count() == 1
    apply(page, ['applyA'])
    state('article', 'done && session.article.score===null')

    go('pipeline')
    assert page.locator('.decision-flow li').count() == 4
    page.locator('[data-do=stage0]').focus()
    page.keyboard.press('Enter')
    apply(page, ['inspect'])
    assert page.locator('#run [role=status].warn').count() == 1
    page.locator('[data-do=stage0]').focus()
    page.keyboard.press('Tab')
    assert page.locator(':focus').get_attribute('data-do') == 'stage1'
    page.keyboard.press('Enter')
    apply(page, ['inspect'])
    state('pipeline', 'done')

    go('single')
    assert page.locator('[data-do=submit]').is_disabled()
    for selected, expected_uk, expected_en in [
        ('E', 'перевищує', 'misses'),
        ('B', 'нижчий', 'lower'),
        ('D', 'правильна', 'is correct'),
    ]:
        apply(page, ['choiceC', 'choice' + selected, 'submit'])
        state('single', f'done && session.single.initial==="{selected}" && session.single.score===null')
        assert (expected_uk if lang == 'uk' else expected_en) in page.locator('#run .notice').inner_text()
        apply(page, ['reset'])

    go('scenario')
    assert page.locator('[data-do=send]').is_disabled()
    assert page.locator('#run table').count() == 1
    assert not page.locator('#run .marked').count()
    apply(page, ['modelB', 'reason1', 'send'])
    state('scenario', 'bad==="reason" && !session.scenario.done')
    apply(page, ['modelD', 'reason0', 'send'])
    state('scenario', 'bad==="model" && !session.scenario.done')
    apply(page, ['modelB', 'send'])
    state('scenario', 'done && session.scenario.first.join("")==="B1" && session.scenario.score===null')


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        for lang in ('uk', 'en'):
            page = browser.new_page(viewport={'width': 320, 'height': 780})
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            check(page, lang)
            assert not errors, errors
            page.close()
        browser.close()
    print('B1, V2, R1 and D1: four UK/EN paths, wrong paths, keyboard and completion verified.')
