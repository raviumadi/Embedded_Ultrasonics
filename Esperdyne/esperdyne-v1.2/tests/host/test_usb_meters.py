from pathlib import Path
import subprocess,tempfile,sys
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'firmware/ESPERDYNE-V1.2'
u=(sketch/'UsbInterface.h').read_text();s=(sketch/(sketch.name+'.ino')).read_text()
peaks=u[u.index('portMUX_TYPE meterMux'):u.index('QueueHandle_t adcEvents')];ui=s[s.index('uint8_t usbMeterPixels'):s.index('// Fit the original Esperdyne serif face')]
code='''#include <cstdint>
#include <cmath>
#include <algorithm>
#include <cassert>
#include <vector>
#include "EsperdyneConfig.h"
using portMUX_TYPE=int;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(x) ((void)0)
#define portEXIT_CRITICAL(x) ((void)0)
#define SSD1306_WHITE 1
uint32_t clockMs=0;uint32_t millis(){return clockMs;}
template<class T>T constrain(T x,T a,T b){return std::max(a,std::min(x,b));}
namespace usb_interface{'''+peaks+'''}
struct Mark{int x,y,h;bool dotted;};
struct Display{std::vector<Mark> marks;int width(){return 128;}
void drawFastVLine(int x,int y,int h,int){marks.push_back({x,y,h,false});}
void drawPixel(int x,int y,int){marks.push_back({x,y,1,true});}};
namespace normal_esperdyne{Display display;}
'''+ui+'''
int main(){uint16_t in[2]={32768,1000},out[2]={2000,4000};
usb_interface::publishMeterPeaks(true,in);usb_interface::publishMeterPeaks(false,out);
clockMs=49;assert(!updateUsbMeters());clockMs=50;assert(updateUsbMeters());assert(usbMeterPixels[0][0]==22);assert(usbMeterPixels[1][0]>0);assert(usbMeterPixels[1][1]>usbMeterPixels[1][0]);
uint16_t a[2],b[2];usb_interface::takeMeterPeaks(a,b);assert(a[0]==0&&a[1]==0&&b[0]==0&&b[1]==0);
drawUsbMeters();int solid=0,dotted=0;for(auto m:normal_esperdyne::display.marks){assert(m.x>=0&&m.x<128&&m.y>=0&&m.y+m.h<=22);if(m.dotted){++dotted;assert(m.x==(USB_AUDIO_ROLE==USB_DUPLEX?2:0)||m.x==(USB_AUDIO_ROLE==USB_DUPLEX?125:127));assert(m.y%2==1);}else{++solid;assert(m.x==0||m.x==127);}}
assert(solid==(USB_HAS_INPUT?2:0));assert((dotted>0)==bool(USB_HAS_OUTPUT));
for(int i=0;i<100;++i){clockMs+=50;assert(updateUsbMeters());}for(auto &dir:usbMeterPixels)for(auto h:dir)assert(h==0);
}
'''
t=Path(tempfile.mkdtemp(prefix='usb-meter-test-'));(t/'test.cpp').write_text(code)
for role in [1,2,3]:
 subprocess.run(['c++','-std=c++17',f'-DUSB_AUDIO_ROLE={role}','-I'+str(sketch),str(t/'test.cpp'),'-o',str(t/'test')],check=True);subprocess.run([str(t/'test')],check=True)
print('PASS all USB roles: independent peaks, consume/reset, full-scale magnitude, decay, solid input, dotted output, edge coordinates and no knob dependency.')
