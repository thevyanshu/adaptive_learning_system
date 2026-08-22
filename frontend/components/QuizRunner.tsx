'use client';

import React, { useState } from 'react';
import { Question } from '../lib/api';
import { CheckCircle2, XCircle, Sparkles, Send, ArrowRight } from 'lucide-react';

interface QuizRunnerProps {
  question: Question;
  conceptName: string;
  onAnswerSubmit: (answer: string, confidence: number) => Promise<{ is_correct: boolean; feedback: string; delta_mastery: number }>;
  onNext: () => void;
}

export const QuizRunner: React.FC<QuizRunnerProps> = ({
  question,
  conceptName,
  onAnswerSubmit,
  onNext,
}) => {
  const [selectedOption, setSelectedOption] = useState<string>('');
  const [shortAnswerText, setShortAnswerText] = useState<string>('');
  const [confidence, setConfidence] = useState<number>(0.8);
  const [isSubmitted, setIsSubmitted] = useState<boolean>(false);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [result, setResult] = useState<{ is_correct: boolean; feedback: string; delta_mastery: number } | null>(null);

  const handleSubmit = async () => {
    const answer = question.type === 'short_answer' ? shortAnswerText.trim() : selectedOption;
    if (!answer) return;

    setIsSubmitting(true);
    try {
      const res = await onAnswerSubmit(answer, confidence);
      setResult(res);
      setIsSubmitted(true);
    } catch (e) {
      console.error(e);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="glass-panel rounded-3xl p-8 max-w-3xl mx-auto border border-slate-800 space-y-6 shadow-2xl relative">
      <div className="flex items-center justify-between border-b border-slate-800 pb-4">
        <span className="text-xs uppercase font-bold tracking-widest text-indigo-400">
          Checking: {conceptName}
        </span>
        <span className="text-xs text-slate-400">Difficulty: {Math.round(question.difficulty * 100)}%</span>
      </div>

      <div className="space-y-4">
        <h2 className="text-xl font-bold text-white leading-snug">{question.prompt}</h2>

        {/* Options for MCQ / True False */}
        {question.type !== 'short_answer' && (
          <div className="space-y-3 pt-2">
            {question.options.map((opt) => (
              <button
                key={opt}
                disabled={isSubmitted}
                onClick={() => setSelectedOption(opt)}
                className={`w-full p-4 rounded-xl border text-left transition-all flex items-center justify-between ${
                  selectedOption === opt
                    ? 'border-indigo-500 bg-indigo-950/40 text-white shadow-md'
                    : 'border-slate-800 bg-slate-900/40 text-slate-300 hover:border-slate-700'
                } ${isSubmitted ? 'cursor-default' : 'cursor-pointer hover:scale-[1.01]'}`}
              >
                <span className="text-sm font-medium">{opt}</span>
                {selectedOption === opt && <span className="w-2.5 h-2.5 rounded-full bg-indigo-400" />}
              </button>
            ))}
          </div>
        )}

        {/* Short Answer Input */}
        {question.type === 'short_answer' && (
          <div className="space-y-2 pt-2">
            <textarea
              disabled={isSubmitted}
              rows={3}
              value={shortAnswerText}
              onChange={(e) => setShortAnswerText(e.target.value)}
              placeholder="Type your explanation here..."
              className="w-full p-4 rounded-xl border border-slate-800 bg-slate-900/50 text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-all font-sans text-sm"
            />
          </div>
        )}
      </div>

      {/* Confidence Slider */}
      {!isSubmitted && (
        <div className="glass-card rounded-xl p-4 border border-slate-800 space-y-2">
          <div className="flex justify-between text-xs text-slate-400">
            <span>How confident are you?</span>
            <span className="font-semibold text-indigo-300">{Math.round(confidence * 100)}%</span>
          </div>
          <input
            type="range"
            min="0.1"
            max="1.0"
            step="0.05"
            value={confidence}
            onChange={(e) => setConfidence(parseFloat(e.target.value))}
            className="w-full accent-indigo-500 cursor-pointer"
          />
        </div>
      )}

      {/* Submission Action */}
      {!isSubmitted ? (
        <button
          onClick={handleSubmit}
          disabled={isSubmitting || (question.type === 'short_answer' ? !shortAnswerText.trim() : !selectedOption)}
          className="w-full py-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-bold flex items-center justify-center gap-2 transition-all cursor-pointer shadow-lg shadow-indigo-600/30"
        >
          {isSubmitting ? (
            'Evaluating...'
          ) : (
            <>
              <Send className="w-4 h-4" /> Submit Answer
            </>
          )}
        </button>
      ) : (
        /* Evaluation Feedback Card */
        <div className="space-y-4 pt-2">
          <div
            className={`p-5 rounded-2xl border ${
              result?.is_correct
                ? 'border-emerald-500/40 bg-emerald-950/30 text-emerald-300'
                : 'border-rose-500/40 bg-rose-950/30 text-rose-300'
            } space-y-2`}
          >
            <div className="flex items-center justify-between">
              <span className="font-bold flex items-center gap-2 text-base">
                {result?.is_correct ? (
                  <>
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" /> Correct!
                  </>
                ) : (
                  <>
                    <XCircle className="w-5 h-5 text-rose-400" /> Incorrect
                  </>
                )}
              </span>
              {result?.delta_mastery !== undefined && (
                <span
                  className={`text-xs font-bold px-2.5 py-1 rounded-full ${
                    result.delta_mastery >= 0
                      ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-500/40'
                      : 'bg-rose-900/60 text-rose-300 border border-rose-500/40'
                  }`}
                >
                  {result.delta_mastery >= 0 ? `+${Math.round(result.delta_mastery * 100)}% Mastery` : `${Math.round(result.delta_mastery * 100)}% Mastery`}
                </span>
              )}
            </div>
            <p className="text-sm text-slate-200">{result?.feedback || question.explanation}</p>
          </div>

          <button
            onClick={onNext}
            className="w-full py-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold flex items-center justify-center gap-2 transition-all cursor-pointer shadow-lg"
          >
            Continue to Next Step <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
};
