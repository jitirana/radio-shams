# radio-shams

Raspberry Pi 3B + RTL-SDR v3 + Airspy SpyVerter (120 MHz LO) observing Jupiter and the Sun at 17-25 MHz.
Based on radio-astronomy-fftw by Mario Cannistrà (MIT): keep his copyright notice in LICENSE and in
`radioshams/predict.py`, and the credit in the README.

## Talking to the user
- Answer in **Brazilian Portuguese**. Code, comments and commit messages in English; README and the web page in Portuguese.
- The Pi stays at the user's home; they update it with `git pull` and `sudo systemctl restart radio-shams`.

## Workflow
- New work on a branch; merge into `main` only when the user asks ("faz o merge"), with `git merge --no-ff`.
- Run `python3 -m pytest -q` (no radio needed); new behaviour gets a test in `tests/`.

## Rules
- No secrets or cloud credentials in the repo: everything is stored and viewed locally (`config.toml` is git-ignored).
- Receive only: nothing here transmits.
- Keep the Pi light: Python standard library + numpy, matplotlib, ephem (all from apt).
