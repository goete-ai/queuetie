# Retained promote-and-place receipts (01.18, 01.19)

Both projects were written by the unreleased b5fce74 build
(`origin/fix/planned-milestone-placement`), the writer of Plymux's retained
promotions. That build first let a delivery reorganization carry a planned
companion. Each project promotes unplanned `02.01` into the required-ownership
milestone `current`, with the exact request in `request.json`:

- `settled/` holds the completed publication;
- `pending/` was interrupted after its receipt, so `pending_transfer` is set.

`make_fixtures.py` regenerates them with that build's `src` on `PYTHONPATH`.
Tests copy these directories and never change them in place.
