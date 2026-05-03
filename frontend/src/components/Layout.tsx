import { NavLink, Outlet, useLocation } from 'react-router-dom'

const NAV = [
  {
    label: 'Overview',
    items: [
      { to: '/', label: 'Dashboard', icon: <IconGrid /> },
      { to: '/invoices', label: 'Invoices', icon: <IconDoc /> },
      { to: '/vendors', label: 'Vendors', icon: <IconBuilding /> },
    ],
  },
  {
    label: 'Tools',
    items: [
      { to: '/upload', label: 'Upload Invoice', icon: <IconUpload /> },
      { to: '/ai', label: 'AI Assistant', icon: <IconSparkle /> },
    ],
  },
]

export default function Layout() {
  const loc = useLocation()

  const pageTitle = ((): string => {
    if (loc.pathname === '/') return 'Dashboard'
    if (loc.pathname.startsWith('/invoices/')) return 'Invoice Detail'
    if (loc.pathname === '/invoices') return 'Invoices'
    if (loc.pathname === '/vendors') return 'Vendors'
    if (loc.pathname === '/upload') return 'Upload Invoice'
    if (loc.pathname === '/ai') return 'AI Assistant'
    return 'Invoice Analytics'
  })()

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <rect x="3" y="3" width="18" height="18" rx="2" />
            <path d="M3 9h18M9 21V9" />
          </svg>
          Invoice Analytics
        </div>
        <nav className="sidebar-nav">
          {NAV.map(group => (
            <div key={group.label}>
              <div className="sidebar-section-label">{group.label}</div>
              {group.items.map(item => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
                >
                  {item.icon}
                  {item.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-footer">v1.0.0 · AI Invoice System</div>
      </aside>

      <header className="topbar">
        <span className="topbar-title">{pageTitle}</span>
        <span className="topbar-meta">{new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })}</span>
      </header>

      <main className="main-content">
        <Outlet />
      </main>
    </div>
  )
}

// ─── Inline SVG icons (no icon library dep) ───────────────────────────────

function IconGrid() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" />
    </svg>
  )
}
function IconDoc() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
      <polyline points="14 2 14 8 20 8" /><line x1="8" y1="13" x2="16" y2="13" /><line x1="8" y1="17" x2="16" y2="17" />
    </svg>
  )
}
function IconBuilding() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <path d="M3 21h18M3 7l9-4 9 4M4 7v14M20 7v14M8 10v4M12 10v4M16 10v4" />
    </svg>
  )
}
function IconUpload() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
      <polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" />
    </svg>
  )
}
function IconSparkle() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <path d="M12 3v3m0 12v3M3 12h3m12 0h3m-2.6-6.4-2.1 2.1M8.7 15.3l-2.1 2.1m0-13.8 2.1 2.1m6.6 6.6 2.1 2.1" />
    </svg>
  )
}
