-- 1. Identify access that does not match policy.
SELECT employee, resource, expected, observed FROM findings WHERE phase = 'ticket';

-- 2. Did Finance membership actually survive the transfer?
SELECT team FROM memberships WHERE employee = 'Maya' AND phase = 'ticket' ORDER BY team;

-- 3. Find inherited roles, then confirm the resource granted by Finance.
SELECT team, inherits FROM inheritance WHERE phase = 'ticket';
SELECT resource FROM grants WHERE team = 'Finance';

-- 4. Trace the exact route to payroll.
SELECT path FROM access_paths WHERE employee = 'Maya' AND resource = 'payroll' AND phase = 'ticket';

-- 5. Confirm that the fix changed only the intended read.
SELECT t.employee, t.resource, t.observed AS before_fix, f.observed AS after_fix FROM checks t JOIN checks f USING (employee, resource) WHERE t.phase = 'ticket' AND f.phase = 'fix' AND t.observed <> f.observed;

-- 6. Count actual checks as well as matches so an empty result cannot look like success.
SELECT phase, COUNT(*) AS tested, SUM(expected = observed) AS passed FROM checks GROUP BY phase ORDER BY phase DESC;
