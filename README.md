# ha-GlueLock

Home Assistant custom integration (HACS) for Glue Home smart locks.

Work in progress.

## Features

- A lock entity per Glue lock: lock, unlock and current state
- Battery level sensor
- Connectivity sensor (whether the lock is reachable through the Glue cloud)

The state comes from the lock's last event and is polled every 60 seconds.

## Installation (HACS)

1. In HACS, open the menu and choose **Custom repositories**.
2. Add `https://github.com/clbi/ha-GlueLock` with type **Integration**.
3. Install **Glue Lock** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → Glue Lock** and sign in
   with your Glue email and password. The password is only used once to create an
   API key; Home Assistant stores the key, not the password.

## Development

```bash
pip install -r requirements_test.txt
python -m pytest
```

## Probing the API (step 1)

`tools/glue_probe.py` checks what the Glue API returns for your lock. It needs
only Python 3.9+ and makes read-only calls unless you pass `--operation`.

```bash
python3 tools/glue_probe.py            # asks for Glue login, creates an API key
python3 tools/glue_probe.py --api-key <KEY>
```

The raw responses end up in `glue_probe_output.json` (without the key).
