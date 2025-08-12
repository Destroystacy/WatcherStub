# Abraham Dashboard

Mobile-responsive React/Tailwind UI components with maroon/soft-yellow theming and gesture support.

## Architecture

### Theme System
- **Design Tokens**: Centralized theme configuration in `theme/tokens.json`
- **CSS Variables**: Dynamic theming with CSS custom properties
- **Tailwind Integration**: Seamless Tailwind CSS theme mapping
- **Dark Mode**: Optimized dark maroon theme with soft yellow accents

### UI Components

#### Templates
- `tailadmin-react/` - Solid, MIT-licensed responsive base
- `admin-one-next/` - Next.js + Tailwind 4.x with TypeScript
- `horizon-ui/` - Polished open-source admin shell
- `material-tailwind/` - Material Design styling variant

#### Theme Configuration
- `theme/tokens.json` - Design token definitions
- `theme/abraham.theme.ts` - TypeScript theme system
- `globals.css` - CSS variable mappings

## Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

## Theme Usage

```tsx
import { abrahamTheme } from './theme/abraham.theme';
import { ThemeProvider } from './components/ThemeProvider';

function App() {
  return (
    <ThemeProvider theme={abrahamTheme}>
      <Dashboard />
    </ThemeProvider>
  );
}

// Using theme helpers
import { themeHelpers } from './theme/abraham.theme';

function Button({ variant = 'primary' }) {
  return (
    <button className={themeHelpers.button(variant)}>
      Click me
    </button>
  );
}
```

## Color Palette

```css
/* Abraham Maroon Theme */
--abraham-color-bg-primary: #2a0f14;
--abraham-color-bg-secondary: #321219;
--abraham-color-text-primary: #f3e7c5;
--abraham-color-accent-secondary: #c7a96b;
```

## Mobile Gestures

```tsx
import { GestureProvider } from './components/GestureProvider';

function MobileInterface() {
  return (
    <GestureProvider
      onSwipeLeft={handleNavigation}
      onPinch={handleZoom}
      onLongPress={handleContextMenu}
    >
      <DashboardContent />
    </GestureProvider>
  );
}
```

## Integration with Abraham

```tsx
// Connect to Abraham orchestrator
import { AbrahamProvider } from '../core/AbrahamProvider';

function Dashboard() {
  return (
    <AbrahamProvider>
      <div className="abraham-dashboard">
        <NavigationRail />
        <MainContent />
        <StatusPanel />
      </div>
    </AbrahamProvider>
  );
}
```

## Configuration

```json
{
  "dashboard_config": {
    "theme": "abraham-maroon",
    "mobile_breakpoint": "768px",
    "gesture_sensitivity": 0.8,
    "animation_duration": "250ms"
  }
}
```

## API Integration

- Real-time updates via WebSocket
- RESTful API for data fetching
- GraphQL for complex queries
- Server-sent events for notifications