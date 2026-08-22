'use client';

import React from 'react';
import { ConceptState, Topic } from '../lib/api';
import { CheckCircle2, Lock, Sparkles, BookOpen, AlertCircle } from 'lucide-react';

interface KnowledgeGraphProps {
  topics: Topic[];
  conceptStates: Record<string, ConceptState>;
  onSelectConcept?: (conceptId: string) => void;
}

export const KnowledgeGraph: React.FC<KnowledgeGraphProps> = ({
  topics,
  conceptStates,
  onSelectConcept,
}) => {
  return (
    <div className="w-full space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold flex items-center gap-2 text-white">
          <Sparkles className="w-5 h-5 text-indigo-400" />
          Knowledge Curriculum DAG
        </h2>
        <div className="flex items-center gap-4 text-xs">
          <span className="flex items-center gap-1.5 text-emerald-400">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block" /> Mastered
          </span>
          <span className="flex items-center gap-1.5 text-cyan-400">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-500 inline-block" /> Practicing
          </span>
          <span className="flex items-center gap-1.5 text-amber-400">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" /> Review Needed
          </span>
          <span className="flex items-center gap-1.5 text-slate-400">
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600 inline-block" /> Unlearned
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {topics.map((topic, topicIdx) => (
          <div
            key={topic.id}
            className="glass-panel rounded-2xl p-5 border border-slate-800 hover:border-slate-700 transition-all duration-300 relative overflow-hidden group"
          >
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
                Topic {topicIdx + 1}
              </span>
              <span className="text-xs text-slate-400">{topic.concepts.length} Concepts</span>
            </div>
            <h3 className="text-lg font-bold text-white mb-2">{topic.name}</h3>
            <p className="text-xs text-slate-400 mb-4 line-clamp-2">{topic.description}</p>

            <div className="space-y-2.5">
              {topic.concepts.map((concept) => {
                const state = conceptStates[concept.id];
                const mastery = state?.mastery || 0;
                const status = state?.status || 'unlearned';

                let statusBadge = (
                  <span className="text-xs text-slate-500 flex items-center gap-1">
                    <BookOpen className="w-3.5 h-3.5" /> 0%
                  </span>
                );

                let cardBorder = 'border-slate-800';
                if (status === 'mastered') {
                  statusBadge = (
                    <span className="text-xs text-emerald-400 font-semibold flex items-center gap-1">
                      <CheckCircle2 className="w-3.5 h-3.5" /> {Math.round(mastery * 100)}%
                    </span>
                  );
                  cardBorder = 'border-emerald-500/30 bg-emerald-950/10';
                } else if (status === 'practicing') {
                  statusBadge = (
                    <span className="text-xs text-cyan-400 font-semibold flex items-center gap-1">
                      <Sparkles className="w-3.5 h-3.5" /> {Math.round(mastery * 100)}%
                    </span>
                  );
                  cardBorder = 'border-cyan-500/30 bg-cyan-950/10';
                } else if (status === 'needs_review') {
                  statusBadge = (
                    <span className="text-xs text-amber-400 font-semibold flex items-center gap-1">
                      <AlertCircle className="w-3.5 h-3.5" /> {Math.round(mastery * 100)}%
                    </span>
                  );
                  cardBorder = 'border-amber-500/30 bg-amber-950/10';
                }

                return (
                  <button
                    key={concept.id}
                    onClick={() => onSelectConcept?.(concept.id)}
                    className={`w-full text-left p-3 rounded-xl border ${cardBorder} hover:scale-[1.02] active:scale-[0.99] transition-all flex items-center justify-between group/concept`}
                  >
                    <div>
                      <h4 className="text-sm font-medium text-slate-200 group-hover/concept:text-indigo-300 transition-colors">
                        {concept.name}
                      </h4>
                      {concept.prerequisites && concept.prerequisites.length > 0 && (
                        <p className="text-[10px] text-slate-500 mt-0.5">
                          Prereqs: {concept.prerequisites.join(', ')}
                        </p>
                      )}
                    </div>
                    <div>{statusBadge}</div>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
