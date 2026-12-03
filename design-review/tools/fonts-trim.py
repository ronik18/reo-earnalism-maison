"""Post-process step: on non-reader pages, set preview text (excerpts, blurbs, search field) in Cormorant Garamond
(already loaded) instead of Source Serif 4 (120 KB), so the reading font is fetched only on reader pages.
Idempotent. Run after build -> optimize-images.js -> inline-css.py. Pipeline order is in tools/README.md."""
import glob,os
SEL={'a':'.ex[lang=en],.card input[type=search],.blurb,.dropcap,.dropcap + p',
     'b':'.excerpt',
     'c':'.recto .blurb[lang="en"]',
     'd':'.excerpt,.reading'}
STACKV="'Cormorant Garamond','Cormorant Fallback','Noto Serif Bengali',Georgia,serif"
VARS={'a':'--f-read','b':'--f-read','c':'--f-read','d':'--font-read'}
BN="'Noto Serif Bengali','Cormorant Garamond',serif"
COMMON=f"--font-reading:{STACKV};--font-reading-bn:{BN};"
EXTRA={'d':f"--font-bn:{BN};"}
STACK="'Cormorant Garamond','Cormorant Fallback','Noto Serif Bengali',Georgia,serif"
n=0
for c,sel in SEL.items():
    for f in sorted(glob.glob(f'prototypes/concept-{c}/*.html')):
        if os.path.basename(f).startswith('reader') or os.path.basename(f).startswith('signin'): continue
        h=open(f).read()
        if '<style data-inlined>' not in h: continue
        import re
        h=re.sub(r'<style data-fonttrim>.*?</style>','',h,flags=re.S)
        css=f"<style data-fonttrim>:root{{{VARS[c]}:{STACK};{COMMON}{EXTRA.get(c,'')}}}{sel}{{font-family:{STACK};font-weight:500;font-size-adjust:.475}}</style>"
        i=h.index('</style>',h.index('<style data-inlined>'))+len('</style>')
        h=h[:i]+css+h[i:];open(f,'w').write(h);n+=1
print('trimmed',n,'pages')
