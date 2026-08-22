import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { LessonReader } from '../components/LessonReader';

describe('LessonReader Component', () => {
  const sampleProps = {
    title: 'Understanding Control Flow',
    overview: 'Control flow structures determine the execution path of a program.\nConditional statements allow branching.',
    codeExample: 'if score >= 90:\n    print("A")\nelse:\n    print("B")',
    analogy: 'Think of control flow like railway track switches routing trains.',
    commonMisconceptions: 'Forgetting indentation or confusing = with ==.',
    keyTakeaway: 'Conditionals evaluate boolean expressions to branch logic cleanly.',
    strategyUsed: 'worked_example',
    onProceedToQuiz: vi.fn(),
  };

  it('renders all pedagogical lesson sections without truncation', () => {
    render(<LessonReader {...sampleProps} />);

    expect(screen.getByText('Understanding Control Flow')).toBeInTheDocument();
    expect(screen.getByText(/Control flow structures determine the execution path/i)).toBeInTheDocument();
    expect(screen.getByText(/railway track switches/i)).toBeInTheDocument();
    expect(screen.getByText(/Forgetting indentation or confusing/i)).toBeInTheDocument();
    expect(screen.getByText(/Conditionals evaluate boolean expressions/i)).toBeInTheDocument();
    expect(screen.getByText(/Strategy: worked example/i)).toBeInTheDocument();
    expect(screen.getByText(/if score >= 90:/i)).toBeInTheDocument();
  });

  it('triggers onProceedToQuiz when the quiz action button is clicked', () => {
    render(<LessonReader {...sampleProps} />);
    const quizBtn = screen.getByRole('button', { name: /Check Understanding \(Quiz\)/i });
    fireEvent.click(quizBtn);
    expect(sampleProps.onProceedToQuiz).toHaveBeenCalledTimes(1);
  });
});
