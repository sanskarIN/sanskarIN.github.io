#!/usr/bin/env python3
"""Audit two Jekyll output trees on a strict local static HTTP server."""
import argparse, functools, hashlib, json, platform, shutil, sys, threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ARTICLE='/research/how-computers-really-work/'
ALIAS='/blog/how-computers-really-work/'
ROUTES={'/':'Sanskar','/ScarpLang/':'Scarp Lang','/research/':'Research & Innovation',ARTICLE:'How Computers Really Work'}

def emit(**record): print(json.dumps(record,ensure_ascii=False),flush=True)
def require(ok,message):
    if not ok: raise AssertionError(message)

class Handler(SimpleHTTPRequestHandler):
    def list_directory(self,path): self.send_error(404,'No index'); return None
    def log_message(self,format,*args): emit(http=format%args)

@contextmanager
def serve(root,prefix):
    with TemporaryDirectory() as tmp:
        mount=Path(tmp)/(prefix.strip('/') or 'root');mount.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(root,mount)
        server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=tmp if prefix else str(mount)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try: yield f'http://127.0.0.1:{server.server_port}'
        finally: server.shutdown();server.server_close();thread.join()

class Audit:
    def __init__(self): self.passed=self.failed=0
    def case(self,name,fn):
        try: detail=fn();self.passed+=1;emit(case=name,status='PASS',detail=detail)
        except Exception as e: self.failed+=1;emit(case=name,status='FAIL',error=str(e))
    def result(self): emit(passed=self.passed,failed=self.failed);return int(bool(self.failed))

def tab_to(page,locator,limit=160):
    expect(locator).to_have_count(1)
    for _ in range(limit+1):
        if locator.evaluate('(e)=>document.activeElement===e'): return
        page.keyboard.press('Tab')
    raise AssertionError(f'Unreachable by Tab: {locator}')

def heading(page,title): expect(page.get_by_role('heading',level=1,name=title,exact=True)).to_have_count(1)

def open_group(page,group):
    toggle=page.get_by_role('button',name='Menu',exact=True)
    if toggle.is_visible() and toggle.get_attribute('aria-expanded')!='true':
        tab_to(page,toggle);page.keyboard.press('Enter');expect(toggle).to_have_attribute('aria-expanded','true')
    summary=page.get_by_role('navigation',name='Main',exact=True).locator('summary').filter(has_text=group)
    tab_to(page,summary)
    return summary

def activate(page,link,href):
    expect(link).to_have_attribute('href',href);tab_to(page,link)
    with page.expect_navigation(wait_until='domcontentloaded') as result: page.keyboard.press('Enter')
    require(result.value and result.value.status==200,'Navigation failed')
    require(urlsplit(page.url).path==href,f'Unexpected URL {page.url}')

def nav_to(page,group,name,href):
    summary=open_group(page,group)
    if not summary.evaluate('(e)=>e.parentElement.open'): page.keyboard.press('Enter')
    activate(page,page.get_by_role('navigation',name='Main',exact=True).get_by_role('link',name=name,exact=True),href)

