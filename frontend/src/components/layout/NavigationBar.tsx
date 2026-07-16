import { NavLink } from 'react-router-dom';

import { appConfig } from '@config/env';
import { useTheme } from '@hooks/useTheme';

import { Button } from '../ui/Button';

type NavigationBarProps = {
  isSidebarCollapsed: boolean;
  onToggleSidebar: () => void;
};

export function NavigationBar({ isSidebarCollapsed, onToggleSidebar }: NavigationBarProps) {
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-surface">
      <div className="flex h-16 items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-3">
          <Button
            aria-label={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            size="sm"
            variant="ghost"
            onClick={onToggleSidebar}
          >
            {isSidebarCollapsed ? 'Expand' : 'Collapse'}
          </Button>
          <NavLink to="/" className="font-semibold tracking-tight text-foreground">
            {appConfig.appName}
          </NavLink>
        </div>

        <Button size="sm" variant="secondary" onClick={toggleTheme}>
          {theme === 'dark' ? 'Light mode' : 'Dark mode'}
        </Button>
      </div>
    </header>
  );
}
