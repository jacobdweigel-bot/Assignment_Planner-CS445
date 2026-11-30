# Testing and verification

## Automated checks

Run from the repository root:

```powershell
python -m unittest discover -s tests -v
node --test tests/model.test.mjs
```

Python 3.11+ runs the app/backend tests. Node.js 20+ is needed only for frontend logic tests. No packages are required. Python tests use disposable databases. HTTP tests launch a real loopback server on an OS-assigned port and shut it down afterward. Tests never touch `data/planner.db`.

| Suite | Count | Coverage |
| --- | --- | --- |
| `test_storage.py` | 10 | Persistence, partial updates, strict booleans, invalid fields/dates, leap days, course edits, protected deletion, missing IDs, opt-in demo data, SQL/HTML input. |
| `test_api.py` | 7 | CRUD workflow, malformed JSON, body limits, host/origin checks, static assets/headers, traversal rejection, route errors, demo endpoint. |
| `model.test.mjs` | 6 | Calendar/DST/leap boundaries, rolling seven-day windows, course/status/search composition, deterministic sorting without mutation, HTML escaping. |

These tests verify business rules and integration boundaries. They do not prove browser rendering, keyboard interaction, or screen-reader compatibility.

## Manual acceptance checklist

Use an isolated database:

```powershell
python run.py --port 8080 --database artifacts/manual-check.db
```

1. Open `http://127.0.0.1:8080`. Check empty onboarding, zero totals, and absence of console/asset errors.
2. Try sample coursework. Verify four courses, eight assignments, two completions, relative dates, and no option to load samples again.
3. Add/edit a course, including code and color. Confirm sidebar/list/progress updates.
4. Create/edit an assignment with notes and high priority; move it between courses. Reload and restart the server to verify persistence.
5. Complete/reopen it. Verify summary totals, course progress, and completion views.
6. Test yesterday, today, six days ahead, and seven days ahead. Verify overdue/upcoming/chart boundaries. Completed work must never count as overdue.
7. Combine course/status filters, case-insensitive title/notes/course search, and each sorting option. Recover from an empty search.
8. Verify a populated course cannot be deleted. Move/remove its assignments, then delete it. Verify canceling and confirming assignment deletion.
9. Use only the keyboard: skip link, navigation, forms, selects, completion, and dialogs. Escape should close dialogs and restore focus. Check error announcements and textual status cues.
10. Check desktop, tablet, and a roughly 390px phone viewport for overflow, readability, reachable course creation, and usable dialogs.
11. Stop the server and attempt a change. Check that an error appears instead of success. Restart and reload/retry to recover.

## Verification record — 2026-10-28

- All 17 Python tests passed on Python 3.14.5.
- All 6 JavaScript tests passed on Node.js 24.15.0.
- Python compilation and JavaScript syntax checks passed.
- A local verification server started successfully with an isolated database.
- Browser visual/interaction checks were **not completed**: browser access was unavailable and the computer-use tool did not approve Microsoft Edge access. Responsive and accessibility behavior remain manually unverified.

Next priorities: complete the browser checklist, add form/focus browser regression tests when automation is available, and exercise concurrent editing before expanding beyond personal use.
