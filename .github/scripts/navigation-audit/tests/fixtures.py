#!/usr/bin/env python3
"""Synthetic positive and deliberately broken negative controls. Not website output."""
import argparse
from pathlib import Path
from html import escape
ARTICLE='/research/how-computers-really-work/'
TITLES={'/':'Sanskar','/ScarpLang/':'Scarp Lang','/research/':'Research & Innovation',ARTICLE:'How Computers Really Work'}
CSS='''*{box-sizing:border-box}html{scroll-padding-top:64px}body{margin:0;font:16px sans-serif}.site-header{position:sticky;top:0;background:white;min-height:56px;z-index:2;border-bottom:1px solid;padding:8px}.skip-link{position:absolute;top:0;left:0;transform:translateY(-200%);z-index:5;background:white}.skip-link:focus{transform:none}main{min-height:150vh;padding:16px}nav ul{list-style:none;padding:0;margin:0}nav a,summary{display:block;padding:8px}.spacer{height:700px}:focus-visible{outline:3px solid blue}#post-attachments-title{margin-top:0}@media(max-width:767px){button[aria-expanded=false]~nav{display:none}}@media(min-width:768px){button[data-nav-toggle]{display:none}nav>ul{display:flex}details>ul{position:absolute;background:white;border:1px solid}}'''
JS='''const toggle=document.querySelector('[data-nav-toggle]'),nav=document.querySelector('nav'),groups=[...nav.querySelectorAll('details')];toggle.addEventListener('click',()=>toggle.setAttribute('aria-expanded',String(toggle.getAttribute('aria-expanded')!=='true')));document.addEventListener('keydown',e=>{const group=e.target.closest('details');if(e.key==='ArrowDown'&&e.target.tagName==='SUMMARY'){e.preventDefault();group.open=true;group.querySelector('a').focus()}else if(e.key==='Escape'&&group?.open){e.preventDefault();group.open=false;group.querySelector('summary').focus()}else if(e.key==='Escape'&&toggle.getAttribute('aria-expanded')==='true'){toggle.setAttribute('aria-expanded','false');toggle.focus()}});document.addEventListener('focusin',e=>{for(const g of groups)if(!g.contains(e.target))g.open=false;if(!nav.contains(e.target)&&e.target!==toggle)toggle.setAttribute('aria-expanded','false')});'''
def create(root,prefix,broken):
    root.mkdir(parents=True,exist_ok=True);(root/'fixture.css').write_text(CSS);(root/'fixture.js').write_text(JS)
    for route,title in TITLES.items():
        folder=root/route.strip('/');folder.mkdir(parents=True,exist_ok=True)
        research_href='/research/' if broken and prefix and route==ARTICLE else prefix+'/research/'
        main=f'<h1>{escape(title)}</h1>'
        if route=='/research/': main+=f'<p><a href="{prefix}{ARTICLE}">How Computers Really Work</a></p>'
        if route==ARTICLE: main+='<div class="spacer"></div><h2 id="post-attachments-title">Resources</h2><div class="spacer"></div>'
        (folder/'index.html').write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{escape(title)}</title><link rel="stylesheet" href="{prefix}/fixture.css"><script src="{prefix}/fixture.js" defer></script></head><body><a class="skip-link" href="#main">Skip to content</a><header class="site-header"><button aria-controls="site-nav" data-nav-toggle aria-expanded="false">Menu</button><nav id="site-nav" aria-label="Main" data-grouped-navigation><ul><li><a href="{prefix}/">Home</a></li><li><details><summary>Work</summary><ul><li><a href="{prefix}/projects/">Projects</a></li><li><a href="{prefix}/ScarpLang/">Scarp Lang</a></li></ul></details></li><li><details><summary>Writing</summary><ul><li><a href="{research_href}">Research</a></li></ul></details></li></ul></nav></header><main id="main" tabindex="-1">{main}</main></body></html>''')
    alias=root/'blog/how-computers-really-work';alias.mkdir(parents=True,exist_ok=True);(alias/'index.html').write_text(f'<!doctype html><meta http-equiv="refresh" content="0; url={prefix}{ARTICLE}"><title>Redirect</title>')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--broken',action='store_true');a=p.parse_args();create(a.directory/'root','',a.broken);create(a.directory/'nested','/preview/site',a.broken)
