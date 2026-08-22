'use client';

import React from 'react';
import { BookOpen, Lightbulb, Code2, AlertTriangle, ArrowRight } from 'lucide-react';

interface LessonReaderProps {
  title: string;
  overview: string;
  codeExample: string;
  analogy: string;
  commonMisconceptions: string;
  keyTakeaway: string;
  strategyUsed?: string;
  onProceedToQuiz: () => void;
}

export const LessonReader: React.FC<LessonReaderProps> = ({
  title,
  overview,
  codeExample,
  analogy,
  commonMisconceptions,
  keyTakeaway,
  strategyUsed,
  onProceedToQuiz,
}) => {
  return (
    <div className="glass-panel rounded-3xl p-8 max-w-4xl mx-auto border border-slate-800 space-y-8 shadow-2xl relative">
      <div className="flex items-center justify-between border-b border-slate-800 pb-6">
        <div>
          {strategyUsed && (
            <span className="text-xs uppercase font-bold tracking-widest text-indigo-400 bg-indigo-950/60 px-3 py-1 rounded-full border border-indigo-800/40">
              Strategy: {strategyUsed.replace('_', ' ')}
            </span>
          )}
          <h1 className="text-3xl font-extrabold text-white mt-3 tracking-tight">{title}</h1>
        </div>
      </div>

      {/* Overview */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-indigo-400" /> Concept Overview
        </h3>
        <div className="text-base text-slate-300 leading-relaxed font-normal whitespace-pre-line space-y-3">
          {overview}
        </div>
      </div>

      {/* Code in Action */}
      {codeExample && (
        <div className="space-y-3">
          <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
            <Code2 className="w-4 h-4 text-cyan-400" /> Code in Action
          </h3>
          <div className="bg-slate-950 rounded-2xl p-5 border border-slate-800 overflow-x-auto shadow-inner">
            <pre className="font-mono text-sm text-cyan-300 leading-relaxed">
              <code>{codeExample}</code>
            </pre>
          </div>
        </div>
      )}

      {/* Intuition & Analogy */}
      {analogy && (
        <div className="glass-card rounded-2xl p-5 border border-indigo-500/20 bg-indigo-950/20 space-y-2">
          <h3 className="text-sm font-bold text-indigo-300 flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-indigo-400" /> Intuition & Mental Model
          </h3>
          <p className="text-sm text-slate-300 italic leading-relaxed">{analogy}</p>
        </div>
      )}

      {/* Common Pitfalls & Misconceptions */}
      {commonMisconceptions && (
        <div className="glass-card rounded-2xl p-5 border border-amber-500/20 bg-amber-950/20 space-y-2">
          <h3 className="text-sm font-bold text-amber-300 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400" /> Common Misconceptions to Avoid
          </h3>
          <p className="text-sm text-slate-300 leading-relaxed">{commonMisconceptions}</p>
        </div>
      )}

      {/* Key Takeaway */}
      {keyTakeaway && (
        <div className="p-5 rounded-2xl bg-gradient-to-r from-indigo-900/40 via-purple-900/40 to-slate-900 border border-indigo-500/30 text-center">
          <span className="text-xs uppercase tracking-widest text-indigo-300 font-semibold block mb-1">
            Key Takeaway
          </span>
          <p className="text-base font-medium text-white">{keyTakeaway}</p>
        </div>
      )}

      {/* Action Button */}
      <div className="pt-4 flex justify-end">
        <button
          onClick={onProceedToQuiz}
          className="px-8 py-4 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold flex items-center gap-3 transition-all hover:scale-105 active:scale-95 shadow-lg shadow-indigo-600/30 cursor-pointer"
        >
          Check Understanding (Quiz)
          <ArrowRight className="w-5 h-5" />
        </button>
      </div>
    </div>
  );
};
