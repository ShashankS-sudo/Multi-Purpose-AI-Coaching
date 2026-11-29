"""Shared Neon PostgreSQL connection helper."""
from __future__ import annotations

import os
import re
from pathlib import Path
import dns.resolver
import psycopg
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent


def get_db_connection() -> psycopg.Connection:
    load_dotenv(BACKEND_DIR / ".env")
    raw_db_url = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_DIRECT")
    if not raw_db_url:
        raise ValueError("DATABASE_URL or DATABASE_URL_DIRECT is missing from backend/.env")

    m = re.match(r"postgresql://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/([^?]+)(?:\?(.+))?", raw_db_url)
    if not m:
        return psycopg.connect(raw_db_url)

    user, password, host, port, dbname, _ = m.groups()
    port = port or "5432"

    try:
        r = dns.resolver.Resolver()
        r.nameservers = ["8.8.8.8", "1.1.1.1"]
        ip = str(r.resolve(host, "A")[0])
        conn_str = f"host={host} hostaddr={ip} port={port} dbname={dbname} user={user} password={password} sslmode=require"
    except Exception:
        conn_str = f"host={host} port={port} dbname={dbname} user={user} password={password} sslmode=require"

    return psycopg.connect(conn_str)
