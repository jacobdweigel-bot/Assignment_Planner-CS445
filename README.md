# Assignment Planner

**Author:** Jacob Weigel

**Course:** CS445

**Team:** Individual project

## Project Abstract

Assignment Planner helps college students organize coursework across multiple classes. Students can manage courses, record assignments with due dates and priorities, track completion, and see upcoming and overdue work in one place. A dashboard shows workload and progress to make planning easier and reduce missed deadlines.

## Current Features

- Create and edit courses with names, course codes, and colors.
- Create, edit, and delete assignments with due dates, priorities, and notes.
- Mark assignments complete or reopen them.
- Filter by course or completion status, search coursework, and sort assignments.
- View open, upcoming, overdue, and completed assignment totals.
- See a seven-day workload chart and completion progress for each course.
- Save changes automatically in a local SQLite database.
- Explore optional sample coursework from the empty planner.

Courses containing assignments cannot be deleted until their assignments are moved or removed.

## Technology

- **Backend:** Python standard library and a local HTTP server.
- **Database:** SQLite.
- **Frontend:** HTML, CSS, and vanilla JavaScript.
- **Tests:** Python `unittest` and the Node.js test runner.

No third-party packages or frontend build steps are required.

## Getting Started

### Requirements

- Python 3.11 or newer.
- A modern web browser.
- Node.js 20 or newer only if you want to run the JavaScript tests.

### Run the application

From the repository root:

```powershell
python run.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. Keep the terminal running while using the app. Press **Ctrl+C** to stop the server.

To use another port or a separate database:

```powershell
python run.py --port 8080 --database data/another-semester.db
```

Then open [http://127.0.0.1:8080](http://127.0.0.1:8080).

### Start planning

1. Choose **Add your first course** in the empty planner.
2. Choose **New assignment**, select a course, and enter its details.
3. Use the checkbox beside an assignment to mark it complete.
4. Select an assignment's title or **...** menu to edit or delete it.
5. Use **Upcoming**, **Completed**, course filters, and search to focus your list.

Add more courses using **+** beside **My courses** or **Add a course** under **Course progress**. Select a course, then **Edit course details**, to change its settings.

For a preview, choose **Try sample coursework** before adding courses. Sample data is optional and can only be loaded into an empty planner.

## Dates and Storage

Assignments use calendar dates without due times. Open assignments become overdue the day after their due date, based on the browser's local date. **Upcoming** and **Due this week** both cover today through the next six days. Dashboard totals and charts cover the whole planner; filters affect the assignment list.

The default database is `data/planner.db`. Changes persist after browser reloads and server restarts. The `data/` directory is excluded from Git.

To back up your coursework, stop the server and copy the database file to a safe location. Restore it while the server is stopped, or use `--database` to select another database file.

## Testing

Run the backend and HTTP integration tests:

```powershell
python -m unittest discover -s tests -v
```

Run the frontend date, filtering, sorting, and text-escaping tests:

```powershell
node --test tests/model.test.mjs
```

The automated suite contains **17 Python tests and 6 JavaScript tests**, all passing at the latest recorded verification. Tests use isolated data and do not modify your planner database. See [Testing and Verification](docs/testing.md) for coverage and the manual acceptance checklist.

## Project Structure

```text
Assignment_Planner-CS445/
|-- README.md                Project overview and setup instructions
|-- run.py                   Application entry point
|-- .gitignore               Files excluded from version control
|-- src/planner/
|   |-- server.py            Local HTTP server and JSON API
|   |-- storage.py           Validation and SQLite persistence
|   `-- static/              HTML, CSS, JavaScript, and favicon
|-- tests/                   Backend, HTTP, and frontend logic tests
|-- docs/                    Requirements, architecture, and testing notes
`-- data/                    Local databases, created at runtime and ignored by Git
```

## Documentation

- [Requirements and Scope](docs/requirements.md)
- [Architecture and API](docs/architecture.md)
- [Testing and Verification](docs/testing.md)

## Project Status

The first functional milestone is implemented: course and assignment management, a designed dashboard, persistent storage, and automated tests.

Manual browser checks for appearance, keyboard interaction, and responsive behavior remain pending. The application is intended for one person on one computer and listens only on the loopback address. Accounts, cloud synchronization, reminders, and public hosting are outside the current scope.
