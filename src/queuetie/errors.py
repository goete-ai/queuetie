"""Expected validation and workflow errors."""

class TaskError(ValueError):
    """A user-correctable input, configuration, or task workflow error."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise TaskError(message)
