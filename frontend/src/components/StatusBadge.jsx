export function StatusBadge({ status }) {
  const s = (status || '').toLowerCase();
  let cls = 'badge-neutral';
  if (['completed', 'accepted', 'selected', 'shortlisted', 'submitted', 'passed', 'verified', 'available now'].includes(s)) {
    cls = 'badge-success';
  } else if (['in progress', 'assessment in progress', 'scheduled', 'interview scheduled', 'partial'].includes(s)) {
    cls = 'badge-primary';
  } else if (['invited', 'pending review', 'on hold', 'rescheduled'].includes(s)) {
    cls = 'badge-warning';
  } else if (['rejected', 'cancelled', 'wrong answer', 'error', 'failed'].includes(s)) {
    cls = 'badge-danger';
  }
  return <span className={`badge ${cls}`}>{status}</span>;
}
