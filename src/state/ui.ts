// UI state management with localStorage persistence

interface UIState {
  mode: 'mobile' | 'desktop';
  sidebarOpen: boolean;
  theme: 'dark' | 'light';
}

const DEFAULT_STATE: UIState = {
  mode: 'mobile',
  sidebarOpen: false,
  theme: 'dark'
};

class UIStateManager {
  private state: UIState;
  private listeners: Set<(state: UIState) => void> = new Set();

  constructor() {
    this.state = this.loadState();
    this.detectInitialMode();
  }

  private loadState(): UIState {
    try {
      const stored = localStorage.getItem('abraham-ui-state');
      if (stored) {
        return { ...DEFAULT_STATE, ...JSON.parse(stored) };
      }
    } catch (e) {
      console.warn('Failed to load UI state from localStorage:', e);
    }
    return { ...DEFAULT_STATE };
  }

  private saveState(): void {
    try {
      localStorage.setItem('abraham-ui-state', JSON.stringify(this.state));
    } catch (e) {
      console.warn('Failed to save UI state to localStorage:', e);
    }
  }

  private detectInitialMode(): void {
    // Auto-detect mode based on viewport if not explicitly set
    if (!localStorage.getItem('abraham-ui-state')) {
      const isMobile = window.innerWidth < 768;
      this.state.mode = isMobile ? 'mobile' : 'desktop';
      this.saveState();
    }
  }

  private notify(): void {
    this.listeners.forEach(listener => listener(this.state));
  }

  getState(): UIState {
    return { ...this.state };
  }

  setMode(mode: 'mobile' | 'desktop'): void {
    this.state.mode = mode;
    this.saveState();
    this.notify();
  }

  toggleMode(): void {
    this.setMode(this.state.mode === 'mobile' ? 'desktop' : 'mobile');
  }

  setSidebarOpen(open: boolean): void {
    this.state.sidebarOpen = open;
    this.saveState();
    this.notify();
  }

  toggleSidebar(): void {
    this.setSidebarOpen(!this.state.sidebarOpen);
  }

  setTheme(theme: 'dark' | 'light'): void {
    this.state.theme = theme;
    this.saveState();
    this.notify();
    
    // Apply theme to document
    document.documentElement.setAttribute('data-theme', theme);
  }

  subscribe(listener: (state: UIState) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  // React hook for easy integration
  useUIState(): [UIState, UIStateManager] {
    const [state, setState] = React.useState(this.getState());

    React.useEffect(() => {
      return this.subscribe(setState);
    }, []);

    return [state, this];
  }
}

// Export singleton instance
export const uiState = new UIStateManager();

// React hook
export function useUIState() {
  const [state, setState] = React.useState(uiState.getState());

  React.useEffect(() => {
    return uiState.subscribe(setState);
  }, []);

  return [state, uiState] as const;
}

// Utility functions
export function isMobileMode(): boolean {
  return uiState.getState().mode === 'mobile';
}

export function isDesktopMode(): boolean {
  return uiState.getState().mode === 'desktop';
}

// Responsive utilities
export function useResponsive() {
  const [windowSize, setWindowSize] = React.useState({
    width: window.innerWidth,
    height: window.innerHeight
  });

  React.useEffect(() => {
    function handleResize() {
      setWindowSize({
        width: window.innerWidth,
        height: window.innerHeight
      });
    }

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  return {
    ...windowSize,
    isMobile: windowSize.width < 768,
    isTablet: windowSize.width >= 768 && windowSize.width < 1024,
    isDesktop: windowSize.width >= 1024,
    isLarge: windowSize.width >= 1280
  };
}

export default uiState;