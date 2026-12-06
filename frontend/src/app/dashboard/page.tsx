"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import { 
  Sparkles, 
  Briefcase, 
  FileText, 
  Cpu, 
  Bot, 
  ArrowUpRight, 
  CheckCircle2, 
  Clock, 
  AlertCircle,
  TrendingUp,
  Award,
  Layers
} from "lucide-react";

interface DashboardData {
  user_name: string;
  target_role: string | null;
  metrics: {
    overall_career_score: number;
    ats_readiness_score: number;
    interview_readiness_score: number;
    profile_completeness_pct: number;
  };
  activity: {
    total_skills: number;
    total_projects: number;
    total_applications: number;
    total_resumes: number;
    total_interviews: number;
    active_applications: number;
  };
  skills_breakdown: Array<{ category: string; count: number }>;
  recent_applications: Array<{
    id: number;
    company: string;
    role: string;
    status: string;
    match_score: number;
    date_applied: string | null;
  }>;
  recent_projects: Array<{
    id: number;
    title: string;
    category: string;
    difficulty: string;
    validation_status: string;
    created_at: string | null;
  }>;
  recommended_actions: Array<{
    id: string;
    category: string;
    title: string;
    description: string;
    impact: string;
    action_url: string;
  }>;
}

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetchApi<DashboardData>("/dashboard");
      setData(res);
    } catch (err: any) {
      setError(err.message || "Failed to load dashboard telemetry.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />

        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="Career Intelligence Dashboard" />

          <main className="flex-1 p-8 max-w-7xl w-full mx-auto space-y-8">
            {loading ? (
              <div className="space-y-6">
                <div className="h-28 bg-zinc-900/50 rounded-2xl animate-pulse border border-zinc-800/80"></div>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  {[...Array(4)].map((_, i) => (
                    <div key={i} className="h-32 bg-zinc-900/40 rounded-2xl animate-pulse border border-zinc-800/80"></div>
                  ))}
                </div>
              </div>
            ) : error ? (
              <div className="p-6 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-400 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <AlertCircle className="w-5 h-5" />
                  <span className="text-sm font-medium">{error}</span>
                </div>
                <button
                  onClick={loadDashboard}
                  className="px-4 py-2 bg-rose-500/20 hover:bg-rose-500/30 rounded-xl text-xs font-semibold"
                >
                  Retry Connection
                </button>
              </div>
            ) : data ? (
              <>
                {/* Greeting & Header Banner */}
                <div className="p-6 rounded-2xl bg-gradient-to-r from-zinc-900 via-[#13131c] to-zinc-900 border border-zinc-800/80 flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <h2 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                      Hello, {data.user_name}
                      <span className="text-xs px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-400 font-normal border border-indigo-500/30">
                        {data.target_role || "Target Role Not Set"}
                      </span>
                    </h2>
                    <p className="text-sm text-zinc-400 mt-1">
                      Here is your real-time career readiness calculation and active pipeline metrics.
                    </p>
                  </div>

                  <div className="flex items-center gap-3">
                    <Link
                      href="/jobs"
                      className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition-all shadow-md shadow-indigo-600/20 flex items-center gap-2"
                    >
                      <Briefcase className="w-4 h-4" />
                      Analyze Target Job
                    </Link>
                    <Link
                      href="/projects"
                      className="px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 text-xs font-semibold transition-all flex items-center gap-2"
                    >
                      <Cpu className="w-4 h-4" />
                      Generate Project
                    </Link>
                  </div>
                </div>

                {/* Core Readiness Scores */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="p-5 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 relative overflow-hidden">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-zinc-400">Career Readiness</span>
                      <TrendingUp className="w-4 h-4 text-indigo-400" />
                    </div>
                    <div className="mt-4 flex items-baseline gap-2">
                      <span className="text-3xl font-extrabold text-white tracking-tight">
                        {data.metrics.overall_career_score}%
                      </span>
                      <span className="text-[11px] text-zinc-500">composite</span>
                    </div>
                    <div className="mt-3 w-full bg-zinc-800 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className="bg-indigo-500 h-1.5 rounded-full transition-all duration-500" 
                        style={{ width: `${Math.min(100, data.metrics.overall_career_score)}%` }}
                      ></div>
                    </div>
                  </div>

                  <div className="p-5 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 relative overflow-hidden">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-zinc-400">ATS Readiness</span>
                      <FileText className="w-4 h-4 text-emerald-400" />
                    </div>
                    <div className="mt-4 flex items-baseline gap-2">
                      <span className="text-3xl font-extrabold text-white tracking-tight">
                        {data.metrics.ats_readiness_score}%
                      </span>
                      <span className="text-[11px] text-zinc-500">parser score</span>
                    </div>
                    <div className="mt-3 w-full bg-zinc-800 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className="bg-emerald-500 h-1.5 rounded-full transition-all duration-500" 
                        style={{ width: `${Math.min(100, data.metrics.ats_readiness_score)}%` }}
                      ></div>
                    </div>
                  </div>

                  <div className="p-5 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 relative overflow-hidden">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-zinc-400">Interview Readiness</span>
                      <Bot className="w-4 h-4 text-purple-400" />
                    </div>
                    <div className="mt-4 flex items-baseline gap-2">
                      <span className="text-3xl font-extrabold text-white tracking-tight">
                        {data.metrics.interview_readiness_score}%
                      </span>
                      <span className="text-[11px] text-zinc-500">technical</span>
                    </div>
                    <div className="mt-3 w-full bg-zinc-800 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className="bg-purple-500 h-1.5 rounded-full transition-all duration-500" 
                        style={{ width: `${Math.min(100, data.metrics.interview_readiness_score)}%` }}
                      ></div>
                    </div>
                  </div>

                  <div className="p-5 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 relative overflow-hidden">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-zinc-400">Profile Completeness</span>
                      <Award className="w-4 h-4 text-amber-400" />
                    </div>
                    <div className="mt-4 flex items-baseline gap-2">
                      <span className="text-3xl font-extrabold text-white tracking-tight">
                        {data.metrics.profile_completeness_pct}%
                      </span>
                      <span className="text-[11px] text-zinc-500">populated</span>
                    </div>
                    <div className="mt-3 w-full bg-zinc-800 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className="bg-amber-500 h-1.5 rounded-full transition-all duration-500" 
                        style={{ width: `${Math.min(100, data.metrics.profile_completeness_pct)}%` }}
                      ></div>
                    </div>
                  </div>
                </div>

                {/* Activity Counter Bar */}
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                  <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/70">
                    <span className="text-[11px] text-zinc-500 block">Verified Skills</span>
                    <span className="text-xl font-bold text-white mt-1 block">{data.activity.total_skills}</span>
                  </div>
                  <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/70">
                    <span className="text-[11px] text-zinc-500 block">Projects Built</span>
                    <span className="text-xl font-bold text-white mt-1 block">{data.activity.total_projects}</span>
                  </div>
                  <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/70">
                    <span className="text-[11px] text-zinc-500 block">Active Applications</span>
                    <span className="text-xl font-bold text-indigo-400 mt-1 block">{data.activity.active_applications}</span>
                  </div>
                  <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/70">
                    <span className="text-[11px] text-zinc-500 block">Resumes Created</span>
                    <span className="text-xl font-bold text-white mt-1 block">{data.activity.total_resumes}</span>
                  </div>
                  <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/70">
                    <span className="text-[11px] text-zinc-500 block">Mock Interviews</span>
                    <span className="text-xl font-bold text-white mt-1 block">{data.activity.total_interviews}</span>
                  </div>
                  <div className="p-4 rounded-xl bg-zinc-900/40 border border-zinc-800/70">
                    <span className="text-[11px] text-zinc-500 block">Total Pipeline</span>
                    <span className="text-xl font-bold text-white mt-1 block">{data.activity.total_applications}</span>
                  </div>
                </div>

                {/* Dynamic Recommended Actions */}
                <div className="space-y-4">
                  <h3 className="text-base font-semibold text-white tracking-tight flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-indigo-400" />
                    Recommended Next Actions
                  </h3>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {data.recommended_actions.map((action) => (
                      <Link
                        key={action.id}
                        href={action.action_url}
                        className="p-5 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 hover:border-indigo-500/40 transition-all flex items-start justify-between group"
                      >
                        <div className="space-y-1.5 pr-4">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-semibold text-white group-hover:text-indigo-300 transition-colors">
                              {action.title}
                            </span>
                            <span className={`text-[10px] font-mono px-2 py-0.5 rounded uppercase font-semibold ${
                              action.impact === "high" ? "bg-rose-500/20 text-rose-400 border border-rose-500/30" : "bg-amber-500/20 text-amber-400 border border-amber-500/30"
                            }`}>
                              {action.impact} impact
                            </span>
                          </div>
                          <p className="text-xs text-zinc-400 leading-relaxed">
                            {action.description}
                          </p>
                        </div>
                        <div className="w-8 h-8 rounded-lg bg-zinc-800 flex items-center justify-center shrink-0 group-hover:bg-indigo-600 transition-colors">
                          <ArrowUpRight className="w-4 h-4 text-zinc-400 group-hover:text-white" />
                        </div>
                      </Link>
                    ))}
                  </div>
                </div>

                {/* Recent Pipeline & Projects Grid */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Recent Applications */}
                  <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-4">
                    <div className="flex items-center justify-between">
                      <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                        <Briefcase className="w-4 h-4 text-indigo-400" />
                        Active Job Pipeline
                      </h4>
                      <Link href="/applications" className="text-xs text-indigo-400 hover:text-indigo-300 font-medium">
                        View All
                      </Link>
                    </div>

                    {data.recent_applications.length === 0 ? (
                      <div className="p-8 text-center text-zinc-500 text-xs border border-dashed border-zinc-800/80 rounded-xl">
                        No active job applications tracked yet. Use Job Analyzer to add jobs.
                      </div>
                    ) : (
                      <div className="divide-y divide-zinc-800/60">
                        {data.recent_applications.map((app) => (
                          <div key={app.id} className="py-3 flex items-center justify-between">
                            <div>
                              <span className="text-sm font-medium text-white block">{app.role}</span>
                              <span className="text-xs text-zinc-400 block">{app.company}</span>
                            </div>
                            <div className="flex items-center gap-3">
                              <span className="text-xs font-semibold text-indigo-400">
                                {app.match_score}% Match
                              </span>
                              <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 font-medium">
                                {app.status}
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Recent Projects */}
                  <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-4">
                    <div className="flex items-center justify-between">
                      <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                        <Cpu className="w-4 h-4 text-purple-400" />
                        Generated Portfolio Projects
                      </h4>
                      <Link href="/projects" className="text-xs text-indigo-400 hover:text-indigo-300 font-medium">
                        View Studio
                      </Link>
                    </div>

                    {data.recent_projects.length === 0 ? (
                      <div className="p-8 text-center text-zinc-500 text-xs border border-dashed border-zinc-800/80 rounded-xl">
                        No projects generated yet. Launch the AI Project Generator to fill skill gaps.
                      </div>
                    ) : (
                      <div className="divide-y divide-zinc-800/60">
                        {data.recent_projects.map((proj) => (
                          <div key={proj.id} className="py-3 flex items-center justify-between">
                            <div>
                              <span className="text-sm font-medium text-white block">{proj.title}</span>
                              <span className="text-xs text-zinc-400 block">{proj.category} • {proj.difficulty}</span>
                            </div>
                            <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-medium">
                              {proj.validation_status}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </>
            ) : null}
          </main>
        </div>
      </div>
    </ProtectedRoute>
  );
}
