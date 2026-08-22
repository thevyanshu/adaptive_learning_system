'use client';

import React, { useEffect, useState } from 'react';
import {
  fetchCourses,
  fetchCourse,
  fetchProgress,
  registerUser,
  Course,
  CourseProgress,
  ConceptState,
} from '../../lib/api';
import { KnowledgeGraph } from '../../components/KnowledgeGraph';
import { DiagnosticModal } from '../../components/DiagnosticModal';
import {
  BarChart3,
  Award,
  Sparkles,
  RotateCcw,
  CheckCircle2,
} from 'lucide-react';

export default function DashboardPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [selectedCourseId, setSelectedCourseId] = useState<string>('');
  const [activeCourse, setActiveCourse] = useState<Course | null>(null);
  const [progress, setProgress] = useState<CourseProgress | null>(null);
  const [isDiagnosticOpen, setIsDiagnosticOpen] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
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
    if (!userId) return;

    async function loadData() {
      try {
        setLoading(true);
        const cList = await fetchCourses();
        setCourses(cList);
        if (cList.length > 0) {
          const targetCourseId = selectedCourseId || cList[0].id;
          if (!selectedCourseId) {
            setSelectedCourseId(targetCourseId);
          }
          const fullCourse = await fetchCourse(targetCourseId);
          setActiveCourse(fullCourse);
          const p = await fetchProgress(userId, targetCourseId);
          setProgress(p);
        }
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [userId, selectedCourseId]);

  const handleCourseChange = async (cid: string) => {
    setSelectedCourseId(cid);
    if (!userId) return;
    try {
      setLoading(true);
      const fullCourse = await fetchCourse(cid);
      setActiveCourse(fullCourse);
      const p = await fetchProgress(userId, cid);
      setProgress(p);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const conceptStatesMap: Record<string, ConceptState> = {};
  if (progress?.concept_states) {
    progress.concept_states.forEach((cs) => {
      conceptStatesMap[cs.concept_id] = cs;
    });
  }

  const overallPct = Math.round((progress?.average_mastery ?? progress?.overall_mastery ?? 0) * 100);
  const masteredCount = progress?.mastered_concepts ?? progress?.mastered_count ?? 0;
  const totalConcepts = progress?.total_concepts || 12;

  const recallAvg =
    progress?.concept_states && progress.concept_states.length > 0
      ? Math.round(
          (progress.concept_states.reduce((acc, s) => acc + (s.recall_mastery || s.mastery || 0), 0) /
            progress.concept_states.length) *
            100
        )
      : 0;

  return (
    <div className="space-y-10 max-w-7xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-6">
        <div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
            <BarChart3 className="w-8 h-8 text-indigo-400" /> Learner Mastery Dashboard
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Real-time concept mastery tracking, Bloom cognitive dimensions, and prerequisite DAG.
          </p>
        </div>

        {/* Course Filter Dropdown */}
        <div className="flex items-center gap-3">
          <label className="text-xs font-semibold text-slate-400">Course:</label>
          <select
            value={selectedCourseId}
            onChange={(e) => handleCourseChange(e.target.value)}
            className="px-4 py-2.5 rounded-xl border border-slate-800 bg-slate-900 text-white text-sm focus:outline-none focus:border-indigo-500 transition-all font-semibold"
          >
            {courses.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Metric Cards Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Overall Mastery Card */}
        <div className="glass-panel rounded-3xl p-6 border border-slate-800 relative overflow-hidden space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-400">
              Overall Course Mastery
            </span>
            <Award className="w-5 h-5 text-indigo-400" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-4xl font-extrabold text-white">{overallPct}%</span>
            <span className="text-xs text-slate-400">mastered</span>
          </div>
          <div className="w-full h-2.5 rounded-full bg-slate-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-indigo-500 to-cyan-400 rounded-full transition-all duration-500"
              style={{ width: `${overallPct}%` }}
            />
          </div>
        </div>

        {/* Mastered Count */}
        <div className="glass-panel rounded-3xl p-6 border border-slate-800 space-y-2">
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
            Mastered Concepts
          </span>
          <div className="flex items-baseline gap-2 pt-2">
            <span className="text-3xl font-extrabold text-white">{masteredCount}</span>
            <span className="text-sm text-slate-500">/ {totalConcepts}</span>
          </div>
          <p className="text-xs text-slate-400">Verified high mastery (&gt;80%)</p>
        </div>

        {/* Cognitive Dimensions */}
        <div className="glass-panel rounded-3xl p-6 border border-slate-800 space-y-2">
          <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">
            Recall vs Application
          </span>
          <div className="flex items-baseline gap-2 pt-2">
            <span className="text-3xl font-extrabold text-white">{recallAvg}%</span>
            <span className="text-xs text-slate-400">Recall / Theory</span>
          </div>
          <p className="text-xs text-slate-400">Balanced cognitive profile</p>
        </div>

        {/* Diagnostic Action Card */}
        <div className="glass-panel rounded-3xl p-6 border border-slate-800 flex flex-col justify-between space-y-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-amber-400">
              Diagnostic Health
            </span>
            <p className="text-xs text-slate-400 mt-1">Calibrate states after return gaps</p>
          </div>
          <button
            onClick={() => setIsDiagnosticOpen(true)}
            className="w-full py-2.5 rounded-xl border border-indigo-500/40 bg-indigo-950/40 hover:bg-indigo-900/60 text-indigo-300 text-xs font-bold flex items-center justify-center gap-1.5 transition-all cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Check Calibration
          </button>
        </div>
      </div>

      {/* Knowledge Graph Section */}
      {activeCourse?.topics && (
        <KnowledgeGraph topics={activeCourse.topics} conceptStates={conceptStatesMap} />
      )}

      {/* Diagnostic Modal */}
      <DiagnosticModal
        isOpen={isDiagnosticOpen}
        onClose={() => setIsDiagnosticOpen(false)}
        onStartDiagnostic={() => {
          setIsDiagnosticOpen(false);
          window.location.href = `/learn/${selectedCourseId}`;
        }}
        reason="A quick diagnostic assessment ensures accurate mastery calibration."
        inactivityDays={1}
      />
    </div>
  );
}
