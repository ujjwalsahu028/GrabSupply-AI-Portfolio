"""Local TCP smoke test, ephemeral port and bounded shutdown."""

import socket
from threading import Thread
from time import sleep

import httpx
import uvicorn
from service_demo import supply

from grabsupply.api import app

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, access_log=False))
    thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            sleep(0.05)
        with httpx.Client(
            base_url=f"http://127.0.0.1:{sock.getsockname()[1]}", trust_env=False
        ) as c:
            print(c.get("/ready").raise_for_status().json())
            result = c.post("/v1/plan", json=supply()).raise_for_status().json()
            assert result["policy"] == "optimal-v1" and result["constraints_valid"]
            print(result["post"])
    finally:
        server.should_exit = True
        thread.join(5)
