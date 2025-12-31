#!/usr/bin/env python3
import argparse
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("engine_watchdog")


def get_current_block(port):
    """Fetches the current block number from the local Hive Engine node via JSON-RPC."""
    url = f"http://localhost:{port}/blockchain"
    headers = {"Content-Type": "application/json"}
    payload = {
        "jsonrpc": "2.0",
        "method": "getStatus",
        "params": {},
        "id": 1,
    }

    try:
        data_bytes = json.dumps(payload).encode("utf-8")
        req = Request(url, data=data_bytes, headers=headers, method="POST")

        with urlopen(req, timeout=10) as response:
            response_data = json.loads(response.read().decode())
            # Result should be in 'result', check for errors
            if "error" in response_data:
                logger.error(f"RPC Error: {response_data['error']}")
                return None

            result = response_data.get("result", {})
            return result.get("lastBlockNumber")

    except (URLError, json.JSONDecodeError) as e:
        logger.error(f"Failed to fetch status from {url}: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error fetching status: {e}")
        return None


def restart_service(service_name):
    """Restarts the specified systemd user service."""
    logger.warning(f"Restarting service: {service_name}")
    try:
        subprocess.run(
            ["systemctl", "--user", "restart", service_name],
            check=True,
            capture_output=True,
            text=True,
        )
        logger.info(f"Successfully restarted {service_name}")
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to restart service {service_name}: {e.stderr}")


def restart_pm2(app_name):
    """Restarts the specified PM2 app."""
    logger.warning(f"Restarting PM2 app: {app_name}")
    try:
        # We use --update-env to be safe, though restart usually handles it.
        # Capturing output to log it.
        subprocess.run(
            ["pm2", "restart", app_name],
            check=True,
            capture_output=True,
            text=True,
        )
        logger.info(f"Successfully restarted PM2 app {app_name}")
    except FileNotFoundError:
        logger.error("PM2 command not found. Is it installed and in your PATH?")
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to restart PM2 app {app_name}: {e.stderr}")


def load_state(state_file):
    """Loads the last seen block number from the state file."""
    if not state_file.exists():
        return None
    try:
        with open(state_file, "r") as f:
            data = json.load(f)
            return data.get("last_block")
    except (json.JSONDecodeError, OSError) as e:
        logger.warning(f"Could not read state file {state_file}: {e}")
        return None


def save_state(state_file, block_number):
    """Saves the current block number to the state file."""
    try:
        state_file.parent.mkdir(parents=True, exist_ok=True)
        with open(state_file, "w") as f:
            json.dump({"last_block": block_number, "updated_at": time.time()}, f)
    except OSError as e:
        logger.error(f"Failed to save state to {state_file}: {e}")


def main():
    parser = argparse.ArgumentParser(description="Watchdog for Hive Engine node.")
    parser.add_argument(
        "--port",
        type=int,
        default=5000,
        help="Port of the Hive Engine node (default: 5000)",
    )
    parser.add_argument(
        "--service",
        default="engine.service",
        help="Service name (systemd) or App name/ID (pm2) to restart (default: engine.service)",
    )
    parser.add_argument(
        "--method",
        choices=["systemd", "pm2"],
        default="systemd",
        help="Restart method: systemd or pm2 (default: systemd)",
    )
    parser.add_argument(
        "--state-file",
        default=os.path.expanduser("~/.cache/engine_watchdog.state"),
        help="File to store last seen block number",
    )
    args = parser.parse_args()

    state_path = Path(args.state_file)
    current_block = get_current_block(args.port)

    if current_block is None:
        logger.error("Could not determine current block number. Exiting.")
        sys.exit(1)

    last_block = load_state(state_path)

    if last_block is not None and current_block == last_block:
        logger.warning(
            f"Block number {current_block} has not changed since last check."
        )
        if args.method == "pm2":
            restart_pm2(args.service)
        else:
            restart_service(args.service)
    else:
        logger.info(f"Block number advanced: {last_block} -> {current_block}")
        save_state(state_path, current_block)


if __name__ == "__main__":
    main()
