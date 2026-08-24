import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { BehaviorProfileData } from '../api/behavior';
import { BehaviorProvider, useBehaviorContext } from './BehaviorContext';

const sampleProfile: BehaviorProfileData = {
  interests: ['Development'],
  workflows: [],
  pain_points: [],
  friction_score: 0.2,
  generated_at: null,
};

function Consumer() {
  const { profile, setProfile } = useBehaviorContext();
  return (
    <>
      <span>{profile ? `score ${profile.friction_score}` : 'none'}</span>
      <button onClick={() => setProfile(sampleProfile)}>load</button>
    </>
  );
}

describe('BehaviorContext', () => {
  it('shares the loaded profile across consumers', () => {
    render(
      <BehaviorProvider>
        <Consumer />
      </BehaviorProvider>,
    );
    expect(screen.getByText('none')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'load' }));
    expect(screen.getByText('score 0.2')).toBeInTheDocument();
  });

  it('throws when used outside a provider', () => {
    function Orphan() {
      useBehaviorContext();
      return null;
    }
    expect(() => render(<Orphan />)).toThrow(
      /must be used within a BehaviorProvider/,
    );
  });
});
