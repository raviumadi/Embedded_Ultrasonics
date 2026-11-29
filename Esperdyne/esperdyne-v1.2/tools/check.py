#!/usr/bin/env python3
"""Run portable source-level checks; never connects to or flashes a device."""
from pathlib import Path
import subprocess,sys,json
root=Path(__file__).resolve().parents[1]
checks=['check_boot.py','test_encoder_task.py','test_listening_modes.py','test_live_meter.py','test_usb_meters.py','test_local_volume.py','test_capture.py','test_stereo96.py','test_profiles.py']
for name in checks:
 print('Checking '+name,flush=True)
 subprocess.run([sys.executable,str(root/'tests/host'/name),str(root)],check=True)
print('All source-level checks passed; no hardware test or upload was performed.')
