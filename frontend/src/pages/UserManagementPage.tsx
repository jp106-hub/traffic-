import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { Modal } from '../components/common/Modal';
import { Badge } from '../components/common/Badge';
import { Users, Plus, RefreshCw, Shield, Trash2, Key } from 'lucide-react';
import { getUsers, createUser, deleteUser } from '../services/userService';
import { User } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const UserManagementPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('operator');
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const data = await getUsers().catch(() => []);
      setUsers(data || []);
    } catch {
      toast.error('Failed to load user access registry');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await createUser({
        email,
        username,
        full_name: fullName,
        password,
        role,
      });
      toast.success('Personnel credentials granted!');
      setIsModalOpen(false);
      setEmail('');
      setUsername('');
      setPassword('');
      loadData();
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to create user');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (confirm('Are you sure you want to revoke this user account?')) {
      try {
        await deleteUser(id);
        toast.success('User credentials revoked');
        loadData();
      } catch {
        toast.error('Failed to revoke account');
      }
    }
  };

  const columns: Column<User>[] = [
    { key: 'id', header: 'Staff ID', sortable: true },
    {
      key: 'full_name',
      header: 'Operator Name',
      render: (u) => (
        <div>
          <p className="font-semibold text-white">{u.full_name || u.username}</p>
          <span className="text-xs text-gray-400">{u.email}</span>
        </div>
      ),
    },
    { key: 'username', header: 'Callsign / User', render: (u) => <span className="font-mono text-xs text-blue-400">@{u.username}</span> },
    {
      key: 'roles',
      header: 'Security Clearance',
      render: (u) => (
        <Badge variant={u.is_superadmin ? 'purple' : 'blue'}>
          {u.is_superadmin ? 'SUPER ADMIN' : u.roles?.[0]?.toUpperCase() || 'OPERATOR'}
        </Badge>
      ),
    },
    {
      key: 'is_active',
      header: 'Access State',
      render: (u) => (
        <Badge variant={u.is_active ? 'green' : 'red'}>
          {u.is_active ? 'ACTIVE' : 'SUSPENDED'}
        </Badge>
      ),
    },
    { key: 'created_at', header: 'Provisioned', render: (u) => formatDateTime(u.created_at) },
    {
      key: 'actions',
      header: 'Revoke',
      render: (u) =>
        u.is_superadmin ? (
          <span className="text-xs text-gray-500">Root Protected</span>
        ) : (
          <button
            onClick={() => handleDelete(u.id)}
            className="p-1.5 rounded-lg text-rose-400 hover:bg-rose-500/10 hover:text-rose-300"
            title="Revoke access"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Personnel & Role-Based Access Control (RBAC)"
        description="Administrative management of municipal operators, dispatch supervisors, and field analysts"
        actions={
          <div className="flex gap-2">
            <button
              onClick={loadData}
              className="flex items-center gap-1.5 rounded-xl border border-gray-800 bg-gray-900/80 px-3 py-2 text-xs font-semibold text-gray-300 hover:bg-gray-800"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
            <button
              onClick={() => setIsModalOpen(true)}
              className="flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white shadow-lg shadow-blue-500/20 hover:bg-blue-500"
            >
              <Plus className="h-3.5 w-3.5" />
              Provision Account
            </button>
          </div>
        }
      />

      <DataTable
        data={users}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No operators registered"
        emptyDescription="Use Provision Account to authorize personnel access."
      />

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Provision Municipal Credentials">
        <form onSubmit={handleCreateUser} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Full Legal Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Officer Marcus Vance"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Username</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="mvance"
                required
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Clearance Role</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="operator">Command Operator</option>
                <option value="analyst">Data Analyst</option>
                <option value="dispatcher">Emergency Dispatcher</option>
                <option value="admin">System Administrator</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Official Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="m.vance@smartcity.gov"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Temporary Security Key</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-gray-800">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="rounded-xl px-4 py-2 text-xs font-semibold text-gray-400 hover:text-white"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500"
            >
              {submitting ? 'Provisioning...' : 'Grant Credentials'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
