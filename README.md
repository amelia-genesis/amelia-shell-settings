# Amelia Shell Settings (`amelia-shell-settings`)

ChromeOS-aligned Settings application & JSON-RPC 2.0 backend daemon (`amelia-settingsd`) for **Amelia Shell**.

## Architecture

- **IA (`amelia_settings/routes.py`)**: Follows ChromeOS `routes.mojom` & `setting.mojom` section/subpage hierarchy (`Network`, `Bluetooth`, `Device`, `Personalization`, `Apps`, `Accessibility`, `Privacy and security`, `System preferences`, `About Amelia`).
- **UI (`amelia_settings/ui.py`)**: GTK4 + Libadwaita MD3 (`Adw.NavigationSplitView`, pill search bar, `Adw.PreferencesPage`) styled with `AmeliaThemeSync` CSS tokens.
- **Backend & Providers (`amelia_settings/backend.py`, `amelia_settings/providers/`)**: Pluggable `AshSettingsProvider` and `SystemSettingsProvider` ready for `org.amelia.Settings1` D-Bus and Linux system daemons (NetworkManager, BlueZ, PipeWire, systemd).
- **Daemon (`amelia_settings/daemon.py`)**: JSON-RPC 2.0 over `~/.cache/amelia-shell/settings.sock`, allowing a future native Ash Views UI (`amelia-settings-ui`) to share the exact same backend.
- **Launcher Integration**: Exports `~/.cache/amelia-shell/settings-index.json` and supports `amelia-settings --section=<id> --subpage=<id>`.

## Quick Start

```bash
# Run Settings UI directly
./bin/amelia-settings

# Deep-link to a section/subpage
./bin/amelia-settings --section=device --subpage=display

# Export launcher search index
./bin/amelia-settings --export-index

# Run unit tests
python3 -m unittest discover -s tests
```

## License

`BSD-3-Clause`