def audit_build(audit,browser,root,prefix):
    label=prefix or 'root'
    emit(build=label,hashes={r:hashlib.sha256((root/r.strip('/')/'index.html').read_bytes()).hexdigest() for r in ROUTES if (root/r.strip('/')/'index.html').is_file()})
    with serve(root,prefix) as origin:
      for width in (320,375,1280):
        context=browser.new_context(viewport={'width':width,'height':720},reduced_motion='reduce')
        context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
        page=context.new_page();page.set_default_timeout(2200);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def goto(route,title=None):
            response=page.goto(origin+prefix+route,wait_until='load');require(response and response.status==200,f'HTTP {response.status if response else None}: {route}')
            if title: heading(page,title)
            return response
        def direct(route,title):
            response=goto(route,title);require(urlsplit(page.url).path==prefix+route,'Wrong direct URL');return {'status':response.status,'url':page.url}
        def case(name,fn): audit.case(f'{label} {width} {name}',fn)
        for route,title in ROUTES.items(): case('direct '+route,lambda r=route,t=title:direct(r,t))
        def journey():
            goto('/','Sanskar');nav_to(page,'Work','Scarp Lang',prefix+'/ScarpLang/');heading(page,'Scarp Lang')
            nav_to(page,'Writing','Research',prefix+'/research/');heading(page,'Research & Innovation')
            links=page.get_by_role('link',name=ROUTES[ARTICLE],exact=True);visible=[links.nth(i) for i in range(links.count()) if links.nth(i).is_visible()]
            require(visible,'Article link missing');activate(page,visible[0],prefix+ARTICLE);heading(page,ROUTES[ARTICLE])
            for path in ('/research/','/ScarpLang/','/'):
                page.go_back(wait_until='domcontentloaded');require(urlsplit(page.url).path==prefix+path,'Back URL');heading(page,ROUTES[path])
            for path in ('/ScarpLang/','/research/',ARTICLE):
                page.go_forward(wait_until='domcontentloaded');require(urlsplit(page.url).path==prefix+path,'Forward URL');heading(page,ROUTES[path])
            return {'back':3,'forward':3}
        case('keyboard journey and history',journey)
        def slash():
            statuses=[]
            for route in ('/ScarpLang/','/research/',ARTICLE):
                response=goto(route.rstrip('/'),ROUTES[route]);require(urlsplit(page.url).path==prefix+route,'Slash not normalized')
                prev=response.request.redirected_from;require(prev is not None,'Missing redirect');statuses.append(prev.response().status)
            return statuses
        case('local directory redirects',slash)
        def escape():
            goto('/','Sanskar');summary=open_group(page,'Work');page.keyboard.press('ArrowDown')
            expect(page.get_by_role('navigation',name='Main',exact=True).get_by_role('link',name='Projects',exact=True)).to_be_focused()
            page.keyboard.press('Escape');expect(summary).to_be_focused();require(not summary.evaluate('(e)=>e.parentElement.open'),'Group still open')
            toggle=page.get_by_role('button',name='Menu',exact=True)
            if toggle.is_visible():
                expect(toggle).to_have_attribute('aria-expanded','true');page.keyboard.press('Escape');expect(toggle).to_be_focused();expect(toggle).to_have_attribute('aria-expanded','false')
            return 'focus restored'
        case('escape focus',escape)
        def anchor():
            goto(ARTICLE+'#post-attachments-title',ROUTES[ARTICLE]);expect(page.locator('#post-attachments-title')).to_have_count(1)
            page.wait_for_timeout(150)
            info=page.evaluate("""()=>{const r=document.getElementById('post-attachments-title').getBoundingClientRect(),h=document.querySelector('.site-header').getBoundingClientRect();return {top:r.top,headerBottom:h.bottom,viewport:innerHeight,scrollY}}""")
            require(info['headerBottom']-1<=info['top']<info['viewport'],f'Anchor obscured: {info}');return info
        case('direct attachment anchor visible',anchor)
        def skip():
            goto(ARTICLE,ROUTES[ARTICLE]);tab_to(page,page.get_by_role('link',name='Skip to content',exact=True));page.keyboard.press('Enter');expect(page.locator('main#main')).to_be_focused();return 'main#main'
        case('keyboard skip',skip)
        def static():
            goto(ARTICLE,ROUTES[ARTICLE]);info=page.evaluate("""()=>({main:document.querySelectorAll('main#main').length,h1:document.querySelectorAll('h1').length,links:[...document.querySelectorAll('nav[data-grouped-navigation] a[href]')].map(e=>({href:e.getAttribute('href'),name:e.textContent.trim()})),width:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth})""")
            require(info['main']==info['h1']==1,'Invalid landmarks');require(info['width']<=info['viewport']+2,'Horizontal overflow');require(len(info['links'])>=4,'Missing links')
            for link in info['links']: require(link['name'] and link['href'].startswith(prefix+'/') and not link['href'].startswith('//'),f'Invalid header link {link}')
            return info
        case('generated HTML and base paths',static)
        def alias():
            response=page.goto(origin+prefix+ALIAS,wait_until='domcontentloaded');require(response and response.status==200,'Alias not served');page.wait_for_url(origin+prefix+ARTICLE,wait_until='domcontentloaded');heading(page,ROUTES[ARTICLE]);return page.url
        case('historic alias',alias)
        def missing():
            response=page.goto(origin+prefix+'/__audit_missing_9f4e2__/',wait_until='domcontentloaded');require(response and response.status==404,'Unexpected fallback');return 404
        case('unknown path 404',missing)
        case('no browser exceptions',lambda:require(not errors,str(errors)));context.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-build',type=Path,required=True);p.add_argument('--nested-build',type=Path,required=True);p.add_argument('--prefix',default='/preview/site');p.add_argument('--chromium',default=shutil.which('chromium'));a=p.parse_args()
    if not a.prefix.startswith('/') or any(not s or s in ('.','..') or not all(c.isalnum() or c in '-_' for c in s) for s in a.prefix[1:].split('/')): p.error('Invalid base prefix')
    for build in (a.root_build,a.nested_build):
        if not (build/'index.html').is_file(): p.error(f'No built index in {build}')
    emit(python=sys.version,platform=platform.platform(),scope='local static host, NOT GitHub Pages',prefix=a.prefix)
    audit=Audit()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=a.chromium,headless=True);emit(browser=browser.version)
        try: audit_build(audit,browser,a.root_build,'');audit_build(audit,browser,a.nested_build,a.prefix)
        finally: browser.close()
    return audit.result()
if __name__=='__main__': raise SystemExit(main())
