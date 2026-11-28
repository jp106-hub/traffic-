import React, { useState, useRef, useEffect } from 'react';
import {
  Menu,
  Sun,
  Moon,
  Bell,
  Search,
  User,
  LogOut,
  Settings,
  ChevronDown,
  Shield,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { useTheme } from '../../contexts/ThemeContext';
import { Link } from 'react-router-dom';

interface HeaderProps {
  onOpenMobileNav: () => void;
  unreadNotificationsCount?: number;
}

export const Header: React.FC<HeaderProps> = ({
  onOpenMobileNav,
  unreadNotificationsCount = 0,
}) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [userDropdownOpen, setUserDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setUserDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-gray-800 bg-gray-900/80 px-4 sm:px-6 backdrop-blur-md">
      {/* Left section: Hamburger & Search */}
      <div className="flex items-center gap-3 lg:gap-6 flex-1">
        <button
          onClick={onOpenMobileNav}
          className="rounded-xl p-2 text-gray-400 hover:bg-gray-800 hover:text-white lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="relative w-full max-w-md hidden sm:block">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search zones, sensors, records, alerts..."
            className="w-full rounded-xl border border-gray-800 bg-gray-800/40 pl-10 pr-4 py-1.5 text-xs text-gray-200 placeholder-gray-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
      </div>

      {/* Right section: System Status, Theme, Notifications, User */}
      <div className="flex items-center gap-2 sm:gap-4">
        {/* Live system status pill */}
        <div className="hidden md:flex items-center gap-2 rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-400 font-medium">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500"></span>
          </span>
          Grid Active
        </div>

        {/* Theme Toggle */}
        <button
          onClick={toggleTheme}
          className="rounded-xl p-2 text-gray-400 hover:bg-gray-800 hover:text-white transition-colors"
          title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
        >
          {theme === 'dark' ? <Sun className="h-5 w-5 text-amber-400" /> : <Moon className="h-5 w-5 text-blue-500" />}
        </button>

        {/* Notification Bell */}
        <Link
          to="/notifications"
          className="relative rounded-xl p-2 text-gray-400 hover:bg-gray-800 hover:text-white transition-colors"
          title="Notifications"
        >
          <Bell className="h-5 w-5" />
          {unreadNotificationsCount > 0 && (
            <span className="absolute top-1.5 right-1.5 flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-rose-400 opacity-75"></span>
              <span className="relative inline-flex h-2 w-2 rounded-full bg-rose-500"></span>
            </span>
          )}
        </Link>

        {/* User Menu */}
        <div className="relative" ref={dropdownRef}>
          <button
            onClick={() => setUserDropdownOpen(!userDropdownOpen)}
            className="flex items-center gap-2.5 rounded-xl border border-gray-800 bg-gray-800/40 p-1.5 pr-3 text-left transition-colors hover:border-gray-700"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600/30 text-blue-400 font-bold text-xs ring-1 ring-blue-500/40">
              {user?.full_name ? user.full_name.charAt(0).toUpperCase() : user?.username?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="hidden sm:block">
              <p className="text-xs font-semibold text-gray-200 leading-tight">
                {user?.full_name || user?.username || 'Admin'}
              </p>
              <p className="text-[10px] text-gray-400 font-medium">
                {user?.is_superadmin ? 'Super Admin' : user?.roles?.[0] || 'Operator'}
              </p>
            </div>
            <ChevronDown className="h-3.5 w-3.5 text-gray-400" />
          </button>

          {/* Dropdown Popover */}
          {userDropdownOpen && (
            <div className="absolute right-0 mt-2 w-52 rounded-2xl border border-gray-800 bg-gray-900 p-2 shadow-2xl backdrop-blur-xl animate-fade-in z-50">
              <div className="px-3 py-2 border-b border-gray-800">
                <p className="text-xs font-semibold text-white">{user?.email || 'admin@smartcity.com'}</p>
                <div className="flex items-center gap-1.5 mt-1 text-[11px] text-blue-400">
                  <Shield className="h-3 w-3" />
                  <span>Authorized Personnel</span>
                </div>
              </div>

              <div className="py-1">
                <Link
                  to="/settings"
                  onClick={() => setUserDropdownOpen(false)}
                  className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium text-gray-300 hover:bg-gray-800 hover:text-white"
                >
                  <Settings className="h-4 w-4 text-gray-400" />
                  Settings
                </Link>
                <Link
                  to="/users"
                  onClick={() => setUserDropdownOpen(false)}
                  className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium text-gray-300 hover:bg-gray-800 hover:text-white"
                >
                  <User className="h-4 w-4 text-gray-400" />
                  User Profile
                </Link>
              </div>

              <div className="border-t border-gray-800 pt-1">
                <button
                  onClick={() => {
                    setUserDropdownOpen(false);
                    logout();
                  }}
                  className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium text-rose-400 hover:bg-rose-500/10 hover:text-rose-300 transition-colors"
                >
                  <LogOut className="h-4 w-4" />
                  Sign Out
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
