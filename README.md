# SYS Monitor 📡

A lightweight, translucent system resource monitor built with Python and PyQt6. Designed with a "Mil-Spec" minimalist aesthetic, this HUD floats borderless on your desktop to track local telemetry and network traffic in real-time. Perfect for keeping a tactical eye on homelab resources.

![HUD Screenshot](Screenshot.png)

## Features
* **Live Telemetry:** Tracks CPU load, RAM usage, and internal Disk Storage.
* **Network Oscilloscope:** Calculates real-time Network I/O (Upload/Download) speeds, visualized as a scrolling waveform.
* **Mil-Spec UI:** Features a translucent frosted glass panel, a 20x20 blueprint grid, and custom hexadecimal greebling.
* **Weather Telemetry (Mock Mode):** Currently features a placeholder mock API for weather data so the HUD works instantly out-of-the-box without requiring immediate API key configuration.

## Development Challenges
Building this UI and compiling it into a standalone Windows executable presented a few unique quirks that required specific workarounds:

* **Silencing the "Ghost Terminal":** Querying the NVIDIA GPU temperature originally caused a hidden command prompt to flash on screen every second, creating massive system lag. This was solved by bypassing standard libraries and using `subprocess.Popen` with the `CREATE_NO_WINDOW` flag to silently pull data directly via `nvidia-smi`.
* **The Taskbar Icon Battle:** While setting the desktop `.exe` icon was straightforward, Windows stubbornly grouped the running PyInstaller process under a generic Python icon on the taskbar. I fixed this by bundling the `.ico` file directly into the executable's internal memory using a custom `resource_path()` function, and utilized `ctypes.windll.shell32` to assign a unique Application ID to the process to force Windows to recognize the branding.

## Requirements
To run the source code, you will need Python installed along with the following external libraries:
```bash
pip install -r requirements.txt
