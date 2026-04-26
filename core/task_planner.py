from JobHunterAgent.core.system_state import GlobalState, SystemPhase

class TaskPlanner:
    def __init__(self, state: GlobalState):
        self.state = state
        self._phase_sequence = [
            SystemPhase.INIT,
            SystemPhase.DISCOVERY,
            SystemPhase.EXTRACTION,
            SystemPhase.SCORING,
            SystemPhase.REPORTING,
            SystemPhase.DONE
        ]

    def next_phase(self):
        """Transitions the system to the next logical phase."""
        current_idx = self._phase_sequence.index(self.state.current_phase)
        if current_idx < len(self._phase_sequence) - 1:
            next_phase = self._phase_sequence[current_idx + 1]
            print(f"[TaskPlanner] Transitioning: {self.state.current_phase.name} -> {next_phase.name}")
            self.state.transition_to(next_phase)
        else:
            print("[TaskPlanner] Already in final phase (DONE).")

    def should_terminate(self) -> bool:
        """Determines if the system has reached the final state."""
        return self.state.current_phase == SystemPhase.DONE

    def get_current_phase(self) -> SystemPhase:
        """Returns the current phase from the state."""
        return self.state.current_phase

    def run_strategy(self, current_data: dict):
        """Decides if it should jump phases or stay based on incoming data (placeholder logic)."""
        # Example logic for skip/jump if needed
        pass
