/**
 * Typed client interacting with the Adaptive Learning Platform FastAPI backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || '/api';

export interface User {
  id: string;
  username: string;
  display_name: string;
  email?: string;
}

export interface Concept {
  id: string;
  name: string;
  slug: string;
  description: string;
  difficulty_estimate: number;
  order_index: number;
  prerequisites: string[];
}

export interface Topic {
  id: string;
  name: string;
  slug: string;
  description: string;
  concepts: Concept[];
}

export interface Course {
  id: string;
  name: string;
  slug: string;
  description: string;
  version: string;
  topics?: Topic[];
}

export interface ConceptState {
  concept_id: string;
  concept_name: string;
  mastery: number;
  recall_mastery: number;
  application_mastery: number;
  analysis_mastery: number;
  confidence: number;
  stability: number;
  misconception_count: number;
  status: 'unlearned' | 'learning' | 'practicing' | 'mastered' | 'needs_review';
  attempt_count: number;
  correct_count: number;
}

export interface CourseProgress {
  user_id: string;
  course_id: string;
  course_name?: string;
  average_mastery: number;
  overall_mastery?: number;
  mastered_concepts: number;
  mastered_count?: number;
  learning_concepts: number;
  unlearned_concepts: number;
  total_concepts: number;
  concept_states: ConceptState[];
}

export interface RecommendationReason {
  concept: string;
  concept_id: string;
  concept_name: string;
  score: number;
  priority_level: 'URGENT' | 'HIGH' | 'MEDIUM' | 'LOW' | 'BLOCKED';
  is_blocked: boolean;
  reasons: string[];
  summary: string;
}

export interface PlannedActivity {
  activity_id: string;
  activity_type: string;
  concept_id: string;
  concept_name: string;
  estimated_duration_minutes: number;
  value_score: number;
  is_completed: boolean;
  rationale?: string;
}

export interface LearningSession {
  id: string;
  user_id: string;
  course_id: string;
  time_budget_minutes: number;
  used_minutes: number;
  planned_activities: PlannedActivity[];
  completed_activities: PlannedActivity[];
  is_completed: boolean;
}

export interface Question {
  id: string;
  prompt: string;
  type: 'mcq' | 'true_false' | 'short_answer';
  difficulty: number;
  options: string[];
  explanation: string;
}

export async function fetchCourses(): Promise<Course[]> {
  const res = await fetch(`${API_BASE}/curriculum/courses`);
  if (!res.ok) throw new Error('Failed to fetch courses');
  return res.json();
}

export async function fetchCourse(courseId: string): Promise<Course> {
  const res = await fetch(`${API_BASE}/curriculum/courses/${courseId}`);
  if (!res.ok) throw new Error('Failed to fetch course details');
  return res.json();
}

export async function fetchRecommendations(courseId: string, userId: string): Promise<RecommendationReason[]> {
  const res = await fetch(`${API_BASE}/curriculum/courses/${courseId}/recommendations?user_id=${userId}`);
  if (!res.ok) return [];
  return res.json();
}

export async function fetchProgress(userId: string, courseId: string): Promise<CourseProgress | null> {
  const res = await fetch(`${API_BASE}/learner/${userId}/progress/${courseId}`);
  if (!res.ok) return null;
  return res.json();
}

export async function planSession(userId: string, courseId: string, timeBudgetMinutes: number): Promise<LearningSession> {
  const res = await fetch(`${API_BASE}/sessions/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, course_id: courseId, time_budget_minutes: timeBudgetMinutes }),
  });
  if (!res.ok) throw new Error('Failed to plan learning session');
  return res.json();
}

export async function completeActivity(sessionId: string, activityId: string, spentMinutes = 5): Promise<LearningSession | null> {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/complete_activity`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ activity_id: activityId, spent_minutes: spentMinutes }),
  });
  if (!res.ok) return null;
  return res.json();
}

export async function startAssessment(userId: string, courseId: string, conceptIds?: string[]): Promise<{ attempt: any; questions: Question[] }> {
  const res = await fetch(`${API_BASE}/assessments/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, course_id: courseId, concept_ids: conceptIds, question_count: 5 }),
  });
  if (!res.ok) throw new Error('Failed to start assessment');
  return res.json();
}

export async function submitAnswer(attemptId: string, questionId: string, studentResponse: string, responseTimeMs = 0) {
  const res = await fetch(`${API_BASE}/assessments/${attemptId}/answer/${questionId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ student_response: studentResponse, response_time_ms: responseTimeMs }),
  });
  if (!res.ok) throw new Error('Failed to submit answer');
  return res.json();
}

export async function evaluateCode(studentCode: string, testAssertions: string) {
  const res = await fetch(`${API_BASE}/code/evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ student_code: studentCode, test_assertions: testAssertions }),
  });
  if (!res.ok) throw new Error('Failed to evaluate code');
  return res.json();
}

export interface StructuredLesson {
  title: string;
  overview: string;
  code_example: string;
  analogy: string;
  common_misconceptions: string;
  key_takeaway: string;
  strategy_used: string;
}

export async function fetchPersonalizedLesson(userId: string, conceptId: string): Promise<StructuredLesson> {
  const res = await fetch(`${API_BASE}/content/lesson`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, concept_id: conceptId }),
  });
  if (!res.ok) {
    throw new Error('Failed to generate personalized lesson');
  }
  return res.json();
}

export async function registerUser(username: string, displayName: string): Promise<User> {
  const res = await fetch(`${API_BASE}/users`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, display_name: displayName }),
  });
  if (!res.ok) throw new Error('Failed to register user');
  return res.json();
}
