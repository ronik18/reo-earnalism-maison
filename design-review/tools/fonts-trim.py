"""Post-process step: on non-reader pages, set preview text (excerpts, blurbs, search field) in Cormorant Garamond
(already loaded) instead of Source Serif 4 (120 KB), so the reading font is fetched only on reader pages.
Idempotent. Run after build -> optimize-images.js -> inline-css.py. Pipeline order is in tools/README.md."""
import glob,os
SEL={'a':'.ex[lang=en],.card input[type=search],.blurb',
     'b':'.excerpt',
     'c':'.recto .blurb[lang="en"]',
     'd':'.excerpt,.reading'}
STACK="'Cormorant Garamond','Cormorant Fallback','Noto Serif Bengali',Georgia,serif"
n=0
for c,sel in SEL.items():
    for f in sorted(glob.glob(f'prototypes/concept-{c}/*.html')):
        if os.path.basename(f).startswith('reader') or os.path.basename(f).startswith('signin'): continue
        h=open(f).read()
        if 'data-fonttrim' in h or '<style data-inlined>' not in h: continue
        css=f"<style data-fonttrim>{sel}{{font-family:{STACK};font-weight:500;font-size-adjust:.475}}</style>"
        i=h.index('</style>',h.index('<style data-inlined>'))+len('</style>')
        h=h[:i]+css+h[i:];open(f,'w').write(h);n+=1
print('trimmed',n,'pages')
