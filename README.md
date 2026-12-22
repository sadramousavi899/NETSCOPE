# NETSCOPE

**A lightweight desktop network monitor built with Python, Tkinter, and psutil.**

NETSCOPE provides a simple graphical overview of network activity on your computer. It displays live download and upload speeds, tracks traffic during the current session, shows available network interfaces, and lets you customize the monitoring interval, chart history, speed units, and appearance.

> NETSCOPE is a local monitoring utility. It reads network statistics exposed by your operating system; it does not run an internet speed test or measure the speed of a remote server.

## Features

### Overview

- Live download speed.
- Live upload speed.
- Total downloaded and uploaded data tracked during the current application session.
- Live chart with separate download and upload lines.
- Current monitoring status and clock.

### Network interfaces

- Lists network interfaces detected by the operating system.
- Displays each interface's operational state (`UP` or `DOWN`).
- Shows the interface MTU and reported link speed when available.
- Displays the operating system's received and sent byte counters for each interface.
- Includes a refresh button to reload the interface information.

### Statistics

- Session download total.
- Session upload total.
- Peak download speed observed during the current session.
- Peak upload speed observed during the current session.
- Session running time.

### Settings

- **Dark and Light themes**.
- **Refresh interval:** 500 ms, 1000 ms, 2000 ms, or 5000 ms.
- **Speed display:** KB/s (automatically displayed as MB/s at higher values) or Mbps.
- **Chart history:** 30, 60, 120, or 300 seconds.
- **Network interface:** monitor all interfaces together or select one interface.
- **Start monitoring automatically:** controls whether monitoring is active when the application starts.
- **Apply changes:** saves and applies the selected settings.
- **Restore defaults:** restores the default configuration.
- **Reset session:** clears the current session's traffic totals, peak speeds, and session timer.

Settings are saved locally and are reused the next time NETSCOPE starts.

## Screenshots

Screenshots can be added here after capturing the application, for example:

```text
screenshots/
├── overview.png
├── network.png
├── statistics.png
└── settings.png
```

Then embed them in this section using Markdown:

```markdown
![NETSCOPE Overview](screenshots/overview.png)
```

## Requirements

