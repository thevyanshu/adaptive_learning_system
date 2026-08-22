'use client';

import React from 'react';
import { AlertCircle, ArrowRight, X } from 'lucide-react';

interface DiagnosticModalProps {
  isOpen: boolean;
  onClose: () => void;
  onStartDiagnostic: () => void;
  reason: string;
  inactivityDays: number;
}

export const DiagnosticModal: React.FC<DiagnosticModalProps> = ({
  isOpen,
  onClose,
  onStartDiagnostic,
  reason,
  inactivityDays,
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-md">
      <div className="glass-panel rounded-3xl max-w-lg w-full p-6 border border-indigo-500/30 shadow-2xl relative space-y-6">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-white p-1 rounded-full bg-slate-800/50"
        >
          <X className="w-4 h-4" />
        </button>

        <div className="flex items-center gap-3">
          <div className="p-3 rounded-2xl bg-amber-950/60 border border-amber-500/30 text-amber-400">
            <AlertCircle className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">Welcome Back!</h3>
            <p className="text-xs text-slate-400">Inactivity Gap: {Math.round(inactivityDays)} days</p>
          </div>
        </div>

        <p className="text-sm text-slate-300 leading-relaxed">
          {reason || 'A quick 3-question diagnostic will recalibrate your concept masteries and refresh your memory.'}
        </p>

        <div className="flex gap-3 pt-2">
          <button
            onClick={onClose}
            className="flex-1 py-3 rounded-xl border border-slate-800 hover:bg-slate-800 text-slate-300 text-sm font-semibold transition-all"
          >
            Skip for Now
          </button>
          <button
            onClick={onStartDiagnostic}
            className="flex-1 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-bold flex items-center justify-center gap-2 transition-all shadow-lg shadow-indigo-600/30"
          >
            Start Diagnostic <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
