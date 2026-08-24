import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import InterestTag, { interestColor } from './InterestTag';

describe('InterestTag', () => {
  it('renders the interest name', () => {
    render(<InterestTag name="Development" />);
    expect(screen.getByText('Development')).toBeInTheDocument();
  });

  it('shows no percentage without a confidence value', () => {
    render(<InterestTag name="Finance" />);
    expect(screen.queryByText(/%/)).not.toBeInTheDocument();
  });

  it('displays confidence as a rounded percentage', () => {
    render(<InterestTag name="Development" confidence={0.6234} />);
    expect(screen.getByText('Development')).toBeInTheDocument();
    expect(screen.getByText('62%')).toBeInTheDocument();
  });

  it('uses the palette color for known categories', () => {
    expect(interestColor('Finance')).toBe('#059669');
    expect(interestColor('Development')).toBe('#2563eb');
  });

  it('falls back to a neutral color for unknown categories', () => {
    expect(interestColor('Pottery')).toBe('#64748b');
  });
});
