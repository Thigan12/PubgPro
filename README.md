# 🚀 Pubg Pro: The Ultimate PC & Gameloop Optimizer

[![GitHub Stars](https://img.shields.io/github/stars/Thigan12/PubgPro?style=for-the-badge)](https://github.com/Thigan12/PubgPro)
[![Python Version](https://img.shields.io/badge/python-3.8+-blue?style=for-the-badge&logo=python)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green?style=for-the-badge)](LICENSE)

**Pubg Pro** is a high-performance utility designed to eliminate lag, reduce input delay, and maximize FPS for PUBG Mobile players on the Gameloop emulator. It combines advanced Windows registry tweaks, hardware calibrations, and emulator-specific optimizations into one powerful GUI.

---

## 💎 Full Feature List

### 🖥️ Display & Monitor Optimization
*   **Game Bar & DVR:** Disable Windows Game Bar & DVR background processes.
*   **Fullscreen Optimizations (FSE):** Global FSE disabling for faster DX11/DX12 processing.
*   **Transparency Effects:** Disable aero transparency to save GPU/DWM resources.
*   **Focus Assist Fix:** Stop notifications from causing micro-stutters during gameplay.
*   **GPU Scheduling (HAGS):** Enable Hardware-accelerated GPU scheduling.
*   **MPO Fix (Multi-Plane Overlay):** Fix desktop flickering and stuttering issues.
*   **VRR/G-Sync Optimization:** Lower latency in windowed modes for sync monitors.

### 🖱️ System Input (Pro Zero-Latency)
*   **Keyboard Response:** Reduced delay and increased repeat rates for rapid fire/movement.
*   **Mouse Precision:** Raw 1:1 linear movement by disabling "Enhance Pointer Precision".
*   **Mouse/Kbd Queue Buffers:** Reduced data buffer size for faster click-to-screen response.
*   **USB Power Management:** Disable Selective Suspend to prevent port-wake lag.
*   **Accessibility Tweak:** Disable Sticky Keys and accidental pop-ups.

### ⚙️ CPU Performance Engine
*   **Core Unparking:** Stop Windows from putting CPU cores to sleep.
*   **CPU Idle States:** Keep clock speeds maximum and consistent.
*   **C-States Management:** Prevent frequency drops during combat.
*   **Win32 Priority:** Prioritize foreground games over background background services.

### 🌐 Advanced Network Performance
*   **Nagle's Algorithm:** Disable packet bundling for instant data transmission (Low Ping).
*   **Network Throttling:** Remove the network data cap in Windows 10/11.
*   **Maximum Ports:** Increase TCP/IP port limit for better connection stability.
*   **Chimney Offload:** Hardware-level network processing offload.
*   **Wi-Fi Optimization:** Disable background scanning and enable Gaming Mode on WLAN.
*   **DNS Changer:** One-click connect to Cloudflare, Google, AdGuard, or OpenDNS.

### � Ultra Response Engine
*   **HPET/Ticks Fix:** Disable High Precision Event Timer for 1:1 synchronization.
*   **100% Responsiveness:** Remove the 20% system CPU reservation.
*   **Telemetry Disable:** Stop Windows data collection during games.
*   **Deep FSO Override:** Direct Fullscreen Optimization override for `androidemulator.exe`.
*   **Net Mode Offload:** Force instant network packet processing.

### 🎮 Gameloop & GFX Tools
*   **90/120 FPS Unlocker:** Force the emulator to run at higher refresh rates.
*   **iPad View:** Custom 4:3 and iPad-style resolution scaling for better FOV.
*   **Smart Engine Auto-Opt:** Automatically calculates memory and CPU core allocation.
*   **Ultra Graphics:** Unlock HD, HDR, and Ultra HD textures with Extreme+ FPS.
*   **Force Close Gameloop:** One-click kill for all stubborn Gameloop processes.

---

## 📦 Pro Gamer Tools
*   **One-Click Ultra Optimize:** Apply all recommended competitive settings at once.
*   **Temp File Cleaner:** Clear temporary files, Prefetch, and junk logs.
*   **System Power Management:** Quickly switch between Balanced, High Performance, and Ultimate Performance plans.
*   **Crosshair Overlay:** Built-in customizable crosshair for precise aiming.

---

## 📥 Installation & Usage

### Method 1: Python Source (For Developers)
1. Clone the repository:
   ```bash
   git clone https://github.com/Thigan12/PubgPro.git
   cd PubgPro
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application (requires **Administrator privileges**):
   ```bash
   python main.py
   ```

---

## 🛡️ Disclaimer
This tool is a performance enhancer and does **not** modify game files or inject code into PUBG Mobile. However, it modifies system registry settings. Use it responsibly. We are not affiliated with Tencent, PUBG, or Gameloop.

---

## 🤝 Support
If you find this tool helpful, consider giving it a ⭐ to support the development! 

**Created by Thigan**
