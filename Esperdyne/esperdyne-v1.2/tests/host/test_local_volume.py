from pathlib import Path
import subprocess,tempfile,sys
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'firmware/ESPERDYNE-V1.2'
build=Path(tempfile.mkdtemp(prefix='esperdyne-volume-test-'))
usb=(sketch/'UsbInterface.h').read_text()
controls=usb[usb.index('portMUX_TYPE localVolumeMux'):usb.index('volatile uint8_t selected=1;')]
playback=usb[usb.index('void playbackTask(void*)'):usb.index('\nvoid begin()')]
harness=r'''
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <vector>
#include <algorithm>
#include "LocalVolumeEncoder.h"
using std::min;using std::max;
#define ARDUINO_ISR_ATTR
using portMUX_TYPE=int;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(x) ((void)0)
#define portEXIT_CRITICAL(x) ((void)0)
#define portENTER_CRITICAL_ISR(x) ((void)0)
#define portEXIT_CRITICAL_ISR(x) ((void)0)
#define pdMS_TO_TICKS(x) (x)
#include "EsperdyneConfig.h"
constexpr uint32_t RATE=USB_SAMPLE_RATE;constexpr size_t FRAMES=RATE/1000;
constexpr size_t CHANNEL_COUNT=USB_CHANNELS,FRAME_BYTES=CHANNEL_COUNT*2,TONE_FRAMES=RATE/1000;
constexpr int I2S_NUM_1=1, ESP_OK=0;using esp_err_t=int;
template<typename T>T constrain(T x,T lo,T hi){return min(hi,max(lo,x));}
uint32_t millis(){return 0;}
void publishMeterPeaks(bool,const uint16_t*) {}
struct EndTest{};
std::vector<int16_t> rendered;int packetLimit=1,packets=0;bool rampToZero=false;
uint32_t toneUntil=1000,localFill=0,dacUnderruns=0,rxErrors=0,dacBytes=0;
int32_t playbackRatePpm=0,playPeak=0;int16_t sineTable[192];
'''+controls+r'''
struct MockAudio {
 float hostMaster=.8f,hostChannel=.5f;
 bool muted=false;
 bool isStreamingActiveRx(){if(rampToZero)setLocalPlaybackVolume(0);return false;}
 struct Buffer {void reset(){}} buffer;
 Buffer& bufferRx(){return buffer;}
 int available(){return 0;}
 size_t readBytes(uint8_t*,size_t){return 0;}
 bool isMute(int){return muted;}
 float volume(int channel){return channel==0?hostMaster:hostChannel;}
} audio;
esp_err_t i2s_write(int,const uint8_t* data,size_t n,size_t* done,int) {
 const int16_t* samples=reinterpret_cast<const int16_t*>(data);
 rendered.insert(rendered.end(),samples,samples+n/2);*done=n;
 if(++packets>=packetLimit)throw EndTest{};
 return ESP_OK;
}
'''+playback+r'''
void turn(LocalVolumeEncoder& v,bool increase){
 // Start and end at state 3; this matches the original Esperdyne direction.
 const uint8_t up[]={2,0,1,3},down[]={1,0,2,3};int completed=0;
 for(uint8_t state:increase?up:down)if(v.update(state))++completed;
 assert(completed==1);
}
void render(unsigned percent){
 rendered.clear();packets=0;setLocalPlaybackVolume(percent);
 for(auto& x:sineTable)x=10000;
 try{playbackTask(nullptr);}catch(const EndTest&){}
 assert(audio.hostMaster==.8f&&audio.hostChannel==.5f);
}
int main(){
 LocalVolumeEncoder v;v.reset(3,50);
 turn(v,true);assert(v.percent()==55);turn(v,false);assert(v.percent()==50);
 // Repeated turns at both stops cannot wrap or accumulate excess movement.
 for(int i=0;i<200;++i)turn(v,true);assert(v.percent()==100);
 turn(v,false);assert(v.percent()==95);
 for(int i=0;i<200;++i)turn(v,false);assert(v.percent()==0);
 turn(v,true);assert(v.percent()==5);
 // Contact bounce and invalid transitions cannot create a detent.
 v.reset(3,50);for(int i=0;i<50;++i){assert(!v.update(2));assert(!v.update(3));}assert(v.percent()==50);
 assert(!v.update(0));assert(v.percent()==50);v.reset(3,50);
 for(uint8_t state:{2,0,1})assert(!v.update(state));assert(v.percent()==50);
 assert(v.update(3));assert(v.percent()==55);
 for(unsigned percent:{0u,2u,50u,98u,100u}){
  render(percent);int expected=int(10000*.8f*.5f*percent/100);
  for(int16_t sample:rendered)assert(abs(int(sample)-expected)<=1);
  for(size_t i=0;i<rendered.size();i+=2)assert(rendered[i]==rendered[i+1]);
 }
 audio.muted=true;render(100);for(auto s:rendered)assert(s==0);audio.muted=false;
 // A local change is smoothed to zero within 10 ms, without altering host gain.
 packetLimit=12;rampToZero=true;render(100);
 assert(rendered.front()>3900);assert(rendered.back()==0);
 for(size_t i=2;i<rendered.size();i+=2)assert(rendered[i]<=rendered[i-2]);
 puts("PASS: encoder direction, detents, bounce, limits, immediate reversal, independent playback gain, host mute, stereo duplication and smoothing");
}
'''
path=build/'test.cpp';path.write_text(harness)
for profile in [1,2,3]:
 subprocess.run(['c++','-std=c++17',f'-DUSB_AUDIO_FORMAT={profile}','-I',str(sketch),str(path),'-o',str(build/'test')],check=True)
 subprocess.run([str(build/'test')],check=True)
