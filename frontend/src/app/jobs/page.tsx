"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import { 
  Briefcase, 
  Sparkles, 
  ArrowRight, 
  CheckCircle2, 
  AlertCircle, 
  TrendingUp, 
  Layers, 
  Cpu, 
  ExternalLink,
  Target,
  RefreshCw,
  Trash2
} from "lucide-react";

interface JobAnalysis {
  id: number;
  job_id: number;
  seniority: string;
  required_skills: string[];
  preferred_skills: string[];
  languages: string[];
  frameworks: string[];
  databases: string[];
  cloud_devops: string[];
  responsibilities: string[];
  keywords: string[];
  interview_topics: string[];
  overall_match: number;
  technical_match: number;
  experience_match: number;
  project_match: number;
  keyword_match: number;
  match_explanations: Record<string, string>;
  skill_gaps: string[];
  recommended_project_ideas: Array<{
    title: string;
    description: string;
    difficulty: string;
    skills_covered: string[];
    resume_value: string;
  }>;
}

interface JobItem {
  id: number;
  title: string;
  company: string;
  location: string;
  employment_type: string;
  url?: string;
  created_at: string;
  analysis?: JobAnalysis;
}

export default function JobsPage() {
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [selectedJob, setSelectedJob] = useState<JobItem | null>(null);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Form input states
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [location, setLocation] = useState("Remote");
  const [jobUrl, setJobUrl] = useState("");
  const [rawDescription, setRawDescription] = useState("");

  useEffect(() => {
    loadJobs();
  }, []);

  const loadJobs = async () => {
    try {
      setLoading(true);
      const res = await fetchApi<JobItem[]>("/jobs");
      setJobs(res);
      if (res.length > 0 && !selectedJob) {
        setSelectedJob(res[0]);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load saved jobs.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !company.trim() || !rawDescription.trim()) return;

    setAnalyzing(true);
    setError(null);

    try {
      const analysisRes = await fetchApi<JobAnalysis>("/jobs/analyze", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          company: company.trim(),
          location: location.trim(),
          url: jobUrl.trim() || undefined,
          raw_description: rawDescription.trim(),
        }),
      });

      // Reload jobs to update list
      await loadJobs();

      // Retrieve newly created full job
      const newJobRes = await fetchApi<JobItem>(`/jobs/${analysisRes.job_id}`);
      setSelectedJob(newJobRes);

      // Reset form fields
      setRawDescription("");
      setTitle("");
      setCompany("");
      setJobUrl("");
    } catch (err: any) {
      setError(err.message || "Failed to analyze job description.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleRematch = async (jobId: number) => {
    try {
      const matchRes = await fetchApi(`/jobs/${jobId}/match`, { method: "POST" });
      const updatedJob = await fetchApi<JobItem>(`/jobs/${jobId}`);
      setSelectedJob(updatedJob);
      loadJobs();
    } catch (err: any) {
      setError(err.message || "Failed to rematch job.");
    }
  };

  const handleDeleteJob = async (jobId: number) => {
    try {
      await fetchApi(`/jobs/${jobId}`, { method: "DELETE" });
      if (selectedJob?.id === jobId) {
        setSelectedJob(null);
      }
      loadJobs();
    } catch (err: any) {
      setError(err.message || "Failed to delete job.");
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />

        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="AI Job Analyzer & Match Engine" />

          <main className="flex-1 p-8 max-w-7xl w-full mx-auto space-y-8">
            {error && (
              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
                <button onClick={() => setError(null)} className="text-zinc-500 hover:text-white">&times;</button>
              </div>
            )}

            {/* Ingestion & Analysis Section */}
            <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80">
              <div className="flex items-center justify-between pb-4 border-b border-zinc-800">
                <div>
                  <h2 className="text-base font-semibold text-white flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-indigo-400" />
                    Analyze Target Opportunity
                  </h2>
                  <p className="text-xs text-zinc-400">
                    Paste any engineering posting. The AI extracts requirements and calculates your exact compatibility.
                  </p>
                </div>
              </div>

              <form onSubmit={handleAnalyze} className="mt-4 space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-zinc-300 mb-1">Target Job Title *</label>
                    <input
                      type="text"
                      required
                      placeholder="e.g. Senior Backend Engineer"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-zinc-300 mb-1">Company *</label>
                    <input
                      type="text"
                      required
                      placeholder="e.g. Stripe, Vercel, Startup"
                      value={company}
                      onChange={(e) => setCompany(e.target.value)}
                      className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-zinc-300 mb-1">Location / Post URL</label>
                    <input
                      type="text"
                      placeholder="Remote / https://careers..."
                      value={jobUrl || location}
                      onChange={(e) => {
                        if (e.target.value.startsWith("http")) setJobUrl(e.target.value);
                        else setLocation(e.target.value);
                      }}
                      className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1">Full Job Description *</label>
                  <textarea
                    rows={5}
                    required
                    placeholder="Paste the complete job description text here (including responsibilities, qualifications, tech stack)..."
                    value={rawDescription}
                    onChange={(e) => setRawDescription(e.target.value)}
                    className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl p-3 outline-none"
                  />
                </div>

                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={analyzing}
                    className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-2 transition-all shadow-md shadow-indigo-600/20"
                  >
                    {analyzing ? (
                      <>
                        <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                        <span>Extracting & Calculating Compatibility...</span>
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4" />
                        <span>Run Full Job Analysis</span>
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>

            {/* Analysis Results & Job Inspector */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* Left Column: Saved Jobs Navigation */}
              <div className="space-y-4">
                <h3 className="text-sm font-semibold text-white flex items-center justify-between">
                  <span>Saved Analyses ({jobs.length})</span>
                  <button onClick={loadJobs} className="text-zinc-500 hover:text-white p-1">
                    <RefreshCw className="w-3.5 h-3.5" />
                  </button>
                </h3>

                {loading ? (
                  <div className="h-40 bg-zinc-900/40 rounded-xl animate-pulse"></div>
                ) : jobs.length === 0 ? (
                  <div className="p-6 text-center text-zinc-500 text-xs border border-dashed border-zinc-800 rounded-xl">
                    No jobs analyzed yet. Submit a posting above.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {jobs.map((job) => {
                      const isSelected = selectedJob?.id === job.id;
                      return (
                        <div
                          key={job.id}
                          onClick={() => setSelectedJob(job)}
                          className={`p-3.5 rounded-xl border cursor-pointer transition-all flex items-center justify-between ${
                            isSelected
                              ? "bg-indigo-600/15 border-indigo-500/40 text-white shadow-sm"
                              : "bg-[#0e0e12] border-zinc-800/80 text-zinc-400 hover:border-zinc-700"
                          }`}
                        >
                          <div className="truncate pr-2">
                            <span className="text-xs font-semibold text-white block truncate">{job.title}</span>
                            <span className="text-[11px] text-zinc-400 block truncate">{job.company}</span>
                          </div>
                          <div className="flex items-center gap-2 shrink-0">
                            {job.analysis && (
                              <span className="text-xs font-bold text-indigo-400">
                                {job.analysis.overall_match}%
                              </span>
                            )}
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleDeleteJob(job.id);
                              }}
                              className="text-zinc-600 hover:text-rose-400 p-1"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Right 2 Columns: Detailed Match Score & Intelligence */}
              <div className="lg:col-span-2 space-y-6">
                {selectedJob?.analysis ? (
                  <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-6">
                    {/* Header Details */}
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-zinc-800 gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-lg font-bold text-white tracking-tight">{selectedJob.title}</h3>
                          <span className="text-[10px] px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-400 border border-indigo-500/30 font-medium">
                            {selectedJob.analysis.seniority}
                          </span>
                        </div>
                        <span className="text-xs text-zinc-400">{selectedJob.company} • {selectedJob.location}</span>
                      </div>

                      <button
                        onClick={() => handleRematch(selectedJob.id)}
                        className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs rounded-lg flex items-center gap-1.5 transition-colors self-start"
                      >
                        <RefreshCw className="w-3.5 h-3.5" />
                        Re-match Profile
                      </button>
                    </div>

                    {/* Compatibility Radar Grid */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      <div className="p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800/60">
                        <span className="text-[10px] text-zinc-500 uppercase font-semibold block">Overall Match</span>
                        <span className="text-2xl font-black text-indigo-400 mt-1 block">
                          {selectedJob.analysis.overall_match}%
                        </span>
                      </div>
                      <div className="p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800/60">
                        <span className="text-[10px] text-zinc-500 uppercase font-semibold block">Tech Stack</span>
                        <span className="text-2xl font-black text-emerald-400 mt-1 block">
                          {selectedJob.analysis.technical_match}%
                        </span>
                      </div>
                      <div className="p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800/60">
                        <span className="text-[10px] text-zinc-500 uppercase font-semibold block">Experience</span>
                        <span className="text-2xl font-black text-purple-400 mt-1 block">
                          {selectedJob.analysis.experience_match}%
                        </span>
                      </div>
                      <div className="p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800/60">
                        <span className="text-[10px] text-zinc-500 uppercase font-semibold block">Keyword Match</span>
                        <span className="text-2xl font-black text-amber-400 mt-1 block">
                          {selectedJob.analysis.keyword_match}%
                        </span>
                      </div>
                    </div>

                    {/* Explanation */}
                    {selectedJob.analysis.match_explanations?.technical && (
                      <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs text-indigo-200">
                        {selectedJob.analysis.match_explanations.technical}
                      </div>
                    )}

                    {/* Skill Gaps & Recommended Projects */}
                    <div className="space-y-4">
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 flex items-center gap-1.5">
                        <Target className="w-3.5 h-3.5 text-rose-400" />
                        Identified Missing Skills ({selectedJob.analysis.skill_gaps.length})
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        {selectedJob.analysis.skill_gaps.length === 0 ? (
                          <span className="text-xs text-emerald-400">Zero skill gaps! You match all core requirements.</span>
                        ) : (
                          selectedJob.analysis.skill_gaps.map((skill, i) => (
                            <span
                              key={i}
                              className="px-2.5 py-1 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs font-medium"
                            >
                              Missing: {skill}
                            </span>
                          ))
                        )}
                      </div>
                    </div>

                    {/* Bridge the Gap: Recommended Projects */}
                    {selectedJob.analysis.recommended_project_ideas.length > 0 && (
                      <div className="space-y-3 pt-2 border-t border-zinc-800">
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 flex items-center gap-1.5">
                          <Cpu className="w-3.5 h-3.5 text-purple-400" />
                          Recommended Projects to Improve Odds
                        </h4>
                        <div className="space-y-3">
                          {selectedJob.analysis.recommended_project_ideas.map((proj, idx) => (
                            <div key={idx} className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 flex items-start justify-between">
                              <div className="space-y-1 pr-4">
                                <h5 className="text-xs font-bold text-white">{proj.title}</h5>
                                <p className="text-xs text-zinc-400">{proj.description}</p>
                                <div className="flex items-center gap-2 pt-1">
                                  <span className="text-[10px] text-indigo-400 font-medium">
                                    Bridges: {proj.skills_covered?.join(", ")}
                                  </span>
                                </div>
                              </div>
                              <Link
                                href={`/projects`}
                                className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold shrink-0 flex items-center gap-1 transition-colors"
                              >
                                Build Project
                                <ArrowRight className="w-3.5 h-3.5" />
                              </Link>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Extracted Requirements Grid */}
                    <div className="pt-2 border-t border-zinc-800 grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                      <div className="space-y-2">
                        <span className="text-zinc-500 font-semibold block">Required Stack</span>
                        <div className="flex flex-wrap gap-1.5">
                          {selectedJob.analysis.required_skills.map((s, i) => (
                            <span key={i} className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-200 text-[11px]">
                              {s}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="space-y-2">
                        <span className="text-zinc-500 font-semibold block">Interview Topics</span>
                        <ul className="list-disc list-inside text-zinc-300 space-y-1 text-[11px]">
                          {selectedJob.analysis.interview_topics.slice(0, 4).map((topic, i) => (
                            <li key={i}>{topic}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="p-12 text-center text-zinc-500 text-xs border border-dashed border-zinc-800 rounded-2xl">
                    Select a job from the left or run a new analysis to inspect full compatibility telemetry.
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
