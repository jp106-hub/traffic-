import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Car,
  Wind,
  CloudSun,
  AlertTriangle,
  Zap,
  Droplets,
  Trash2,
  Brain,
  Map,
  Cpu,
  MessageSquare,
  FileText,
  Bell,
  Users,
  Settings,
  ChevronLeft,
  ChevronRight,
  ShieldAlert,
  X,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';

interface NavItem {
  name: string;
  path: string;
  icon: React.ComponentType<{ className?: string }>;
  adminOnly?: boolean;
  badge?: number;
}

interface SidebarProps {
  isCollapsed: boolean;
  setIsCollapsed: (collapsed: boolean) => void;
  isMobileOpen: boolean;
  setIsMobileOpen: (open: boolean) => void;
  unreadNotificationsCount?: number;
}

export const Sidebar: React.FC<SidebarProps> = ({
  isCollapsed,
  setIsCollapsed,
  isMobileOpen,
  setIsMobileOpen,
  unreadNotificationsCount = 0,
}) => {
  const { user } = useAuth();
  const isAdmin = user?.is_superadmin || user?.roles?.includes('admin') || user?.roles?.includes('superadmin');

  const navItems: NavItem[] = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Traffic', path: '/traffic', icon: Car },
    { name: 'Environment', path: '/environment', icon: Wind },
    { name: 'Weather', path: '/weather', icon: CloudSun },
    { name: 'Emergency', path: '/emergency', icon: AlertTriangle },
    { name: 'Electricity', path: '/electricity', icon: Zap },
    { name: 'Water', path: '/water', icon: Droplets },
    { name: 'Waste', path: '/waste', icon: Trash2 },
    { name: 'AI Predictions', path: '/predictions', icon: Brain },
    { name: 'City Map', path: '/map', icon: Map },
    { name: 'IoT Sensors', path: '/sensors', icon: Cpu },
    { name: 'AI Assistant', path: '/ai-assistant', icon: MessageSquare },
    { name: 'Reports', path: '/reports', icon: FileText },
    { name: 'Notifications', path: '/notifications', icon: Bell, badge: unreadNotificationsCount },
    { name: 'User Management', path: '/users', icon: Users, adminOnly: true },
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

  const filteredItems = navItems.filter((item) => !item.adminOnly || isAdmin);

  return (
    <>
      {/* Mobile Backdrop */}
      {isMobileOpen && (
        <div
          onClick={() => setIsMobileOpen(false)}
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-40 flex flex-col border-r border-gray-800 bg-gray-900 transition-all duration-300 lg:static ${
          isMobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        } ${isCollapsed ? 'w-20' : 'w-64'}`}
      >
        {/* Logo & Header */}
        <div className="flex h-16 items-center justify-between px-4 border-b border-gray-800">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-600 shadow-md shadow-blue-500/30">
              <ShieldAlert className="h-5 w-5 text-white" />
            </div>
            {!isCollapsed && (
              <div className="flex flex-col">
                <span className="text-base font-bold tracking-tight text-white">SCIS</span>
                <span className="text-[10px] uppercase tracking-wider text-blue-400 font-semibold">
                  Smart Command
                </span>
              </div>
            )}
          </div>

          {/* Close button for Mobile */}
          <button
            onClick={() => setIsMobileOpen(false)}
            className="p-1 rounded-lg text-gray-400 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation List */}
        <div className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {filteredItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={() => setIsMobileOpen(false)}
              className={({ isActive }) =>
                `group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-blue-600/15 text-blue-400 border border-blue-500/30 shadow-sm'
                    : 'text-gray-400 hover:bg-gray-800/60 hover:text-gray-200'
                }`
              }
              title={isCollapsed ? item.name : undefined}
            >
              <item.icon className="h-5 w-5 shrink-0 transition-transform group-hover:scale-110" />
              {!isCollapsed && <span className="truncate">{item.name}</span>}
              {!isCollapsed && item.badge !== undefined && item.badge > 0 && (
                <span className="ml-auto inline-flex items-center rounded-full bg-rose-500 px-2 py-0.5 text-xs font-bold text-white">
                  {item.badge}
                </span>
              )}
              {isCollapsed && item.badge !== undefined && item.badge > 0 && (
                <span className="absolute top-2 right-2 h-2 w-2 rounded-full bg-rose-500 ring-2 ring-gray-900" />
              )}
            </NavLink>
          ))}
        </div>

        {/* Footer / Collapse Toggle */}
        <div className="hidden lg:flex items-center justify-between border-t border-gray-800 p-4">
          {!isCollapsed && (
            <span className="text-xs text-gray-400">Collapse menu</span>
          )}
          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="rounded-lg p-1.5 text-gray-400 hover:bg-gray-800 hover:text-white transition-colors"
          >
            {isCollapsed ? (
              <ChevronRight className="h-5 w-5" />
            ) : (
              <ChevronLeft className="h-5 w-5" />
            )}
          </button>
        </div>
      </aside>
    </>
  );
};
