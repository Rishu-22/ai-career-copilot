"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import { CheckSquare, Plus, Trash2, AlertCircle, BarChart3 } from "lucide-react";

const STATUSES = ["Saved", "Applied", "Screening", "Interview", "Offer", "Rejected"];

interface ApplicationItem {
  id: number;
  company: string;
  role: string;
  status: string;
  match_score?: number;
  notes?: string;
  created_at: string;
}

interface ApplicationStats {
  total: number;
  by_status: Record<string, number>;
  response_rate: number;
  interview_rate: number;
  offer_rate: number;
}

export default function ApplicationsPage() {
  const [apps, setApps] = useState<ApplicationItem[]>([]);
  const [stats, setStats] = useState<ApplicationStats | null>(null);
  const [filterStatus, setFilterStatus] = useState<string>("ALL");
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState("Applied");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    try {
      const query = filterStatus === "ALL" ? "" : `?status=${encodeURIComponent(filterStatus)}`;
      const [listRes, statsRes] = await Promise.all([
        fetchApi<ApplicationItem[]>(`/applications${query}`),
        fetchApi<ApplicationStats>("/applications/stats"),
      ]);
      setApps(listRes);
      setStats(statsRes);
    } catch (err: any) {
      setError(err.message || "Failed to load applications.");
    }
  };

  useEffect(() => {
    loadData();
  }, [filterStatus]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await fetchApi("/applications", {
        method: "POST",
        body: JSON.stringify({ company, role, status, notes: notes || undefined }),
      });
      setCompany("");
      setRole("");
      setNotes("");
      await loadData();
    } catch (err: any) {
      setError(err.message || "Failed to add application.");
    } finally {
      setLoading(false);
    }
  };

  const handleStageChange = async (id: number, newStatus: string) => {
    try {
      await fetchApi(`/applications/${id}`, {
        method: "PUT",
        body: JSON.stringify({ status: newStatus }),
      });
      await loadData();
    } catch (err: any) {
      setError(err.message || "Failed to update stage.");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await fetchApi(`/applications/${id}`, { method: "DELETE" });
      await loadData();
    } catch (err: any) {
      setError(err.message || "Failed to delete application.");
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />
        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="Job Application Tracker" />
          <main className="flex-1 p-8 max-w-7xl w-full mx-auto space-y-8">
            {error && (
              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
                <button onClick={() => setError(null)} className="text-zinc-400 hover:text-white">&times;</button>
              </div>
            )}

            {/* Funnel Metrics */}
            {stats && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-5">
                  <p className="text-xs text-zinc-400">Total Applications</p>
                  <p className="text-2xl font-bold text-white mt-1">{stats.total}</p>
                </div>
                <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-5">
                  <p className="text-xs text-zinc-400">Response Rate</p>
                  <p className="text-2xl font-bold text-indigo-400 mt-1">{Math.round(stats.response_rate)}%</p>
                </div>
                <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-5">
                  <p className="text-xs text-zinc-400">Interview Rate</p>
                  <p className="text-2xl font-bold text-amber-400 mt-1">{Math.round(stats.interview_rate)}%</p>
                </div>
                <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-5">
                  <p className="text-xs text-zinc-400">Offer Rate</p>
                  <p className="text-2xl font-bold text-emerald-400 mt-1">{Math.round(stats.offer_rate)}%</p>
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* Add Application Form */}
              <form onSubmit={handleCreate} className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-4 h-fit">
                <div className="flex items-center gap-2">
                  <Plus className="w-5 h-5 text-indigo-400" />
                  <h2 className="text-sm font-semibold text-white">Track New Application</h2>
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Company</label>
                  <input
                    type="text"
                    required
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    placeholder="e.g. Stripe"
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Role</label>
                  <input
                    type="text"
                    required
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    placeholder="e.g. Backend Engineer"
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Stage</label>
                  <select
                    value={status}
                    onChange={(e) => setStatus(e.target.value)}
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Notes (optional)</label>
                  <textarea
                    rows={2}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Referral, recruiter contact, etc."
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white"
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-medium"
                >
                  {loading ? "Saving..." : "Add Application"}
                </button>
              </form>

              {/* Applications List */}
              <div className="lg:col-span-2 bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <BarChart3 className="w-4 h-4 text-indigo-400" />
                    <h2 className="text-sm font-semibold text-white">Pipeline ({apps.length})</h2>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {["ALL", ...STATUSES].map((s) => (
                      <button
                        key={s}
                        onClick={() => setFilterStatus(s)}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-medium transition-colors ${
                          filterStatus === s
                            ? "bg-indigo-600 text-white"
                            : "bg-[#141418] text-zinc-400 hover:text-white border border-zinc-800"
                        }`}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>

                {apps.length === 0 ? (
                  <div className="py-12 text-center">
                    <CheckSquare className="w-8 h-8 text-zinc-600 mx-auto mb-2" />
                    <p className="text-xs text-zinc-400">No applications in this stage yet.</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {apps.map((app) => (
                      <div
                        key={app.id}
                        className="p-4 bg-[#141418] border border-zinc-800 rounded-xl flex items-center justify-between gap-4"
                      >
                        <div>
                          <p className="text-sm font-medium text-white">
                            {app.role} <span className="text-zinc-400 font-normal">@ {app.company}</span>
                          </p>
                          {app.notes && <p className="text-xs text-zinc-400 mt-1">{app.notes}</p>}
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <select
                            value={app.status}
                            onChange={(e) => handleStageChange(app.id, e.target.value)}
                            className="px-2.5 py-1.5 bg-[#0e0e11] border border-zinc-700 rounded-lg text-xs text-white"
                          >
                            {STATUSES.map((s) => (
                              <option key={s} value={s}>{s}</option>
                            ))}
                          </select>
                          <button
                            onClick={() => handleDelete(app.id)}
                            className="p-1.5 text-zinc-500 hover:text-rose-400"
                            title="Delete"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </main>
        </div>
      </div>
    </ProtectedRoute>
  );
}
