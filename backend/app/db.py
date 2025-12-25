import asyncpg
from app.config import settings


class Database:
    def __init__(self):
        self.pool: asyncpg.pool.Pool | None = None

    async def connect(self):
        """Create PostgreSQL connection pool."""
        self.pool = await asyncpg.create_pool(dsn=settings.DATABASE_URL)
        print("🚀 Connected to PostgreSQL")

    async def disconnect(self):
        """Close the pool on shutdown."""
        if self.pool:
            await self.pool.close()
            print("🛑 PostgreSQL disconnected")

    async def fetch(self, query: str, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetch(query, *args)

    async def fetchrow(self, query: str, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(query, *args)

    async def execute(self, query: str, *args):
        async with self.pool.acquire() as conn:
            return await conn.execute(query, *args)


# GLOBAL INSTANCE
db = Database()
