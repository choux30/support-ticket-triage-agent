import os
import secrets

from fastapi import Header, HTTPException


def reader(x_api_key: str = Header(default="")):
    if os.getenv("WRITER_KEY") == os.getenv("READER_KEY"):
        raise HTTPException(503, "Set two distinct keys.")
    for role in ("WRITER", "READER"):
        key = os.getenv(role + "_KEY")
        if key and secrets.compare_digest(key.encode(), x_api_key.encode()):
            return role
    raise HTTPException(401, "A valid reader or writer key is required.")


def writer(x_api_key: str = Header(default="")):
    if reader(x_api_key) != "WRITER":
        raise HTTPException(403, "A writer key is required.")
