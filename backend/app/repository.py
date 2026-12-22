import json
from redis.asyncio import Redis


class RoomRepository:
    def __init__(self, client: Redis, ttl: int):
        self.client, self.ttl = client, ttl

    def key(self, room_id):
        return "party:room:" + room_id

    async def get(self, room_id):
        raw = await self.client.get(self.key(room_id))
        return json.loads(raw) if raw else None

    async def create(self, room):
        return await self.client.set(self.key(room["id"]), json.dumps(room), nx=True, ex=self.ttl)

    async def save(self, room, activity=False):
        return await self.client.set(self.key(room["id"]), json.dumps(room), xx=True,
                                     **({"ex": self.ttl} if activity else {"keepttl": True}))

    async def delete(self, room_id):
        await self.client.delete(self.key(room_id))
