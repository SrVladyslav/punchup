from workflows.events import Event


class Activity(Event):
    """Something the UI should see; `data` is sent to the client as is."""

    data: dict


class ReviseEvent(Event):
    round: int
    draft: str
    feedback: str


class DraftEvent(Event):
    round: int
    draft: str


class ApprovedEvent(Event):
    draft: str
    approved: bool
    revisions: int
