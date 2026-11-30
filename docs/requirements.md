# Requirements and milestone scope

## Purpose

Help a college student see what needs doing across courses, record deadlines and priorities, and track completion. This milestone serves one student on one computer.

## Acceptance criteria

| ID | Requirement | Acceptance criterion |
| --- | --- | --- |
| F1 | Manage courses | Create/edit name, code, and color; delete only when no assignments reference the course. |
| F2 | Manage coursework | Create/edit title, course, due date, priority, and notes; delete with explicit UI confirmation. |
| F3 | Track completion | Complete and reopen assignments without losing details. |
| F4 | Recognize deadlines | Distinguish overdue, due-today, and future work. Completed assignments never count as overdue. |
| F5 | Find work | Combine course, status, and search filters; sort by due date, priority, or title. |
| F6 | See the next week | Upcoming includes only open work due today through six days later, inclusive. |
| F7 | Review progress | Show global totals, upcoming daily workload, and completed/total counts by course. |
| F8 | Preserve work | Save successful changes to SQLite and reload after restarting. |
| F9 | Start intentionally | Begin empty; offer opt-in samples only while there are no courses. |
| F10 | Handle errors | Display validation/connection errors and offer retry for loading failures. |

## Data rules

- Course name: trimmed text, 1–80 characters. Course code: trimmed text, 1–20 characters. Codes may repeat for different sections.
- Course color: a six-digit hexadecimal CSS color.
- Assignment title: trimmed text, 1–140 characters. Notes: trimmed text, up to 3,000 characters.
- Course references must exist. Due dates must be real `YYYY-MM-DD` calendar dates in years 0001–9999. Past dates are allowed.
- Priority is `low`, `medium`, or `high`, defaulting to `medium`. Completion is a JSON boolean, defaulting to `false`.
- Course deletion never cascades to assignments. Move or delete its coursework first.

## Experience and quality

The design uses warm neutrals, violet accents, course colors, compact assignment rows, and a weekly workload panel. CSS supplies the decorative artwork; external fonts, images, and network services are unnecessary.

Native controls, labels, dialogs, focus indicators, a skip link, textual status labels, and live feedback support keyboard and assistive-technology use. Responsive breakpoints support smaller screens. Manual visual and accessibility acceptance testing remains necessary.

Server-side validation is mandatory. Use SQL parameters and escape rendered text. Serve only explicit static assets. Bind to loopback and reject untrusted hosts and cross-origin writes.

## Outside this milestone

Accounts, multi-user authorization, remote access, reminders, due times, calendar integrations, attachments, recurrence, grades, and cloud backup are not implemented.