main=(sketch/(sketch.name+'.ino')).read_text()
ui=main[main.index('void tickUsbLocalControls()'):main.index('\nbool usbBoot = false;')]
ui_harness=r'''
#include <cassert>
#include <cstdio>
#include <cstdint>
#define portENTER_CRITICAL(x) ((void)0)
#define portEXIT_CRITICAL(x) ((void)0)
bool USB_HAS_OUTPUT=true,usbOledReady=true;
uint32_t usbEncoderEvents=0,clockMs=0;int usbEncoderMux=0;
bool updateUsbMeters(){return false;}
int volumeDraws=0,statusDraws=0;uint32_t drawnPercent=0;
uint32_t millis(){return clockMs;}
namespace usb_interface {uint32_t percent=100;uint32_t localPlaybackVolume(){return percent;}}
void drawUsbVolumeScreen(uint32_t p){++volumeDraws;drawnPercent=p;}
void drawUsbScreen(){++statusDraws;}
'''+ui+r'''
int main(){
 tickUsbLocalControls();assert(volumeDraws==0&&statusDraws==0);
 clockMs=100;usbEncoderEvents=1;usb_interface::percent=95;tickUsbLocalControls();
 assert(volumeDraws==1&&drawnPercent==95);
 clockMs=110;usbEncoderEvents=2;usb_interface::percent=90;tickUsbLocalControls();
 assert(volumeDraws==1);clockMs=140;tickUsbLocalControls();assert(volumeDraws==2&&drawnPercent==90);
 clockMs=3109;tickUsbLocalControls();assert(statusDraws==0);
 clockMs=3110;tickUsbLocalControls();assert(statusDraws==1);
 // A turn at the maximum still opens the volume screen without wrapping.
 clockMs=3200;usbEncoderEvents=3;usb_interface::percent=100;tickUsbLocalControls();
 assert(volumeDraws==3&&drawnPercent==100);
 // Timeout remains correct across millis() rollover.
 clockMs=0xfffffff0;usbEncoderEvents=4;tickUsbLocalControls();
 clockMs=uint32_t(0xfffffff0u+2999u);tickUsbLocalControls();assert(statusDraws==1);
 clockMs=uint32_t(0xfffffff0u+3000u);tickUsbLocalControls();assert(statusDraws==2);
 USB_HAS_OUTPUT=false;clockMs+=100;usbEncoderEvents=5;int before=volumeDraws;
 tickUsbLocalControls();assert(volumeDraws==before);
 puts("PASS: volume-screen activation, refresh limit, three-second return, max-limit display, timer rollover and microphone-only exclusion");
}
'''
ui_path=build/'ui_test.cpp';ui_path.write_text(ui_harness)
subprocess.run(['c++','-std=c++17',str(ui_path),'-o',str(build/'ui_test')],check=True)
subprocess.run([str(build/'ui_test')],check=True)
