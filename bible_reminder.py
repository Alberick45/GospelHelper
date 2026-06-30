"""
Daily Bible Verse Reminder
- Runs in the Windows system tray
- Pops up a verse every hour until you tick it as read
- Moves to the next verse the following day
- Starts from Genesis 1:1
"""

import json
import os
import sys
import time
import threading
import datetime
import subprocess
from pathlib import Path

# ── Try to import Windows-specific libs gracefully ──────────────────────────
try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False

try:
    from win10toast import ToastNotifier
    HAS_TOAST = True
except ImportError:
    HAS_TOAST = False

# ── Data file lives next to this script (or next to the EXE if compiled) ─────
if getattr(sys, 'frozen', False):
    # PyInstaller temp folder contains bundled assets (like verses.json)
    BUNDLE_DIR = Path(sys._MEIPASS)
    # The running folder of the EXE contains the writeable state.json
    BASE_DIR = Path(sys.executable).parent
else:
    BUNDLE_DIR = Path(__file__).parent
    BASE_DIR = Path(__file__).parent

STATE_FILE  = BASE_DIR / "state.json"
VERSES_FILE = BASE_DIR / "verses.json"
BUNDLED_VERSES_FILE = BUNDLE_DIR / "verses.json"

# ── A starter set of verses (Genesis → you can extend the list freely) ───────
GENESIS_VERSES = [
    ("Genesis 1:1",  "In the beginning God created the heavens and the earth."),
    ("Genesis 1:2",  "Now the earth was formless and empty, darkness was over the surface of the deep, and the Spirit of God was hovering over the waters."),
    ("Genesis 1:3",  "And God said, 'Let there be light,' and there was light."),
    ("Genesis 1:4",  "God saw that the light was good, and he separated the light from the darkness."),
    ("Genesis 1:5",  "God called the light 'day,' and the darkness he called 'night.' And there was evening, and there was morning—the first day."),
    ("Genesis 1:26", "Then God said, 'Let us make mankind in our image, in our likeness, so that they may rule over the fish in the sea and the birds in the sky.'"),
    ("Genesis 1:27", "So God created mankind in his own image, in the image of God he created them; male and female he created them."),
    ("Genesis 1:31", "God saw all that he had made, and it was very good. And there was evening, and there was morning—the sixth day."),
    ("Genesis 2:7",  "Then the Lord God formed a man from the dust of the ground and breathed into his nostrils the breath of life, and the man became a living being."),
    ("Genesis 2:18", "The Lord God said, 'It is not good for the man to be alone. I will make a helper suitable for him.'"),
    ("Genesis 3:15", "And I will put enmity between you and the woman, and between your offspring and hers; he will crush your head, and you will strike his heel."),
    ("Genesis 6:8",  "But Noah found favor in the eyes of the Lord."),
    ("Genesis 6:22", "Noah did everything just as God commanded him."),
    ("Genesis 8:1",  "But God remembered Noah and all the wild animals and the livestock that were with him in the ark, and he sent a wind over the earth, and the waters receded."),
    ("Genesis 9:13", "I have set my rainbow in the clouds, and it will be the sign of the covenant between me and the earth."),
    ("Genesis 12:1", "The Lord had said to Abram, 'Go from your country, your people and your father's household to the land I will show you.'"),
    ("Genesis 12:2", "I will make you into a great nation, and I will bless you; I will make your name great, and you will be a blessing."),
    ("Genesis 15:1", "After this, the word of the Lord came to Abram in a vision: 'Do not be afraid, Abram. I am your shield, your very great reward.'"),
    ("Genesis 17:1", "When Abram was ninety-nine years old, the Lord appeared to him and said, 'I am God Almighty; walk before me faithfully and be blameless.'"),
    ("Genesis 18:14","Is anything too hard for the Lord? I will return to you at the appointed time next year, and Sarah will have a son."),
    ("Genesis 21:1", "Now the Lord was gracious to Sarah as he had said, and the Lord did for Sarah what he had promised."),
    ("Genesis 22:14","So Abraham called that place The Lord Will Provide. And to this day it is said, 'On the mountain of the Lord it will be provided.'"),
    ("Genesis 26:24","That night the Lord appeared to him and said, 'I am the God of your father Abraham. Do not be afraid, for I am with you; I will bless you.'"),
    ("Genesis 28:15","I am with you and will watch over you wherever you go, and I will bring you back to this land. I will not leave you until I have done what I have promised you."),
    ("Genesis 32:28","Then the man said, 'Your name will no longer be Jacob, but Israel, because you have struggled with God and with humans and have overcome.'"),
    ("Genesis 39:2", "The Lord was with Joseph so that he prospered, and he lived in the house of his Egyptian master."),
    ("Genesis 39:21","But while Joseph was there in the prison, the Lord was with him; he showed him kindness and granted him favor in the eyes of the prison warden."),
    ("Genesis 45:5", "And now, do not be distressed and do not be angry with yourselves for selling me here, because it was to save lives that God sent me ahead of you."),
    ("Genesis 50:20","You intended to harm me, but God intended it for good to accomplish what is now being done, the saving of many lives."),
    ("Genesis 50:24","Then Joseph said to his brothers, 'I am about to die. But God will surely come to your aid and take you up out of this land to the land he promised on oath to Abraham, Isaac and Jacob.'"),
]