- Python 3.9 or newer recommended.
- Tkinter (the Python GUI toolkit; on some Linux distributions it is installed separately).
- [psutil](https://pypi.org/project/psutil/) for reading system and network statistics.

NETSCOPE uses Python's standard library for its interface, configuration handling, timing, and data formatting. `psutil` is the only third-party Python package required by the current application.

## Installation

### 1. Get the source code

Clone the repository:

```bash
git clone https://github.com/YOUR-USERNAME/NETSCOPE.git
cd NETSCOPE
```

Replace `YOUR-USERNAME` with the GitHub account or organization that hosts the repository. You can also download the repository as a ZIP file and extract it.

### 2. Install Tkinter

Tkinter is included with many Python installations, but Linux users may need to install the system package.

**Debian / Ubuntu:**

```bash
sudo apt update
sudo apt install python3 python3-tk python3-venv
```

**Fedora:**

```bash
sudo dnf install python3 python3-tkinter
```

**Arch Linux:**

```bash
sudo pacman -S python tk
```

**Windows:**

Install Python from [python.org](https://www.python.org/downloads/). The standard Windows installer normally includes Tcl/Tk support. If Tkinter is unavailable, modify or reinstall Python and ensure the Tcl/Tk component is selected.

**macOS:**

Install a Python distribution that includes Tk support. If your Python installation does not provide Tkinter, install a compatible Tk-enabled Python distribution for your Python version.

### 3. Create and activate a virtual environment

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**Windows Command Prompt:**

```bat
py -m venv .venv
.venv\Scripts\activate.bat
```

### 4. Install the Python dependency

```bash
python -m pip install --upgrade pip
python -m pip install psutil
```

### 5. Run NETSCOPE

From the project directory, run:

```bash
python main.py
```

If your system uses `python3` to launch Python 3, use:

```bash
python3 main.py
```

## Quick start

1. Launch NETSCOPE with `python main.py`.
2. Open **Overview** to see live download and upload speeds and the activity chart.
3. Open **Network** to inspect detected interfaces and their reported details.
4. Open **Statistics** to review traffic totals and peak speeds for the current session.
5. Open **Settings** to choose a theme, refresh interval, speed unit, chart history, and network interface.
6. Select **Apply changes** to save and apply your settings.

## Configuration and data storage

NETSCOPE stores its settings in the following location:

```text
~/.netscope/settings.json
```

On Linux and macOS, `~` refers to your home directory. On Windows, the home directory is resolved by Python for the current user.

The settings file is created automatically when settings are saved. It contains preferences such as the theme, refresh interval, display unit, selected interface, chart history, and automatic monitoring option.

**Session statistics are kept in memory.** They are reset when you use **Reset session** or close the application. NETSCOPE does not currently save historical traffic records to a database or export reports.

To reset your saved preferences manually, close NETSCOPE and remove the `.netscope` configuration directory from your home folder. The application will recreate its default settings the next time settings are saved.

## How the measurements work

NETSCOPE uses `psutil.net_io_counters(pernic=True)` to read the byte counters reported by the operating system for each network interface.

- **Download speed** is calculated from the increase in received bytes between two samples, divided by the elapsed time.
- **Upload speed** is calculated from the increase in sent bytes between two samples, divided by the elapsed time.
- **Session totals** add the received and sent byte differences observed while monitoring is active.
- **Peak speeds** record the highest sampled download and upload speeds during the current session.

When **All interfaces** is selected, the application adds the counters' changes across the detected interfaces. When one interface is selected, only that interface contributes to the live speeds and session totals.

The Network page displays interface counters reported by the operating system. Those counters may represent activity accumulated since the operating system started, so they are different from NETSCOPE's session totals.

## Important notes and limitations

- NETSCOPE reports operating-system network interface counters; it is not an internet speed-test tool.
- Results depend on the interfaces and counters exposed by the operating system and the permissions available to the current user.
- Virtual adapters, VPNs, loopback interfaces, and other system interfaces may appear in the interface list. Their presence and reported values depend on the host system.
- Link speed and MTU are reported by the operating system and may be unavailable or shown as zero on some adapters.
- Session totals and peak speeds are based on periodic samples. Very short bursts between samples may not be represented exactly.
- Selecting **All interfaces** can include traffic from multiple active interfaces. Depending on the system configuration, this may include virtual or overlapping traffic counters.
- The current version does not provide per-application traffic attribution, remote monitoring, packet inspection, bandwidth limiting, alerting, or historical database storage.
- The current version does not include an installer or a packaged executable; run it from Python.

## Troubleshooting

### `ModuleNotFoundError: No module named 'psutil'`

Activate your virtual environment and install the dependency:

```bash
python -m pip install psutil
```

### `ModuleNotFoundError: No module named '_tkinter'` or `No module named 'tkinter'`

Install the Tkinter package for your operating system. On Debian or Ubuntu:

```bash
sudo apt install python3-tk
```

If you created your virtual environment before installing Tkinter, you may need to recreate the environment using the system Python after installing the package.

### The application window does not open on Linux

NETSCOPE requires a graphical desktop session. If you are connected through a text-only terminal or SSH session without GUI forwarding, Tkinter may not be able to open a window.

### An interface is missing or shows unexpected values

Check whether the operating system detects the interface. Some adapters may be hidden, inactive, virtual, or unavailable to the current user. Use the **Refresh** button on the Network page to reload the displayed interface information.

### Settings do not appear to change

Open **Settings**, choose the desired values, and click **Apply changes**. If saving fails, NETSCOPE displays an error. Make sure your user account can write to its home directory.

## Project structure

The current minimal project layout is:

```text
NETSCOPE/
├── main.py          # Application interface and monitoring logic
├── README.md        # Project documentation
└── .venv/           # Optional local Python virtual environment (not committed)
```

If you add more modules, tests, screenshots, or packaging files, update this section to match the repository.

## Development

To check the main file for Python syntax errors:

```bash
python -m py_compile main.py
```

To install the runtime dependency in a development environment:

```bash
python -m pip install psutil
```

Contributions, bug reports, and suggestions are welcome. When reporting a bug, include your operating system, Python version, steps to reproduce the issue, and the full error message. Avoid including private network information in screenshots or logs.

## Privacy

NETSCOPE reads local network interface statistics through `psutil`. The current source code does not contain network upload, telemetry, analytics, account sign-in, or cloud synchronization functionality. Settings are stored locally in the user's home directory.

## License

No license has been specified for this repository yet. Before publishing, add a `LICENSE` file and choose the terms under which others may use, modify, and distribute the project. Without an explicit license, standard copyright restrictions apply.

## Acknowledgements

- [Python](https://www.python.org/) — programming language.
- [Tkinter](https://docs.python.org/3/library/tkinter.html) — graphical user interface.
- [psutil](https://github.com/giampaolo/psutil) — cross-platform system and network information.

---

**NETSCOPE** · Lightweight network monitoring for your desktop.
