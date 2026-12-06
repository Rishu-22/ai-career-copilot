"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import {
  Compass,
  Sparkles,
  CheckCircle2,
  Circle,
  AlertCircle,
  Clock,
  BookOpen,
  Edit3,
  Plus,
  Trash2,
  Save,
  X,
} from "lucide-react";

interface DayItem {
  id: string;
  day?: number;
  topic?: string;
  topic_summary?: string;
  title: string;
  tasks?: string;
  duration_minutes?: number;
  is_done: boolean;
  resource_url?: string;
}

interface Milestone {
  id: number;
  title: string;
  phase_label: string;
  estimated_hours: number;
  is_completed: boolean;
  topics: string[];
  action_items: DayItem[];
  recommended_projects: string[];
}

interface Roadmap {
  id: number;
  target_role: string;
  timeframe_weeks: number;
  overview?: string;
  progress_percentage: number;
  status: string;
  milestones: Milestone[];
}

export default function RoadmapPage() {
  const [roadmap, setRoadmap] = useState<Roadmap | null>(null);
  const [targetRole, setTargetRole] = useState("Senior Backend Engineer");
  const [timeframeWeeks, setTimeframeWeeks] = useState(12);
  const [loading, setLoading] = useState(false);
  const [editingMilestoneId, setEditingMilestoneId] = useState<number | null>(null);
  const [draftItems, setDraftItems] = useState<DayItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadCurrent = async () => {
    try {
      const data = await fetchApi<Roadmap | null>("/roadmap/current");
      setRoadmap(data);
    } catch {
      setRoadmap(null);
    }
  };

  useEffect(() => {
    loadCurrent();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setEditingMilestoneId(null);
    try {
      const created = await fetchApi<Roadmap>("/roadmap/generate", {
        method: "POST",
        body: JSON.stringify({
          target_role: targetRole,
          timeframe_weeks: timeframeWeeks,
        }),
      });
      setRoadmap(created);
    } catch (err: any) {
      setError(err.message || "Failed to generate roadmap.");
    } finally {
      setLoading(false);
    }
  };

  const handleToggleDay = async (m: Milestone, itemIndex: number) => {
    if (!roadmap) return;
    const updatedItems = m.action_items.map((it, idx) =>
      idx === itemIndex ? { ...it, is_done: !it.is_done } : it
    );
    try {
      await fetchApi(`/roadmap/${roadmap.id}/milestones/${m.id}`, {
        method: "PUT",
        body: JSON.stringify({ action_items: updatedItems }),
      });
      await loadCurrent();
    } catch (err: any) {
      setError(err.message || "Failed to update day progress.");
    }
  };

  const startEditing = (m: Milestone) => {
    setEditingMilestoneId(m.id);
    setDraftItems(m.action_items.map((it) => ({ ...it })));
  };

  const handleAddDraftDay = () => {
    const nextDay = draftItems.length > 0 ? Math.max(...draftItems.map((d) => d.day || 0)) + 1 : 1;
    setDraftItems([
      ...draftItems,
      {
        id: `custom_${Date.now()}`,
        day: nextDay,
        topic: "Custom Study Topic",
        topic_summary: "Short summary of what to learn on this day.",
        title: `Day ${nextDay}: Custom Practice`,
        tasks: "Hands-on practice or project milestone.",
        duration_minutes: 60,
        is_done: false,
      },
    ]);
  };

  const handleSaveDraft = async (m: Milestone) => {
    if (!roadmap) return;
    try {
      await fetchApi(`/roadmap/${roadmap.id}/milestones/${m.id}`, {
        method: "PUT",
        body: JSON.stringify({ action_items: draftItems }),
      });
      setEditingMilestoneId(null);
      await loadCurrent();
    } catch (err: any) {
      setError(err.message || "Failed to save schedule changes.");
    }
  };

  const getUniqueTopicSummaries = (m: Milestone) => {
    const seen = new Map<string, string>();
    for (const item of m.action_items) {
      if (item.topic && !seen.has(item.topic)) {
        seen.set(
          item.topic,
          item.topic_summary || "Core concepts, patterns, and hands-on practice for this topic."
        );
      }
    }
    for (const t of m.topics) {
      if (!seen.has(t)) {
        seen.set(t, "Core concepts, architecture trade-offs, and practical exercises.");
      }
    }
    return Array.from(seen.entries()).map(([topic, summary]) => ({ topic, summary }));
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />
        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="AI Career Roadmap & Day-by-Day Schedule" />
          <main className="flex-1 p-8 max-w-6xl w-full mx-auto space-y-8">
            {error && (
              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
                <button onClick={() => setError(null)} className="text-zinc-400 hover:text-white">&times;</button>
              </div>
            )}

            <form onSubmit={handleGenerate} className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 flex flex-wrap items-end gap-4">
              <div className="flex-1 min-w-[220px]">
                <label className="block text-xs text-zinc-400 mb-1.5">Target Role</label>
                <input
                  type="text"
                  required
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                />
              </div>
              <div className="w-40">
                <label className="block text-xs text-zinc-400 mb-1.5">Timeframe (Weeks)</label>
                <input
                  type="number"
                  min={4}
                  max={52}
                  value={timeframeWeeks}
                  onChange={(e) => setTimeframeWeeks(Number(e.target.value))}
                  className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-medium flex items-center gap-2"
              >
                <Sparkles className="w-4 h-4" />
                {loading ? "Generating..." : "Generate Detailed Roadmap"}
              </button>
            </form>

            {!roadmap ? (
              <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-12 text-center">
                <Compass className="w-8 h-8 text-indigo-400 mx-auto mb-3" />
                <h3 className="text-sm font-semibold text-white">No Active Career Roadmap</h3>
                <p className="text-xs text-zinc-400 mt-1">
                  Enter your target role above to generate a detailed topic summary and editable day-by-day schedule.
                </p>
              </div>
            ) : (
              <div className="space-y-6">
                <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-base font-semibold text-white">{roadmap.target_role}</h2>
                      <p className="text-xs text-zinc-400">{roadmap.timeframe_weeks}-week progression plan</p>
                    </div>
                    <span className="text-sm font-bold text-indigo-400">
                      {Math.round(roadmap.progress_percentage)}% Complete
                    </span>
                  </div>
                  <div className="w-full h-2 bg-zinc-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-indigo-500 transition-all"
                      style={{ width: `${Math.min(100, Math.round(roadmap.progress_percentage))}%` }}
                    />
                  </div>
                  {roadmap.overview && <p className="text-xs text-zinc-300 pt-1">{roadmap.overview}</p>}
                </div>

                {roadmap.milestones.map((m) => {
                  const isEditing = editingMilestoneId === m.id;
                  const topicSummaries = getUniqueTopicSummaries(m);

                  return (
                    <div key={m.id} className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-5">
                      <div className="flex flex-wrap items-start justify-between gap-4">
                        <div>
                          <span className="text-[11px] text-indigo-400 font-medium">{m.phase_label}</span>
                          <h3 className="text-base font-semibold text-white mt-0.5">{m.title}</h3>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="text-xs text-zinc-400 flex items-center gap-1">
                            <Clock className="w-3.5 h-3.5" />
                            {m.estimated_hours}h est.
                          </span>
                          {!isEditing ? (
                            <button
                              onClick={() => startEditing(m)}
                              className="px-3 py-1.5 bg-[#141418] hover:bg-zinc-800 border border-zinc-700 text-xs text-white rounded-lg inline-flex items-center gap-1.5"
                            >
                              <Edit3 className="w-3.5 h-3.5" />
                              Alter Schedule
                            </button>
                          ) : (
                            <div className="flex items-center gap-2">
                              <button
                                onClick={() => handleSaveDraft(m)}
                                className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-xs text-white rounded-lg inline-flex items-center gap-1"
                              >
                                <Save className="w-3.5 h-3.5" />
                                Save
                              </button>
                              <button
                                onClick={() => setEditingMilestoneId(null)}
                                className="px-3 py-1.5 bg-zinc-800 text-xs text-zinc-300 rounded-lg inline-flex items-center gap-1"
                              >
                                <X className="w-3.5 h-3.5" />
                                Cancel
                              </button>
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Topic Summaries */}
                      <div className="space-y-2">
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 flex items-center gap-1.5">
                          <BookOpen className="w-3.5 h-3.5 text-indigo-400" />
                          What to Learn (Topic Summaries)
                        </h4>
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                          {topicSummaries.map((ts) => (
                            <div key={ts.topic} className="p-3.5 bg-[#141418] border border-zinc-800 rounded-xl space-y-1">
                              <p className="text-xs font-semibold text-white">{ts.topic}</p>
                              <p className="text-[11px] text-zinc-400 leading-relaxed">{ts.summary}</p>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Day-by-Day Schedule */}
                      <div className="space-y-2.5">
                        <div className="flex items-center justify-between">
                          <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                            Day-by-Day Schedule
                          </h4>
                          {isEditing && (
                            <button
                              onClick={handleAddDraftDay}
                              className="px-2.5 py-1 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-[11px] inline-flex items-center gap-1"
                            >
                              <Plus className="w-3 h-3" />
                              Add Day
                            </button>
                          )}
                        </div>

                        {isEditing ? (
                          <div className="space-y-3">
                            {draftItems.map((item, idx) => (
                              <div key={item.id || idx} className="p-4 bg-[#141418] border border-zinc-700 rounded-xl space-y-2.5">
                                <div className="flex flex-wrap gap-2 items-center justify-between">
                                  <div className="flex items-center gap-2 flex-1 min-w-[200px]">
                                    <input
                                      type="number"
                                      min={1}
                                      value={item.day ?? idx + 1}
                                      onChange={(e) => {
                                        const next = [...draftItems];
                                        next[idx].day = Number(e.target.value);
                                        setDraftItems(next);
                                      }}
                                      className="w-16 px-2 py-1 bg-[#0e0e11] border border-zinc-700 rounded-lg text-xs text-white"
                                    />
                                    <input
                                      type="text"
                                      value={item.title}
                                      onChange={(e) => {
                                        const next = [...draftItems];
                                        next[idx].title = e.target.value;
                                        setDraftItems(next);
                                      }}
                                      className="flex-1 px-2.5 py-1 bg-[#0e0e11] border border-zinc-700 rounded-lg text-xs text-white"
                                    />
                                  </div>
                                  <div className="flex items-center gap-2">
                                    <input
                                      type="number"
                                      min={15}
                                      step={15}
                                      value={item.duration_minutes ?? 60}
                                      onChange={(e) => {
                                        const next = [...draftItems];
                                        next[idx].duration_minutes = Number(e.target.value);
                                        setDraftItems(next);
                                      }}
                                      className="w-20 px-2 py-1 bg-[#0e0e11] border border-zinc-700 rounded-lg text-xs text-white"
                                    />
                                    <span className="text-[11px] text-zinc-400">min</span>
                                    <button
                                      onClick={() => setDraftItems(draftItems.filter((_, i) => i !== idx))}
                                      className="p-1 text-zinc-500 hover:text-rose-400"
                                      title="Remove day"
                                    >
                                      <Trash2 className="w-3.5 h-3.5" />
                                    </button>
                                  </div>
                                </div>
                                <input
                                  type="text"
                                  value={item.topic || ""}
                                  placeholder="Topic name"
                                  onChange={(e) => {
                                    const next = [...draftItems];
                                    next[idx].topic = e.target.value;
                                    setDraftItems(next);
                                  }}
                                  className="w-full px-2.5 py-1 bg-[#0e0e11] border border-zinc-700 rounded-lg text-xs text-indigo-300"
                                />
                                <textarea
                                  rows={2}
                                  value={item.tasks || ""}
                                  placeholder="Daily tasks & exercises..."
                                  onChange={(e) => {
                                    const next = [...draftItems];
                                    next[idx].tasks = e.target.value;
                                    setDraftItems(next);
                                  }}
                                  className="w-full px-2.5 py-1.5 bg-[#0e0e11] border border-zinc-700 rounded-lg text-xs text-zinc-300"
                                />
                              </div>
                            ))}
                          </div>
                        ) : (
                          <div className="space-y-2">
                            {m.action_items.map((item, idx) => (
                              <div
                                key={item.id || idx}
                                onClick={() => handleToggleDay(m, idx)}
                                className={`p-3.5 rounded-xl border cursor-pointer flex items-start justify-between gap-3 transition-colors ${
                                  item.is_done
                                    ? "bg-emerald-500/5 border-emerald-500/30"
                                    : "bg-[#141418] border-zinc-800 hover:border-zinc-700"
                                }`}
                              >
                                <div className="flex items-start gap-3">
                                  {item.is_done ? (
                                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                                  ) : (
                                    <Circle className="w-4 h-4 text-zinc-500 shrink-0 mt-0.5" />
                                  )}
                                  <div className="space-y-1">
                                    <div className="flex flex-wrap items-center gap-2">
                                      {item.day && (
                                        <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-400">
                                          Day {item.day}
                                        </span>
                                      )}
                                      <p className={`text-xs font-medium ${item.is_done ? "text-zinc-400 line-through" : "text-white"}`}>
                                        {item.title}
                                      </p>
                                      {item.topic && (
                                        <span className="text-[11px] text-zinc-400">· {item.topic}</span>
                                      )}
                                    </div>
                                    {item.tasks && <p className="text-[11px] text-zinc-400">{item.tasks}</p>}
                                  </div>
                                </div>
                                {item.duration_minutes && (
                                  <span className="text-[11px] text-zinc-500 shrink-0">{item.duration_minutes}m</span>
                                )}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </main>
        </div>
      </div>
    </ProtectedRoute>
  );
}
