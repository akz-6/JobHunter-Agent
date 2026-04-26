import asyncio
from JobHunterAgent.core.openclaude_bridge import open_claude
from JobHunterAgent.core.message_bus import message_bus
from JobHunterAgent.core.task_planner import TaskPlanner

class BaseAgent:
    """Base class for all PicoClaw-style agents with execution enforcement."""
    
    def __init__(self, name: str, planner: TaskPlanner = None):
        self.name = name
        self.bridge = open_claude
        self.bus = message_bus
        self.planner = planner
        self.step_budget = 100
        self.steps_taken = 0

    def subscribe(self, topic: str, callback):
        """Helper to subscribe to the MessageBus."""
        self.bus.subscribe(topic, callback)

    async def publish(self, topic: str, payload: dict):
        """Helper to publish to the MessageBus."""
        print(f"[{self.name}] Publishing event: {topic}")
        await self.bus.publish(topic, payload)

    async def act(self, tool_func, *args, **kwargs):
        """Single entry point for tool execution with budget control."""
        if self.steps_taken >= self.step_budget:
            print(f"[{self.name}] ERROR: Step budget exceeded ({self.step_budget}). Blocking tool call.")
            return None
            
        self.steps_taken += 1
        try:
            if asyncio.iscoroutinefunction(tool_func):
                return await tool_func(*args, **kwargs)
            else:
                return tool_func(*args, **kwargs)
        except Exception as e:
            print(f"[{self.name}] Tool execution error: {e}")
            return None

    async def think(self, prompt: str, schema: dict = None):
        """reasoning/planning entry point using OpenClaudeBridge."""
        if schema:
            return await self.act(self.bridge.extract_structured, prompt, schema)
        return await self.act(self.bridge.reason, prompt)

    async def run(self):
        """Initializes the agent's subscriptions and logic."""
        print(f"[{self.name}] Agent active and listening.")
