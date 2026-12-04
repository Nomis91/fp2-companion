# Contributing

Thanks for helping with Aqara FP2 Companion. This file says where changes
go, how to test them and how a release is made.

## Branches

- `dev` is the default branch. Open every pull request against `dev`.
- `main` holds the code of the latest release. Nothing is pushed to `main`
  directly except a release or an urgent fix (see Releases).
- Pull requests are squash merged, so the branch history of a pull request
  does not need to be tidy.

## Pull Requests

- Keep one subject per pull request. A fix and an unrelated cleanup go in
  two pull requests.
- Say in the description why the change is needed and what it changes, and
  list the tests you ran.
- A change in behavior needs a test that fails without it. Discovery and
  app logic are tested in `tests/`, and the integration inside Home
  Assistant in `tests_ha/`.
- A new user-facing text goes in `translations/en.json` and
  `translations/it.json`. A test keeps the two files in step.
- Update the README when the change affects what a user sees or does.
- Never commit a token, a session file, a real device serial, an IP
  address, a host name or an account. Use the placeholder values the tests
  already use.

## Running the Tests

CI runs all three suites on every pull request.

```
python3 -m pytest tests
python3 -m pytest -c tests_ha/pytest.ini tests_ha
NODE_PATH="$(npm root -g)" node tests/card/fp2-companion-smoke.js
```

- `tests` needs Python 3.12 or later with `pytest`, `pyyaml` and
  `cryptography`.
- `tests_ha` needs `pytest-homeassistant-custom-component` and the Python
  version that current Home Assistant requires (3.14).
- The card smoke test needs Node.js and `jsdom` (`npm install -g jsdom`).

No test reaches the network.

## Releases

The maintainer makes the releases.

1. Set the new version in `custom_components/fp2_companion/manifest.json`
   and `CARD_VERSION` in
   `custom_components/fp2_companion/www/fp2-companion-card.js`, on `dev`.
2. Merge `dev` into `main` with a fast-forward.
3. Tag the release on `main` as `vX.Y.Z` and publish it on GitHub. The
   release notes list only what changed.

An urgent fix branches from `main`, is released from `main`, and `main` is
then merged back into `dev`.

## Design and Protocol

[docs/DESIGN.md](docs/DESIGN.md) explains how the integration is built and
why. [docs/PROTOCOL.md](docs/PROTOCOL.md) describes the Aqara cloud API it
uses. Read the relevant decision there before changing how discovery,
sign-in or the cloud client work.
