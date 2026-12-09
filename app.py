import ctypes
import logging
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

import cv2
import mss
import numpy as np
import pystray
from PIL import Image, ImageDraw

APP_NAME = "Quick QR Scanner"
HOTKEY_TEXT = "Ctrl + Space"
LOG_PATH = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "QuickQRScanner" / "scanner.log"
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=str(LOG_PATH), level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")

# Windows RegisterHotKey: Ctrl + Space
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
MOD_CONTROL = 0x0002
VK_SPACE = 0x20
WM_HOTKEY = 0x0312
HOTKEY_ID = 1
WM_QUIT = 0x0012

def notify(title, message):
    try:
        if tray_icon:
            tray_icon.notify(message, title)
        else:
            user32.MessageBoxW(None, message, title, 0x40)
    except Exception:
        logging.exception("Notification failed")

def is_web_url(value):
    try:
        parsed = urlparse(value.strip())
        return parsed.scheme.lower() in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False

def scan_screens():
    found = []
    detector = cv2.QRCodeDetector()
    try:
        with mss.mss() as sct:
            # sct.monitors[0] is the combined virtual desktop; includes all monitors.
            shot = np.array(sct.grab(sct.monitors[0]))
            image = cv2.cvtColor(shot, cv2.COLOR_BGRA2BGR)

        try:
            result = detector.detectAndDecodeMulti(image)
            if result and len(result) >= 2 and result[0]:
                decoded = result[1]
                found.extend([x.strip() for x in decoded if x and x.strip()])
        except cv2.error:
            pass

        if not found:
            text, points, _ = detector.detectAndDecode(image)
            if text and text.strip():
                found.append(text.strip())

        # Preserve order while removing duplicates.
        return list(dict.fromkeys(found))
    except Exception:
        logging.exception("Screen scan failed")
        notify(APP_NAME, "স্ক্রিন স্ক্যান করা যায়নি। লগ ফাইল দেখুন।")
        return []

def scan_and_open():
    logging.info("Scan requested")
    values = scan_screens()
    urls = [v for v in values if is_web_url(v)]
    if not urls:
        notify(APP_NAME, "কোনো QR কোডের ওয়েব লিংক পাওয়া যায়নি।")
        return
    for url in urls:
        try:
            webbrowser.open_new_tab(url)
            time.sleep(0.25)
        except Exception:
            logging.exception("Could not open URL")
    notify(APP_NAME, f"{len(urls)}টি QR লিংক নতুন ট্যাবে খোলা হয়েছে।")

def make_icon():
    img = Image.new("RGB", (64, 64), (30, 41, 59))
    draw = ImageDraw.Draw(img)
    # Simple QR-like mark
    for x, y in [(10,10), (38,10), (10,38)]:
        draw.rectangle((x,y,x+15,y+15), outline="white", width=4)
        draw.rectangle((x+5,y+5,x+10,y+10), fill="white")
    for x,y in [(39,39),(48,39),(39,48),(52,52),(47,47)]:
        draw.rectangle((x,y,x+5,y+5), fill="white")
    return img

def startup_enabled():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
        try:
            winreg.QueryValueEx(key, "QuickQRScanner")
            return True
        except FileNotFoundError:
            return False
        finally:
            winreg.CloseKey(key)
    except Exception:
        return False

def set_startup(enabled):
    import winreg
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
    try:
        if enabled:
            if getattr(sys, "frozen", False):
                command = '"' + sys.executable + '"'
            else:
                pythonw = Path(sys.executable).with_name("pythonw.exe")
                command = '"' + str(pythonw if pythonw.exists() else sys.executable) + '" "' + str(Path(__file__).resolve()) + '"'
            winreg.SetValueEx(key, "QuickQRScanner", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "QuickQRScanner")
            except FileNotFoundError:
                pass
    finally:
        winreg.CloseKey(key)

def toggle_startup(icon, item):
    try:
        set_startup(not startup_enabled())
        notify(APP_NAME, "Windows startup setting updated.")
    except Exception:
        logging.exception("Startup setting failed")
        notify(APP_NAME, "Startup setting পরিবর্তন করা যায়নি।")

def quit_app(icon, item):
    icon.stop()
    user32.PostThreadMessageW(hotkey_thread_id, WM_QUIT, 0, 0)

tray_icon = None
hotkey_thread_id = None

def run_hotkey_loop():
    global hotkey_thread_id
    hotkey_thread_id = kernel32.GetCurrentThreadId()
    if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL, VK_SPACE):
        logging.error("Could not register Ctrl+Space hotkey")
        notify(APP_NAME, "Ctrl + Space শর্টকাটটি নিবন্ধন করা যায়নি। অন্য অ্যাপ এটি ব্যবহার করছে কি না দেখুন।")
        return
    notify(APP_NAME, "চালু হয়েছে। স্ক্যান করতে Ctrl + Space চাপুন।")
    msg = ctypes.wintypes.MSG()
    while True:
        result = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if result <= 0 or msg.message == WM_QUIT:
            break
        if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
            threading.Thread(target=scan_and_open, daemon=True).start()
    user32.UnregisterHotKey(None, HOTKEY_ID)

def main():
    global tray_icon
    if os.name != "nt":
        print("This app is designed for Windows.")
        return
    import ctypes.wintypes
    tray_icon = pystray.Icon(
        "QuickQRScanner",
        make_icon(),
        APP_NAME,
        menu=pystray.Menu(
            pystray.MenuItem("Scan now  (Ctrl + Space)", lambda icon, item: threading.Thread(target=scan_and_open, daemon=True).start()),
            pystray.MenuItem("Start with Windows", toggle_startup, checked=lambda item: startup_enabled()),
            pystray.MenuItem("Exit", quit_app)
        )
    )
    thread = threading.Thread(target=run_hotkey_loop, daemon=True)
    thread.start()
    tray_icon.run()

if __name__ == "__main__":
    main()