# 📱 AI Companion Display

<div align="center">

![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/streamlit-1.28+-FF4B4B.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Google AI](https://img.shields.io/badge/Google%20AI-Gemini-4285F4.svg)
![Platform](https://img.shields.io/badge/platform-windows%20%7C%20linux%20%7C%20macos-lightgrey.svg)
![Status](https://img.shields.io/badge/status-active-success.svg)

</div>

AI-powered screen capture assistant that syncs with your phone for a seamless second-screen experience.

## 🛠️ Tech Stack

![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=flat-square&logo=streamlit)
![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?style=flat-square&logo=google)
![WebSocket](https://img.shields.io/badge/Sync-WebSocket-010101?style=flat-square)
![SQLite](https://img.shields.io/badge/DB-SQLite-003B57?style=flat-square&logo=sqlite)
![Pillow](https://img.shields.io/badge/Image-Pillow-yellow?style=flat-square)
![PyAutoGUI](https://img.shields.io/badge/Capture-PyAutoGUI-orange?style=flat-square)

## ✨ Features

<table>
<tr>
<td width="50%">

### 💻 Desktop Features
- 📸 **Screen Capture**: Multi-screenshot capture with hotkeys
- 🤖 **AI Analysis**: Powered by Gemini 3 Pro
- ⌨️ **Hotkey Support**: Quick capture with global shortcuts
- 📚 **History**: SQLite-backed searchable history
- 🗑️ **Quick Clear**: One-click capture reset

</td>
<td width="50%">

### 📱 Mobile Features
- 📲 **Real-time Sync**: Instant phone display updates
- 🖱️ **Scroll Sync**: Desktop-to-phone scroll mirroring
- 🌐 **Web Interface**: No app installation needed
- 🔄 **Live Status**: Processing status indicators
- 📊 **Rich Display**: Images + formatted responses

</td>
</tr>
</table>

## 🚀 Quick Start

> **💡 Quick Demo**: Capture screens with `Ctrl+Shift+9`, send to AI with `Ctrl+Shift+0`, view on phone!

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up API Key

Create a `.env` file in the project root (copy from `.env.example`):

```bash
cp .env.example .env
```

Then edit `.env` and add your API key:

```bash
GEMINI_API_KEY=your_api_key_here
```

Get your API key from: https://aistudio.google.com/app/apikey

> 📖 **For detailed configuration options**, see [CONFIGURATION.md](CONFIGURATION.md)

### 3. Run the Application

```bash
streamlit run src/app.py
```

**Note**: Run as administrator on Windows for hotkey support.

### 4. Connect Your Phone

1. Click "🚀 Start Phone Sync" in the app
2. Note the IP address shown (e.g., `http://192.168.1.100:8766/`)
3. Open that URL on your phone's browser
4. Keep the browser tab open

## 🎮 Usage

### 🎹 Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>9</kbd> | 📸 Capture Screenshot |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>0</kbd> | 🚀 Send to AI |
| <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>C</kbd> | 🗑️ Clear All |

### Desktop Controls

- **Ctrl+Shift+9**: Capture screenshot
- **Ctrl+Shift+0**: Send captured screenshots to AI
- **Ctrl+Shift+C**: Clear all screenshots

Or use the buttons in the Streamlit interface.

### Phone Display

Your phone will automatically receive:
- Screenshot count updates
- AI processing status
- Final AI analysis with the captured image
- Scroll synchronization from your desktop

### History Tab

- View past 10 analysis sessions
- See timestamps and screenshot counts
- Review AI responses with code formatting
- View captured images from each session
- Delete individual entries or clear all history

## 📁 Project Structure

```
AI-Companion-Display/
├── .env                # API keys (create this, never commit!)
├── .gitignore          # Git ignore rules
├── requirements.txt    # Python dependencies
├── README.md           # This file
├── history.db          # SQLite database (auto-created)
├── src/
│   ├── app.py          # Main Streamlit UI
│   ├── backend.py      # Gemini AI API interactions
│   ├── capture.py      # Screenshot capture and hotkeys
│   ├── phone_sync.py   # WebSocket and phone sync
│   ├── database.py     # SQLite database operations
│   ├── web/
│   │   └── index.html  # Phone display interface
│   └── utils/          # Utility functions (optional)
```

### Module Architecture

The application follows a modular architecture for better maintainability:

- **app.py**: Streamlit UI and main application logic
- **backend.py**: Handles all Gemini AI API interactions
- **capture.py**: Screenshot capture logic and hotkey management
- **phone_sync.py**: WebSocket server and phone synchronization
- **database.py**: SQLite operations for history persistence
- **config.py**: Centralized configuration management (reads from `.env`)

## 🔧 Configuration

All configuration is managed through environment variables in a `.env` file. See [CONFIGURATION.md](CONFIGURATION.md) for detailed options.

**Quick configuration examples:**

```bash
# .env file
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3-pro-preview
WEBSOCKET_PORT=8765
HTTP_PORT=8766
LOG_LEVEL=INFO
HOTKEY_CAPTURE=ctrl+shift+9
HOTKEY_SEND=ctrl+shift+0
USE_SCROLL_ZONE=false
```

**Never commit your `.env` file** - it's automatically git-ignored.

## 🐛 Troubleshooting

<details>
<summary><b>Hotkeys not working</b></summary>

- Run the app as administrator (Windows)
- Install keyboard package: `pip install keyboard`
- Check if other applications are intercepting the hotkeys

</details>

<details>
<summary><b>Phone won't connect</b></summary>

- Ensure both devices are on the same network
- Check firewall settings
- Verify the IP address is correct
- Try disabling VPN if active

</details>

<details>
<summary><b>API errors</b></summary>

- Verify your `GEMINI_API_KEY` is set correctly
- Check your API quota at https://aistudio.google.com/
- Ensure you're using a valid model name (e.g., `gemini-3-pro-preview`)

</details>

---

<div align="center">

## 📝 License

**MIT License** - Feel free to modify and use as needed!

## 🙏 Credits

Built with ❤️ using:

[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Google AI](https://img.shields.io/badge/Google%20Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)

### ⭐ Star this repo if you find it helpful!

</div>
