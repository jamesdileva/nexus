import { describe, expect, it } from 'vitest';
import html from '../index.html?raw';
import css from './index.css?raw';
import tokens from './theme.css?raw';

const SHELL_VARS = [
  '--nexus-bg',
  '--nexus-fg',
  '--nexus-border',
  '--nexus-card',
  '--nexus-divider',
];

const LEGACY_SHELL_HEXES = [
  '--nexus-bg: #f5f6f8',
  '--nexus-fg: #1f2430',
  '--nexus-border: #d9dde3',
  '--nexus-card: #ffffff',
  '--nexus-divider: #e6e9ee',
];

describe('theme token contract', () => {
  it('keeps every color declaration in index.css on tokens (no literal hexes)', () => {
    const literals = css.match(/#[0-9a-fA-F]{3,8}\b/g) ?? [];
    expect(literals).toEqual([]);
  });

  it('defines all five shell tokens for dark', () => {
    const block = tokens.match(/\[data-theme='dark'\]\s*\{([^}]*)\}/);
    expect(block).not.toBeNull();
    for (const v of SHELL_VARS) {
      expect(block?.[1]).toContain(`${v}:`);
    }
  });

  it('pins light defaults byte-for-byte to the legacy shell hexes', () => {
    const block = tokens.match(/:root[^{]*\{([^}]*)\}/);
    expect(block).not.toBeNull();
    for (const decl of LEGACY_SHELL_HEXES) {
      expect(block?.[1]).toContain(decl);
    }
  });

  it('runs a FOUC guard in <head> before any app code', () => {
    const head = html.slice(0, html.indexOf('</head>'));
    const guard = head.match(/<script>([\s\S]*?)<\/script>/);
    expect(guard).not.toBeNull();
    expect(guard?.[1]).toContain("'nexus-theme'");
    expect(guard?.[1]).toContain("setAttribute(\n            'data-theme',");
    expect(head).not.toContain('type="module"');
  });
});
