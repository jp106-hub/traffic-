import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Car, AlertTriangle, Map, Bell } from 'lucide-react';

export const MobileNav: React.FC = () => {
  const quickLinks = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Traffic', path: '/traffic', icon: Car },
    { name: 'Alerts', path: '/emergency', icon: AlertTriangle },
    { name: 'Map', path: '/map', icon: Map },
    { name: 'Notifs', path: '/notifications', icon: Bell },
  ];

  return (
    <nav className="fixed bottom-0 inset-x-0 z-30 flex h-16 items-center justify-around border-t border-gray-800 bg-gray-900/95 px-2 backdrop-blur-md lg:hidden">
      {quickLinks.map((item) => (
        <NavLink
          key={item.path}
          to={item.path}
          className={({ isActive }) =>
            `flex flex-col items-center justify-center py-1 px-3 text-xs font-medium transition-colors ${
              isActive ? 'text-blue-500' : 'text-gray-400 hover:text-gray-200'
            }`
          }
        >
          <item.icon className="h-5 w-5 mb-1" />
          <span className="text-[10px]">{item.name}</span>
        </NavLink>
      ))}
    </nav>
  );
};
