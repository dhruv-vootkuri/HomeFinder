import { NavLink } from 'react-router-dom'
import { Home, Users, BarChart2, HelpCircle } from 'lucide-react'

const links = [
  { to: '/', icon: Home, label: 'Dashboard' },
  { to: '/clients', icon: Users, label: 'All Clients' },
  { to: '/stats', icon: BarChart2, label: 'Statistics' },
]

export default function Sidebar() {
  return (
    <aside className="w-16 lg:w-56 flex flex-col bg-slate-900 border-r border-slate-800 shrink-0">
      <div className="flex items-center gap-3 px-4 py-5 border-b border-slate-800">
        <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center text-white font-bold text-sm">H</div>
        <span className="hidden lg:block font-semibold text-white text-sm">HomeFinder</span>
      </div>
      <nav className="flex-1 py-4 space-y-1 px-2">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                isActive
                  ? 'bg-brand-600 text-white'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800'
              }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            <span className="hidden lg:block">{label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="p-3 border-t border-slate-800">
        <div className="flex items-center gap-2 px-2 py-2 rounded-lg text-slate-500 text-xs">
          <HelpCircle className="w-4 h-4" />
          <span className="hidden lg:block">Help</span>
        </div>
      </div>
    </aside>
  )
}
