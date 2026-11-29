from pathlib import Path
import subprocess,sys,tempfile
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'firmware/ESPERDYNE-V1.2'
p=sketch/'NormalEsperdyne.h';s=p.read_text();fn=s.split('void refreshMicMeters() {',1)[1].split('\n}\n\nvoid drawUI() {',1)[0]
code='''#include <cmath>
#include <cstdint>
#include <cassert>
#include <algorithm>
using std::fmaxf; using std::log10f;
template<class T>T constrain(T x,T a,T b){return std::max(a,std::min(x,b));}
uint32_t now=0;uint32_t millis(){return now;}
uint32_t lastMicMeterMs=0; uint16_t micPendingPeak[2]={0,0};float micEnvelope[2]={0,0};uint8_t micBarPixels[2]={0,0};const uint8_t MIC_BAR_HEIGHT=22;
bool oledOn=true;int redraws=0;void drawUI(){++redraws;}
void refreshMicMeters(){'''+fn+'''
}
int main(){
now=49;refreshMicMeters();assert(redraws==0);
micPendingPeak[0]=32768;micPendingPeak[1]=1000;now=50;refreshMicMeters();assert(redraws==1&&micBarPixels[0]==22&&micBarPixels[1]>0&&micBarPixels[1]<22);assert(micPendingPeak[0]==0);
now=100;refreshMicMeters();assert(redraws==2&&micEnvelope[0]<32768);
for(int i=0;i<100;i++){now+=50;refreshMicMeters();}assert(redraws==102&&micBarPixels[0]==0&&micBarPixels[1]==0);
now+=50;refreshMicMeters();assert(redraws==103); // steady silence still redraws
now+=1;refreshMicMeters();assert(redraws==103);
oledOn=false;now+=50;refreshMicMeters();assert(redraws==103);
oledOn=true;now+=50;refreshMicMeters();assert(redraws==104);
lastMicMeterMs=0xfffffff0U;now=40;refreshMicMeters();assert(redraws==105);
}
'''
tmp=Path(tempfile.mkdtemp(prefix='esperdyne-meter-'));(tmp/'test.cpp').write_text(code);subprocess.run(['c++','-std=c++17',str(tmp/'test.cpp'),'-o',str(tmp/'test')],check=True);subprocess.run([str(tmp/'test')],check=True);print('PASS: actual meter function refreshes independently at 20 Hz, handles stereo peaks/decay, steady silence, OLED off and timer rollover.')
