import { describe, it, expect, vi, beforeEach } from 'vitest';
import {
  fetchCourses,
  fetchCourse,
  fetchProgress,
  fetchPersonalizedLesson,
  planSession,
  startAssessment,
  submitAnswer,
  registerUser,
} from '../lib/api';

describe('Frontend API Client (lib/api.ts)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('fetchCourses correctly retrieves and parses course list', async () => {
    const mockCourses = [
      { id: 'c1', name: 'Python Fundamentals', slug: 'python-fundamentals', description: 'Test course' },
    ];
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockCourses,
    } as any);

    const courses = await fetchCourses();
    expect(courses).toHaveLength(1);
    expect(courses[0].name).toBe('Python Fundamentals');
    expect(globalThis.fetch).toHaveBeenCalledWith(expect.stringContaining('/curriculum/courses'));
  });

  it('fetchProgress correctly parses LearnerCourseProgressSchema with average_mastery and concept_states', async () => {
    const mockProgress = {
      user_id: 'u1',
      course_id: 'c1',
      course_name: 'Python Fundamentals',
      average_mastery: 0.75,
      mastered_concepts: 3,
      learning_concepts: 2,
      unlearned_concepts: 7,
      total_concepts: 12,
      concept_states: [
        {
          concept_id: 'conc1',
          concept_name: 'Variables',
          mastery: 0.85,
          recall_mastery: 0.90,
          application_mastery: 0.80,
          confidence: 0.88,
          status: 'mastered',
        },
      ],
    };

    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockProgress,
    } as any);

    const progress = await fetchProgress('u1', 'c1');
    expect(progress).not.toBeNull();
    expect(progress?.average_mastery).toBe(0.75);
    expect(progress?.mastered_concepts).toBe(3);
    expect(progress?.concept_states).toHaveLength(1);
    expect(progress?.concept_states[0].status).toBe('mastered');
  });

  it('fetchPersonalizedLesson sends POST request and parses full pedagogical lesson', async () => {
    const mockLesson = {
      title: 'Understanding Variables',
      overview: 'Variables are symbolic names referencing values in memory.',
      code_example: 'x = 10\nprint(x)',
      analogy: 'Think of variables as labels stuck onto memory boxes.',
      common_misconceptions: 'Variables are not fixed containers; they are pointers.',
      key_takeaway: 'Variables bind names to objects.',
      strategy_used: 'explanation_first',
    };

    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockLesson,
    } as any);

    const lesson = await fetchPersonalizedLesson('u1', 'conc1');
    expect(lesson.title).toBe('Understanding Variables');
    expect(lesson.code_example).toContain('x = 10');
    expect(lesson.analogy).toContain('boxes');
    expect(lesson.strategy_used).toBe('explanation_first');
    expect(globalThis.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/content/lesson'),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ user_id: 'u1', concept_id: 'conc1' }),
      })
    );
  });

  it('planSession submits time budget and returns ranked activities', async () => {
    const mockSession = {
      id: 'sess1',
      user_id: 'u1',
      course_id: 'c1',
      time_budget_minutes: 20,
      planned_activities: [
        {
          activity_id: 'act1',
          activity_type: 'practice',
          concept_id: 'conc1',
          concept_name: 'Variables',
          estimated_duration_minutes: 5,
        },
      ],
    };

    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockSession,
    } as any);

    const session = await planSession('u1', 'c1', 20);
    expect(session.id).toBe('sess1');
    expect(session.planned_activities).toHaveLength(1);
  });

  it('registerUser posts username and retrieves persisted User record', async () => {
    const mockUser = {
      id: 'u123',
      username: 'thevyanshu',
      display_name: 'Divyanshu',
    };

    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockUser,
    } as any);

    const user = await registerUser('thevyanshu', 'Divyanshu');
    expect(user.id).toBe('u123');
    expect(user.username).toBe('thevyanshu');
  });
});
