# ha-GlueLock

Home Assistant custom integration (HACS) for Glue Home smart locks.

Work in progress.

## Probing the API (step 1)

`tools/glue_probe.py` checks what the Glue API returns for your lock. It needs
only Python 3.9+ and makes read-only calls unless you pass `--operation`.

```bash
python3 tools/glue_probe.py            # asks for Glue login, creates an API key
python3 tools/glue_probe.py --api-key <KEY>
```

The raw responses end up in `glue_probe_output.json` (without the key).
