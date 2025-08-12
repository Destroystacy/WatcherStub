/**
 * Abraham Theme System
 * Design token mapping for consistent UI theming across components
 */

import tokens from './tokens.json';

export type ThemeTokens = typeof tokens.tokens;
export type SemanticTokens = typeof tokens.semantic;

/**
 * CSS Custom Properties Generator
 * Converts design tokens to CSS variables for Tailwind integration
 */
export function generateCSSVariables(tokenObject: any, prefix = '--abraham'): Record<string, string> {
  const variables: Record<string, string> = {};
  
  function flatten(obj: any, currentKey = ''): void {
    for (const [key, value] of Object.entries(obj)) {
      const newKey = currentKey ? `${currentKey}-${key}` : key;
      
      if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        flatten(value, newKey);
      } else {
        variables[`${prefix}-${newKey}`] = String(value);
      }
    }
  }
  
  flatten(tokenObject);
  return variables;
}

/**
 * Tailwind Configuration Extension
 * Maps design tokens to Tailwind theme configuration
 */
export const tailwindTheme = {
  extend: {
    colors: {
      'abraham-bg': {
        primary: 'var(--abraham-color-bg-primary)',
        secondary: 'var(--abraham-color-bg-secondary)',
        tertiary: 'var(--abraham-color-bg-tertiary)',
        surface: 'var(--abraham-color-bg-surface)'
      },
      'abraham-card': {
        DEFAULT: 'var(--abraham-color-card-default)',
        hover: 'var(--abraham-color-card-hover)',
        active: 'var(--abraham-color-card-active)',
        border: 'var(--abraham-color-card-border)'
      },
      'abraham-text': {
        primary: 'var(--abraham-color-text-primary)',
        secondary: 'var(--abraham-color-text-secondary)',
        muted: 'var(--abraham-color-text-muted)',
        inverse: 'var(--abraham-color-text-inverse)'
      },
      'abraham-accent': {
        primary: 'var(--abraham-color-accent-primary)',
        secondary: 'var(--abraham-color-accent-secondary)',
        success: 'var(--abraham-color-accent-success)',
        warning: 'var(--abraham-color-accent-warning)',
        error: 'var(--abraham-color-accent-error)',
        info: 'var(--abraham-color-accent-info)'
      }
    },
    spacing: {
      'abraham-xs': 'var(--abraham-spacing-xs)',
      'abraham-sm': 'var(--abraham-spacing-sm)',
      'abraham-md': 'var(--abraham-spacing-md)',
      'abraham-lg': 'var(--abraham-spacing-lg)',
      'abraham-xl': 'var(--abraham-spacing-xl)',
      'abraham-2xl': 'var(--abraham-spacing-2xl)',
      'abraham-3xl': 'var(--abraham-spacing-3xl)'
    },
    borderRadius: {
      'abraham-sm': 'var(--abraham-radius-sm)',
      'abraham-md': 'var(--abraham-radius-md)', 
      'abraham-lg': 'var(--abraham-radius-lg)',
      'abraham-xl': 'var(--abraham-radius-xl)'
    },
    fontFamily: {
      'abraham-primary': 'var(--abraham-typography-fontFamily-primary)',
      'abraham-mono': 'var(--abraham-typography-fontFamily-mono)'
    },
    fontSize: {
      'abraham-xs': 'var(--abraham-typography-fontSize-xs)',
      'abraham-sm': 'var(--abraham-typography-fontSize-sm)',
      'abraham-base': 'var(--abraham-typography-fontSize-base)',
      'abraham-lg': 'var(--abraham-typography-fontSize-lg)',
      'abraham-xl': 'var(--abraham-typography-fontSize-xl)',
      'abraham-2xl': 'var(--abraham-typography-fontSize-2xl)',
      'abraham-3xl': 'var(--abraham-typography-fontSize-3xl)'
    },
    boxShadow: {
      'abraham-sm': 'var(--abraham-shadow-sm)',
      'abraham-md': 'var(--abraham-shadow-md)',
      'abraham-lg': 'var(--abraham-shadow-lg)',
      'abraham-xl': 'var(--abraham-shadow-xl)'
    },
    transitionDuration: {
      'abraham-fast': 'var(--abraham-animation-duration-fast)',
      'abraham-normal': 'var(--abraham-animation-duration-normal)',
      'abraham-slow': 'var(--abraham-animation-duration-slow)'
    }
  }
};

/**
 * Component Theme Helpers
 * Utility functions for applying consistent theming
 */
export const themeHelpers = {
  /**
   * Get button styling based on variant
   */
  button: (variant: 'primary' | 'secondary' | 'ghost' = 'primary') => {
    const base = 'px-abraham-md py-abraham-sm rounded-abraham-md font-medium transition-all abraham-normal';
    
    switch (variant) {
      case 'primary':
        return `${base} bg-abraham-accent-secondary text-abraham-text-inverse hover:opacity-90`;
      case 'secondary':
        return `${base} bg-abraham-card border border-abraham-card-border text-abraham-text-primary hover:bg-abraham-card-hover`;
      case 'ghost':
        return `${base} bg-transparent text-abraham-text-primary hover:bg-abraham-card`;
      default:
        return base;
    }
  },

  /**
   * Get status indicator styling
   */
  status: (status: 'working' | 'complete' | 'error' | 'idle' = 'idle') => {
    const statusColors = {
      working: 'text-abraham-accent-warning',
      complete: 'text-abraham-accent-success',
      error: 'text-abraham-accent-error',
      idle: 'text-abraham-text-muted'
    };
    
    return `inline-flex items-center gap-2 ${statusColors[status]}`;
  },

  /**
   * Get card styling with optional interactive states
   */
  card: (interactive = false) => {
    const base = 'bg-abraham-card border border-abraham-card-border rounded-abraham-md shadow-abraham-md';
    
    if (interactive) {
      return `${base} hover:bg-abraham-card-hover transition-colors abraham-normal cursor-pointer`;
    }
    
    return base;
  },

  /**
   * Get priority indicator styling
   */
  priority: (level: 'high' | 'medium' | 'low' = 'medium') => {
    const priorityColors = {
      high: 'bg-abraham-accent-error text-white',
      medium: 'bg-abraham-accent-warning text-abraham-text-inverse',
      low: 'bg-abraham-accent-info text-white'
    };
    
    return `inline-flex items-center px-2 py-1 rounded-abraham-sm text-xs font-medium ${priorityColors[level]}`;
  }
};

/**
 * Theme Context for React Components
 */
export interface ThemeContextValue {
  tokens: ThemeTokens;
  semantic: SemanticTokens;
  helpers: typeof themeHelpers;
  mode: 'light' | 'dark';
  toggleMode: () => void;
}

/**
 * CSS Variables Injection
 * Call this function to inject theme variables into the document
 */
export function injectThemeVariables(rootElement: HTMLElement = document.documentElement): void {
  const cssVariables = generateCSSVariables(tokens.tokens);
  
  Object.entries(cssVariables).forEach(([property, value]) => {
    rootElement.style.setProperty(property, value);
  });
  
  // Add theme class for CSS selectors
  rootElement.classList.add('abraham-theme');
}

/**
 * Default theme configuration
 */
export const abrahamTheme = {
  tokens: tokens.tokens,
  semantic: tokens.semantic,
  helpers: themeHelpers,
  tailwind: tailwindTheme,
  generateCSSVariables,
  injectThemeVariables
};

export default abrahamTheme;