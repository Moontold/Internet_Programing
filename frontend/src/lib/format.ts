import type { HomeworkStatus, LessonFormat, LessonStatus } from '../api/types';

export const fmtMoney = (value: number) => `${value.toLocaleString('ru-RU')} ₽`;

export const fmtSize = (bytes: number) =>
  bytes > 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1).replace('.', ',')} МБ` : `${Math.max(1, Math.round(bytes / 1024))} КБ`;

export function plural(count: number, [one, few, many]: [string, string, string]) {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
  return many;
}

export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;

export const formatLabel: Record<LessonFormat, string> = { offline: 'Очно', online: 'Онлайн' };

export const statusLabel: Record<LessonStatus, string> = {
  planned: 'Запланировано',
  held: 'Проведено',
  cancelled: 'Отменено',
};
export const statusColor: Record<LessonStatus, string> = { planned: 'blue', held: 'green', cancelled: 'gray' };

export const homeworkStatusLabel: Record<HomeworkStatus, string> = {
  not_checked: 'Не проверено',
  done: 'Выполнено',
  not_done: 'Не выполнено',
};

export const gradeLabel = (student: { grade: number | null; grade_note: string }) =>
  [student.grade ? `${student.grade} класс` : null, student.grade_note || null].filter(Boolean).join(', ') || '—';
