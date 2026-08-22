import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QuizRunner } from '../components/QuizRunner';
import { Question } from '../lib/api';

describe('QuizRunner Component', () => {
  const sampleQuestion: Question = {
    id: 'q1',
    prompt: 'Which keyword defines a function in Python?',
    type: 'mcq',
    difficulty: 0.2,
    options: ['func', 'def', 'function', 'define'],
    explanation: 'The def keyword is used to define functions in Python.',
  };

  it('renders question prompt, options, and confidence slider', () => {
    const handleAnswerSubmit = vi.fn().mockResolvedValue({
      is_correct: true,
      feedback: 'Correct! def defines functions.',
      delta_mastery: 0.12,
    });
    const handleNext = vi.fn();

    render(
      <QuizRunner
        question={sampleQuestion}
        conceptName="Functions"
        onAnswerSubmit={handleAnswerSubmit}
        onNext={handleNext}
      />
    );

    expect(screen.getByText('Which keyword defines a function in Python?')).toBeInTheDocument();
    expect(screen.getByText('def')).toBeInTheDocument();
    expect(screen.getByText('func')).toBeInTheDocument();
    expect(screen.getByText(/How confident are you\?/i)).toBeInTheDocument();
  });

  it('allows option selection, confidence calibration, and submission', async () => {
    const handleAnswerSubmit = vi.fn().mockResolvedValue({
      is_correct: true,
      feedback: 'Excellent job! def is the right keyword.',
      delta_mastery: 0.15,
    });
    const handleNext = vi.fn();

    render(
      <QuizRunner
        question={sampleQuestion}
        conceptName="Functions"
        onAnswerSubmit={handleAnswerSubmit}
        onNext={handleNext}
      />
    );

    // Select the correct option
    const defOption = screen.getByText('def');
    fireEvent.click(defOption);

    // Submit answer
    const submitBtn = screen.getByRole('button', { name: /Submit Answer/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(handleAnswerSubmit).toHaveBeenCalledWith('def', 0.8);
      expect(screen.getByText(/Excellent job! def is the right keyword/i)).toBeInTheDocument();
      expect(screen.getByText(/\+15% Mastery/i)).toBeInTheDocument();
    });
  });
});
