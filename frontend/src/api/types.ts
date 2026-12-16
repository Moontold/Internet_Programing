export type Role = 'tutor' | 'parent' | 'student';
export type LessonFormat = 'offline' | 'online';
export type LessonStatus = 'planned' | 'held' | 'cancelled';
export type HomeworkStatus = 'not_checked' | 'done' | 'not_done';
export type Scope = 'this' | 'following' | 'all';

export interface Profile {
  id: number;
  role: Role;
  full_name: string;
  login: string;
}

export interface ParentShort {
  id: number;
  full_name: string;
  phone: string;
}
export interface ChildShort {
  id: number;
  full_name: string;
  grade: number | null;
  is_active: boolean;
}
export interface Parent extends ParentShort {
  login: string;
  contacts_note: string;
  is_active: boolean;
  children: ChildShort[];
  balance: number;
  debt: number;
}
export interface ParentCreate {
  full_name: string;
  login: string;
  password: string;
  phone: string;
  contacts_note: string;
}
export interface ParentUpdate {
  full_name?: string;
  phone?: string;
  contacts_note?: string;
  is_active?: boolean;
}

export interface StudentShort {
  id: number;
  full_name: string;
  grade: number | null;
  grade_note: string;
  format: LessonFormat;
  is_active: boolean;
}
export interface StudentListItem extends StudentShort {
  parent: ParentShort;
  parent_balance: number;
}
export interface Student extends StudentListItem {
  login: string;
  price_per_lesson: number;
  series: Series[];
  stats: StudentStats;
}
export interface StudentStats {
  homework_done_percent: number | null;
  homework_avg_grade: number | null;
}
export interface StudentCreate {
  full_name: string;
  login: string;
  password: string;
  parent_id: number;
  grade: number | null;
  grade_note: string;
  format: LessonFormat;
  price_per_lesson: number;
}
export interface StudentUpdate {
  full_name?: string;
  parent_id?: number;
  grade?: number | null;
  grade_note?: string;
  format?: LessonFormat;
  price_per_lesson?: number;
  is_active?: boolean;
}

export interface SeriesStudent {
  id: number;
  full_name: string;
}
export interface Series {
  id: number;
  first_start: string;
  duration_minutes: number;
  interval_weeks: number;
  until: string | null;
  title: string;
  color: string | null;
  students: SeriesStudent[];
}
export interface SeriesCreate {
  first_start: string;
  duration_minutes: number;
  interval_weeks: number;
  until: string | null;
  title: string;
  student_ids: number[];
}

export interface FileInfo {
  id: number;
  original_name: string;
  size: number;
  mime: string;
  created_at: string;
}

export interface LessonParticipant {
  student_id: number;
  full_name: string;
  price: number | null;
  homework_status: HomeworkStatus | null;
  homework_grade: number | null;
  paid: boolean | null;
}
export interface LessonShort {
  id: number;
  series_id: number | null;
  scheduled_start: string;
  duration_minutes: number;
  status: LessonStatus;
  detached: boolean;
  color: string | null;
  own_color: boolean;
  topic: string;
  title: string;
  format: LessonFormat | null;
  participants: LessonParticipant[];
  has_homework: boolean;
}
export interface Lesson extends LessonShort {
  original_start: string;
  homework_text: string;
  homework_saved_at: string | null;
  parent_comment: string | null;
  tutor_notes: string | null;
  files: FileInfo[];
  previous_grade: number | null;
}
export interface LessonCreate {
  scheduled_start: string;
  duration_minutes: number;
  title: string;
  student_ids: number[];
}
export type ColorScope = 'this' | 'all';
export interface LessonColorUpdate {
  scope: ColorScope;
  color: string | null;
}
export interface LessonUpdate {
  scope?: Scope;
  scheduled_start?: string;
  duration_minutes?: number;
  student_ids?: number[];
  topic?: string;
  parent_comment?: string;
  tutor_notes?: string;
}
export interface ParticipantUpdate {
  homework_status?: HomeworkStatus;
  homework_grade?: number;
  clear_grade?: boolean;
  price?: number;
}

export interface ChildCard {
  student: StudentShort;
  series: Series[];
  stats: StudentStats;
}
export interface ChildrenList extends ParentBalance {
  children: ChildCard[];
}

export interface ParentBalance {
  balance: number;
  debt: number;
}
export interface Payment {
  id: number;
  amount: number;
  paid_on: string;
  comment: string;
  created_at: string;
}
export interface PaymentCreate {
  amount: number;
  paid_on: string;
  comment: string;
}
export type PaymentUpdate = Partial<PaymentCreate>;
export interface UnpaidCharge {
  lesson_id: number;
  student_id: number;
  student_name: string;
  held_at: string;
  price: number;
}
export interface ParentFinance extends ParentBalance {
  unpaid: UnpaidCharge[];
  payments: Payment[];
}
export interface ParentAccountRow extends ParentBalance {
  parent: ParentShort;
  unpaid_count: number;
}
export interface FinanceSummary {
  parents: ParentAccountRow[];
  total_debt: number;
  total_prepaid: number;
}
export interface MonthStatsItem {
  month: string;
  lessons_count: number;
  earned: number;
  received: number;
}
export interface MonthlyStats {
  year: number;
  months: MonthStatsItem[];
}

export type NotificationKind =
  | 'lesson_soon'
  | 'lesson_soon_tutor'
  | 'homework'
  | 'debt'
  | 'lesson_cancelled'
  | 'lesson_moved'
  | 'schedule_changed'
  | 'homework_missing'
  | 'payment_reminder';
export interface NotificationItem {
  id: number;
  kind: NotificationKind;
  title: string;
  body: string;
  lesson_id: number | null;
  created_at: string;
  read: boolean;
}
export interface NotificationsList {
  items: NotificationItem[];
  unread_count: number;
}

export interface Crumb {
  id: number;
  title: string;
}
export interface TopicNode {
  id: number;
  title: string;
  position: number;
  total_count: number;
  published_count: number;
  files_count: number;
  children: TopicNode[];
}
export interface TopicTree {
  topics: TopicNode[];
}
export interface MaterialShort {
  id: number;
  title: string;
  is_published: boolean;
  position: number;
  updated_at: string;
  files_count: number;
}
export interface TopicDetail {
  id: number;
  title: string;
  parent_id: number | null;
  crumbs: Crumb[];
  children: TopicNode[];
  materials: MaterialShort[];
}
export interface MaterialDetail {
  id: number;
  topic_id: number;
  title: string;
  body_md: string;
  is_published: boolean;
  position: number;
  created_at: string;
  updated_at: string;
  crumbs: Crumb[];
  files: FileInfo[];
}
export interface SearchHit {
  id: number;
  title: string;
  path: string;
}
export interface SearchResults {
  topics: SearchHit[];
  materials: SearchHit[];
}
export interface MaterialPatch {
  title?: string;
  body_md?: string;
  is_published?: boolean;
}
export type MoveDirection = 'up' | 'down';

export type VkUnlinkReason = 'messages_forbidden';
export interface VkStatus {
  enabled: boolean;
  linked: boolean;
  community_url: string | null;
  code: string | null;
  code_expires_at: string | null;
  unlinked_reason: VkUnlinkReason | null;
}
