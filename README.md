# Daily Bible Verse Reminder

A lightweight Windows background app that shows you one Bible verse per day,
starting from Genesis. Once you tick it as read, it moves to the next verse the
following day.

---

## Quick Start

1. Make sure **Python 3.8+** is installed → https://www.python.org/downloads/
   *(Tick "Add Python to PATH" during install!)*

2. Double-click **`setup_and_run.bat`** — it will:
   - Install the required packages (`pystray`, `pillow`)
   - Enable auto-start with Windows
   - Launch the app immediately

3. A **gold cross icon** will appear in your system tray (bottom-right, near the clock).

---

## How It Works

| Feature | Detail |
|---|---|
| **Daily pop-up** | Appears on startup and every hour until you tick |
| **Tick to advance** | Click "I've read this verse" → next verse tomorrow |
| **Tray icon** | Right-click → Show verse / Quit |
| **Auto-start** | Runs silently every time Windows starts |
| **Progress file** | Saved in `state.json` next to the script |

---

## Removing Auto-Start

Open a Command Prompt in this folder and run:

```
python bible_reminder.py --remove-autostart
```

---

## Adding More Verses

Open `bible_reminder.py` and extend the `GENESIS_VERSES` list at the top.
Each entry is a tuple: `("Reference", "Verse text")`.

The app currently includes 30 selected verses from Genesis. You can add
the complete chapter-by-chapter text to get the full book.

---

## Files

```
bible_reminder/
├── bible_reminder.py     ← Main app
├── setup_and_run.bat     ← One-click installer
├── README.md             ← This file
└── state.json            ← Created automatically; tracks your progress
```
