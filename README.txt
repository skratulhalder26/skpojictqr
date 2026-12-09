# Quick QR Scanner (Windows)

## What it does
- Runs in the Windows notification area (system tray).
- Press **Ctrl + Space** to capture the combined Windows desktop and scan for QR codes.
- Opens detected `http://` and `https://` QR links in new browser tabs.
- Tray menu includes **Scan now**, **Start with Windows**, and **Exit**.

## Build a standalone EXE
1. Install Python 3.10 or newer from https://www.python.org/downloads/windows/
   - During setup, enable **Add Python to PATH**.
2. Extract this ZIP to a normal folder.
3. Double-click `build.bat`.
4. When it finishes, find `QuickQRScanner.exe` inside the `dist` folder.
5. Run the EXE. It will appear in the Windows system tray.

## Run without building an EXE
Double-click `run.bat`, or run `python app.py` from this folder.

## Notes
- This app captures the whole virtual desktop (all connected monitors) when the shortcut is pressed.
- It only opens web links using HTTP or HTTPS. Other QR contents are ignored.
- If several web QR codes are visible, each unique link is opened in a new tab.
- Windows or another program may already use Ctrl+Space. If the shortcut cannot be registered, close the conflicting app or change its shortcut.
- The app needs screen-capture permission if Windows security software prompts for it.
- The QR image is processed locally; screenshots are not uploaded.
- To exit, right-click the tray icon and choose **Exit**.
- The app writes diagnostic information to `%LOCALAPPDATA%\QuickQRScanner\scanner.log`.

## Privacy
Screen capture happens only after you press the hotkey or choose Scan now. The app does not continuously record the screen.
