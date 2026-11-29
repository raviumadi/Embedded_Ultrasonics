from pathlib import Path
import subprocess,tempfile,sys
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'firmware/ESPERDYNE-V1.2'
source=(sketch/(sketch.name+'.ino')).read_text()
code=source[source.index('void usbEncoderTask('):source.index('void drawUsbVolumeScreen')]
assert 'attachInterrupt' not in source and 'portENTER_CRITICAL_ISR' not in source
assert 'portENTER_CRITICAL_ISR' not in (sketch/'UsbInterface.h').read_text()
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <algorithm>
#include "LocalVolumeEncoder.h"
using std::max;using TickType_t=uint32_t;
#define pdMS_TO_TICKS(x) TickType_t(x)
#define portENTER_CRITICAL(x) ((void)0)
#define portEXIT_CRITICAL(x) ((void)0)
constexpr int INPUT_PULLUP=1,ENCODER_A_PIN=6,ENCODER_B_PIN=5,OLED_WIDTH=128,SSD1306_BLACK=0,pdPASS=1;
bool USB_HAS_OUTPUT=true,usbOledReady=true;LocalVolumeEncoder usbVolumeEncoder;
int usbEncoderMux=0;uint32_t usbEncoderEvents=0;
std::vector<uint8_t> states;unsigned indexState=0;bool allocateOK=true,errorShown=false,errorLogged=false;
void (*createdTask)(void*)=nullptr;
struct EndTask{};
void pinMode(int p,int mode){assert((p==5||p==6)&&mode==INPUT_PULLUP);}
int digitalRead(int pin){assert(pin==5||pin==6);return pin==6?states[indexState]>>1:states[indexState]&1;}
TickType_t xTaskGetTickCount(){return 0;}
void vTaskDelayUntil(TickType_t* wake,TickType_t period){assert(period==1);*wake+=period;if(++indexState>=states.size())throw EndTask{};}
int xTaskCreatePinnedToCore(void(*fn)(void*),const char*,int stack,void*,int priority,void*,int core){assert(stack==3072&&priority==1&&core==0);if(!allocateOK)return 0;createdTask=fn;return pdPASS;}
namespace usb_interface {
 uint32_t volume=100;
 uint32_t localPlaybackVolume(){return volume;}
 void setLocalPlaybackVolume(uint32_t p){assert(p<=100);volume=p;}
 struct Log {void println(const char*){errorLogged=true;}} Console;
}
namespace normal_esperdyne {
 struct Screen {void setFont(){}void fillRect(int,int,int,int,int){}void setCursor(int,int){}void print(const char*){errorShown=true;}void display(){}} display;
}
'''+code+r'''
int main(){
 states={3,1,0,2,3,2,0,1,3,2,0,1,3,1,0,2,3};
 beginUsbLocalControls();assert(createdTask);
 try{createdTask(nullptr);}catch(const EndTask&){}
 assert(usb_interface::volume==95&&usbEncoderEvents==4);
 createdTask=nullptr;USB_HAS_OUTPUT=false;beginUsbLocalControls();assert(!createdTask);
 USB_HAS_OUTPUT=true;allocateOK=false;indexState=0;beginUsbLocalControls();assert(!createdTask&&errorShown&&errorLogged);
 puts("PASS: task-based encoder, 1ms scheduling, 5% steps/end stops, no GPIO ISRs, microphone exclusion and allocation failure reporting");
}
'''
root=Path(tempfile.mkdtemp(prefix='esperdyne-encoder-task-test-'));p=root/'test.cpp';p.write_text(harness)
subprocess.run(['c++','-std=c++17','-I',str(sketch),str(p),'-o',str(root/'test')],check=True);subprocess.run([str(root/'test')],check=True)
