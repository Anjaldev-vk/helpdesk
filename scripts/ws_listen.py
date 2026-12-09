import asyncio
import json
import sys

import websockets


async def main(org_id, token):
    async with websockets.connect(f"ws://127.0.0.1:8000/ws/orgs/{org_id}/") as ws:
        await ws.send(json.dumps({"type": "auth", "token": token}))
        print(await ws.recv(), flush=True)
        async for message in ws:
            print(message, flush=True)


asyncio.run(main(sys.argv[1], sys.argv[2]))
