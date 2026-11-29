#pragma once
#include "EsperdyneConfig.h"
// Esperdyne full-duplex USB Audio prototype: 192 kHz mono IN and mono OUT.
// ADC setup derived from Ravi Umadi's Esperdyne v1.1 (CC-BY-SA 4.0).
// Uses Phil Schatzmann's AudioTools (GPLv3) and the local S3 recovery patch.
#define USB_AUDIO_EXTRA_PACKET_SAMPLES 0
#include "AudioTools.h"
#include "AudioTools/Communication/USB/USBAudioStream.h"
#include "driver/i2s.h"
#include "soc/usb_dwc_struct.h"
#include "esp32-hal-tinyusb.h"
#if !defined(CONFIG_IDF_TARGET_ESP32S3) || TUSB_VERSION_NUMBER != 2001
#error This compact FIFO layout requires ESP32-S3 and the tested TinyUSB 0.20.1 core.
#endif

namespace usb_interface {
using namespace audio_tools;
constexpr uint32_t RATE=USB_SAMPLE_RATE;
constexpr size_t CHANNEL_COUNT=USB_CHANNELS;
constexpr size_t FRAMES=RATE/1000, FRAME_BYTES=CHANNEL_COUNT*sizeof(int16_t);
constexpr uint32_t ADC_RATE=RATE;
constexpr size_t ADC_FRAMES=ADC_RATE/1000;
constexpr size_t TONE_FRAMES=RATE/1000;
static_assert(FRAMES*FRAME_BYTES <= (USB_AUDIO_FORMAT==USB_STEREO_192K ? 768 : 384), "USB audio packet exceeds profile limit");

#if USB_AUDIO_FORMAT == USB_STEREO_192K && USB_AUDIO_ROLE == USB_MIC
// A 768-byte IN FIFO leaves no room for CDC. Diagnostics use the COM/UART
// connector; native USB exposes only audio and needs manual BOOT for uploads.
HardwareSerial &Console=Serial0;
#else
// Reserve a smaller, unused CDC notification packet, keeping bulk serial at 64.
// Register before USBCDC's constructor; the core's later duplicate registration
// is rejected without replacing this callback. The existing CDC class is reused.
static uint16_t compactCdcDescriptor(uint8_t* dst,uint8_t* itf) {
  uint8_t str=tinyusb_add_string_descriptor("Esperdyne diagnostics");
  uint8_t desc[TUD_CDC_DESC_LEN]={TUD_CDC_DESCRIPTOR(*itf,str,0x85,8,0x03,0x84,64)};
  memcpy(dst,desc,sizeof(desc));*itf+=2;return sizeof(desc);
}
struct RegisterCompactCDC {
  RegisterCompactCDC(){tinyusb_enable_interface(USB_INTERFACE_CDC,TUD_CDC_DESC_LEN,compactCdcDescriptor);}
} registerCDC;
USBCDC Console;
#endif

// The installed DWC2 OUT allocator reserves two maximum-size packets. At 192 kHz
// this exceeds the S3 FIFO pool. Use the documented one-packet minimum instead:
// 13 SETUP words + 1 global NAK + packet words + 1 status + 2 per physical OUT EP.
// Verify against the actual lowest allocated TX FIFO before writing GRXFSIZ.
class CompactBackend:public USBAudioBackendTinyUSB {
 public:
  uint32_t rxWords=0,txFloor=0;bool rxAllocated=false;
  bool isoAllocEndpoint(uint8_t port,uint8_t ep,uint16_t packet) override {
#if USB_AUDIO_FORMAT == USB_STEREO_192K && USB_AUDIO_ROLE == USB_MIC
    if((ep&0x80) && packet==768) {
      // Control-only OUT: one 64-byte packet plus SETUP/status/EP overhead.
      // 45 RX words + 16 EP0 TX words + 192 audio TX words = 253/256.
      USB_DWC.grxfsiz_reg.rxfdep=45;
      rxWords=45;
    }
#endif
    if(!(ep&0x80)) {
      uint32_t floor=USB_DWC.gnptxfsiz_reg.nptxfstaddr;
      for(int i=0;i<4;i++) if(USB_DWC.dieptxf_regs[i].inepntxfdep)
        floor=min(floor,uint32_t(USB_DWC.dieptxf_regs[i].inepntxfstaddr));
      uint32_t needed=13+1+(packet+3)/4+1+2*7;
      txFloor=floor;rxWords=max(uint32_t(USB_DWC.grxfsiz_reg.rxfdep),needed);
      if(rxWords>floor) return false;
      USB_DWC.grxfsiz_reg.rxfdep=rxWords;rxAllocated=true;return true;
    }
    return USBAudioBackendTinyUSB::isoAllocEndpoint(port,ep,packet);
  }
};
class DuplexAudio:public USBAudioDeviceESP32 {
 public: CompactBackend compact;
 protected: USBAudioBackend& backend() override {return compact;}
};
DuplexAudio audio;
// Separate device-side attenuation; never changes USB feature-unit volume.
portMUX_TYPE localVolumeMux = portMUX_INITIALIZER_UNLOCKED;
uint32_t localPlaybackPercent = 100;
uint32_t localPlaybackVolume() {
  portENTER_CRITICAL(&localVolumeMux);
  const uint32_t percent = localPlaybackPercent;
  portEXIT_CRITICAL(&localVolumeMux);
  return percent;
}
void setLocalPlaybackVolume(uint32_t percent) {
  portENTER_CRITICAL(&localVolumeMux);
  localPlaybackPercent = percent > 100 ? 100 : percent;
  portEXIT_CRITICAL(&localVolumeMux);
}
volatile uint8_t selected=1;
volatile uint32_t adcBytes=0,dacBytes=0,adcOverruns=0,dacUnderruns=0;
volatile int32_t adcPeak[2]={0,0},playPeak=0;
volatile uint32_t localFill=0,toneUntil=0;
volatile uint32_t rxErrors=0;
volatile uint32_t captureDspUs=0;
volatile int32_t playbackRatePpm=0;
// UI peaks are independent of the once-per-second diagnostic counters.
// Workers publish once per block; OLED consumes under the same cross-core lock.
portMUX_TYPE meterMux=portMUX_INITIALIZER_UNLOCKED;
uint16_t meterInput[2]={0,0},meterOutput[2]={0,0};
void publishMeterPeaks(bool input,const uint16_t peaks[2]) {
  portENTER_CRITICAL(&meterMux);
  uint16_t *dst=input?meterInput:meterOutput;
  for(unsigned ch=0;ch<2;++ch)if(peaks[ch]>dst[ch])dst[ch]=peaks[ch];
  portEXIT_CRITICAL(&meterMux);
}
void takeMeterPeaks(uint16_t input[2],uint16_t output[2]) {
  portENTER_CRITICAL(&meterMux);
  for(unsigned ch=0;ch<2;++ch) {
    input[ch]=meterInput[ch];output[ch]=meterOutput[ch];
    meterInput[ch]=meterOutput[ch]=0;
  }
  portEXIT_CRITICAL(&meterMux);
}
QueueHandle_t adcEvents=nullptr;
bool inputOK=false,outputOK=false;
int16_t sineTable[TONE_FRAMES];

bool startI2S(i2s_port_t port,bool input) {
  i2s_config_t c={};c.mode=(i2s_mode_t)(I2S_MODE_MASTER|(input?I2S_MODE_RX:I2S_MODE_TX));
  c.sample_rate=input?ADC_RATE:RATE;c.bits_per_sample=I2S_BITS_PER_SAMPLE_16BIT;
  c.channel_format=I2S_CHANNEL_FMT_RIGHT_LEFT;c.communication_format=I2S_COMM_FORMAT_STAND_I2S;
  c.intr_alloc_flags=ESP_INTR_FLAG_LEVEL1;c.dma_buf_count=8;c.dma_buf_len=input?ADC_FRAMES:FRAMES;
  c.use_apll=false;
  const unsigned mclkMultiple=input ? 24576000/RATE : 128;
  c.fixed_mclk=c.sample_rate*mclkMultiple;
  c.mclk_multiple=input&&RATE==48000 ? I2S_MCLK_MULTIPLE_512 :
    (input&&RATE==96000 ? I2S_MCLK_MULTIPLE_256 : I2S_MCLK_MULTIPLE_128);
  c.tx_desc_auto_clear=!input;
  i2s_pin_config_t p={};p.mck_io_num=input?42:I2S_PIN_NO_CHANGE;
  p.bck_io_num=input?39:15;p.ws_io_num=input?41:17;
  p.data_out_num=input?I2S_PIN_NO_CHANGE:16;p.data_in_num=input?40:I2S_PIN_NO_CHANGE;
  esp_err_t e=i2s_driver_install(port,&c,input?16:0,input?&adcEvents:nullptr);
  if(e!=ESP_OK)return false;
  if(i2s_set_pin(port,&p)!=ESP_OK){i2s_driver_uninstall(port);return false;}
  if(!input)i2s_zero_dma_buffer(port);
  return true;
}

// In simplex mode AudioTools stores the single feature unit in volume()/isMute().
float inputGain(uint8_t channel=1) {
  if(USB_AUDIO_ROLE == USB_DUPLEX) return audio.captureGain(channel);
  return (audio.isMute(0)||audio.isMute(channel)) ? 0.0f : audio.volume(0)*audio.volume(channel);
}

void captureTask(void*) {
  int16_t in[ADC_FRAMES*2],out[FRAMES*CHANNEL_COUNT];
  for(;;) {
    size_t n=0;esp_err_t e=i2s_read(I2S_NUM_0,in,sizeof(in),&n,pdMS_TO_TICKS(20));
    if(e!=ESP_OK&&n==0){vTaskDelay(1);continue;}
    n-=n%4;adcBytes+=n;
    const uint32_t dspStart=micros();
    size_t outputFrames=0;
    uint16_t blockPeaks[2]={0,0};
    const float gains[2]={inputGain(1),inputGain(CHANNEL_COUNT==2?2:1)};
    for(size_t i=0;i<n/4;i++) {
      for(int ch=0;ch<2;ch++) {
        const uint16_t magnitude=uint16_t(abs(int32_t(in[2*i+ch])));
        adcPeak[ch]=max(int32_t(adcPeak[ch]),int32_t(magnitude));
        blockPeaks[ch]=max(blockPeaks[ch],magnitude);
      }
#if USB_AUDIO_FORMAT != USB_MONO_192K
      out[2*outputFrames]=int16_t(in[2*i]*gains[0]);
      out[2*outputFrames+1]=int16_t(in[2*i+1]*gains[1]);
      ++outputFrames;
#else
      out[outputFrames++]=int16_t(in[2*i+selected]*gains[0]);
#endif
    }
    publishMeterPeaks(true,blockPeaks);
    captureDspUs=micros()-dspStart;
    if(audio.isStreamingActiveTx())audio.write((uint8_t*)out,outputFrames*FRAME_BYTES);
    i2s_event_t ev;
    while(adcEvents&&xQueueReceive(adcEvents,&ev,0)==pdTRUE)
      if(ev.type==I2S_EVENT_RX_Q_OVF)adcOverruns++;
  }
}

// Playback uses a small adaptive linear resampler so the DAC's hardware clock
// can differ slightly from the host clock without recurring FIFO underruns.
void playbackTask(void*) {
  constexpr unsigned CAP=8192/CHANNEL_COUNT,TARGET=RATE*8/1000;
  int16_t fifo[CAP*CHANNEL_COUNT],usb[FRAMES*CHANNEL_COUNT*4],out[FRAMES*2];
  unsigned read=0,count=0,phaseTone=0;double phase=0,fillAverage=TARGET;
  bool primed=false,wasActive=false;
  float localGain=localPlaybackVolume()/100.0f;
  constexpr float localGainStep=1.0f/(RATE*0.01f);
  for(;;) {
    bool active=audio.isStreamingActiveRx();
    if(active&&!wasActive){read=0;count=0;phase=0;primed=false;fillAverage=TARGET;}
    if(!active&&wasActive){audio.bufferRx().reset();read=0;count=0;primed=false;}
    wasActive=active;
    while(active&&audio.available()>=int(FRAME_BYTES)&&count<CAP-2) {
      size_t availableFrames=audio.available()/FRAME_BYTES;
      size_t want=min(sizeof(usb)/FRAME_BYTES,min(availableFrames,size_t(CAP-count)))*FRAME_BYTES;
      size_t n=audio.readBytes((uint8_t*)usb,want);
      if(!n)break;
      for(size_t i=0;i<n/FRAME_BYTES;i++) {
        for(size_t ch=0;ch<CHANNEL_COUNT;ch++)
          fifo[((read+count)%CAP)*CHANNEL_COUNT+ch]=usb[i*CHANNEL_COUNT+ch];
        ++count;
      }
    }
    if(!primed&&count>=TARGET)primed=true;
    fillAverage=.99*fillAverage+.01*count;
    double step=1.0+max(-.01,min(.01,(fillAverage-TARGET)*.00001));
    playbackRatePpm=int32_t((step-1.0)*1000000);
    bool testTone=(int32_t(toneUntil-millis())>0);
    float gains[2];
    for(size_t ch=0;ch<2;ch++) {
      const uint8_t usbChannel=CHANNEL_COUNT==2?ch+1:1;
      gains[ch]=(audio.isMute(0)||audio.isMute(usbChannel))?0.0f:audio.volume(0)*audio.volume(usbChannel);
    }
    const float localTarget=localPlaybackVolume()/100.0f;
    uint16_t blockPeaks[2]={0,0};
    for(unsigned i=0;i<FRAMES;i++) {
      if(localGain<localTarget)localGain=min(localTarget,localGain+localGainStep);
      else if(localGain>localTarget)localGain=max(localTarget,localGain-localGainStep);
      int32_t values[2]={0,0};
      if(active&&primed&&count>=2) {
        for(size_t ch=0;ch<CHANNEL_COUNT;ch++) {
          int32_t a=fifo[read*CHANNEL_COUNT+ch],b=fifo[((read+1)%CAP)*CHANNEL_COUNT+ch];
          values[ch]=int32_t(a+(b-a)*phase);
        }
        phase+=step;unsigned used=unsigned(phase);phase-=used;
        used=min(used,count);read=(read+used)%CAP;count-=used;
      }else if(active&&primed){dacUnderruns++;primed=false;phase=0;}
      if(CHANNEL_COUNT==1)values[1]=values[0];
      if(testTone){values[0]=values[1]=sineTable[phaseTone];phaseTone=(phaseTone+1)%TONE_FRAMES;}
      for(size_t ch=0;ch<2;ch++) {
        int32_t value=int32_t(values[ch]*gains[ch]*localGain);
        value=constrain(value,-32768,32767);out[2*i+ch]=int16_t(value);
        playPeak=max(int32_t(playPeak),abs(value));
        blockPeaks[ch]=max(blockPeaks[ch],uint16_t(abs(value)));
      }
    }
    publishMeterPeaks(false,blockPeaks);
    localFill=count;
    size_t done=0;
    while(done<sizeof(out)) {
      size_t n=0;esp_err_t e=i2s_write(I2S_NUM_1,(uint8_t*)out+done,sizeof(out)-done,&n,pdMS_TO_TICKS(20));
      done+=n;if(e!=ESP_OK&&!n){rxErrors++;break;}
    }
    dacBytes+=done;
  }
}

void begin() {
  Console.begin(115200);
#if !(USB_AUDIO_FORMAT == USB_STEREO_192K && USB_AUDIO_ROLE == USB_MIC)
  Console.setTxTimeoutMs(5);
#endif
  AudioToolsLogger.begin(Console,AudioToolsLogLevel::Warning);
  inputOK=!USB_HAS_INPUT || startI2S(I2S_NUM_0,true);
  outputOK=!USB_HAS_OUTPUT || startI2S(I2S_NUM_1,false);
  for(size_t i=0;i<TONE_FRAMES;i++)sineTable[i]=int16_t(1036*sinf(2*PI*i/TONE_FRAMES)); // -30 dBFS test only.
  auto c=audio.defaultConfig(USB_AUDIO_ROLE == USB_MIC ? TX_MODE : (USB_AUDIO_ROLE == USB_SPEAKER ? RX_MODE : RXTX_MODE));c.sample_rate=RATE;c.channels=CHANNEL_COUNT;c.bits_per_sample=16;
#if USB_AUDIO_FORMAT == USB_STEREO_192K
  c.product=USB_AUDIO_ROLE==USB_MIC?"Esperdyne Mic 192k Stereo":"Esperdyne Speaker 192k Stereo";
  c.serial=USB_AUDIO_ROLE==USB_MIC?"ESPERDYNE-MIC-192S-001":"ESPERDYNE-SPK-192S-001";
#elif USB_AUDIO_FORMAT == USB_STEREO_48K
  c.product=USB_AUDIO_ROLE==USB_MIC?"Esperdyne Mic 48k Stereo":(USB_AUDIO_ROLE==USB_SPEAKER?"Esperdyne Speaker 48k Stereo":"Esperdyne Duplex 48k Stereo");
  c.serial=USB_AUDIO_ROLE==USB_MIC?"ESPERDYNE-MIC-48S-001":(USB_AUDIO_ROLE==USB_SPEAKER?"ESPERDYNE-SPK-48S-001":"ESPERDYNE-DUP-48S-001");
#elif USB_AUDIO_FORMAT == USB_STEREO_96K
  c.product=USB_AUDIO_ROLE==USB_MIC?"Esperdyne Mic 96k Stereo":(USB_AUDIO_ROLE==USB_SPEAKER?"Esperdyne Speaker 96k Stereo":"Esperdyne Duplex 96k Stereo");
  c.serial=USB_AUDIO_ROLE==USB_MIC?"ESPERDYNE-MIC-96S-001":(USB_AUDIO_ROLE==USB_SPEAKER?"ESPERDYNE-SPK-96S-001":"ESPERDYNE-DUP-96S-001");
#else
  c.product=USB_AUDIO_ROLE == USB_MIC ? "Esperdyne Mic 192k" : (USB_AUDIO_ROLE == USB_SPEAKER ? "Esperdyne Speaker 192k" : "Esperdyne Duplex 192k");
  c.serial=USB_AUDIO_ROLE == USB_MIC ? "ESPERDYNE-COMBO-MIC-001" : (USB_AUDIO_ROLE == USB_SPEAKER ? "ESPERDYNE-COMBO-SPK-001" : "ESPERDYNE-COMBO-DUP-001");
#endif
  c.self_powered=false;c.begin_usb=false;c.enable_multi_sample_rate=false;
  c.enable_feedback_ep=false;c.rx_start_fill_percent=0;c.fifo_packets=96;
  bool ok=audio.begin(c);USB.begin();
  if(!inputOK||!outputOK||!ok)for(;;){Console.printf("INIT adc=%d dac=%d usb=%d\n",inputOK,outputOK,ok);delay(1000);}
  // Start playback first. Stereo capture runs on core 0 so it cannot
  // preempt the Arduino setup/UI task before the other workers are created.
  if(USB_HAS_OUTPUT) xTaskCreatePinnedToCore(playbackTask,"DAC playback",24576,nullptr,3,nullptr,1);
  if(USB_HAS_INPUT) xTaskCreatePinnedToCore(captureTask,"ADC capture",4096,nullptr,3,nullptr,CHANNEL_COUNT==2?0:1);

}
void tick() {
  while(Console.available()) {
    char c=Console.read();if(CHANNEL_COUNT==1&&c=='l')selected=0;if(CHANNEL_COUNT==1&&c=='r')selected=1;if(c=='t')toneUntil=millis()+3000;
  }
  static uint32_t last=0;
  if(millis()-last>=1000) {
    last=millis();
    Console.printf("in=%d out=%d adc=%lu dac=%lu peak=%ld,%ld playpeak=%ld in_ok=%lu in_fail=%lu out_pkts=%lu out_bytes=%lu out_drop=%lu fifo=%lu under=%lu adc_over=%lu write_err=%lu rxwords=%lu txfloor=%lu alloc=%d heap=%u ppm=%ld capgain=%.5f outgain=%.5f localvol=%lu dsp_us=%lu\n",
      audio.isStreamingActiveTx(),audio.isStreamingActiveRx(),(unsigned long)adcBytes,(unsigned long)dacBytes,
      (long)adcPeak[0],(long)adcPeak[1],(long)playPeak,(unsigned long)audio.dbgXferSuccess,(unsigned long)audio.dbgXferFailed,
      (unsigned long)audio.getRxXferCount(),(unsigned long)audio.getRxTotalBytes(),(unsigned long)audio.getRxDroppedBytes(),
      (unsigned long)localFill,(unsigned long)dacUnderruns,(unsigned long)adcOverruns,(unsigned long)rxErrors,
      (unsigned long)audio.compact.rxWords,(unsigned long)audio.compact.txFloor,audio.compact.rxAllocated,ESP.getFreeHeap(),(long)playbackRatePpm,inputGain(),(audio.isMute(0)||audio.isMute(1))?0.0f:audio.volume(0)*audio.volume(1), (unsigned long)localPlaybackVolume(),(unsigned long)captureDspUs);
    adcPeak[0]=adcPeak[1]=playPeak=0;
  }
  delay(1);
}

}
