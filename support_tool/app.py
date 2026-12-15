"""FastAPI app for the support team.  Run: uvicorn support_tool.app:app --reload"""
import os
import sqlite3
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from support_tool import queries
from support_tool.config import DB_PATH
from support_tool.db import build, connect

if not os.path.exists(DB_PATH):
    build().close()
app = FastAPI(title="Daily Brew — Where is my order?")
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")


def get_db():
    """One SQLite connection per request. Sharing a single connection across FastAPI's worker
    threads crashed the server on macOS when the page made two requests at once."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


class Reply(BaseModel):
    reply: str


@app.get("/")
def index():
    return FileResponse(STATIC)


@app.get("/api/search")
def search(q: str, conn: sqlite3.Connection = Depends(get_db)):
    return queries.search(conn, q)


@app.get("/api/tickets/open")
def open_tickets(conn: sqlite3.Connection = Depends(get_db)):
    return queries.open_tickets(conn)


@app.get("/api/flags")
def flags(conn: sqlite3.Connection = Depends(get_db)):
    return queries.flags(conn)


@app.post("/api/tickets/{ticket_id}/send")
def send_reply(ticket_id: str, body: Reply, conn: sqlite3.Connection = Depends(get_db)):
    """Demo 'send': stores the (possibly edited) reply. No real WhatsApp/email is sent."""
    if not conn.execute("SELECT 1 FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone():
        raise HTTPException(404, "ticket not found")
    if not body.reply.strip():
        raise HTTPException(400, "reply is empty")
    conn.execute("INSERT INTO sent_replies (ticket_id, reply, sent_at) VALUES (?,?,?)",
                 (ticket_id, body.reply.strip(), datetime.now().isoformat(timespec="seconds")))
    conn.commit()
    return {"ok": True, "ticket_id": ticket_id}
