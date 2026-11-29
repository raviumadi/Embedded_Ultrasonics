from pathlib import Path
import subprocess,tempfile,sys
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'firmware/ESPERDYNE-V1.2'
s=(sketch/'UsbInterface.h').read_text();code=s[s.index('float inputGain('):s.index('// Playback uses')]
harness=r'''
#include <cassert>
#include <cstdint>
#include <cmath>
#include <cstdio>
#include <vector>
#include <algorithm>
#include "EsperdyneConfig.h"
using std::min;using std::max;
constexpr uint32_t RATE=USB_SAMPLE_RATE,ADC_RATE=RATE;
constexpr size_t CHANNEL_COUNT=USB_CHANNELS,FRAMES=RATE/1000,ADC_FRAMES=ADC_RATE/1000,FRAME_BYTES=CHANNEL_COUNT*2;
constexpr int ESP_OK=0,I2S_NUM_0=0,I2S_EVENT_RX_Q_OVF=1,pdTRUE=1;
#define pdMS_TO_TICKS(x) (x)
using esp_err_t=int;struct i2s_event_t{int type;};int adcEvents=0;
unsigned adcBytes=0,adcOverruns=0,captureDspUs=0;int32_t adcPeak[2]={0,0};uint8_t selected=1;
uint32_t micros(){return 0;}void vTaskDelay(int){}int xQueueReceive(int,i2s_event_t*,int){return 0;}
void publishMeterPeaks(bool,const uint16_t*) {}
struct EndTest{};std::vector<int16_t> received;
struct Audio {
 float captureGain(uint8_t ch){return ch==1?.5f:.25f;}
 bool isMute(int){return false;}float volume(int ch){return ch==0?1.0f:(ch==1?.5f:.25f);}
 bool isStreamingActiveTx(){return true;}
 void write(uint8_t*p,size_t n){auto*s=reinterpret_cast<int16_t*>(p);received.assign(s,s+n/2);throw EndTest{};}
} audio;
esp_err_t i2s_read(int,void*dst,size_t n,size_t*done,int){
 auto*p=reinterpret_cast<int16_t*>(dst);for(size_t i=0;i<n/4;++i){p[2*i]=1000+i;p[2*i+1]=-2*(1000+i);}*done=n;return ESP_OK;
}
'''+code+r'''
int main(){try{captureTask(nullptr);}catch(const EndTest&){}
 assert(received.size()*2==FRAMES*FRAME_BYTES);
 for(size_t i=0;i<FRAMES;++i){
  if(CHANNEL_COUNT==2){assert(received[2*i]==int16_t((1000+i)*.5f));assert(received[2*i+1]==int16_t((-2000-2*int(i))*.25f));}
  else assert(received[i]==-1000-int(i));
 }
 puts("PASS: native-rate capture, stereo slots/per-channel gain, mono slot selection and format-sized packets");
}
'''
root=Path(tempfile.mkdtemp(prefix='esperdyne-capture-test-'));p=root/'test.cpp';p.write_text(harness)
for profile in [1,2,3,4]:
 subprocess.run(['c++','-std=c++17',f'-DUSB_AUDIO_FORMAT={profile}',f'-DUSB_AUDIO_ROLE={1 if profile==4 else 3}','-I',str(sketch),str(p),'-o',str(root/'test')],check=True);subprocess.run([str(root/'test')],check=True)
