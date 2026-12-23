import sqlite3

conn = sqlite3.connect("AccessTrace.db")

# Cursor allows you to execute SQL commands and retrieve their results
c = conn.cursor()

'''
Goal: Identify if an employee has access to a resource.

Ex:
Employee: Maya
Resource: payroll

Expected: DENY
Actual: ALLOW

Access path:
Maya > Reporting > Finance > payroll

Finding: FAILED (Unauthorized access detected)
'''

memberships = {}
c.execute("SELECT employee, team FROM memberships WHERE phase = 'ticket'")
for row in c:
    name = row[0]
    department = row[1]
    memberships.setdefault(name, []).append(department)

print(memberships)

inheritance = {}
c.execute("SELECT team, inherits FROM inheritance WHERE phase = 'ticket'")
for team, inherits in c:
    inheritance.setdefault(team, []).append(inherits)

print(inheritance)

c.close()
conn.close()
