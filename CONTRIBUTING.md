# Contributing

Thanks for your interest in improving yt-autopilot.

## Getting started

```bash
git clone https://github.com/Protector47/yt-autopilot.git
cd yt-autopilot
pip install -e ".[dev]"
pytest
```

## Before you open a pull request

- Run the full checks locally and make sure they pass:

  ```bash
  pytest
  ruff check .
  python scripts/check_dashes.py
  ```

- Keep tests offline. No test may reach the network. Mock LLM providers, cloud
  TTS, image APIs, and the YouTube API.
- Add or update tests for any behavior you change.

## Style

- Write like a senior engineer. Clear names, short functions, no filler.
- Do not use em dashes or en dashes anywhere. Use a plain hyphen or reword.
  The `scripts/check_dashes.py` check enforces this and runs in CI.
- Follow the ruff configuration in `pyproject.toml`.

## Scope

This project stays defensive and compliant. We do not accept features for fake
engagement, view or subscriber inflation, or anything that works around the
YouTube API Terms of Service.

## Reporting issues

Open a GitHub issue with steps to reproduce, your Python version, and your OS.
For security reports, follow [SECURITY.md](SECURITY.md) instead.
