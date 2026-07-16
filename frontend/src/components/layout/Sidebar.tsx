import { NavLink } from 'react-router-dom';

import { classNames } from '@utils/classNames';

type SidebarProps = {
  isCollapsed: boolean;
};

export function Sidebar({ isCollapsed }: SidebarProps) {
  return (
    <aside
      className={classNames(
        'hidden border-r border-border bg-panel transition-all duration-200 md:block',
        isCollapsed ? 'w-20' : 'w-64',
      )}
      aria-label="Primary navigation"
    >
      <nav className="space-y-2 p-4">
        <NavLink
          to="/"
          className={({ isActive }) =>
            classNames(
              'block rounded-md px-3 py-2 text-sm font-medium',
              isActive ? 'bg-accent text-accent-foreground' : 'text-muted hover:bg-subtle',
            )
          }
        >
          Home
        </NavLink>
        {!isCollapsed && (
          <div className="rounded-md border border-dashed border-border p-3 text-xs text-muted">
            Future product modules will be added here.
          </div>
        )}
      </nav>
    </aside>
  );
}
