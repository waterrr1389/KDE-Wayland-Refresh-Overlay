# KDE Wayland Refresh Overlay

Experimental PyQt6 overlay for KDE Wayland that shows:

- `LIVE Hz`: frame-interval based estimate (1-second sliding window by default)
- `MODE Hz`: current display mode refresh rate from `kscreen-doctor`

It creates an overlay on every screen by default and supports tray-based mode switching:

- Click-through mode (default)
- Draggable mode

## Requirements

- KDE Plasma on Wayland
- `python3`
- `PyQt6`
- `kscreen-doctor`

## Run

```bash
cd /home/frisk/overlay
./run_overlay.sh
```

Or:

```bash
cd /home/frisk/overlay
python3 -m overlay.main
```

## CLI options

```bash
python3 -m overlay.main \
  --smoothing-window-sec 1.0 \
  --poll-modehz-sec 2.0 \
  --style dashboard
```

Available options:

- `--smoothing-window-sec <float>`: LIVE Hz averaging window (seconds), default `1.0`
- `--poll-modehz-sec <float>`: MODE Hz polling interval (seconds), default `2.0`
- `--style dashboard`: overlay style (currently only `dashboard`)
- `--primary-only`: show only on primary screen (default is all screens)
- `--start-draggable`: start in draggable mode (default is click-through)

## Tray controls

From the tray icon menu:

- `Switch to Drag Mode` / `Switch to Click-Through`
- `Hide Overlay` / `Show Overlay`
- `Quit`

## Enable auto start with systemd --user

```bash
mkdir -p ~/.config/systemd/user
cp /home/frisk/overlay/systemd/refresh-overlay.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now refresh-overlay.service
```

Check status:

```bash
systemctl --user status refresh-overlay.service
```

## Validation (VRR visibility)

1. Start overlay.
2. Observe `LIVE Hz` at desktop idle.
3. Create load changes (window dragging, high-FPS video/game).
4. Confirm `LIVE Hz` changes with workload while `MODE Hz` remains the mode reference.
5. If a game is in true fullscreen/exclusive mode and overlay disappears, test with borderless windowed mode.

## Notes

- `LIVE Hz` is an estimate from frame swap cadence, not a driver-level hardware counter.
- If `MODE Hz` shows `N/A`, verify `kscreen-doctor -j` works in your session.
- On Wayland, some fullscreen/exclusive clients can bypass normal composition paths; overlays may be occluded in that mode.
