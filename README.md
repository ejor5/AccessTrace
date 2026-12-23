# AccessTrace

**Can a closed access ticket prove that a former Finance employee can no longer read payroll?**

In this simulated transfer, the direct membership was removed correctly. One effective permission survived. Tracing the grant explained why, and replaying the same six reads after the change showed exactly what the fix affected.

## Investigation 01 · Retained payroll access

Maya transferred to Marketing. The access policy permits campaign reads and denies payroll reads. The first query in [the investigation](investigation.sql) returned one exception. Maya could still read the synthetic payroll row.

| Reading the evidence | Ticket closed | After the fix |
|---|---|---|
| Direct groups for Maya | Marketing, Reporting | Marketing, Reporting |
| Reporting inherits Finance | Yes | No |
| Maya can read payroll | Yes, against policy | No |
| Checks matching policy | 5 of 6 | 6 of 6 |

```mermaid
flowchart LR
  M[Maya] --> R[Reporting]
  M --> K[Marketing]
  R -->|Removed in fix| F[Finance]
  F --> P[Payroll read]
  K --> C[Campaigns read]
  L[Leo] --> F
  N[Nina] --> K
```

Removing the Reporting group's link to Finance changed only Maya's payroll result in this sample. Leo retained payroll access. Maya and Nina retained campaign access. The other two denied reads stayed denied. [Compare all 12 results](evidence/checks.csv).

**Scope of the finding.** The test proves a read was possible in the lab. It cannot establish past use. A group change can affect every member, so a real review would need to check all affected users and approved exceptions before removing the link.

## Reproduce the result

Use Python 3.9 or newer. No external packages, credentials or database server are required. Run these commands from the repository root.

```bash
python3 AccessTrace.py
python3 -m unittest -v
python3 AccessTrace.py --shell
```

In the shell, paste each SELECT from [investigation.sql](investigation.sql) on its own line. Type `exit` to quit. To export a fresh database and CSV, run `python3 AccessTrace.py --save` in a working directory without an existing AccessTrace.db or checks.csv.

## Run the independent analyzer (work in progress)

From the repository root, run:

```bash
python3 analyzer.py
```

On Windows, use `py analyzer.py` if that is your Python launcher. The ZIP includes
a synthetic `AccessTrace.db` fixture for immediate use. It is ignored by Git
because it can be reproduced from the starter lab. If the database is absent
after cloning, create it with `python3 AccessTrace.py --save` (or `py AccessTrace.py --save` on Windows).

The analyzer currently loads two adjacency dictionaries from the same
`ticket` snapshot: employee-to-team memberships and group-to-inherited-group
relationships. It prints both maps. This is the current implementation checkpoint;
it does not yet calculate access or detect policy violations.

The next step is to load team-to-resource grants. In the existing lab, grants
implicitly permit reads; the `grants` table has no action column. Explicit
read/write permissions can be introduced in a later version.

## What the lab measures

- **Policy** specifies six expected outcomes for three fictional employees and two resources.
- **Configuration** records direct group membership, group inheritance and resource grants in SQLite.
- **Observed reads** use a Python permission calculation and SQLite's authorizer callback. A recursive SQL view reconstructs the path for comparison. Opening an exported database directly does not enforce these simulated identities.

## Project status

The completed work is the SQL investigation, diagnosis and verification of the simulated fix. The replay uses an AI-generated starter lab. The regression checks package the expected outcomes for repeatable review. EJ’s independent analyzer is in `analyzer.py`, with the membership and inheritance loading stages implemented.

- **v1.0 · In development** · Build a separate Python analyzer that explains nested group permissions and flags policy violations.
- **v2.0 · Planned** · Compare predictions with reads enforced by PostgreSQL roles and measure false positives and missed violations against independent test cases.
