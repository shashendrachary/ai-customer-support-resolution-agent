import { useState } from 'react';
import { Outlet } from 'react-router-dom';

import { Container } from '@components/ui/Container';

import { Footer } from './Footer';
import { NavigationBar } from './NavigationBar';
import { Sidebar } from './Sidebar';

export function Layout() {
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

  return (
    <div className="min-h-screen bg-surface text-foreground">
      <NavigationBar
        isSidebarCollapsed={isSidebarCollapsed}
        onToggleSidebar={() => setIsSidebarCollapsed((currentValue) => !currentValue)}
      />
      <div className="flex min-h-[calc(100vh-4rem)]">
        <Sidebar isCollapsed={isSidebarCollapsed} />
        <div className="flex min-w-0 flex-1 flex-col">
          <main className="flex-1 py-8">
            <Container>
              <Outlet />
            </Container>
          </main>
          <Footer />
        </div>
      </div>
    </div>
  );
}
