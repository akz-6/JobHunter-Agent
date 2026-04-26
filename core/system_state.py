from enum import Enum, auto
from datetime import datetime
import uuid

class SystemPhase(Enum):
    INIT = auto()
    DISCOVERY = auto()
    EXTRACTION = auto()
    SCORING = auto()
    REPORTING = auto()
    DONE = auto()

class GlobalState:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        self.current_phase = SystemPhase.INIT
        self.start_time = datetime.now()
        self.end_time = None

    def transition_to(self, new_phase: SystemPhase):
        """Changes the current phase and marks the end_time if transition is to DONE."""
        self.current_phase = new_phase
        if new_phase == SystemPhase.DONE:
            self.end_time = datetime.now()

    def get_status(self):
        """Returns the current state summary."""
        return {
            "session_id": self.session_id,
            "current_phase": self.current_phase.name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration": str(datetime.now() - self.start_time)
        }
