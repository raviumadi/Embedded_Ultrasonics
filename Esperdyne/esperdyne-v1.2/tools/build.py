#!/usr/bin/env python3
"""Build one USB profile using the supplied patched library. Never flashes."""
from pathlib import Path
import argparse,os,shutil,subprocess
root=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('--format',choices=['mono192','stereo96','stereo48','stereo192'],default='mono192');a.add_argument('--role',choices=['mic','speaker','duplex'],default='duplex');a.add_argument('--boot',choices=['normal','usb'],default='normal');a.add_argument('--output',type=Path);opts=a.parse_args()
if opts.format=='stereo192' and opts.role=='duplex':a.error('192 kHz stereo duplex exceeds native USB bandwidth')
cli=os.environ.get('ARDUINO_CLI') or shutil.which('arduino-cli')
if not cli:
 candidate=Path('/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli')
 if candidate.exists():cli=str(candidate)
if not cli:a.error('Install arduino-cli or set ARDUINO_CLI to its executable')
fmt={'mono192':1,'stereo96':2,'stereo48':3,'stereo192':4}[opts.format];role={'mic':1,'speaker':2,'duplex':3}[opts.role]
out=(opts.output or root/'build'/(opts.format+'_'+opts.role+('_usbboot' if opts.boot=='usb' else ''))).resolve()
default_usb=int(opts.boot=='usb')
subprocess.run([cli,'compile','--fqbn','esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=default,FlashSize=16M,PSRAM=opi','--library',str(root/'vendor/arduino-audio-tools'),'--build-property',f'compiler.cpp.extra_flags=-DUSB_AUDIO_FORMAT={fmt} -DUSB_AUDIO_ROLE={role} -DESPERDYNE_DEFAULT_USB={default_usb}','--build-path',str(out),str(root)],check=True)
print('Built '+opts.format+' '+opts.role+' at '+str(out))
