"""A pretend network that loses messages. The sender tries again."""
import asyncio
import random


class Network:
    def __init__(self, service, drop_rate=0.0, max_tries=30, seed=None):
        self.service = service
        self.drop_rate = drop_rate
        self.max_tries = max_tries
        self.rng = random.Random(seed)
        self.lost_requests = 0
        self.lost_replies = 0

    async def send(self, record):
        for attempt in range(self.max_tries):
            if self.rng.random() < self.drop_rate / 2:  # request never arrives
                self.lost_requests += 1
            else:
                answer = await self.service.submit(record)
                if self.rng.random() >= self.drop_rate / 2:
                    return answer
                self.lost_replies += 1  # saved, but the sender does not know
            await asyncio.sleep(self.rng.uniform(0, min(0.05, 0.001 * 2 ** attempt)))
        return "gave up"