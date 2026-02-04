import { describe, it, expect } from 'vitest';
import { getEvaluationSteps } from '../evaluations';

describe('getEvaluationSteps', () => {
  it('returns empty array if no tags', () => {
    const internship = { tags: [] } as any;
    expect(getEvaluationSteps(internship)).toEqual([]);
  });

  it('parses intermediate pending tag', () => {
    const internship = { tags: ['intermediate.1:pending'] } as any;
    const steps = getEvaluationSteps(internship);
    expect(steps).toHaveLength(1);
    expect(steps[0].number).toBe('1');
    expect(steps[0].color).toBe('grey-4');
  });

  it('parses self evaluation tag', () => {
    const internship = { tags: ['intermediate.self:1:pending'] } as any;
    const steps = getEvaluationSteps(internship, true);

    expect(steps).toHaveLength(1);
    expect(steps[0].number).toBe('1');
  });

  it('sorts steps', () => {
    const internship = { tags: ['intermediate.2:pending', 'intermediate.1:approved'] } as any;
    const steps = getEvaluationSteps(internship);
    expect(steps[0].number).toBe('1');
    expect(steps[1].number).toBe('2');
  });

  it('puts final (0) at the end', () => {
    const internship = { tags: ['intermediate.0:pending', 'intermediate.1:approved'] } as any;
    const steps = getEvaluationSteps(internship);
    expect(steps[0].number).toBe('1');
    expect(steps[1].number).toBe('0');
  });
});
