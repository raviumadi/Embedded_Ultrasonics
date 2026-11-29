from pathlib import Path
import sys,tempfile,subprocess
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'firmware/ESPERDYNE-V1.2'
root=Path(tempfile.mkdtemp(prefix='esperdyne-stereo96-test-'))
usb=(sketch/'UsbInterface.h').read_text();controls=usb[usb.index('portMUX_TYPE localVolumeMux'):usb.index('volatile uint8_t selected=1;')];playback=usb[usb.index('void playbackTask(void*)'):usb.index('\nvoid begin()')]
harness=r'''
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#ifndef USB_AUDIO_FORMAT
#define USB_AUDIO_FORMAT 2
#endif
#include "EsperdyneConfig.h"
using std::min;using std::max;using portMUX_TYPE=int;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(x) ((void)0)
#define portEXIT_CRITICAL(x) ((void)0)
#define pdMS_TO_TICKS(x) (x)
constexpr uint32_t RATE=USB_SAMPLE_RATE;
constexpr size_t FRAMES=RATE/1000,CHANNEL_COUNT=USB_CHANNELS,FRAME_BYTES=CHANNEL_COUNT*2,TONE_FRAMES=RATE/1000;
constexpr int I2S_NUM_1=1,ESP_OK=0;using esp_err_t=int;
template<typename T>T constrain(T x,T lo,T hi){return min(hi,max(lo,x));}
uint32_t millis(){return 0;}
uint32_t toneUntil=0,localFill=0,dacUnderruns=0,rxErrors=0,dacBytes=0;
int32_t playbackRatePpm=0,playPeak=0;int16_t sineTable[TONE_FRAMES];
void publishMeterPeaks(bool,const uint16_t*) {}
struct EndTest{};std::vector<int16_t> rendered;
'''+controls+r'''
struct Audio {
 std::vector<int16_t> input;size_t consumed=0;bool muteRight=false;
 bool isStreamingActiveRx(){return true;}
 struct Buffer{void reset(){}} buffer;Buffer& bufferRx(){return buffer;}
 int available(){return int((input.size()-consumed)*2);}
 size_t readBytes(uint8_t*dest,size_t n){n=min(n,size_t(available()));memcpy(dest,input.data()+consumed,n);consumed+=n/2;return n;}
 bool isMute(int ch){return ch==2&&muteRight;}
 float volume(int ch){return ch==0?.8f:(ch==1?.5f:.25f);}
} audio;
esp_err_t i2s_write(int,const uint8_t*src,size_t n,size_t*done,int){
 const auto*p=reinterpret_cast<const int16_t*>(src);rendered.assign(p,p+n/2);*done=n;throw EndTest{};
}
'''+playback+r'''
void run(bool mute){
 audio.input.clear();audio.consumed=0;audio.muteRight=mute;
 for(int i=0;i<1920;++i){audio.input.push_back(1000+i);audio.input.push_back(-2*(1000+i));}
 setLocalPlaybackVolume(50);rendered.clear();
 try{playbackTask(nullptr);}catch(const EndTest&){}
 assert(rendered.size()==FRAMES*2);
 for(size_t i=0;i<rendered.size();i+=2){
  assert(rendered[i]>0);
  if(mute)assert(rendered[i+1]==0);
  else {assert(rendered[i+1]<0);assert(abs(int(rendered[i])+int(rendered[i+1]))<=1);}
 }
}
int main(){run(false);run(true);puts("PASS: stereo FIFO/frame alignment, independent channel gain/mute, local gain and shared ASRC phase");}
'''
(root/'stereo.cpp').write_text(harness);
for profile in [2,3,4]:
 subprocess.run(['c++','-O2','-std=c++17',f'-DUSB_AUDIO_FORMAT={profile}',f'-DUSB_AUDIO_ROLE={2 if profile==4 else 3}','-I',str(sketch),str(root/'stereo.cpp'),'-o',str(root/'stereo')],check=True)
 subprocess.run([str(root/'stereo')],check=True)
