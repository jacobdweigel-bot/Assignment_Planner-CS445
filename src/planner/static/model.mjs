// Calendar dates stay in local time; do not parse YYYY-MM-DD as UTC.
export function dateKey(value = new Date()) {
  return `${String(value.getFullYear()).padStart(4, '0')}-${String(value.getMonth() + 1).padStart(2, '0')}-${String(value.getDate()).padStart(2, '0')}`;
}

export function parseDate(value) {
  const [year, month, day] = value.split('-').map(Number);
  const result = new Date(2000, month - 1, day, 12);
  result.setFullYear(year);
  return result;
}

export function addDays(key, days) {
  const result = parseDate(key);
  result.setDate(result.getDate() + days);
  return dateKey(result);
}

export function summarize(assignments, today = dateKey()) {
  const open = assignments.filter(a => !a.completed);
  return {
    todo: open.length,
    week: open.filter(a => a.due_date >= today && a.due_date <= addDays(today, 6)).length,
    overdue: open.filter(a => a.due_date < today).length,
    done: assignments.length - open.length,
  };
}

export function selectAssignments(assignments, courses, { view = 'overview', courseId = null, filter = 'open', query = '', sort = 'due', today = dateKey() } = {}) {
  const needle = query.trim().toLocaleLowerCase();
  const courseNames = new Map(courses.map(c => [c.id, `${c.code} ${c.name}`]));
  const priorities = { high: 0, medium: 1, low: 2 };
  return assignments.filter(a => {
    if (courseId !== null && a.course_id !== courseId) return false;
    if (view === 'completed' && !a.completed) return false;
    if (view === 'upcoming' && (a.completed || a.due_date < today || a.due_date > addDays(today, 6))) return false;
    if (view !== 'completed' && view !== 'upcoming') {
      if (filter === 'open' && a.completed) return false;
      if (filter === 'done' && !a.completed) return false;
    }
    return !needle || `${a.title} ${a.notes} ${courseNames.get(a.course_id) || ''}`.toLocaleLowerCase().includes(needle);
  }).sort((a, b) => {
    if (sort === 'priority') return priorities[a.priority] - priorities[b.priority] || a.due_date.localeCompare(b.due_date) || a.id - b.id;
    if (sort === 'title') return a.title.localeCompare(b.title) || a.id - b.id;
    return a.due_date.localeCompare(b.due_date) || priorities[a.priority] - priorities[b.priority] || a.id - b.id;
  });
}

export function escapeHTML(value) {
  return String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}
