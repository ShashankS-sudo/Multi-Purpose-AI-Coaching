import os
import re
import psycopg
import dns.resolver
from dotenv import load_dotenv

load_dotenv("backend/.env")
raw = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_DIRECT")
m = re.match(r"postgresql://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?/([^?]+)", raw)
user, pwd, host, port, dbname = m.groups()
port = port or "5432"

r = dns.resolver.Resolver()
r.nameservers = ["8.8.8.8"]
ip = str(r.resolve(host, "A")[0])

conn = psycopg.connect(f"host={host} hostaddr={ip} port={port} dbname={dbname} user={user} password={pwd} sslmode=require")
cur = conn.cursor()

cur.execute("""
    SELECT t.pack_id, COUNT(q.id)
    FROM questions q
    JOIN taxonomy_nodes t ON q.node_id = t.id
    GROUP BY t.pack_id
    ORDER BY t.pack_id;
""")
print("MCQ Questions per Pack:")
for pack_id, cnt in cur.fetchall():
    print(f"  - {pack_id}: {cnt}")

cur.execute("SELECT COUNT(*) FROM questions WHERE node_id = 'eng_proficiency';")
print("English Proficiency Placement Check Questions:", cur.fetchone()[0])

cur.execute("SELECT COUNT(*) FROM coding_problems WHERE starter_code ? 'python' AND starter_code ? 'java' AND starter_code ? 'cpp' AND starter_code ? 'c' AND solution_code ? 'python';")
print("Coding problems (4-language boilerplate + solution):", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM coding_tests;")
print("Coding test cases:", cur.fetchone()[0])

cur.execute("SELECT COUNT(*) FROM interview_questions;")
print("Technical interview questions:", cur.fetchone()[0])

for tbl in ["lessons", "vocabulary_items", "listening_items", "role_play_scenarios", "audio_assets"]:
    cur.execute(f"SELECT COUNT(*) FROM {tbl};")
    print(f"  {tbl}: {cur.fetchone()[0]}")

conn.close()
