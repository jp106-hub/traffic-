import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { StatCard } from '../components/common/StatCard';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { SearchInput } from '../components/common/SearchInput';
import { FilterDropdown } from '../components/common/FilterDropdown';
import { AlertTriangle, Plus, RefreshCw, ShieldAlert, CheckCircle2, Siren } from 'lucide-react';
import { getIncidents, createIncident, updateIncident } from '../services/incidentService';
import { getZones } from '../services/zoneService';
import { EmergencyIncident, CityZone } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const EmergencyPage: React.FC = () => {
  const [incidents, setIncidents] = useState<EmergencyIncident[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [incidentType, setIncidentType] = useState<any>('accident');
  const [severity, setSeverity] = useState<any>('medium');
  const [zoneId, setZoneId] = useState<number>(1);
  const [unitsDispatched, setUnitsDispatched] = useState<number>(2);
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [incidentsData, zonesData] = await Promise.all([
        getIncidents().catch(() => []),
        getZones().catch(() => []),
      ]);
      setIncidents(incidentsData || []);
      setZones(zonesData || []);
      if (zonesData && zonesData.length > 0) setZoneId(zonesData[0].id);
    } catch {
      toast.error('Failed to load incident dispatch log');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const zone = zones.find((z) => z.id === Number(zoneId));
      await createIncident({
        title,
        description: description || undefined,
        incident_type: incidentType,
        severity,
        status: 'reported',
        zone_id: Number(zoneId),
        latitude: zone?.latitude ?? 40.7128,
        longitude: zone?.longitude ?? -74.006,
        reported_at: new Date().toISOString(),
        units_dispatched: Number(unitsDispatched),
      });
      toast.success('Emergency incident logged & units alerted!');
      setIsModalOpen(false);
      setTitle('');
      setDescription('');
      loadData();
    } catch {
      toast.error('Failed to dispatch incident');
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdateStatus = async (id: number, newStatus: string) => {
    try {
      await updateIncident(id, { status: newStatus as any });
      toast.success(`Incident status transitioned to ${newStatus}`);
      loadData();
    } catch {
      toast.error('Failed to update status');
    }
  };

  const filteredIncidents = incidents.filter((inc) => {
    const matchesSearch =
      !search ||
      inc.title.toLowerCase().includes(search.toLowerCase()) ||
      (inc.description && inc.description.toLowerCase().includes(search.toLowerCase()));
    const matchesSeverity = severityFilter === 'all' || inc.severity === severityFilter;
    const matchesStatus = statusFilter === 'all' || inc.status === statusFilter;
    return matchesSearch && matchesSeverity && matchesStatus;
  });

  const columns: Column<EmergencyIncident>[] = [
    { key: 'id', header: 'Case ID', sortable: true },
    {
      key: 'title',
      header: 'Incident',
      render: (r) => (
        <div>
          <p className="font-semibold text-white">{r.title}</p>
          <span className="text-xs text-gray-400 capitalize">{r.incident_type}</span>
        </div>
      ),
    },
    {
      key: 'zone_id',
      header: 'Sector',
      render: (r) => {
        const zone = zones.find((z) => z.id === r.zone_id);
        return <span className="font-medium text-gray-200">{zone?.name || `Zone ${r.zone_id}`}</span>;
      },
    },
    {
      key: 'severity',
      header: 'Severity',
      sortable: true,
      render: (r) => {
        const variant =
          r.severity === 'critical'
            ? 'red'
            : r.severity === 'high'
            ? 'amber'
            : r.severity === 'medium'
            ? 'yellow'
            : 'blue';
        return <Badge variant={variant}>{r.severity.toUpperCase()}</Badge>;
      },
    },
    {
      key: 'status',
      header: 'Workflow Stage',
      render: (r) => {
        const variant =
          r.status === 'resolved'
            ? 'green'
            : r.status === 'on_scene'
            ? 'purple'
            : r.status === 'dispatched'
            ? 'yellow'
            : 'blue';
        return <Badge variant={variant}>{r.status.replace('_', ' ').toUpperCase()}</Badge>;
      },
    },
    { key: 'units_dispatched', header: 'Units', render: (r) => `${r.units_dispatched || 1} units` },
    { key: 'reported_at', header: 'Reported', render: (r) => formatDateTime(r.reported_at) },
    {
      key: 'actions',
      header: 'Advance State',
      render: (r) => {
        if (r.status === 'resolved') {
          return <span className="text-xs text-emerald-400 flex items-center gap-1 font-medium"><CheckCircle2 className="w-3.5 h-3.5" /> Resolved</span>;
        }
        const nextState =
          r.status === 'reported' ? 'dispatched' : r.status === 'dispatched' ? 'on_scene' : 'resolved';
        return (
          <button
            onClick={() => handleUpdateStatus(r.id, nextState)}
            className="text-xs px-2.5 py-1 rounded-lg bg-gray-800 text-blue-400 hover:bg-gray-700 hover:text-blue-300 font-semibold"
          >
            Mark {nextState.replace('_', ' ')}
          </button>
        );
      },
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Emergency Dispatch & Incident Response"
        description="Priority response dispatch, 911 coordination, fire, rescue and road blockage tracking"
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
              className="flex items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white shadow-lg shadow-rose-600/30 hover:bg-rose-500"
            >
              <Siren className="h-3.5 w-3.5 animate-pulse" />
              Dispatch Incident
            </button>
          </div>
        }
      />

      {/* Incident Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <StatCard
          label="Total Incidents"
          value={incidents.length}
          icon={AlertTriangle}
          color="blue"
          subtitle="All recorded events"
        />
        <StatCard
          label="Active Dispatches"
          value={incidents.filter((i) => i.status !== 'resolved' && i.status !== 'closed').length}
          icon={Siren}
          color="amber"
          subtitle="Emergency response underway"
        />
        <StatCard
          label="Critical Threats"
          value={incidents.filter((i) => i.severity === 'critical' && i.status !== 'resolved').length}
          icon={ShieldAlert}
          color="red"
          subtitle="Immediate hazard"
        />
        <StatCard
          label="Resolved Cases"
          value={incidents.filter((i) => i.status === 'resolved').length}
          icon={CheckCircle2}
          color="green"
          subtitle="Cleared by responders"
        />
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row gap-3 items-center justify-between">
        <SearchInput
          value={search}
          onChange={setSearch}
          placeholder="Search incident title, notes..."
          className="w-full sm:w-72"
        />
        <div className="flex gap-2">
          <FilterDropdown
            label="Severity"
            value={severityFilter}
            onChange={setSeverityFilter}
            options={[
              { value: 'all', label: 'All Severities' },
              { value: 'critical', label: 'Critical' },
              { value: 'high', label: 'High' },
              { value: 'medium', label: 'Medium' },
              { value: 'low', label: 'Low' },
            ]}
          />
          <FilterDropdown
            label="Status"
            value={statusFilter}
            onChange={setStatusFilter}
            options={[
              { value: 'all', label: 'All Statuses' },
              { value: 'reported', label: 'Reported' },
              { value: 'dispatched', label: 'Dispatched' },
              { value: 'on_scene', label: 'On Scene' },
              { value: 'resolved', label: 'Resolved' },
            ]}
          />
        </div>
      </div>

      {/* Incidents Table */}
      <DataTable
        data={filteredIncidents}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No emergencies registered"
        emptyDescription="All zones reporting normal conditions. Use Dispatch Incident if a threat is reported."
      />

      {/* Dispatch Modal */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Dispatch Emergency Units">
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Incident Headline</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Multi-vehicle collision on Main Bridge"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Sector / Zone</label>
            <select
              value={zoneId}
              onChange={(e) => setZoneId(Number(e.target.value))}
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            >
              {zones.map((z) => (
                <option key={z.id} value={z.id}>
                  {z.name} ({z.code})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Incident Type</label>
              <select
                value={incidentType}
                onChange={(e) => setIncidentType(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="accident">Accident / Collision</option>
                <option value="fire">Fire Emergency</option>
                <option value="medical">Medical / EMS</option>
                <option value="flood">Flood / Drainage</option>
                <option value="hazard">Hazardous Spill</option>
                <option value="crime">Civil / Crime</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Severity Level</label>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Units to Dispatch</label>
            <input
              type="number"
              value={unitsDispatched}
              onChange={(e) => setUnitsDispatched(Number(e.target.value))}
              min={1}
              max={20}
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Detailed Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Notes on roadblock, casualties, fire extent, or specialized unit needs..."
              rows={3}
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
              className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500"
            >
              {submitting ? 'Dispatching...' : 'Confirm Dispatch'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
