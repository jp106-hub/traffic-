import React, { useState, useEffect } from 'react';
import { PageHeader } from '../components/common/PageHeader';
import { DataTable, Column } from '../components/common/DataTable';
import { Modal } from '../components/common/Modal';
import { Badge } from '../components/common/Badge';
import { FileText, Download, Plus, RefreshCw, CheckCircle2, FileSpreadsheet, Code, Globe } from 'lucide-react';
import { getReports, generateReport, downloadReportFile } from '../services/reportService';
import { getZones } from '../services/zoneService';
import { Report, CityZone } from '../types';
import { formatDateTime } from '../utils/formatters';
import toast from 'react-hot-toast';

export const ReportsPage: React.FC = () => {
  const [reports, setReports] = useState<Report[]>([]);
  const [zones, setZones] = useState<CityZone[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);

  // Form State
  const [title, setTitle] = useState('Executive Smart City Health Briefing');
  const [reportType, setReportType] = useState('executive');
  const [format, setFormat] = useState<'csv' | 'json' | 'html' | 'pdf'>('csv');
  const [zoneId, setZoneId] = useState<string>('all');
  const [dateRange, setDateRange] = useState('Last 24 Hours');
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [rData, zData] = await Promise.all([
        getReports().catch(() => []),
        getZones().catch(() => []),
      ]);
      setReports(rData || []);
      setZones(zData || []);
    } catch {
      toast.error('Failed to load reports');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleTypeChange = (newType: string) => {
    setReportType(newType);
    const domainNames: Record<string, string> = {
      executive: 'Executive Smart City Health Briefing',
      traffic: 'Traffic Congestion & Arterial Analytics Report',
      environmental: 'Environmental & Air Quality Audit',
      weather: 'Meteorological & Severe Weather Intelligence',
      incidents: 'Accident & Emergency Incident Summary',
      electricity: 'Power Grid & Electricity Consumption Audit',
      water: 'Water Resources & Potable Turbidity Report',
      waste: 'Municipal Waste Collection & Cleanliness Report',
      sensors: 'IoT Sensor Fleet & Telemetry Health Report',
    };
    if (domainNames[newType]) {
      setTitle(domainNames[newType]);
    }
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const rep = await generateReport({
        title,
        report_type: reportType,
        format,
        zone_id: zoneId === 'all' ? undefined : Number(zoneId),
        date_range: dateRange,
      });
      toast.success('Municipal intelligence report compiled & saved to storage!');
      setIsModalOpen(false);
      loadData();
      // Auto-trigger download
      if (rep && rep.id) {
        await downloadReportFile(rep.id, `${title.replace(/\s+/g, '_')}.${format}`);
      }
    } catch {
      toast.error('Failed to generate report');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDownload = async (rep: Report) => {
    try {
      const ext = rep.format || 'json';
      const cleanTitle = rep.title.replace(/\s+/g, '_');
      await downloadReportFile(rep.id, `${cleanTitle}.${ext}`);
      toast.success(`Downloaded ${rep.title}`);
    } catch {
      toast.error('Failed to download report file');
    }
  };

  const columns: Column<Report>[] = [
    { key: 'id', header: 'ID', sortable: true, render: (r) => <span className="font-mono text-xs text-gray-400">#{r.id}</span> },
    {
      key: 'title',
      header: 'Document Title',
      render: (r) => <span className="font-semibold text-white">{r.title}</span>,
    },
    {
      key: 'report_type',
      header: 'Domain Type',
      render: (r) => <span className="capitalize text-gray-300">{r.report_type}</span>,
    },
    {
      key: 'format',
      header: 'Format',
      render: (r) => {
        const fmt = (r.format || 'pdf').toLowerCase();
        const variant = fmt === 'csv' ? 'green' : fmt === 'json' ? 'purple' : 'blue';
        return <Badge variant={variant}>{fmt.toUpperCase()}</Badge>;
      },
    },
    {
      key: 'file_path',
      header: 'Storage Path',
      render: (r) => (
        <span className="font-mono text-[11px] text-gray-400 truncate max-w-xs block" title={r.file_path || ''}>
          {r.file_path ? r.file_path.split(/[\\/]/).pop() : 'Standard Storage'}
        </span>
      ),
    },
    { key: 'created_at', header: 'Compiled On', render: (r) => formatDateTime(r.created_at) },
    {
      key: 'actions',
      header: 'Action',
      render: (r) => (
        <button
          onClick={() => handleDownload(r)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-blue-500/30 bg-blue-500/10 text-xs font-semibold text-blue-400 hover:bg-blue-500/20 hover:text-blue-300 transition-all"
        >
          <Download className="w-3.5 h-3.5" />
          Download
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Municipal Audits & Intelligence Reports"
        description="Comprehensive daily, weekly, environmental and traffic analytics briefings with exportable CSV, JSON and HTML formats"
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
              Compile Report
            </button>
          </div>
        }
      />

      <DataTable
        data={reports}
        columns={columns}
        keyExtractor={(item) => item.id}
        isLoading={loading}
        emptyTitle="No reports archived"
        emptyDescription="Generate a report to compile current sensor and incident metrics into a downloadable briefing."
      />

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} title="Generate Municipal Intelligence Briefing">
        <form onSubmit={handleGenerate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Domain Analytics Type</label>
            <select
              value={reportType}
              onChange={(e) => handleTypeChange(e.target.value)}
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white focus:ring-1 focus:ring-blue-500"
            >
              <option value="executive">Executive Smart City Health Overview</option>
              <option value="traffic">Traffic Flow & Congestion Report</option>
              <option value="environmental">Environmental & Air Quality Audit</option>
              <option value="weather">Weather Intelligence & Precipitation Briefing</option>
              <option value="incidents">Emergency & Accident Incident Summary</option>
              <option value="electricity">Power Grid & Electricity Consumption</option>
              <option value="water">Water Resource & Potable Quality Report</option>
              <option value="waste">Municipal Waste Collection & Cleanliness</option>
              <option value="sensors">IoT Sensor Fleet Status & Telemetry</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Document Title</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Q1 Municipal Energy & Traffic Summary"
              required
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Export Format</label>
              <select
                value={format}
                onChange={(e) => setFormat(e.target.value as any)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="csv">CSV Spreadsheet (.csv)</option>
                <option value="json">JSON Telemetry Stream (.json)</option>
                <option value="html">HTML / PDF Ready Briefing (.html)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-300 mb-1">Municipal Sector / Zone</label>
              <select
                value={zoneId}
                onChange={(e) => setZoneId(e.target.value)}
                className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
              >
                <option value="all">Citywide (All 8 Zones)</option>
                {zones.map((z) => (
                  <option key={z.id} value={z.id}>
                    {z.name} ({z.code})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-300 mb-1">Audit Horizon / Date Range</label>
            <select
              value={dateRange}
              onChange={(e) => setDateRange(e.target.value)}
              className="w-full rounded-xl border border-gray-800 bg-gray-800/80 px-3 py-2 text-sm text-white"
            >
              <option value="Last 24 Hours">Last 24 Hours</option>
              <option value="Past 7 Days">Past 7 Days</option>
              <option value="Month to Date">Month to Date (30 Days)</option>
              <option value="Current Operational Cycle">Current Operational Cycle</option>
            </select>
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
              className="flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 shadow-md shadow-blue-500/20"
            >
              <Download className="w-3.5 h-3.5" />
              {submitting ? 'Generating File...' : 'Compile & Download Report'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
