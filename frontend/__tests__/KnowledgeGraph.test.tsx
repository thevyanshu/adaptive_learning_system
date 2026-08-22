import React from 'react';
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { KnowledgeGraph } from '../components/KnowledgeGraph';
import { Topic, ConceptState } from '../lib/api';

describe('KnowledgeGraph Component', () => {
  const sampleTopics: Topic[] = [
    {
      id: 't1',
      name: 'Python Basics',
      slug: 'python-basics',
      order: 1,
      concepts: [
        {
          id: 'c1',
          name: 'Variables',
          slug: 'variables',
          difficulty: 0.2,
          order: 1,
          prerequisites: [],
        },
        {
          id: 'c2',
          name: 'Data Types',
          slug: 'data-types',
          difficulty: 0.3,
          order: 2,
          prerequisites: ['c1'],
        },
      ],
    },
  ];

  const sampleConceptStates: Record<string, ConceptState> = {
    c1: {
      concept_id: 'c1',
      concept_name: 'Variables',
      mastery: 0.85,
      recall_mastery: 0.90,
      application_mastery: 0.80,
      analysis_mastery: 0.70,
      confidence: 0.88,
      stability: 1.0,
      misconception_count: 0,
      status: 'mastered',
      attempt_count: 5,
      correct_count: 5,
    },
    c2: {
      concept_id: 'c2',
      concept_name: 'Data Types',
      mastery: 0.45,
      recall_mastery: 0.50,
      application_mastery: 0.40,
      analysis_mastery: 0.30,
      confidence: 0.60,
      stability: 1.0,
      misconception_count: 0,
      status: 'practicing',
      attempt_count: 2,
      correct_count: 1,
    },
  };

  it('renders topics and concept nodes with accurate status and mastery tags', () => {
    render(<KnowledgeGraph topics={sampleTopics} conceptStates={sampleConceptStates} />);

    expect(screen.getByText('Knowledge Curriculum DAG')).toBeInTheDocument();
    expect(screen.getByText('Python Basics')).toBeInTheDocument();
    expect(screen.getByText('Variables')).toBeInTheDocument();
    expect(screen.getByText('Data Types')).toBeInTheDocument();
    expect(screen.getByText('85%')).toBeInTheDocument();
    expect(screen.getByText('45%')).toBeInTheDocument();
  });
});
