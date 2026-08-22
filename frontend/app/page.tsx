'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { Course, fetchCourses, registerUser, User } from '../lib/api';
import { BookOpen, Sparkles, UserCheck, ArrowRight, UserPlus } from 'lucide-react';

export default function HomePage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [activeUser, setActiveUser] = useState<User>({
    id: 'user_default',
    username: 'thevyanshu',
    display_name: 'Divyanshu',
  });
  const [newUsername, setNewUsername] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const c = await fetchCourses();
        setCourses(c);
        // Ensure default user is registered
        const u = await registerUser('thevyanshu', 'Divyanshu');
        setActiveUser(u);
        localStorage.setItem('active_user_id', u.id);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUsername.trim()) return;
    try {
      const u = await registerUser(newUsername.trim(), newUsername.trim());
      setActiveUser(u);
      localStorage.setItem('active_user_id', u.id);
      setNewUsername('');
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-12 max-w-5xl mx-auto">
      {/* Hero Header */}
      <div className="text-center space-y-4 pt-4">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-indigo-950/60 border border-indigo-500/30 text-indigo-300 text-xs font-semibold">
          <Sparkles className="w-3.5 h-3.5" /> Next-Gen Adaptive Mastery Engine
        </div>
        <h1 className="text-4xl md:text-5xl font-extrabold text-white tracking-tight leading-tight">
          Master Computer Science with an <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 via-cyan-400 to-purple-400">
            Intelligent AI Tutor
          </span>
        </h1>
        <p className="text-slate-400 max-w-2xl mx-auto text-base">
          Curriculum prerequisite graph enforcement, metacognitive confidence calibration, and real-time concept mastery tracking.
        </p>
      </div>

      {/* Learner Profile Selector */}
      <div className="glass-panel rounded-2xl p-6 border border-slate-800 flex flex-col md:flex-row items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="p-3 rounded-2xl bg-indigo-600/20 border border-indigo-500/30 text-indigo-400">
            <UserCheck className="w-6 h-6" />
          </div>
          <div>
            <span className="text-xs uppercase tracking-wider font-semibold text-slate-500 block">
              Active Learner
            </span>
            <h3 className="text-lg font-bold text-white">{activeUser.display_name}</h3>
            <span className="text-xs text-slate-400">@{activeUser.username}</span>
          </div>
        </div>

        <form onSubmit={handleCreateUser} className="flex items-center gap-3 w-full md:w-auto">
          <input
            type="text"
            value={newUsername}
            onChange={(e) => setNewUsername(e.target.value)}
            placeholder="Switch / Create Username"
            className="px-4 py-2.5 rounded-xl border border-slate-800 bg-slate-900/60 text-white placeholder-slate-500 text-sm focus:outline-none focus:border-indigo-500 transition-all w-full md:w-56"
          />
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer whitespace-nowrap"
          >
            <UserPlus className="w-3.5 h-3.5" /> Switch
          </button>
        </form>
      </div>

      {/* Course Catalog */}
      <div className="space-y-6">
        <h2 className="text-2xl font-bold text-white flex items-center gap-2.5">
          <BookOpen className="w-5 h-5 text-cyan-400" />
          Available Courses
        </h2>

        {loading ? (
          <div className="p-12 text-center text-slate-500">Loading courses...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {courses.map((course) => (
              <div
                key={course.id}
                className="glass-panel rounded-3xl p-7 border border-slate-800 hover:border-indigo-500/50 transition-all duration-300 relative group overflow-hidden flex flex-col justify-between"
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider text-indigo-400 bg-indigo-950/40 px-2.5 py-1 rounded-md border border-indigo-800/30">
                      v{course.version}
                    </span>
                  </div>
                  <h3 className="text-xl font-extrabold text-white group-hover:text-indigo-300 transition-colors">
                    {course.name}
                  </h3>
                  <p className="text-sm text-slate-400 leading-relaxed">{course.description}</p>
                </div>

                <div className="pt-6 mt-6 border-t border-slate-800 flex items-center justify-between">
                  <span className="text-xs text-slate-500">12 Concepts & 4 Topics</span>
                  <Link
                    href={`/learn/${course.id}`}
                    className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-xs flex items-center gap-2 transition-all shadow-lg shadow-indigo-600/30 group-hover:scale-105"
                  >
                    Start Learning <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