# ── State helpers ────────────────────────────────────────────────────────────

def load_verses():
    # Try local verses.json first
    if VERSES_FILE.exists():
        try:
            with open(VERSES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading verses.json: {e}")
    # Then try bundled verses.json
    if BUNDLED_VERSES_FILE.exists():
        try:
            with open(BUNDLED_VERSES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading bundled verses.json: {e}")
    return GENESIS_VERSES


def download_verses_bg():
    # If verses.json or bundled verses.json exists, do not download
    if VERSES_FILE.exists() or BUNDLED_VERSES_FILE.exists():
        return

    def download():
        url = "https://raw.githubusercontent.com/thiagobodruk/bible/master/json/en_kjv.json"
        try:
            import urllib.request
            req = urllib.request.Request(
                url,
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                raw_data = response.read().decode('utf-8-sig')
                data = json.loads(raw_data)

            downloaded_verses = []
            for book in data:
                book_name = book.get('name', '')
                chapters = book.get('chapters', [])
                for c_idx, chapter in enumerate(chapters):
                    chapter_num = c_idx + 1
                    for v_idx, verse_text in enumerate(chapter):
                        verse_num = v_idx + 1
                        ref = f"{book_name} {chapter_num}:{verse_num}"
                        downloaded_verses.append((ref, verse_text))

            if downloaded_verses:
                with open(VERSES_FILE, "w", encoding="utf-8") as f:
                    json.dump(downloaded_verses, f, indent=2, ensure_ascii=False)
                print(f"Successfully downloaded and parsed {len(downloaded_verses)} verses to verses.json")
        except Exception as e:
            print(f"Failed to download/parse Bible: {e}")

    threading.Thread(target=download, daemon=True).start()


def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"verse_index": 0, "last_read_date": None}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def get_today():
    return datetime.date.today().isoformat()


def current_verse(state):
    verses = load_verses()
    idx = state.get("verse_index", 0) % len(verses)
    ref, text = verses[idx]
    return idx, ref, text


def already_read_today(state):
    return state.get("last_read_date") == get_today()


def mark_as_read(state):
    verses = load_verses()
    state["last_read_date"] = get_today()
    state["verse_index"]    = (state["verse_index"] + 1) % len(verses)
    save_state(state)


# ── Desktop notification helper (supports Windows & macOS) ────────────────────

def show_notification(title, message):
    """Show a desktop notification (supports Windows & macOS)."""
    if sys.platform == "win32":
        ps_script = f"""
Add-Type -AssemblyName System.Windows.Forms
$notify = New-Object System.Windows.Forms.NotifyIcon
$notify.Icon = [System.Drawing.SystemIcons]::Information
$notify.BalloonTipIcon  = 'Info'
$notify.BalloonTipTitle = '{title}'
$notify.BalloonTipText  = '{message}'
$notify.Visible = $true
$notify.ShowBalloonTip(8000)
Start-Sleep -Seconds 9
$notify.Dispose()
"""
        subprocess.Popen(
            ["powershell", "-WindowStyle", "Hidden", "-Command", ps_script],
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        )
    elif sys.platform == "darwin":
        try:
            # macOS notification via AppleScript
            escaped_msg = message.replace('"', '\\"')
            escaped_title = title.replace('"', '\\"')
            cmd = f'display notification "{escaped_msg}" with title "{escaped_title}"'
            subprocess.Popen(["osascript", "-e", cmd])
        except Exception as e:
            print(f"Failed to show macOS notification: {e}")


def show_verse_popup(state):
    """Open a simple GUI popup with the verse and a Tick button."""
    import tkinter as tk
    from tkinter import font as tkfont

    idx, ref, text = current_verse(state)
    verses = load_verses()
    total = len(verses)

    root = tk.Tk()
    root.title("Daily Bible Verse")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    # ── Center on screen ──
    w, h = 480, 300
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ── Colors ──
    BG      = "#1a1a2e"
    GOLD    = "#e0c06a"
    WHITE   = "#f0ece2"
    BTN_BG  = "#2e5339"
    BTN_FG  = "#ffffff"

    root.configure(bg=BG)

    # Header
    hdr_font = tkfont.Font(family="Georgia", size=11, weight="bold")
    body_font = tkfont.Font(family="Georgia", size=13, slant="italic")
    sub_font  = tkfont.Font(family="Segoe UI", size=9)
    btn_font  = tkfont.Font(family="Segoe UI", size=11, weight="bold")

    tk.Label(root, text="✞  Daily Bible Verse", font=hdr_font,
             fg=GOLD, bg=BG).pack(pady=(18, 2))

    tk.Label(root, text=f"Verse {idx+1} of {total}", font=sub_font,
             fg="#888888", bg=BG).pack()

    tk.Frame(root, height=1, bg=GOLD).pack(fill="x", padx=30, pady=8)

    tk.Label(root, text=f'"{text}"', font=body_font,
             fg=WHITE, bg=BG, wraplength=420, justify="center").pack(padx=24)

    tk.Label(root, text=f"— {ref}", font=sub_font,
             fg=GOLD, bg=BG).pack(pady=(10, 4))

    tk.Frame(root, height=1, bg="#333355").pack(fill="x", padx=30, pady=4)

    def on_tick():
        mark_as_read(state)
        root.destroy()
        show_notification("Bible Reminder ✓",
                          f"Marked {ref} as read. See you tomorrow!")

    btn = tk.Button(root, text="✓  I've read this verse",
                    font=btn_font, fg=BTN_FG, bg=BTN_BG,
                    activebackground="#3d6e4e", relief="flat",
                    padx=16, pady=8, cursor="hand2", command=on_tick)
    btn.pack(pady=12)

    root.mainloop()


# ── Background watcher thread ────────────────────────────────────────────────

def watcher():
    """
    Every hour, check whether today's verse has been read.
    If not, pop up the reminder.
    """
    # Show immediately on startup
    time.sleep(3)
    state = load_state()
    if not already_read_today(state):
        show_verse_popup(state)

    while True:
        time.sleep(3600)  # wait 1 hour
        state = load_state()
        if not already_read_today(state):
            show_verse_popup(state)


# ── System tray icon ─────────────────────────────────────────────────────────

def make_icon_image():
    """Draw a simple cross icon for the tray."""
    size = 64
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    gold = (224, 192, 106, 255)
    draw.rectangle([28, 8,  36, 56], fill=gold)
    draw.rectangle([16, 20, 48, 28], fill=gold)
    return img


def run_tray():
    state = load_state()

    def show_now(icon, item):
        state2 = load_state()
        show_verse_popup(state2)

    def quit_app(icon, item):
        icon.stop()

    icon = pystray.Icon(
        "BibleReminder",
        make_icon_image(),
        "Daily Bible Reminder",
        menu=pystray.Menu(
            pystray.MenuItem("Show Today's Verse", show_now, default=True),
            pystray.MenuItem("Quit", quit_app),
        )
    )

    thread = threading.Thread(target=watcher, daemon=True)
    thread.start()
    icon.run()


# ── Auto-start helper ────────────────────────────────────────────────────────

def install_autostart():
    """Add this script to Windows startup via the registry."""
    if sys.platform != "win32":
        print("✓ Auto-start registration is only supported on Windows.")
        return
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE
        )
        exe  = sys.executable
        script = str(Path(__file__).resolve())
        winreg.SetValueEx(key, "DailyBibleReminder", 0, winreg.REG_SZ,
                          f'"{exe}" "{script}"')
        winreg.CloseKey(key)
        print("✓ Auto-start enabled. This will run every time Windows starts.")
    except Exception as e:
        print(f"Could not set auto-start: {e}")


def remove_autostart():
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, "DailyBibleReminder")
        winreg.CloseKey(key)
        print("✓ Auto-start removed.")
    except Exception as e:
        print(f"Could not remove auto-start: {e}")


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if "--install-autostart" in sys.argv:
        install_autostart()
        sys.exit(0)

    if "--remove-autostart" in sys.argv:
        remove_autostart()
        sys.exit(0)

    if not HAS_TRAY:
        print("pystray / Pillow not installed. Run: pip install pystray pillow")
        sys.exit(1)

    download_verses_bg()
    run_tray()
