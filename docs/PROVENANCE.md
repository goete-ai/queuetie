# Source provenance

This extraction uses the seven files supplied by the project owner in this
conversation. The Python implementation identified itself as Projector's vendored
Plymux task tracker; the representative data came from Plymux. The owner reported
that no documentation or license existed for this newly developed tracker. No
license was inferred or added and no third-party source was copied into the
runtime package.

## Original input identities

| Original filename | Bytes | SHA-256 |
| --- | ---: | --- |
| `task_tracker.py` | 40,194 | `2859de1df3f5b5888ba648074058aa8d5ae47dd1d032495876e184022410f8f1` |
| `tasks.py` | 11,134 | `f4304088feb436fa7ef8825de69a8a6dd3db4ae7a0cf70d4090a0befe80b5e6a` |
| `test_task_tracker.py` | 51,404 | `7f7bb6a0d7d1540573279ad294fc1e8c70ea5aaf513578dbf61ce7a85e3a0c73` |
| `plymux-TASKS.md` | 874,311 | `fa4b4efbfb900530a08e4fd213b1d41ced5a9afa495c933d17a99deea7cabbda` |
| `plymux-TODO.md` | 22,879 | `506bce4f4f9a367ae0bb4dee7883c5fe8873d3b4066a8fc959540a45abe6e260` |
| `plymux-DONE.md` | 574,711 | `2124a0f2c6107a4e64057769e62f9e887f6af5b33118652ab6a564331e8fd3fd` |
| `plymux-task-state.json` | 7,642 | `f062aa4182b2633cdbaae87766da2cb5b589af0e033af35f9793cf899a816a6d` |

The four data files are copied without the `plymux-` prefix into
`tests/fixtures/plymux/`. Their bytes are unchanged. The fixture references to
parent-project documents and application results remain historical source data,
not claims established by queuetie's tests.

The original implementation is refactored across catalogue, tracker, rendering,
configuration, Git, evidence, storage, operations, and CLI modules. No duplicate
legacy implementation is shipped beside the active code.

`tests/test_workflow.py` retains all 46 original regression cases, with changed
package imports, canonical API names, and module CLI invocation. The former Projector-only foreign
checkpoint refusal is deliberately replaced by isolation/preservation tests:
active checkpoint nonadoption, unknown checkpoint nonadoption, arbitrary
checkpoint contents, completion independence, and the checkpoint branch of
first-sync validation. Other dependency, planning, deferral, evidence, concurrent
writer, byte-preservation, and interruption assertions are retained.

## Project icon

The project owner supplied the [original queuetie icon](assets/queuetie.icns).
The [PNG version](assets/queuetie.png) displays the same artwork in the README.
Both assets accompany the source distribution. To regenerate the PNG on macOS,
run this from the repository root:

```bash
sips -s format png docs/assets/queuetie.icns --out docs/assets/queuetie.png
```
