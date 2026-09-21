import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import CollapsibleSection, {
  SECTION_STORAGE_KEY,
} from './CollapsibleSection';

beforeEach(() => {
  window.localStorage.clear();
});

describe('CollapsibleSection', () => {
  it('renders the title and body open by default', () => {
    render(
      <CollapsibleSection title="Time usage" sectionId="time-usage">
        <p>Body content</p>
      </CollapsibleSection>,
    );
    const toggle = screen.getByTestId('section-toggle-time-usage');
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Body content')).toBeInTheDocument();
  });

  it('collapses and expands the body on toggle', () => {
    render(
      <CollapsibleSection title="Friction" sectionId="friction">
        <p>Hidden body</p>
      </CollapsibleSection>,
    );
    const toggle = screen.getByTestId('section-toggle-friction');
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('Hidden body')).not.toBeInTheDocument();
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Hidden body')).toBeInTheDocument();
  });

  it('honours defaultOpen=false', () => {
    render(
      <CollapsibleSection
        title="Browser activity"
        sectionId="browser-activity"
        defaultOpen={false}
      >
        <p>Collapsed body</p>
      </CollapsibleSection>,
    );
    expect(
      screen.getByTestId('section-toggle-browser-activity'),
    ).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('Collapsed body')).not.toBeInTheDocument();
  });

  it('persists the open state across remounts', () => {
    const { unmount } = render(
      <CollapsibleSection title="Friction" sectionId="friction">
        <p>Persisted body</p>
      </CollapsibleSection>,
    );
    fireEvent.click(screen.getByTestId('section-toggle-friction'));
    expect(
      JSON.parse(window.localStorage.getItem(SECTION_STORAGE_KEY) ?? '{}'),
    ).toEqual({ friction: false });
    unmount();
    render(
      <CollapsibleSection title="Friction" sectionId="friction">
        <p>Persisted body</p>
      </CollapsibleSection>,
    );
    expect(
      screen.getByTestId('section-toggle-friction'),
    ).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText('Persisted body')).not.toBeInTheDocument();
  });

  it('falls back to open when storage is corrupt', () => {
    window.localStorage.setItem(SECTION_STORAGE_KEY, 'not-json{{{');
    render(
      <CollapsibleSection title="Friction" sectionId="friction">
        <p>Fallback body</p>
      </CollapsibleSection>,
    );
    expect(
      screen.getByTestId('section-toggle-friction'),
    ).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText('Fallback body')).toBeInTheDocument();
  });
});
