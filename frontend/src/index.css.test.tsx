import { describe, expect, it } from 'vitest';
import './index.css';
import mainSrc from './main.tsx?raw';

describe('index.css spacing contract', () => {
  it('lays out stat cells as a spaced grid so numbers stop crowding', () => {
    const stats = document.createElement('div');
    stats.className = 'stats';
    const cell = document.createElement('div');
    const label = document.createElement('span');
    cell.append(label);
    stats.append(cell);
    document.body.append(stats);
    const cs = getComputedStyle(stats);
    expect(cs.display).toBe('grid');
    expect(cs.marginTop).toBe('16px');
    const cellCs = getComputedStyle(cell);
    expect(cellCs.flexDirection).toBe('column');
    expect(cellCs.paddingTop).toBe('16px');
  });

  it('gives browser domain rows vertical rhythm', () => {
    const list = document.createElement('ul');
    list.setAttribute('aria-label', 'Top domains');
    const row = document.createElement('li');
    list.append(row);
    document.body.append(list);
    const cs = getComputedStyle(row);
    expect(cs.paddingTop).toBe('8px');
    expect(cs.paddingBottom).toBe('8px');
  });

  it('keeps readable base typography and page padding', () => {
    const root = document.createElement('div');
    root.id = 'root';
    document.body.append(root);
    expect(getComputedStyle(document.body).lineHeight).toBe('1.5');
    expect(getComputedStyle(root).paddingTop).toBe('24px');
  });

  it('is imported by the app entrypoint', () => {
    expect(mainSrc).toContain("import './index.css';");
  });
});
