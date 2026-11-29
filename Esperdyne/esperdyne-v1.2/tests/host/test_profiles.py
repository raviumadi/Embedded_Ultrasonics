from pathlib import Path
import subprocess,tempfile,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
if not (root/'EsperdyneConfig.h').exists():root=root/'firmware/ESPERDYNE-V1.2'
tmp=Path(tempfile.mkdtemp(prefix='esperdyne-profiles-'));src=tmp/'test.cpp';src.write_text('#include "EsperdyneConfig.h"\nstatic_assert(USB_SAMPLE_RATE*USB_CHANNELS*2/1000<=1023);\n#if USB_AUDIO_ROLE==USB_DUPLEX\nstatic_assert(USB_SAMPLE_RATE*USB_CHANNELS*2*8*2<12000000);\n#endif\nint main(){}\n')
count=0
for fmt in [1,2,3,4]:
 for role in [1,2,3]:
  p=subprocess.run(['c++','-std=c++17','-fsyntax-only',f'-DUSB_AUDIO_FORMAT={fmt}',f'-DUSB_AUDIO_ROLE={role}','-I'+str(root),str(src)],capture_output=True,text=True)
  if fmt==4 and role==3:assert p.returncode!=0 and 'duplex exceeds' in p.stderr
  else:assert p.returncode==0,p.stderr;count+=1
assert count==11
print('PASS: eleven legal profiles, full-speed packet/payload limits, stereo192 duplex rejected.')
