import { useState } from 'react';
import { Menu, X } from 'lucide-react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { BrandLogo } from '@/components/common/BrandLogo';
import { DevRoleSwitcher } from '@/components/layout/DevRoleSwitcher';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

const PUBLIC_NAV = [
  { label: 'How It Works', to: '/how-it-works' },
  { label: 'Features', to: '/features' },
  { label: 'About', to: '/about' },
  { label: 'Contact', to: '/contact' },
];

export function PublicLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink-primary">
      <header className="sticky top-0 z-30 border-b border-border-subtle bg-surface">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="focus:outline-none">
            <BrandLogo tone="dark" />
          </Link>

          <nav aria-label="Public navigation" className="hidden items-center gap-6 md:flex">
            {PUBLIC_NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  cn(
                    'text-sm font-medium transition-colors',
                    isActive
                      ? 'text-navy'
                      : 'text-ink-secondary hover:text-ink-primary',
                  )
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden items-center gap-2.5 md:flex">
            <DevRoleSwitcher />
            <Button variant="outline" size="sm" asChild>
              <Link to="/login">Log In</Link>
            </Button>
            <Button size="sm" asChild>
              <Link to="/register">Get Started</Link>
            </Button>
          </div>

          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            aria-label="Toggle public menu"
            onClick={() => setMobileOpen((prev) => !prev)}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>

        {mobileOpen && (
          <div className="border-t border-border-subtle bg-surface px-4 py-4 md:hidden">
            <nav className="flex flex-col gap-2">
              {PUBLIC_NAV.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className="rounded-md px-3 py-2 text-sm font-medium text-ink-primary hover:bg-canvas"
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
            <div className="mt-4 flex flex-col gap-2 border-t border-border-subtle pt-4">
              <Button variant="outline" size="sm" asChild>
                <Link to="/login" onClick={() => setMobileOpen(false)}>
                  Log In
                </Link>
              </Button>
              <Button size="sm" asChild>
                <Link to="/register" onClick={() => setMobileOpen(false)}>
                  Get Started
                </Link>
              </Button>
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-border-subtle bg-surface py-10">
        <div className="mx-auto grid max-w-7xl gap-8 px-4 sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
          <div className="space-y-2">
            <BrandLogo tone="dark" />
            <p className="text-xs leading-relaxed text-ink-secondary">
              One network. Shared capacity. Smarter logistics for semi-urban and
              rural businesses.
            </p>
          </div>
          <div>
            <h4 className="text-xs font-semibold tracking-wide text-ink-primary uppercase">
              Platform
            </h4>
            <ul className="mt-2.5 space-y-1.5 text-xs text-ink-secondary">
              <li>
                <Link to="/how-it-works" className="hover:text-ink-primary">
                  How It Works
                </Link>
              </li>
              <li>
                <Link to="/features" className="hover:text-ink-primary">
                  Solutions &amp; Features
                </Link>
              </li>
              <li>
                <Link to="/about" className="hover:text-ink-primary">
                  About Us
                </Link>
              </li>
            </ul>
          </div>
          <div>
            <h4 className="text-xs font-semibold tracking-wide text-ink-primary uppercase">
              Portals
            </h4>
            <ul className="mt-2.5 space-y-1.5 text-xs text-ink-secondary">
              <li>
                <Link to="/login" className="hover:text-ink-primary">
                  Business &amp; Transporter Login
                </Link>
              </li>
              <li>
                <Link to="/driver/login" className="hover:text-ink-primary">
                  Driver Portal Login
                </Link>
              </li>
              <li>
                <Link to="/register" className="hover:text-ink-primary">
                  Create Account
                </Link>
              </li>
            </ul>
          </div>
          <div>
            <h4 className="text-xs font-semibold tracking-wide text-ink-primary uppercase">
              Support
            </h4>
            <ul className="mt-2.5 space-y-1.5 text-xs text-ink-secondary">
              <li>
                <Link to="/contact" className="hover:text-ink-primary">
                  Contact Operations
                </Link>
              </li>
              <li>Guntur · Vijayawada · Tenali · Mangalagiri · Narasaraopet</li>
            </ul>
          </div>
        </div>
      </footer>
    </div>
  );
}
