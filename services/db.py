"""Shared PostgreSQL connection pool (Neon cloud or local/Docker PostgreSQL) with strict RLS tenant context."""
from __future__ import annotations

import atexit
import os
import re
import threading
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Iterator

import dns.resolver
import psycopg
from dotenv import load_dotenv
from psycopg_pool import ConnectionPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
LOCAL_DB_HOSTS = ("localhost", "127.0.0.1", "db", "postgres")
_POOL_LOCK = threading.Lock()
_POOL: ConnectionPool | None = None
_POOL_DSN: str | None = None


@lru_cache(maxsize=8)
def _resolve_ipv4_cached(host: str) -> str | None:
    try:
        r = dns.resolver.Resolver()
        r.nameservers = ["8.8.8.8", "1.1.1.1"]
        return str(r.resolve(host, "A")[0])
    except Exception:
        return None


def _build_conn_str() -> str:
    load_dotenv(BACKEND_DIR / ".env")
    raw_db_url = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_DIRECT")
    if not raw_db_url:
        raise ValueError("DATABASE_URL or DATABASE_URL_DIRECT is missing from backend/.env")

    m = re.match(r"postgresql://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/([^?]+)(?:\?(.+))?", raw_db_url)
    if not m:
        return raw_db_url

    user, password, host, port, dbname, query = m.groups()
    port = port or "5432"

    # Local / Docker PostgreSQL: keep URL as-is (no forced SSL, no public DNS lookup).
    if host in LOCAL_DB_HOSTS or (query and ("sslmode=disable" in query or "sslmode=prefer" in query)):
        return raw_db_url

    ip = _resolve_ipv4_cached(host)
    if ip:
        return f"host={host} hostaddr={ip} port={port} dbname={dbname} user={user} password={password} sslmode=require"
    return f"host={host} port={port} dbname={dbname} user={user} password={password} sslmode=require"


def _apply_tenant_context(conn: psycopg.Connection, tenant_id: str | None) -> None:
    """Reset any prior session role, set app.current_tenant, and enforce vidwan_app for tenant queries."""
    ctx_val = "" if tenant_id is None else str(tenant_id)
    with conn.cursor() as cur:
        cur.execute("RESET ROLE")
        cur.execute("SELECT set_config('app.current_tenant', %s, false)", (ctx_val,))
        if ctx_val != "__system__":
            cur.execute("SET ROLE vidwan_app")
    conn.commit()


def _reset_pooled_state(conn: psycopg.Connection) -> None:
    """Scrub tenant role and context cleanly before returning a connection to the pool."""
    try:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute("RESET ROLE")
            cur.execute("SELECT set_config('app.current_tenant', '', false)")
        conn.commit()
    except Exception:
        try:
            conn.close()
        except Exception:
            pass


def get_db_pool() -> ConnectionPool:
    """Return the process-wide lazy PostgreSQL connection pool."""
    global _POOL, _POOL_DSN
    dsn = _build_conn_str()
    if _POOL is not None and _POOL_DSN == dsn:
        return _POOL
    with _POOL_LOCK:
        if _POOL is not None and _POOL_DSN != dsn:
            _POOL.close()
            _POOL = None
        if _POOL is None:
            _POOL = ConnectionPool(
                conninfo=dsn,
                min_size=1,
                max_size=12,
                timeout=15.0,
                max_idle=300.0,
                check=ConnectionPool.check_connection,
                open=True,
            )
            _POOL_DSN = dsn
            atexit.register(close_db_pool)
    return _POOL


def close_db_pool() -> None:
    global _POOL, _POOL_DSN
    with _POOL_LOCK:
        if _POOL is not None:
            _POOL.close()
            _POOL = None
            _POOL_DSN = None


def open_direct_connection(tenant_id: str | None = "__system__") -> psycopg.Connection:
    """Open an unpooled standalone connection (used for bulk schema migration/seeding)."""
    conn = psycopg.connect(_build_conn_str())
    _apply_tenant_context(conn, tenant_id)
    return conn


@contextmanager
def get_db_connection(tenant_id: str | None = "__system__") -> Iterator[psycopg.Connection]:
    """Borrow a pooled PostgreSQL connection with strict RLS tenant context isolation."""
    pool = get_db_pool()
    with pool.connection() as conn:
        try:
            _apply_tenant_context(conn, tenant_id)
        except (psycopg.OperationalError, psycopg.InterfaceError):
            try:
                conn.close()
            except Exception:
                pass
            with pool.connection() as fresh_conn:
                _apply_tenant_context(fresh_conn, tenant_id)
                try:
                    yield fresh_conn
                finally:
                    _reset_pooled_state(fresh_conn)
            return
        try:
            yield conn
        finally:
            _reset_pooled_state(conn)
