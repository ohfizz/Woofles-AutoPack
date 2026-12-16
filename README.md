# Woofles AutoPack

Screen test tool for a Roblox Studio session. It watches for the Open Pack and Repack buttons and clicks them. F8 stops it from any window. Ctrl+C stops it while this window is focused. Moving the mouse to the top-left corner is the emergency stop.

## Run on Windows

The exe is 64-bit and does not need Python installed. It runs on 64-bit Windows 10 and Windows 11. It does not run on 32-bit Windows.

Keep these files in the same folder:

- `vvoofles.exe`
- `open_pack.png`
- `repack.png`
- `verification.png`
- `yes_button.png`

Double-click `vvoofles.exe`. The first launch can take a few seconds. The program loads those images from the folder the exe is in, so the exe will not find them if it is moved on its own.

## Run from source

```bat
pip install -r requirements.txt
python controller.py
```

Rebuild the exe from this folder:

```bat
python -m PyInstaller --onefile --console --clean --noconfirm --name vvoofles --distpath . controller.py
```
