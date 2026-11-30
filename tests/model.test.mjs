import test from 'node:test';
import assert from 'node:assert/strict';
import { addDays, dateKey, parseDate, summarize, selectAssignments, escapeHTML } from '../src/planner/static/model.mjs';

const courses = [{ id: 1, code: 'CS 445', name: 'Software Engineering' }, { id: 2, code: 'ART 210', name: 'Design' }];
const assignments = [
  { id: 1, course_id: 1, title: 'Overdue', due_date: '2026-10-27', priority: 'low', notes: '', completed: false },
  { id: 2, course_id: 1, title: 'Today', due_date: '2026-10-28', priority: 'high', notes: 'Testing plan', completed: false },
  { id: 3, course_id: 2, title: 'End of week', due_date: '2026-11-03', priority: 'medium', notes: '', completed: false },
  { id: 4, course_id: 2, title: 'Next week', due_date: '2026-11-04', priority: 'high', notes: '', completed: false },
  { id: 5, course_id: 1, title: 'Finished', due_date: '2026-10-27', priority: 'high', notes: '', completed: true },
];
const today = '2026-10-28';

test('calendar arithmetic crosses month, year, leap day, and DST boundaries', () => {
  for (const [start, days, expected] of [
    ['2026-10-31', 1, '2026-11-01'], ['2026-12-31', 1, '2027-01-01'],
    ['2028-02-28', 1, '2028-02-29'], ['2026-03-08', 1, '2026-03-09'],
    ['2026-11-01', 1, '2026-11-02'], ['2026-01-01', -1, '2025-12-31'],
  ]) assert.equal(addDays(start, days), expected);
  assert.equal(dateKey(parseDate('0001-01-01')), '0001-01-01');
  assert.equal(dateKey(parseDate(today)), today);
});

test('summary excludes completed work from overdue and upcoming, and includes day six', () => {
  assert.deepEqual(summarize(assignments, today), { todo: 4, week: 2, overdue: 1, done: 1 });
  assert.deepEqual(summarize([], today), { todo: 0, week: 0, overdue: 0, done: 0 });
});

test('upcoming is exactly today through six days from today', () => {
  assert.deepEqual(selectAssignments(assignments, courses, { view: 'upcoming', today }).map(a => a.id), [2, 3]);
});

test('course, status, and case-insensitive search compose', () => {
  assert.deepEqual(selectAssignments(assignments, courses, { courseId: 1, query: ' TESTING ', today }).map(a => a.id), [2]);
  assert.equal(selectAssignments(assignments, courses, { query: 'software', today }).length, 2);
  assert.deepEqual(selectAssignments(assignments, courses, { view: 'completed', today }).map(a => a.id), [5]);
  assert.equal(selectAssignments(assignments, courses, { filter: 'all', today }).length, 5);
  assert.equal(selectAssignments(assignments, courses, { query: 'not found', today }).length, 0);
});

test('priority sorting is deterministic and never mutates source data', () => {
  const before = structuredClone(assignments);
  assert.deepEqual(selectAssignments(assignments, courses, { sort: 'priority', today }).map(a => a.id), [2, 4, 3, 1]);
  assert.deepEqual(assignments, before);
});

test('user content is escaped before insertion into HTML or attributes', () => {
  assert.equal(escapeHTML('<img src=x onerror="alert(1)"> & \'hi\''), '&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; &#39;hi&#39;');
});
