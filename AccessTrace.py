"""AccessTrace 01 | Run with Python 3.9+ using only the standard library.

    py AccessTrace.py               # replay in memory
    py AccessTrace.py --shell       # replay, then try SQL against that copy
    py AccessTrace.py --save        # also export a new AccessTrace.db and CSV

This is a fictional control test. Python models the identities. SQLite's
authorizer checks the demo reads only. Opening the saved file directly does
not enforce per-user security. Do not put real data in this lab.
"""
import argparse
import csv
from pathlib import Path
import sqlite3

SCHEMA = """
CREATE TABLE memberships (
    phase TEXT, employee TEXT, team TEXT, PRIMARY KEY(phase, employee, team)
);
CREATE TABLE inheritance (
    phase TEXT, team TEXT, inherits TEXT, PRIMARY KEY(phase, team, inherits)
);
CREATE TABLE grants (team TEXT, resource TEXT, PRIMARY KEY(team, resource));
CREATE TABLE policy (employee TEXT, resource TEXT, expected TEXT,
                     PRIMARY KEY(employee, resource));
CREATE TABLE payroll (demo_id INTEGER);
CREATE TABLE campaigns (demo_id INTEGER);
INSERT INTO payroll VALUES (101);
INSERT INTO campaigns VALUES (202);
INSERT INTO grants VALUES ('Finance','payroll'), ('Marketing','campaigns');
INSERT INTO policy VALUES
    ('Maya','payroll','DENY'), ('Maya','campaigns','ALLOW'),
    ('Leo','payroll','ALLOW'), ('Leo','campaigns','DENY'),
    ('Nina','payroll','DENY'), ('Nina','campaigns','ALLOW');

-- Snapshot 1. Transfers have already been processed.
INSERT INTO memberships VALUES
    ('ticket','Maya','Reporting'), ('ticket','Maya','Marketing'),
    ('ticket','Leo','Finance'), ('ticket','Nina','Marketing');
INSERT INTO inheritance VALUES ('ticket','Reporting','Finance');

-- Snapshot 2. Simulate removing only Reporting's link to Finance.
INSERT INTO memberships SELECT 'fix', employee, team FROM memberships WHERE phase='ticket';
INSERT INTO inheritance SELECT 'fix', team, inherits FROM inheritance
WHERE phase='ticket' AND NOT (team='Reporting' AND inherits='Finance');

-- Explain every grant, keeping alternative paths and skipping cycles.
CREATE VIEW access_paths AS
WITH RECURSIVE paths(phase, employee, team, route, visited) AS (
  SELECT phase, employee, team, employee || ' -> ' || team, '|' || team || '|'
  FROM memberships
  UNION ALL
  SELECT p.phase, p.employee, i.inherits, p.route || ' -> ' || i.inherits,
         p.visited || i.inherits || '|'
  FROM paths p JOIN inheritance i ON p.phase=i.phase AND p.team=i.team
  WHERE instr(p.visited, '|' || i.inherits || '|') = 0
)
SELECT phase, employee, resource, route || ' -> ' || resource AS path
FROM paths JOIN grants USING (team);

CREATE TABLE checks (
    phase TEXT, employee TEXT, resource TEXT, expected TEXT, observed TEXT,
    detail TEXT, PRIMARY KEY(phase, employee, resource)
);
CREATE VIEW findings AS SELECT * FROM checks WHERE expected <> observed;
"""

def effective_resources(db, phase, employee):
    """Compute reachability independently of the recursive SQL view."""
    todo = [r[0] for r in db.execute(
        "SELECT team FROM memberships WHERE phase=? AND employee=?", (phase, employee))]
    visited = set()
    while todo:
        team = todo.pop()
        if team in visited:
            continue
        visited.add(team)
        todo.extend(r[0] for r in db.execute(
            "SELECT inherits FROM inheritance WHERE phase=? AND team=?", (phase, team)))
    return {res for team, res in db.execute("SELECT team, resource FROM grants")
            if team in visited}

def test_read(db, allowed, resource):
    statement = {'payroll': 'SELECT demo_id FROM payroll',
                 'campaigns': 'SELECT demo_id FROM campaigns'}[resource]
    denied = []
    def guard(action, table, column, database, source):
        if action == sqlite3.SQLITE_READ and table not in allowed:
            denied.append(table)
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    db.set_authorizer(guard)
    try:
        result = db.execute(statement).fetchone()
        if result is None:
            raise RuntimeError("Missing test row")
        return 'ALLOW', 'Synthetic row returned'
    except sqlite3.DatabaseError as err:
        if resource not in denied:
            raise
        return 'DENY', str(err)
    finally:
        db.set_authorizer(lambda *args: sqlite3.SQLITE_OK)

def replay():
    # Authorization runs at statement preparation. Disable statement reuse.
    db = sqlite3.connect(':memory:', cached_statements=0)
    db.executescript(SCHEMA)
    tests = db.execute("SELECT employee, resource, expected FROM policy").fetchall()
    for phase in ('ticket','fix'):
        for employee, resource, expected in tests:
            allowed = effective_resources(db, phase, employee)
            observed, detail = test_read(db, allowed, resource)
            predicted = db.execute(
                "SELECT EXISTS(SELECT 1 FROM access_paths WHERE phase=? AND employee=? AND resource=?)",
                (phase, employee, resource)).fetchone()[0]
            if bool(predicted) != (observed == 'ALLOW'):
                raise RuntimeError('SQL explanation and read disagree')
            db.execute("INSERT INTO checks VALUES (?,?,?,?,?,?)",
                       (phase, employee, resource, expected, observed, detail))
    db.commit()
    return db

def display(cursor):
    print(' | '.join(x[0] for x in cursor.description))
    for row in cursor:
        print(' | '.join(map(str, row)))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shell', action='store_true')
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    db = replay()
    display(db.execute("SELECT phase, employee, resource, expected, observed FROM checks ORDER BY rowid"))
    if args.save:
        if any(Path(p).exists() for p in ('AccessTrace.db','checks.csv')):
            raise SystemExit('Existing files preserved. Run --save in an empty folder.')
        with sqlite3.connect('AccessTrace.db') as target:
            db.backup(target)
        target.close()
        with open('checks.csv','x',newline='',encoding='utf-8') as f:
            out = csv.writer(f)
            cur = db.execute("SELECT * FROM checks ORDER BY rowid")
            out.writerow([x[0] for x in cur.description])
            out.writerows(cur)
    if args.shell:
        print("Use one SELECT per line. Start with SELECT * FROM findings; or type exit.")
        db.execute('PRAGMA query_only=ON')
        while True:
            try:
                sql = input('SQL> ').strip()
            except (EOFError, KeyboardInterrupt):
                break
            if sql.lower() in ('exit','quit','.quit'):
                break
            if sql:
                try:
                    cur = db.execute(sql)
                    if cur.description:
                        display(cur)
                except sqlite3.Error as exc:
                    print(exc)
    db.close()

if __name__ == '__main__':
    main()
