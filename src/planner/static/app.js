import { dateKey, parseDate, addDays, summarize, selectAssignments, escapeHTML as esc } from './model.mjs';

const $ = selector => document.querySelector(selector);
const paths = {
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M16 3v4M8 3v4M3 11h18M8 15h2m4 0h2"/>',
  'check-circle': '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  layers: '<path d="m12 3 10 5-10 5L2 8l10-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
  x: '<path d="m6 6 12 12M6 18 18 6"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
};
const icon = name => `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name] || paths.layers}</svg>`;
document.querySelectorAll('[data-icon]').forEach(el => { el.innerHTML = icon(el.dataset.icon); });

let state = { courses: [], assignments: [] };
let view = 'overview';
let courseId = null;
let filter = 'open';
let busy = false;
let loaded = false;
let toastTimer;
let today = dateKey();

function toast(message, error = false) {
  clearTimeout(toastTimer);
  const el = $('#toast');
  el.textContent = message;
  el.classList.toggle('error', error);
  el.hidden = false;
  toastTimer = setTimeout(() => { el.hidden = true; }, error ? 7000 : 3500);
}

async function api(path, method = 'GET', data) {
  const response = await fetch(`/api/${path}`, {
    method,
    headers: data === undefined ? {} : { 'Content-Type': 'application/json' },
    ...(data === undefined ? {} : { body: JSON.stringify(data) }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Something went wrong. Please try again.');
  return result;
}

async function refresh() {
  state = await api('state');
  loaded = true;
  today = dateKey();
  render();
}

async function mutate(action, success) {
  if (busy) return false;
  busy = true;
  document.querySelectorAll('dialog button[type="submit"]').forEach(b => { b.disabled = true; });
  try {
    await action();
    // Once the write is acknowledged, close its form even if the subsequent read fails.
    document.querySelectorAll('dialog[open]').forEach(d => d.close());
    try {
      await refresh();
      toast(success);
    } catch {
      showLoadError('Your change was saved, but the dashboard could not refresh. Reload to see it.');
    }
    return true;
  } catch (error) {
    const active = document.querySelector('dialog[open] .form-error');
    if (active) active.textContent = error.message;
    else toast(error.message || 'Could not reach the planner. Check that the server is running.', true);
    return false;
  } finally {
    busy = false;
    document.querySelectorAll('dialog button[type="submit"]').forEach(b => { b.disabled = false; });
  }
}

function dueLabel(a) {
  const formatted = parseDate(a.due_date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  if (a.completed) return { text: formatted, style: '' };
  if (a.due_date < today) return { text: `Overdue · ${formatted}`, style: 'overdue' };
  if (a.due_date === today) return { text: 'Due today', style: 'today' };
  if (a.due_date === addDays(today, 1)) return { text: 'Tomorrow', style: '' };
  return { text: formatted, style: '' };
}

function render() {
  const stats = summarize(state.assignments, today);
  $('#stat-todo').textContent = stats.todo;
  $('#stat-week').textContent = stats.week;
  $('#stat-overdue').textContent = stats.overdue;
  $('#stat-done').textContent = stats.done;
  $('#upcoming-count').textContent = stats.week;
  $('#overdue-hint').textContent = stats.overdue ? 'A little extra attention' : 'All caught up. Nice work.';
  $('#header-date').textContent = parseDate(today).toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' });
  $('#welcome-message').textContent = stats.todo
    ? `You have ${stats.todo} open assignment${stats.todo === 1 ? '' : 's'} across ${state.courses.length} course${state.courses.length === 1 ? '' : 's'}. Let's take it one step at a time.`
    : state.assignments.length ? 'Everything is checked off. Enjoy a little breathing room — you earned it.' : 'Give your coursework a home, and your mind a little space.';
  $('#course-navigation').innerHTML = state.courses.length ? state.courses.map(c => {
    const count = state.assignments.filter(a => a.course_id === c.id && !a.completed).length;
    return `<button class="course-nav ${courseId === c.id ? 'active' : ''}" data-course="${c.id}" style="--course-color:${c.color}" title="${esc(c.name)}" ${courseId === c.id ? 'aria-current="page"' : ''}><span class="course-dot"></span><span class="course-label">${esc(c.code)}</span><span class="course-nav-count">${count}</span></button>`;
  }).join('') : '<p class="no-courses">A fresh semester starts here.<br>Add your first course with +.</p>';
  document.querySelectorAll('[data-view]').forEach(b => {
    const active = courseId === null && b.dataset.view === view;
    b.classList.toggle('active', active);
    if (active) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  });
  const course = state.courses.find(c => c.id === courseId);
  const label = course ? course.code : { overview: 'Overview', upcoming: 'Upcoming', completed: 'Completed' }[view];
  $('#breadcrumb-view').textContent = label;
  $('#page-title').innerHTML = course ? `${esc(course.name)}<span>.</span>` : { overview: "Let's make progress<span>.</span>", upcoming: 'A little look ahead<span>.</span>', completed: 'Look how far you’ve come<span>.</span>' }[view];
  $('#page-subtitle').textContent = course ? `${course.code} · A little focus goes a long way.` : { overview: 'Your deadlines, your priorities, your next small win.', upcoming: 'Your next seven days, with a little more breathing room.', completed: 'Every checked box is a step forward.' }[view];
  $('#list-description').innerHTML = course ? `<button class="course-edit-button" data-edit-course="${course.id}">Edit course details</button>` : 'A clear view of what needs your attention.';
  $('.tabs').hidden = view === 'upcoming' || view === 'completed';
  document.querySelectorAll('[data-filter]').forEach(b => {
    b.classList.toggle('active', b.dataset.filter === filter);
    b.setAttribute('aria-pressed', b.dataset.filter === filter);
  });
  renderList();
  renderInsights();
}

function renderList() {
  if (!loaded) return;
  const items = selectAssignments(state.assignments, state.courses, { view, courseId, filter, query: $('#search').value, sort: $('#sort').value, today });
  $('#list-count').textContent = items.length;
  $('#list-footer-count').textContent = `${items.length} assignment${items.length === 1 ? '' : 's'} in view`;
  const courses = new Map(state.courses.map(c => [c.id, c]));
  if (!items.length) {
    const empty = !state.courses.length;
    const search = Boolean($('#search').value.trim());
    $('#assignment-list').innerHTML = `<div class="empty-state">${icon(empty ? 'layers' : 'check-circle')}<h3>${search ? 'Nothing by that name. Yet.' : empty ? 'Your semester starts here.' : view === 'completed' || filter === 'done' ? 'Your wins will live here.' : 'A little breathing room.'}</h3><p>${search ? 'Try another title, course, or word from your notes.' : empty ? 'Add a course and give your first assignment a home. Or take a look around with sample coursework.' : view === 'upcoming' ? 'No open assignments due in the next seven days.' : view === 'completed' || filter === 'done' ? 'Complete an assignment to see your progress here.' : 'No open assignments in this view. Ready for your next step?'}</p><div class="empty-actions">${empty ? '<button class="button primary" data-action="add-course">Add your first course</button><button class="button secondary" data-action="demo">Try sample coursework</button>' : search ? '<button class="button secondary" data-action="clear-search">Clear search</button>' : '<button class="button secondary" data-action="new-assignment">New assignment</button><button class="button secondary" data-action="add-course">Add a course</button>'}</div></div>`;
    return;
  }
  $('#assignment-list').innerHTML = items.map(a => {
    const c = courses.get(a.course_id);
    const due = dueLabel(a);
    return `<article class="assignment-row ${a.completed ? 'completed' : ''}" data-id="${a.id}"><button class="complete-button" data-toggle="${a.id}" aria-label="${a.completed ? 'Reopen' : 'Complete'} ${esc(a.title)}" aria-pressed="${a.completed}">${a.completed ? icon('check') : ''}</button><div class="assignment-body"><button class="assignment-title" data-edit="${a.id}" title="Edit assignment">${esc(a.title)}</button><div class="assignment-meta"><span class="course-chip" style="--course-color:${c.color}"><span class="course-dot"></span>${esc(c.code)}</span><span class="meta-dot"></span><span class="due-date ${due.style}">${icon('calendar')}${esc(due.text)}</span></div></div><span class="priority ${a.priority}">${a.priority[0].toUpperCase() + a.priority.slice(1)}</span><button class="edit-assignment" data-edit="${a.id}" aria-label="Edit ${esc(a.title)}" title="Edit assignment">···</button></article>`;
  }).join('');
}

function renderInsights() {
  const days = Array.from({ length: 7 }, (_, i) => {
    const key = addDays(today, i);
    return { key, count: state.assignments.filter(a => !a.completed && a.due_date === key).length };
  });
  const max = Math.max(3, ...days.map(d => d.count));
  $('#week-range').textContent = `${parseDate(today).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })} – ${parseDate(addDays(today, 6)).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}`;
  $('#week-chart').innerHTML = days.map((d, i) => `<div class="chart-day ${i === 0 ? 'is-today' : ''}" title="${d.key}: ${d.count} open assignments"><div class="chart-bar-space"><div class="chart-bar" style="--bar-height:${d.count / max * 100}%"></div>${d.count ? `<span class="bar-number">${d.count}</span>` : ''}</div><span class="chart-label">${esc(parseDate(d.key).toLocaleDateString(undefined, { weekday: 'short' }))}</span><span class="sr-only">${d.count} open assignments</span></div>`).join('');
  const total = days.reduce((sum, d) => sum + d.count, 0);
  $('#week-summary').textContent = total ? `${total} assignment${total === 1 ? '' : 's'} on the horizon` : 'A clear week ahead';
  $('#course-total').textContent = `${state.courses.length} COURSE${state.courses.length === 1 ? '' : 'S'}`;
  $('#course-progress').innerHTML = state.courses.length ? state.courses.map(c => {
    const all = state.assignments.filter(a => a.course_id === c.id);
    const done = all.filter(a => a.completed).length;
    const percent = all.length ? Math.round(done / all.length * 100) : 0;
    return `<div class="course-progress-item" style="--course-color:${c.color}"><div class="course-progress-heading"><button data-course="${c.id}" title="View ${esc(c.name)}"><span class="course-dot"></span>${esc(c.code)}</button><span>${done} / ${all.length} done</span></div><div class="progress-track" role="progressbar" aria-label="${esc(c.code)} completion" aria-valuenow="${percent}" aria-valuemin="0" aria-valuemax="100"><div class="progress-fill" style="--progress:${percent}%"></div></div></div>`;
  }).join('') : '<p class="progress-empty">Your courses and small wins will appear here.</p>';
  $('#course-progress').insertAdjacentHTML('beforeend', '<button class="text-button" data-action="add-course">Add a course ↗</button>');
}

function navigate(nextView, nextCourse = null) {
  view = nextView;
  courseId = nextCourse;
  filter = 'open';
  $('#search').value = '';
  render();
}

function resetForm(dialog) {
  const form = dialog.querySelector('form');
  form.reset();
  form.elements.id.value = '';
  form.querySelector('.form-error').textContent = '';
  return form;
}

function openCourse(id) {
  if (!loaded) return toast('Wait for the planner to load first.', true);
  const dialog = $('#course-dialog');
  const form = resetForm(dialog);
  const course = state.courses.find(c => c.id === id);
  $('#course-dialog-title').textContent = course ? 'Edit course' : 'New course';
  $('#delete-course').hidden = !course;
  if (course) for (const key of ['id', 'name', 'code', 'color']) form.elements[key].value = course[key];
  dialog.showModal();
}

function openAssignment(id) {
  if (!loaded) return toast('Wait for the planner to load first.', true);
  if (!state.courses.length) {
    toast('Add your first course, then give it an assignment.');
    return openCourse();
  }
  const dialog = $('#assignment-dialog');
  const form = resetForm(dialog);
  form.elements.course_id.innerHTML = state.courses.map(c => `<option value="${c.id}">${esc(c.code)} · ${esc(c.name)}</option>`).join('');
  if (courseId) form.elements.course_id.value = courseId;
  form.elements.due_date.value = today;
  const assignment = state.assignments.find(a => a.id === id);
  $('#assignment-dialog-title').textContent = assignment ? 'Edit assignment' : 'New assignment';
  $('#delete-assignment').hidden = !assignment;
  if (assignment) for (const key of ['id', 'title', 'course_id', 'due_date', 'priority', 'notes']) form.elements[key].value = assignment[key];
  dialog.showModal();
}

function confirmDelete(message) {
  return new Promise(resolve => {
    const dialog = $('#confirm-dialog');
    $('#confirm-message').textContent = message;
    dialog.returnValue = 'cancel';
    dialog.addEventListener('close', () => resolve(dialog.returnValue === 'delete'), { once: true });
    dialog.showModal();
  });
}

document.addEventListener('click', async event => {
  const b = event.target.closest('button');
  if (!b || busy) return;
  if (b.matches('.close-dialog')) return b.closest('dialog').close();
  if (b.dataset.view) return navigate(b.dataset.view);
  if (b.dataset.course) return navigate('overview', Number(b.dataset.course));
  if (b.dataset.filter) { filter = b.dataset.filter; return render(); }
  if (b.dataset.editCourse) return openCourse(Number(b.dataset.editCourse));
  if (b.dataset.edit) return openAssignment(Number(b.dataset.edit));
  if (b.dataset.toggle) {
    const a = state.assignments.find(a => a.id === Number(b.dataset.toggle));
    return mutate(() => api(`assignments/${a.id}`, 'PATCH', { completed: !a.completed }), a.completed ? 'Back on your list. You’ve got this.' : 'One step closer. Nicely done.');
  }
  if (b.id === 'add-course' || b.dataset.action === 'add-course') return openCourse();
  if (b.id === 'new-assignment' || b.dataset.action === 'new-assignment') return openAssignment();
  if (b.dataset.action === 'clear-search') { $('#search').value = ''; return renderList(); }
  if (b.dataset.action === 'demo') return mutate(() => api('demo', 'POST', {}), 'Welcome to your sample semester. Make it your own.');
  if (b.dataset.action === 'retry') return load();
  if (b.id === 'focus-button') {
    const next = selectAssignments(state.assignments, state.courses, { today })[0];
    if (next) return openAssignment(next.id);
    return state.courses.length ? openAssignment() : openCourse();
  }
  if (b.id === 'delete-assignment') {
    const id = Number($('#assignment-form').elements.id.value);
    if (await confirmDelete('Delete this assignment and its notes? This cannot be undone.')) {
      await mutate(() => api(`assignments/${id}`, 'DELETE'), 'Assignment deleted. A little less on your plate.');
    }
  }
  if (b.id === 'delete-course') {
    const id = Number($('#course-form').elements.id.value);
    if (state.assignments.some(a => a.course_id === id)) {
      $('#course-form .form-error').textContent = 'Move or delete this course’s assignments before deleting the course.';
      return;
    }
    if (await confirmDelete('Delete this course? This cannot be undone.')) {
      const deleted = await mutate(() => api(`courses/${id}`, 'DELETE'), 'Course deleted.');
      if (deleted && courseId === id) navigate('overview');
    }
  }
});

$('#course-form').addEventListener('submit', event => {
  event.preventDefault();
  const form = event.currentTarget;
  const id = form.elements.id.value;
  const data = Object.fromEntries(new FormData(form));
  delete data.id;
  mutate(() => api(`courses${id ? `/${id}` : ''}`, id ? 'PUT' : 'POST', data), id ? 'Course updated.' : 'A new course. A fresh start.');
});

$('#assignment-form').addEventListener('submit', event => {
  event.preventDefault();
  const form = event.currentTarget;
  const id = form.elements.id.value;
  const data = Object.fromEntries(new FormData(form));
  delete data.id;
  data.course_id = Number(data.course_id);
  mutate(() => api(`assignments${id ? `/${id}` : ''}`, id ? 'PATCH' : 'POST', data), id ? 'Assignment updated. Plan adjusted.' : 'Assignment saved. You’ve got a plan.');
});

$('#search').addEventListener('input', renderList);
$('#sort').addEventListener('change', renderList);

function showLoadError(message) {
  $('#assignment-list').innerHTML = `<div class="empty-state error-state"><h3>Couldn't open your planner.</h3><p>${esc(message)}</p><button class="button secondary" data-action="retry">Try again</button></div>`;
}

async function load() {
  try { await refresh(); }
  catch { showLoadError('Check that the Python server is still running, then try again.'); }
}

// Refresh date-sensitive labels after midnight and data after returning to the tab.
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && !busy && !document.querySelector('dialog[open]')) load();
});
setInterval(() => {
  if (loaded && today !== dateKey()) { today = dateKey(); render(); }
}, 30_000);
load();
