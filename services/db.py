"""Shared PostgreSQL connection helper (Neon cloud or local/Docker PostgreSQL) with RLS tenant context."""
from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
import dns.resolver
import psycopg
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

LOCAL_DB_HOSTS = ("localhost", "127.0.0.1", "db", "postgres")


@lru_cache(maxsize=8)
def _resolve_ipv4_cached(host: str) -> str | None:
    try:
        r = dns.resolver.Resolver()
        r.nameservers = ["8.8.8.8", "1.1.1.1"]
        return str(r.resolve(host, "A")[0])
    except Exception:
        return None


def _open_raw_connection(raw_db_url: str) -> psycopg.Connection:
    m = re.match(r"postgresql://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/([^?]+)(?:\?(.+))?", raw_db_url)
    if not m:
        return psycopg.connect(raw_db_url)

    user, password, host, port, dbname, query = m.groups()
    port = port or "5432"

    # Local / Docker PostgreSQL: connect with the URL as-is (no forced SSL, no public DNS lookup).
    if host in LOCAL_DB_HOSTS or (query and ("sslmode=disable" in query or "sslmode=prefer" in query)):
        return psycopg.connect(raw_db_url)

    ip = _resolve_ipv4_cached(host)
    if ip:
        conn_str = f"host={host} hostaddr={ip} port={port} dbname={dbname} user={user} password={password} sslmode=require"
    else:
        conn_str = f"host={host} port={port} dbname={dbname} user={user} password={password} sslmode=require"
    return psycopg.connect(conn_str)


def get_db_connection(tenant_id: str | None = "__system__") -> psycopg.Connection:
    load_dotenv(BACKEND_DIR / ".env")
    raw_db_url = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_DIRECT")
    if not raw_db_url:
        raise ValueError("DATABASE_URL or DATABASE_URL_DIRECT is missing from backend/.env")

    conn = _open_raw_connection(raw_db_url)

    # Set session-scoped PostgreSQL RLS tenant context.
    # '__system__' is reserved for trusted auth/seed/system operations;
    # tenant-scoped connections switch to non-BYPASSRLS role `vidwan_app` so PostgreSQL
    # strictly enforces tenant_isolation RLS policies on every query.
    ctx_val = "" if tenant_id is None else str(tenant_id)
    with conn.cursor() as cur:
        cur.execute("SELECT set_config('app.current_tenant', %s, false)", (ctx_val,))
        if ctx_val != "__system__":
            cur.execute("SET ROLE vidwan_app")
    conn.commit()
    return conn
