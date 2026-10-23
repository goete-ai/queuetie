# Agent instructions

Work the backlog with `./queuetie` as described in [docs/BACKLOG.md](docs/BACKLOG.md),
and verify changes following [docs/TESTING.md](docs/TESTING.md).

Fix failures you can reproduce, and make reasonable decisions yourself, such as
release version numbers. Neither is a blocker. Reserve `blocked` for prerequisites
you cannot provide; see [what counts as a blocker](docs/BACKLOG.md#decide-and-repair-dont-block).

When you encounter an issue, fix it in place if that is quick. Otherwise
investigate briefly, record what you found, and add a backlog item with an
appropriate priority; see [handling issues you encounter](docs/BACKLOG.md#handling-issues-you-encounter).

Write every commit message as `[area] Summary sentence.`, a short explanatory
body and a `Task: NN.NN` trailer, never a placeholder such as `NN.NN: completed`;
see [commit messages](docs/COMMITS.md).
