#!/usr/bin/env python3
"""Run offline qualification: no browser network, no site-production claims."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from urllib.error import HTTPError
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from audit import Audit, ARTICLE, ROUTES, serve, require, emit, open_group, tab_to
from fixtures import create, CSS, JS

def offline_dom(browser,audit,folder,prefix,broken,width):
    page=browser.new_page(viewport={'width':width,'height':720});page.set_default_timeout(2200)
    label=f'{"broken" if broken else "good"} {prefix or "root"} {width}'
    def load(route):
        nonlocal page
        page.close()
        page=browser.new_page(viewport={'width':width,'height':720});page.set_default_timeout(2200)
        html=(folder/route.strip('/')/'index.html').read_text()
        # Inline synthetic-only assets: offline DOM checks never initiate network.
        html=html.replace(f'<link rel="stylesheet" href="{prefix}/fixture.css">',f'<style>{CSS}</style>')
        html=html.replace(f'<script src="{prefix}/fixture.js" defer></script>','')
        html=html.replace('</body>',f'<script>{JS}</script></body>')
        page.set_content(html,wait_until='load')
    def focus():
        load('/');summary=open_group(page,'Work');page.keyboard.press('ArrowDown')
        expect(page.get_by_role('link',name='Projects',exact=True)).to_be_focused()
        page.keyboard.press('Escape');expect(summary).to_be_focused()
        toggle=page.get_by_role('button',name='Menu',exact=True)
        if toggle.is_visible(): page.keyboard.press('Escape');expect(toggle).to_be_focused();expect(toggle).to_have_attribute('aria-expanded','false')
        return 'nested escape restored focus'
    def link_paths():
        load(ARTICLE);links=page.locator('nav a').evaluate_all('(es)=>es.map(e=>[e.textContent,e.getAttribute("href")])')
        invalid=[l for l in links if not l[0].strip() or not l[1].startswith(prefix+'/') or l[1].startswith('//')]
        require(not invalid,f'Invalid header links: {invalid}');return links
    def keyboard_project():
        load('/');summary=open_group(page,'Work');page.keyboard.press('Enter')
        link=page.get_by_role('link',name='Scarp Lang',exact=True);tab_to(page,link);expect(link).to_be_focused();expect(link).to_have_attribute('href',prefix+'/ScarpLang/');return 'keyboard reaches named project link; no navigation attempted'
    audit.case(label+' escape',focus);audit.case(label+' paths',link_paths);audit.case(label+' keyboard project',keyboard_project);page.close()

def http_control(audit,folder,prefix):
    with serve(folder,prefix) as origin:
        def direct():
            r=urlopen(origin+prefix+ARTICLE,timeout=3);require(r.status==200,'Wrong status');return r.status
        def slash():
            r=urlopen(origin+prefix+ARTICLE.rstrip('/'),timeout=3);require(r.status==200 and r.url.endswith(ARTICLE),'Wrong redirect');return r.url
        def missing():
            try: urlopen(origin+prefix+'/missing-93/',timeout=3)
            except HTTPError as e: require(e.code==404,f'wrong error {e.code}');return e.code
            raise AssertionError('missing route served')
        audit.case((prefix or 'root')+' HTTP direct',direct);audit.case((prefix or 'root')+' HTTP slash',slash);audit.case((prefix or 'root')+' HTTP no fallback',missing)

if __name__=='__main__':
    broken='--broken' in sys.argv; audit=Audit();emit(scope='SYNTHETIC ONLY',broken=broken)
    with TemporaryDirectory() as tmp, sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('NAV_AUDIT_CHROMIUM') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None),headless=True);emit(browser=browser.version)
        for prefix,sub in [('', 'root'),('/preview/site','nested')]:
            folder=Path(tmp)/sub;create(folder,prefix,broken)
            for width in (320,375,1280): offline_dom(browser,audit,folder,prefix,broken,width)
            http_control(audit,folder,prefix)
        browser.close()
    raise SystemExit(audit.result())
