"""MP4 sample replacement in an independent clone of the verified v3.3 master."""
import ctypes,os,struct,json,subprocess,itertools
from pathlib import Path
def assemble(src,dst,shots,changed):
 assert changed==[2,10,26,38,39,40,47,48,72,73,74,78]
 with open(src,'rb') as f:h=bytearray(f.read(372360))
 def read(i):return struct.unpack_from('>I',h,i)[0]
 def put(i,x):struct.pack_into('>I',h,i,x)
 assert h[372356:]==b'mdat' and read(97984)==40 and struct.unpack_from('>6I',h,98000)==(1,2,1,2,1,1)
 sync={read(i)-1 for i in range(728,1120,4)}
 offsets=[]
 for i in range(1136,1120+read(1120),8):offsets.extend([read(i+4)]*read(i))
 assert len(offsets)==12762
 chunks=[]
 for p in (149092,316215,371553):
  assert h[p+4:p+8]==b'stco'
  for j in range(read(p+12)):
   i=p+16+4*j
   chunks.append((read(i),i,j+1 if p==149092 else None))
 chunks.sort()
 changes=[]
 for shot in shots:
  n=shot['id']
  if n not in changed:continue
  a=shot['start'];z=a+shot['frames']
  assert a in sync
  offsets[a:z]=[2000]*(z-a)
  path=Path(f'cuts34/{n}.mp4')
  packets=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_packets','-of','json',path]))['packets']
  assert len(packets)==z-a
  data=path.read_bytes()
  lo,hi=[read(149108+4*(x-1)) for x in (a,z)]
  with open(src,'rb') as f:f.seek(lo);old=f.read(hi-lo)
  out=bytearray()
  for (pos,idx,j),(end,*_) in zip(chunks,chunks[1:]):
   if not lo<=pos<hi:continue
   put(idx,lo+len(out))
   if j is None:out.extend(old[pos-lo:end-lo]);continue
   assert a<=j<z and read(98044+4*j)==end-pos
   p=packets[j-a];start=int(p['pos']);size=int(p['size'])
   assert p['pts']==p['dts']==1000*(j-a) and ('K' in p['flags'])==(j in sync)
   put(98044+4*j,size)
   out.extend(data[start:start+size])
  print(n,hi-lo,len(out),flush=True)
  assert len(out)<=hi-lo
  changes.append((lo,out.ljust(hi-lo,b'\0')))
 runs=[(len(list(g)),k) for k,g in itertools.groupby(offsets)]
 length=16+8*len(runs);free=96864-length
 assert free>=8
 put(1120,length);put(1132,len(runs))
 for i,(count,value) in enumerate(runs):put(1136+8*i,count);put(1140+8*i,value)
 h[1120+length:97984]=struct.pack('>I4s',free,b'free')+bytes(free-8)
 assert not dst.exists()
 if ctypes.CDLL(None,use_errno=True).clonefile(os.fsencode(src),os.fsencode(dst),0):raise OSError(ctypes.get_errno())
 with dst.open('r+b') as f:
  f.write(h)
  for pos,buf in changes:f.seek(pos);f.write(buf)
 subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',dst,'-map','0:v','-map','0:a','-f','null','-'],check=True)
