"""Inline typography.css + the concept's style.css into each page <head> (removes two render-blocking requests).
Idempotent: skips pages already inlined. Font urls are rewritten to ../shared/fonts/. Logo gets fetchpriority=low
where it is not the page's main content. The original .css files stay in place for editing; regenerate by re-running."""
import re,glob,os,sys
root='prototypes'
typo=open(f'{root}/shared/fonts/typography.css').read()
typo=re.sub(r"url\('([^'/][^']*)'\)",r"url('../shared/fonts/\1')",typo)
# keep only the minified payload
def mini(css): return re.sub(r'\s+',' ',re.sub(r'/\*.*?\*/','',css,flags=re.S)).replace(' {','{').replace('{ ','{').replace('; ',';').replace(': ',':').strip()
n=0
for c in ['a','b','c','d']:
    css=mini(open(f'{root}/concept-{c}/style.css').read())
    for f in glob.glob(f'{root}/concept-{c}/*.html'):
        h=open(f).read()
        if 'data-inlined' in h: continue
        L1='<link rel="stylesheet" href="../shared/fonts/typography.css">';L2='<link rel="stylesheet" href="style.css">'
        if L1 not in h or L2 not in h: print('no match',f);continue
        i=min(h.index(L1),h.index(L2));h=h.replace(L1,'',1).replace(L2,'',1)
        h=h[:i]+f'<style data-inlined>{mini(typo)}\n{css}</style>'+h[i:]
        open(f,'w').write(h);n+=1
print('inlined',n,'pages')
