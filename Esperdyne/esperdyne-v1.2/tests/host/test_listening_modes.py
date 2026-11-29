from pathlib import Path
import subprocess,tempfile,sys
sketch=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'firmware/ESPERDYNE-V1.2'
root=Path(tempfile.mkdtemp(prefix='esperdyne-listening-test-'))
source=(sketch/'NormalEsperdyne.h').read_text()
ui=source[source.index('void drawUI() {'):source.index('void splashScreen()')]
stubs=r'''
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <random>
#include <algorithm>
#include "ListeningModes.h"
constexpr int OLED_WIDTH=128,OLED_HEIGHT=32;
int FreeSerif9pt7b;
bool oledOn=true;float carrierFreq1=45000,carrierFreq2=65000,outGain=.5f;int fileIndex=4;
ListeningModes listeningMode;
void drawMicBars(){}
struct Item{int x,y;std::string text;};
struct Screen {
 std::vector<Item> items;int x=0,y=0;
 void clearDisplay(){items.clear();}void setFont(const int* =nullptr){}void setTextSize(int){}
 void getTextBounds(const char*s,int,int,int16_t*x,int16_t*y,uint16_t*w,uint16_t*h){*x=*y=0;*w=strlen(s)*6;*h=8;}
 void setCursor(int a,int b){x=a;y=b;}
 void print(const char*s){items.push_back({x,y,s});}
 void print(int n){print(std::to_string(n).c_str());}
 void display(){}
} display;
'''
tests=r'''
float clip(float x){return std::max(-1.f,std::min(1.f,x));}
ListeningModes::StereoFrame oldHT(int16_t a,int16_t b,float gain,float sa,float sb,float& pa,float& pb,bool mixed){
 float x=a/32768.f*10.f*cosf(pa);pa+=sa;if(pa>2.f*M_PI)pa-=2.f*M_PI;x=clip(x*gain);
 float y=b/32768.f*10.f*cosf(pb);pb+=sb;if(pb>2.f*M_PI)pb-=2.f*M_PI;y=clip(y*gain);
 if(mixed){int16_t m=int16_t(clip((x+y)*.5f)*32767.f);return{m,m};}
 return{int16_t(x*32767.f),int16_t(y*32767.f)};
}
int main(){
 const char*labels[]={"MX-HT","ST-HT","MX-PT","ST-PT"};
 for(int i=0;i<4;++i){
  assert(strcmp(listeningMode.label(),labels[i])==0);
  drawUI();int units=0;bool editorOK=false,statusOK=false;
  for(auto &item:display.items){
   if(item.text=="kHz")++units;
   if(item.x==31&&item.y==21)editorOK=item.text==(i<2?"F":"V");
   if(item.x==0&&item.y==25)statusOK=item.text==labels[i];
   if(i>=2)assert(!((item.x==3||item.x==107)&&(item.y==0||item.y==21)));
  }
  assert(units==(i<2?2:0)&&editorOK&&statusOK);
  if(i>=2){for(int j=0;j<20;++j)listeningMode.toggleEdit();assert(!listeningMode.frequencyEditing());}
  listeningMode.next();
 }
 assert(listeningMode.mode()==ListeningModes::MX_HT&&listeningMode.frequencyEditing());
 listeningMode.toggleEdit();assert(!listeningMode.frequencyEditing());
 for(int i=0;i<4;++i)listeningMode.next();assert(!listeningMode.frequencyEditing());
 listeningMode.toggleEdit();assert(listeningMode.frequencyEditing());
 std::mt19937 rng(42);std::uniform_int_distribution<int> dist(-32768,32767);
 // Both HT paths must match the old processing, including phase progression.
 for(bool mixed:{true,false}){
  ListeningModes mode;if(!mixed)mode.next();float pa=.1f,pb=.3f,ra=pa,rb=pb;
  for(int i=0;i<10000;++i){int16_t a=dist(rng),b=dist(rng);
   auto actual=mode.process(a,b,.5f,1.4726216f,2.1271200f,pa,pb);
   auto expected=oldHT(a,b,.5f,1.4726216f,2.1271200f,ra,rb,mixed);
   assert(actual.left==expected.left&&actual.right==expected.right&&pa==ra&&pb==rb);
  }
 }
 // PT applies volume/mixing only, leaves channels and oscillator phases intact.
 for(bool mixed:{true,false}){
  ListeningModes mode;mode.next();mode.next();if(!mixed)mode.next();
  for(float gain:{0.f,.5f,1.f})for(int i=0;i<1000;++i){
   int16_t a=dist(rng),b=dist(rng);float pa=.25f,pb=.75f;
   auto out=mode.process(a,b,gain,1.47f,2.12f,pa,pb);
   assert(pa==.25f&&pb==.75f);
   if(mixed){assert(out.left==out.right);assert(abs(out.left-int((float(a)+b)*.5f*gain))<=1);}
   else {assert(abs(out.left-int(a*gain))<=1);assert(abs(out.right-int(b*gain))<=1);}
  }
 }
 ListeningHoldButton hold;int fired=0;
 for(uint32_t t=0;t<2000;++t)if(hold.update(true,t)){++fired;assert(t==500);}assert(fired==1);
 hold.update(false,2000);assert(!hold.update(true,2001));assert(!hold.update(true,2500));assert(hold.update(true,2501));
 ListeningHoldButton bounce;assert(!bounce.update(true,0));assert(!bounce.update(false,499));assert(!bounce.update(true,500));assert(!bounce.update(true,999));assert(bounce.update(true,1000));
 ListeningHoldButton wrap;assert(!wrap.update(true,0xffffff00));assert(wrap.update(true,uint32_t(0xffffff00u+500u)));
 ListeningPressButton press;assert(!press.update(true,0));assert(!press.update(true,29));assert(press.update(true,30));assert(!press.update(true,1000));assert(!press.update(false,1001));assert(!press.update(false,1031));assert(!press.update(true,1100));assert(press.update(true,1130));
 puts("PASS: four modes/labels, blank PT frequency fields, forced volume editing, HT edit restoration, 20000 bit-exact HT frames, 6000 PT frames, stereo/mix, phase preservation and one-action buttons");
}
'''
p=root/'test.cpp';p.write_text(stubs+ui+tests)
subprocess.run(['c++','-std=c++17','-I',str(sketch),str(p),'-o',str(root/'test')],check=True)
subprocess.run([str(root/'test')],check=True)
