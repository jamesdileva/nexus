import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { TopDomainsData } from '../api/browser';
import { BrowserProvider, useBrowserContext } from './BrowserContext';

const sample: TopDomainsData = {
  domains: [{ domain: 'github.com', visit_count: 30, avg_duration_ms: 60_000 }],
};

function Consumer() {
  const { domains, setDomains } = useBrowserContext();
  return (
    <>
      <span>{domains ? domains.domains[0].domain : 'none'}</span>
      <button onClick={() => setDomains(sample)}>load</button>
    </>
  );
}

describe('BrowserContext', () => {
  it('shares the loaded domain data across consumers', () => {
    render(
      <BrowserProvider>
        <Consumer />
      </BrowserProvider>,
    );
    expect(screen.getByText('none')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'load' }));
    expect(screen.getByText('github.com')).toBeInTheDocument();
  });

  it('throws when used outside a provider', () => {
    function Orphan() {
      useBrowserContext();
      return null;
    }
    expect(() => render(<Orphan />)).toThrow(
      /must be used within a BrowserProvider/,
    );
  });
});
