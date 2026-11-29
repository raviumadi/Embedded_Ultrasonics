from pathlib import Path
import subprocess,sys,tempfile
root=Path(tempfile.mkdtemp(prefix='esperdyne-boot-test-'))
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
source=(sketch/(sketch.name+'.ino')).read_text()
start=source.index('void waitForUsbKnobRelease()');brace=source.index('{',start);depth=1;end=brace+1
while depth:
 depth+=(source[end]=='{')-(source[end]=='}');end+=1
wait=source[start:end]+'\n';routing=source[source.index('bool usbBoot = false;'):]
stubs=r'''
#include <cassert>
#include <cstdio>
#include <vector>
#include "EsperdyneConfig.h"
#define INPUT_PULLUP 1
#define LOW 0
#define HIGH 1
#define SSD1306_SWITCHCAPVCC 2
std::vector<int> samples;unsigned cursor;int normalStarts,usbStarts,normalTicks,usbTicks,controlsStarts,releaseScreens,statusScreens;
bool usbOledReady=false,displayReady=true,holdForever=false,expectedHeld=false;
struct StillHeld{};
void pinMode(int,int){}
void delay(int ms){if(holdForever&&cursor>100){assert(ms==5);throw StillHeld{};}}
int digitalRead(int pin){assert(pin==4);if(cursor>=samples.size()){assert(holdForever);++cursor;return LOW;}return samples[cursor++];}
void assertReleased(){if(expectedHeld){assert(cursor>=21);for(unsigned i=cursor-10;i<cursor;++i)assert(samples[i]==HIGH);}}
struct WireStub{void begin(){}}Wire;
namespace normal_esperdyne{
 struct Screen{bool begin(int,int){return displayReady;}}display;
 void setup(){assertReleased();++normalStarts;}void loop(){++normalTicks;}
}
namespace usb_interface{
 void begin(){assertReleased();++usbStarts;}void tick(){++usbTicks;}
}
void drawUsbScreen(){++statusScreens;}
void drawUsbReleaseScreen(bool selected){assert(selected==(bool(ESPERDYNE_DEFAULT_USB)!=expectedHeld));++releaseScreens;assert(usbStarts==0&&normalStarts==0&&controlsStarts==0);}
void beginUsbLocalControls(){assert(usbStarts==1);++controlsStarts;}
void tickUsbLocalControls(){}
'''
tests=r'''
void reset(){cursor=normalStarts=usbStarts=normalTicks=usbTicks=controlsStarts=releaseScreens=statusScreens=0;usbOledReady=false;displayReady=true;holdForever=false;expectedHeld=false;samples.clear();}
void run(int heldFrom,int releaseAt){
 reset();expectedHeld=heldFrom==0&&releaseAt==11;
 for(int i=0;i<11;++i)samples.push_back(i>=heldFrom&&i<releaseAt?LOW:HIGH);
 samples.insert(samples.end(),10,HIGH);setup();loop();
 bool expectedUSB=bool(ESPERDYNE_DEFAULT_USB)!=expectedHeld;
 assert(usbBoot==expectedUSB);
 assert(usbStarts==int(expectedUSB)&&usbTicks==int(expectedUSB));
 assert(normalStarts==int(!expectedUSB)&&normalTicks==int(!expectedUSB));
 assert(controlsStarts==int(expectedUSB)&&releaseScreens==int(expectedHeld));
}
int main(){
 run(0,11);run(11,11);
 for(int i=1;i<11;++i)run(i,11);
 for(int i=1;i<11;++i)run(0,i);
 reset();expectedHeld=true;samples.assign(1011,LOW);samples.insert(samples.end(),10,HIGH);setup();
 assert(cursor==1021&&releaseScreens==1&&usbStarts+normalStarts==1);
 reset();expectedHeld=true;samples.assign(11,LOW);samples.insert(samples.end(),5,HIGH);samples.push_back(LOW);samples.insert(samples.end(),10,HIGH);setup();
 assert(cursor==27&&usbStarts+normalStarts==1);
 reset();expectedHeld=true;samples.assign(11,LOW);holdForever=true;
 try{setup();assert(false);}catch(const StillHeld&){}
 assert(usbStarts==0&&normalStarts==0&&controlsStarts==0&&releaseScreens==1&&statusScreens==0);
 reset();expectedHeld=true;displayReady=false;samples.assign(11,LOW);samples.insert(samples.end(),10,HIGH);setup();
 assert(usbStarts+normalStarts==1&&releaseScreens==0&&statusScreens==0);
 printf("26 boot cases passed with default USB=%d\n",ESPERDYNE_DEFAULT_USB);
}
'''
for default in [0,1]:
 src=root/'boot_test.cpp';src.write_text(stubs+wait+routing+tests)
 subprocess.run(['c++','-std=c++17',f'-DESPERDYNE_DEFAULT_USB={default}','-I'+str(sketch),str(src),'-o',str(root/'boot_test')],check=True)
 subprocess.run([str(root/'boot_test')],check=True)
invalid=subprocess.run(['c++','-std=c++17','-DESPERDYNE_DEFAULT_USB=2','-I'+str(sketch),'-fsyntax-only',str(src)],capture_output=True,text=True)
assert invalid.returncode and 'must be 0 or 1' in invalid.stderr
print('52 boot cases passed; invalid default rejected.')
