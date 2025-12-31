# Hive Engine Watchdog

A simple Python-based watchdog for Hive Engine nodes. It monitors the block height via JSON-RPC and restarts the node (via Systemd or PM2) if it stops advancing.

## Files

- `engine_watchdog.py`: The main script.
- `engine-watchdog.service`: Systemd service unit.
- `engine-watchdog.timer`: Systemd timer unit.

## Installation

1. **Script**:
   Copy `engine_watchdog.py` to a location in your PATH or where you keep your scripts (e.g., `~/bin`).

   ```bash
   chmod +x engine_watchdog.py
   cp engine_watchdog.py ~/bin/
   ```

2. **Systemd (Optional)**:
   If you want to run it via Systemd timer:
   Copy the unit files to `~/.config/systemd/user/`.

   ```bash
   mkdir -p ~/.config/systemd/user
   cp engine-watchdog.service engine-watchdog.timer ~/.config/systemd/user/
   systemctl --user daemon-reload
   systemctl --user enable --now engine-watchdog.timer
   ```

   _Edit `engine-watchdog.service` to point to the correct location of the script if it's not in `~/bin/python/`._

## Usage

### Manual

```bash
./engine_watchdog.py --help
```

### Options

- `--port`: Hive Engine node port (default: 5000).
- `--path`: Path to `blockchain` endpoint (default: `/blockchain`). Not usually needed as it uses JSON-RPC.
- `--service`:
  - If using `systemd` (default): The systemd service name to restart (e.g., `engine.service`).
  - If using `pm2`: The PM2 app name or ID (e.g., `my-hive-node`).
- `--method`: `systemd` or `pm2`.

### Examples

**Systemd Service:**
Restart `engine.service` if stuck:

```bash
./engine_watchdog.py --service engine.service
```

**PM2 App:**
Restart PM2 app `hive-engine` if stuck:

```bash
./engine_watchdog.py --method pm2 --service hive-engine
```

**Cron:**
Run every 5 minutes checking a PM2 app:

```bash
*/5 * * * * /path/to/engine_watchdog.py --method pm2 --service hive-engine
```
