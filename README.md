# AI-Virtual-Assistant

## Gemini API key

Set `GEMINI_API_KEY` in the same PowerShell session before starting the assistant:

```powershell
$env:GEMINI_API_KEY = "<your Gemini API key>"
python run.py
```

Friday reads the key when it starts. After changing or rotating the key, fully close Friday and start it again from a PowerShell session where `GEMINI_API_KEY` is set. If Friday starts at sign-in, sign out and back in after changing a saved user-level key, then start Friday again.

Do not commit the API key. Rotate any key that has already been exposed.

## Start Friday at sign-in

Run `setup_autostart.ps1` once from PowerShell to register a per-user Windows Task Scheduler task. The task starts `run.py` when you sign in and uses the Python 3.13 installation under your Windows user profile.

## WhatsApp message alerts

Friday polls the connected Android phone's active notifications over ADB and speaks when a WhatsApp or WhatsApp Business notification is new or updated. Existing notifications are treated as the startup baseline, so they are not announced when Friday first starts. Friday announces the displayed sender or group name when Android provides it; for an unsaved sender, WhatsApp must show the phone number in the notification. Message contents are not spoken or saved.

Before starting Friday:

1. Enable USB debugging on the phone and authorize this computer, or connect the phone over ADB Wi-Fi.
2. Confirm `adb devices` lists the phone as `device`. `run.py` also runs `device.bat` to set up the project's ADB connection.
3. Allow WhatsApp notifications and enable notification previews on the phone. If previews or sender details are hidden, Android may not expose enough information to identify the sender or group.

The monitor checks every five seconds. Notifications are briefly suppressed while Friday sends a WhatsApp message or starts a WhatsApp call, plus a short grace period afterward, to avoid announcing Friday's own outgoing activity as an incoming message. If the phone is disconnected, Friday logs the ADB error and retries automatically.

If multiple ADB devices are connected, Friday selects the only wireless device when there is exactly one. To select a specific device instead, set `FRIDAY_ADB_DEVICE` to its serial from `adb devices` before starting Friday, for example:

```powershell
$env:FRIDAY_ADB_DEVICE = "your-device-ip:5555"
python run.py
```

## Gmail arrival alerts

Friday monitors Gmail notifications on the connected Android phone and speaks only "You have received a new email." Sender, address, subject, and message preview are not announced or saved. Existing notifications are treated as the startup baseline.

Enable Gmail notifications for the account on the phone and keep the phone connected to Friday over ADB (USB or wireless). Gmail notifications must be allowed to show in Android's notification shade; notification previews can remain hidden. Alerts are checked every five seconds.

## Add a contact

Run `python engine\db.py` from the project folder, then enter the contact name and phone number when prompted. The contact is saved to the project-root `friday.db`; the ID is assigned automatically.

## Use the "computer" hotword

With Friday running, say "computer" to open the Siri Wave listening screen and start voice command recognition. Friday releases the hotword microphone while it listens for your command, then resumes hotword monitoring when the command is complete.

## Search in a browser by voice

Say “open Google,” “open Edge,” or “open Brave.” Friday opens the requested browser, asks what to search for, and opens the corresponding Google, Bing, or Brave Search results. It does not read or summarize the results, so browser search does not require `GEMINI_API_KEY`. Edge and Brave must be installed on Windows.

## Search or play on YouTube

Say “open YouTube.” Friday asks what you want to see. Reply “play” followed by a song or video title to play it, or say “search for” followed by a topic to open YouTube search results. If Friday doesn't hear or understand the reply, it keeps the Siri screen open and asks again; say “cancel” to leave the prompt. Direct commands such as “play Steal My Girl on YouTube” continue to play immediately.

## Project structure

- `main.py` starts the assistant, its UI, and background monitors.
- `engine/command.py` handles speech input/output and exposes the UI command entry point.
- `engine/assistant/router.py` dispatches recognized commands to the appropriate action.
- `engine/actions/` contains focused modules for applications, YouTube, contacts, Gemini, hotword handling, and UI sounds.
- `engine/features.py` re-exports the former feature names for compatibility with existing imports.
- Other `engine/` modules provide shared services such as browser and YouTube search parsing, Android notifications, configuration, and database access.
- `tests/` contains the automated regression tests.
