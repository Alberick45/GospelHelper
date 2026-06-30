# GospelHelper Mobile Version (Android & iOS)

This folder contains the structure/guidelines to develop the mobile version of the GospelHelper Daily Bible Verse Reminder. 

Since mobile platforms do not support Python's Tkinter or system tray libraries natively, the mobile version is best implemented using a mobile-first framework like **React Native (Expo)** or **Flutter**.

## Recommended Stack
- **Framework:** React Native with Expo
- **Database:** AsyncStorage (to store progress local file similar to `state.json`) + Local JSON (for `verses.json`)
- **Notifications:** Expo Notifications (to schedule daily notifications offline)

## Project Setup (React Native + Expo)

1. **Initialize the app:**
   ```bash
   npx create-expo-app@latest mobile-app
   ```
2. **Install Notification libraries:**
   ```bash
   npx expo install expo-notifications expo-device
   ```

## Key Logic Implementation

### 1. Daily Offline Notifications
You can register local scheduled notifications that run on the mobile device completely offline, triggering once every 24 hours (or daily).

```javascript
import * as Notifications from 'expo-notifications';

async function scheduleDailyVerseNotification(verseText, verseRef) {
  await Notifications.scheduleNotificationAsync({
    content: {
      title: "Daily Bible Verse ✞",
      body: `"${verseText}" — ${verseRef}`,
      data: { text: verseText, ref: verseRef },
    },
    trigger: {
      hour: 8, // Triggers at 8:00 AM daily
      minute: 0,
      repeats: true,
    },
  });
}
```

### 2. Loading Verses & Progress
Copy `verses.json` into the assets folder of the React Native app, and use React Native's `AsyncStorage` to track which verse index the user is on (similar to `state.json` on the desktop app).
