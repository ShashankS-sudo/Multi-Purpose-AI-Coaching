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
    SELECT node_id, COUNT(*)
    FROM questions
    GROUP BY node_id
    ORDER BY node_id;
""")
print("Aptitude Questions (`questions` table):")
for node_id, cnt in cur.fetchall():
    print(f"  - {node_id}: {cnt}")
cur.execute("SELECT COUNT(*) FROM questions;")
print("Total Aptitude Questions:", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM question_answer_keys;")
print("Total Aptitude Answer Keys:", cur.fetchone()[0])

cur.execute("""
    SELECT question_kind, level, COUNT(*)
    FROM english_questions
    GROUP BY question_kind, level
    ORDER BY question_kind, level;
""")
print("\nEnglish Questions (`english_questions` table):")
for kind, lvl, cnt in cur.fetchall():
    print(f"  - {kind} ({lvl}): {cnt}")
cur.execute("SELECT COUNT(*) FROM english_questions;")
print("Total English Questions:", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM english_question_answer_keys;")
print("Total English Answer Keys:", cur.fetchone()[0])

cur.execute(
    "SELECT COUNT(*) FROM coding_problems "
    "WHERE starter_code ? 'python' AND starter_code ? 'java' AND starter_code ? 'cpp' AND starter_code ? 'c' "
    "AND solution_code ? 'python' AND solution_code ? 'java' AND solution_code ? 'cpp' AND solution_code ? 'c';"
)
print("\nCoding problems (4-language boilerplate + 4-language solutions):", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM coding_tests;")
print("Coding test cases:", cur.fetchone()[0])

cur.execute("SELECT COUNT(*) FROM interview_questions;")
print("Technical interview questions:", cur.fetchone()[0])

cur.execute("""
    SELECT subject, COUNT(*)
    FROM cs_fundamentals_questions
    GROUP BY subject
    ORDER BY subject;
""")
print("\nCS Fundamentals Questions (`cs_fundamentals_questions` table):")
for subj, cnt in cur.fetchall():
    print(f"  - {subj}: {cnt}")
cur.execute("SELECT COUNT(*) FROM cs_fundamentals_questions;")
print("Total CS Questions:", cur.fetchone()[0])
cur.execute("SELECT COUNT(*) FROM cs_fundamentals_answer_keys;")
print("Total CS Answer Keys:", cur.fetchone()[0])

cur.execute("SELECT COUNT(*) FROM lessons WHERE node_id NOT LIKE 'eng_%';")
print("Placement Lesson Cards (`lessons`):", cur.fetchone()[0])

for tbl in ["lessons", "vocabulary_items", "listening_items", "role_play_scenarios", "audio_assets"]:
    cur.execute(f"SELECT COUNT(*) FROM {tbl};")
    print(f"  {tbl}: {cur.fetchone()[0]}")

conn.close()
