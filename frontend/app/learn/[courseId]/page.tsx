'use client';

import React, { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import {
  fetchCourse,
  fetchRecommendations,
  planSession,
  completeActivity,
  startAssessment,
  submitAnswer,
  fetchPersonalizedLesson,
  registerUser,
  Course,
  LearningSession,
  Question,
  RecommendationReason,
  StructuredLesson,
} from '../../../lib/api';
import { LessonReader } from '../../../components/LessonReader';
import { QuizRunner } from '../../../components/QuizRunner';
import { Clock, Sparkles, CheckCircle2, ArrowRight, Play, ArrowLeft } from 'lucide-react';
import Link from 'next/link';

export default function LearnCoursePage() {
  const params = useParams();
  const router = useRouter();
  const courseId = params.courseId as string;

  const [course, setCourse] = useState<Course | null>(null);
  const [recommendations, setRecommendations] = useState<RecommendationReason[]>([]);
  const [timeBudget, setTimeBudget] = useState<number>(20);
  const [session, setSession] = useState<LearningSession | null>(null);
  const [currentStepIndex, setCurrentStepIndex] = useState<number>(0);
  const [stepMode, setStepMode] = useState<'budget_select' | 'lesson' | 'quiz' | 'completed'>('budget_select');

  const [currentLesson, setCurrentLesson] = useState<StructuredLesson | null>(null);
  const [currentQuestion, setCurrentQuestion] = useState<Question | null>(null);
  const [currentAttemptId, setCurrentAttemptId] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);
  const [lessonLoading, setLessonLoading] = useState<boolean>(false);
  const [userId, setUserId] = useState<string>('');

  useEffect(() => {
    async function initUser() {
      let uid = typeof window !== 'undefined' ? localStorage.getItem('active_user_id') : null;
      if (!uid) {
        try {
          const u = await registerUser('thevyanshu', 'Divyanshu');
          uid = u.id;
          localStorage.setItem('active_user_id', u.id);
        } catch (e) {
          console.error(e);
        }
      }
      if (uid) {
        setUserId(uid);
      }
    }
    initUser();
  }, []);

  useEffect(() => {
    if (!userId || !courseId) return;

    async function initCourse() {
      try {
        setLoading(true);
        const c = await fetchCourse(courseId);
        setCourse(c);
        const recs = await fetchRecommendations(courseId, userId);
        setRecommendations(recs);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    initCourse();
  }, [courseId, userId]);

  const loadLessonForActivity = async (conceptId: string) => {
    if (!userId) return;
    try {
      setLessonLoading(true);
      const lesson = await fetchPersonalizedLesson(userId, conceptId);
      setCurrentLesson(lesson);
    } catch (e) {
      console.error('Error fetching lesson:', e);
      setCurrentLesson(null);
    } finally {
      setLessonLoading(false);
    }
  };

  const handleStartSession = async () => {
    if (!userId) return;
    try {
      setLoading(true);
      const sess = await planSession(userId, courseId, timeBudget);
      setSession(sess);
      setCurrentStepIndex(0);
      setStepMode('lesson');
      if (sess.planned_activities.length > 0) {
        await loadLessonForActivity(sess.planned_activities[0].concept_id);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleProceedToQuiz = async () => {
    if (!session || !session.planned_activities[currentStepIndex] || !userId) return;
    const act = session.planned_activities[currentStepIndex];
    try {
      setLoading(true);
      const res = await startAssessment(userId, courseId, [act.concept_id]);
      setCurrentAttemptId(res.attempt.id);
      setCurrentQuestion(res.questions[0] || null);
      setStepMode('quiz');
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleAnswerSubmit = async (answer: string, confidence: number) => {
    if (!currentAttemptId || !currentQuestion)
      return { is_correct: false, feedback: '', delta_mastery: 0 };
    return await submitAnswer(currentAttemptId, currentQuestion.id, answer);
  };

  const handleNextStep = async () => {
    if (!session) return;
    const currentAct = session.planned_activities[currentStepIndex];
    if (currentAct) {
      completeActivity(session.id, currentAct.activity_id, currentAct.estimated_duration_minutes).catch(console.error);
    }
    const nextIdx = currentStepIndex + 1;
    if (nextIdx < session.planned_activities.length) {
      setCurrentStepIndex(nextIdx);
      setStepMode('lesson');
      const nextAct = session.planned_activities[nextIdx];
      await loadLessonForActivity(nextAct.concept_id);
    } else {
      setStepMode('completed');
    }
  };

  if (loading && !session) {
    return (
      <div className="p-16 text-center text-slate-400">
        <Sparkles className="w-8 h-8 mx-auto mb-3 animate-spin text-indigo-400" />
        Preparing learning sequence...
      </div>
    );
  }

  const currentActivity = session?.planned_activities[currentStepIndex];

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Top Header */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-4">
        <Link
          href="/"
          className="flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Courses
        </Link>
        {session && (
          <div className="flex items-center gap-4 text-xs">
            <span className="text-slate-400 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-indigo-400" /> Budget: {session.time_budget_minutes}m
            </span>
            <span className="text-slate-400">
              Activity {currentStepIndex + 1} of {session.planned_activities.length}
            </span>
          </div>
        )}
      </div>

      {/* Step Mode 1: Budget Selection */}
      {stepMode === 'budget_select' && (
        <div className="glass-panel rounded-3xl p-8 max-w-2xl mx-auto border border-slate-800 space-y-8 text-center shadow-2xl">
          <div className="space-y-3">
            <div className="inline-flex p-3 rounded-2xl bg-indigo-600/20 text-indigo-400 border border-indigo-500/30 mb-2">
              <Clock className="w-7 h-7" />
            </div>
            <h2 className="text-2xl font-extrabold text-white">How much time do you have?</h2>
            <p className="text-sm text-slate-400">
              The AI Session Planner will optimize your sequence to maximize learning value per minute.
            </p>
          </div>

          <div className="grid grid-cols-4 gap-3">
            {[10, 20, 30, 60].map((mins) => (
              <button
                key={mins}
                onClick={() => setTimeBudget(mins)}
                className={`py-4 rounded-2xl border text-center font-bold text-sm transition-all cursor-pointer ${
                  timeBudget === mins
                    ? 'border-indigo-500 bg-indigo-600/20 text-white shadow-lg'
                    : 'border-slate-800 bg-slate-900/40 text-slate-400 hover:border-slate-700'
                }`}
              >
                {mins} mins
              </button>
            ))}
          </div>

          {/* Top Recommendation Summary */}
          {recommendations.length > 0 && (
            <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 text-left space-y-1.5">
              <span className="text-[10px] uppercase font-bold tracking-wider text-indigo-400">
                Top Priority Target
              </span>
              <h4 className="text-sm font-bold text-white">{recommendations[0].concept_name}</h4>
              <p className="text-xs text-slate-400">{recommendations[0].summary}</p>
            </div>
          )}

          <button
            onClick={handleStartSession}
            className="w-full py-4 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold flex items-center justify-center gap-2 text-base transition-all shadow-xl shadow-indigo-600/30 hover:scale-[1.02] active:scale-[0.98] cursor-pointer"
          >
            <Play className="w-5 h-5 fill-current" /> Start Learning Session
          </button>
        </div>
      )}

      {/* Step Mode 2: Lesson Presentation */}
      {stepMode === 'lesson' && currentActivity && (
        <>
          {lessonLoading ? (
            <div className="p-20 text-center text-slate-400 space-y-3">
              <Sparkles className="w-8 h-8 mx-auto animate-pulse text-indigo-400" />
              <p className="text-sm font-medium">
                Generating personalized lesson for {currentActivity.concept_name}...
              </p>
            </div>
          ) : (
            <LessonReader
              title={currentLesson?.title || `Understanding ${currentActivity.concept_name}`}
              overview={
                currentLesson?.overview ||
                `${currentActivity.concept_name} is an essential building block in Python programming.`
              }
              codeExample={
                currentLesson?.code_example ||
                `# Demonstration of ${currentActivity.concept_name}\nprint("Learning ${currentActivity.concept_name}...")`
              }
              analogy={
                currentLesson?.analogy ||
                `Think of ${currentActivity.concept_name} as a fundamental construct that enables modular and reliable code.`
              }
              commonMisconceptions={
                currentLesson?.common_misconceptions ||
                `Be mindful of syntax, scoping, and edge cases when implementing ${currentActivity.concept_name}.`
              }
              keyTakeaway={
                currentLesson?.key_takeaway ||
                `${currentActivity.concept_name} provides clean structure and predictable behavior.`
              }
              strategyUsed={currentLesson?.strategy_used || currentActivity.activity_type}
              onProceedToQuiz={handleProceedToQuiz}
            />
          )}
        </>
      )}

      {/* Step Mode 3: Quiz Assessment */}
      {stepMode === 'quiz' && currentQuestion && currentActivity && (
        <QuizRunner
          question={currentQuestion}
          conceptName={currentActivity.concept_name}
          onAnswerSubmit={handleAnswerSubmit}
          onNext={handleNextStep}
        />
      )}

      {/* Step Mode 4: Completed Session */}
      {stepMode === 'completed' && (
        <div className="glass-panel rounded-3xl p-10 max-w-xl mx-auto border border-emerald-500/30 text-center space-y-6 shadow-2xl">
          <div className="inline-flex p-4 rounded-3xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-400">
            <CheckCircle2 className="w-10 h-10" />
          </div>
          <h2 className="text-3xl font-extrabold text-white">Session Completed!</h2>
          <p className="text-sm text-slate-300">
            Great job! Your concept masteries and cognitive metrics have been updated and calibrated in real time.
          </p>

          <div className="flex gap-4 pt-2">
            <Link
              href="/dashboard"
              className="flex-1 py-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-sm transition-all shadow-lg"
            >
              View Mastery Dashboard
            </Link>
            <button
              onClick={() => setStepMode('budget_select')}
              className="flex-1 py-4 rounded-xl border border-slate-800 hover:bg-slate-800 text-slate-300 font-bold text-sm transition-all"
            >
              Start Another Session
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
