import asyncio

class MessageBus:
    def __init__(self):
        self._subscribers = {}
        self._queue = asyncio.Queue()

    def subscribe(self, topic: str, callback):
        """Registers a callback for a specific message topic."""
        if topic not in self._subscribers:
            self._subscribers[topic] = []
        self._subscribers[topic].append(callback)

    async def publish(self, topic: str, payload: dict):
        """Places a message into the event queue."""
        await self._queue.put((topic, payload))

    async def _process_queue(self):
        """Processes messages asynchronously."""
        while True:
            topic, payload = await self._queue.get()
            if topic in self._subscribers:
                for callback in self._subscribers[topic]:
                    # Launch concurrent task for the callback
                    asyncio.create_task(callback(payload))
            self._queue.task_done()

    def start(self):
        """Starts the message processing loop in the background."""
        asyncio.create_task(self._process_queue())

message_bus = MessageBus()
