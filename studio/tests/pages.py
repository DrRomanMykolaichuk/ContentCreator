"""Exercise the public entry points over HTTP. Pass the directory URL as argv[1]."""
import sys,os,zipfile
from playwright.sync_api import sync_playwright
url=sys.argv[1].rstrip('/')+'/'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--disable-gpu'])
    p=b.new_page()
    p.set_default_timeout(19000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    for lang in ['uk','en']:
        p.goto(url+'?lang='+lang+'#catalog')
        p.wait_for_selector('#groups li')
        assert p.locator('#groups li').count()==67
        p.fill('#query','Debugging Lab')
        assert p.locator('#groups li').count()==1
        p.locator('#groups a[href*="format=T7"]').click()
        p.wait_for_selector('#b-rows')
        assert p.locator('#choose').inner_text().startswith('T7')
        p.goto(url+'?lang='+lang)
        p.locator('.hero a[href*="course=research"]').click()
        p.wait_for_selector('.lessonCard')
        assert p.locator('.lessonCard').count()==6
        p.frame_locator('#courseFrame').locator('.research textarea').first.wait_for(timeout=5000)
        p.goto(url+'?lang='+lang)
        p.locator('.hero a[href*="course=source"]').click()
        p.click('#generate')
        assert p.locator('.sourceCard').count()==6
        p.click('#acceptCourse')
        assert p.locator('.lessonCard').count()==6
        p.on('dialog',lambda dialog:dialog.accept()) if lang=='uk' else None
        p.goto(url+'?lang='+lang)
        p.locator('.hero a[href*="course=demo"]').click()
        p.locator('#courseMain').wait_for()
        assert p.locator('.lessonCard').count()==4
        for ext in ('.html','.json','-SCORM12.zip'):
            link=p.locator('#courseMain a[href$="Course-'+lang+ext+'"]')
            assert link.count()==1
            response=p.request.get(url+link.get_attribute('href'))
            assert response.ok and len(response.body())>3000
        assert not p.locator('#hydration').count()
        assert p.locator('html').get_attribute('lang')==lang
        with p.expect_download() as item:
            p.click('#courseZip')
            if '#courseZip' in ('#courseZip','#scorm'):
                p.check('#reviewApprove')
                p.click('#releaseZip')
        with zipfile.ZipFile(item.value.path()) as zip:
            assert not zip.testzip() and zip.read('index.html').count(b'"credit":true')==4
        p.goto(url+'?lang='+lang+'#lecture')
        p.locator('.sheet a[href*="studio.html"][href*="format="]').click()
        p.locator('#choose').wait_for()
        assert p.locator('#choose').inner_text().startswith('P2')
        p.goto(url+'?lang='+lang+'#create')
        p.locator('a[href*="studio.html"][href*="format="]').click()
        p.click('#choose')
        p.click('[data-code="M3"]')
        p.frame_locator('#view').locator('video').wait_for()
        assert p.frame_locator('#view').locator('video').evaluate("e=>e.src.startsWith('data:video/webm')&&e.src.length>5000")
        assert not errors,errors
        print(lang,'home, lesson, create, media and SCORM download verified')
    b.close()
