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

cur.execute("SELECT COUNT(*) FROM questions;")
q_cnt = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM question_answer_keys;")
k_cnt = cur.fetchone()[0]
print(f"MCQ Questions: {q_cnt} | Answer Keys: {k_cnt}")

cur.execute("""
    SELECT COUNT(*) FROM coding_problems
    WHERE starter_code ? 'python'
      AND starter_code ? 'java'
      AND starter_code ? 'cpp'
      AND starter_code ? 'c'
      AND solution_code ? 'python';
""")
c_cnt = cur.fetchone()[0]
cur.execute("SELECT kind, COUNT(*) FROM coding_tests GROUP BY kind ORDER BY kind;")
print(f"Coding problems with Python+Java+C+++C boilerplate & solution: {c_cnt}")
for k, cnt in cur.fetchall():
    print(f"  coding_tests[{k}]: {cnt}")

cur.execute("SELECT subject, COUNT(*) FROM interview_questions GROUP BY subject ORDER BY subject;")
print("Interview subject sets:")
for subj, cnt in cur.fetchall():
    print(f"  - {subj}: {cnt}")

conn.close()
