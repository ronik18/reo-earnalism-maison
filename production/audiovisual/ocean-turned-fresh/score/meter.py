import subprocess as sp, concurrent.futures as cf,json,re,soundfile as sf
def meter(inp,a,b):
 log=sp.run(['ffmpeg','-hide_banner','-ss',str(a),'-t',str(b-a),'-i',inp,'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],capture_output=True,text=True,check=True).stderr
 return [float(re.findall(k+r':\s+([-0-9.]+)',log)[-1]) for k in ['I','Peak']]
def check(ab):
 a,b=ab
 v,vp=meter('../Ocean-voice-level-v4.wav',a,b)
 m,mp=meter('score.wav',a,b)
 return dict(start=a,end=b,voice_LUFS=v,voice_dBTP=vp,music_LUFS=m,music_dBTP=mp,margin_LU=round(v-m,1))
t=[0,19.945,81.37,181.235,282.285,364.535,426.44,470.97,488.7415]
with cf.ThreadPoolExecutor(4) as pool:
 rows=list(pool.map(check,list(zip(t,t[1:]))+[(0,t[-1])]))
for a,b in [(342.67,346.21),(520.75,523.75)]:
 x,sr=sf.read('score.wav',start=round(48000*a),stop=round(48000*b))
 assert not x.any()
print(rows)
json.dump(rows,open('levels.json','w'),indent=2)
