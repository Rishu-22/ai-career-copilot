"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import { 
  FileText, 
  Upload, 
  Sparkles, 
  Plus, 
  Trash2, 
  Download, 
  CheckCircle2, 
  AlertCircle, 
  TrendingUp, 
  History,
  Copy,
  Save,
  Check
} from "lucide-react";

interface ResumeVersion {
  id: number;
  version_number: number;
  changelog?: string;
  ats_score: number;
  created_at: string;
}

interface ResumeItem {
  id: number;
  title: string;
  target_role?: string;
  summary?: string;
  ats_score: number;
  skills: string[];
  experience_items: Array<{
    company: string;
    role: string;
    duration?: string;
    bullets: string[];
  }>;
  education_items: Array<{
    institution: string;
    degree: string;
    year?: string;
  }>;
  project_items: Array<{
    title: string;
    tech?: string;
    bullets: string[];
  }>;
  contact_info: {
    full_name?: string;
    email?: string;
    phone?: string;
    location?: string;
    linkedin?: string;
    github?: string;
  };
  versions: ResumeVersion[];
}

interface OptimizationResult {
  ats_score: number;
  previous_score: number;
  target_role?: string;
  missing_keywords: string[];
  matched_keywords: string[];
  keyword_coverage_pct: number;
  weak_bullets_count: number;
  bullet_improvements: Array<{
    original: string;
    suggested: string;
    rationale: string;
    status_label: string;
  }>;
  section_quality: Record<string, string>;
  summary_suggestion?: string;
}

export default function ResumesPage() {
  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [selectedResume, setSelectedResume] = useState<ResumeItem | null>(null);
  const [loading, setLoading] = useState(false);
  const [optimizing, setOptimizing] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [optResult, setOptResult] = useState<OptimizationResult | null>(null);
  const [message, setMessage] = useState<{ text: string; type: "success" | "error" } | null>(null);

  // Form edit state for currently selected resume
  const [activeTab, setActiveTab] = useState<"editor" | "ats" | "history">("editor");
  const [targetJobText, setTargetJobText] = useState("");
  const [newSkill, setNewSkill] = useState("");

  useEffect(() => {
    loadResumes();
  }, []);

  const loadResumes = async () => {
    try {
      setLoading(true);
      const res = await fetchApi<ResumeItem[]>("/resumes");
      setResumes(res);
      if (res.length > 0 && !selectedResume) {
        setSelectedResume(res[0]);
      }
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to load resumes.", type: "error" });
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);
    setMessage(null);

    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("copilot_token") : null;
      const response = await fetch("http://127.0.0.1:8000/api/v1/resumes/upload", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Upload failed");
      }

      const newResume: ResumeItem = await response.json();
      setMessage({ text: `Parsed '${file.name}' with ATS Score: ${newResume.ats_score}%`, type: "success" });
      await loadResumes();
      setSelectedResume(newResume);
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to parse document.", type: "error" });
    } finally {
      setUploading(false);
    }
  };

  const handleCreateNew = async () => {
    try {
      const newResume = await fetchApi<ResumeItem>("/resumes", {
        method: "POST",
        body: JSON.stringify({
          title: "Senior Full Stack Resume",
          target_role: "Staff Software Engineer",
          summary: "Results-driven engineer with expertise in distributed microservices and cloud infrastructure.",
          skills: ["Python", "FastAPI", "React", "PostgreSQL", "Docker", "AWS"],
          experience_items: [
            {
              company: "High Growth Tech",
              role: "Senior Software Engineer",
              duration: "2023 - Present",
              bullets: [
                "Architected event-driven microservice system processing 50k+ daily transactions with 99.9% uptime.",
                "Reduced API response latency by 35% through Redis caching and query indexing."
              ]
            }
          ],
          education_items: [
            {
              institution: "University of Technology",
              degree: "B.S. in Computer Science",
              year: "2019 - 2023"
            }
          ],
          project_items: [],
          contact_info: {
            full_name: "Candidate Name",
            email: "engineer@example.com",
            phone: "+1 (555) 019-2834",
            location: "San Francisco, CA"
          }
        }),
      });
      await loadResumes();
      setSelectedResume(newResume);
      setMessage({ text: "Created new ATS resume template.", type: "success" });
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to create resume.", type: "error" });
    }
  };

  const handleSaveResume = async () => {
    if (!selectedResume) return;
    setSaving(true);
    try {
      const updated = await fetchApi<ResumeItem>(`/resumes/${selectedResume.id}`, {
        method: "PUT",
        body: JSON.stringify({
          title: selectedResume.title,
          target_role: selectedResume.target_role,
          summary: selectedResume.summary,
          skills: selectedResume.skills,
          experience_items: selectedResume.experience_items,
          education_items: selectedResume.education_items,
          project_items: selectedResume.project_items,
          contact_info: selectedResume.contact_info,
          changelog: "Updated resume sections via builder"
        }),
      });
      setSelectedResume(updated);
      setMessage({ text: "Resume saved and version history recorded!", type: "success" });
      loadResumes();
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to save resume.", type: "error" });
    } finally {
      setSaving(false);
    }
  };

  const handleOptimize = async () => {
    if (!selectedResume) return;
    setOptimizing(true);
    setMessage(null);

    try {
      const res = await fetchApi<OptimizationResult>(`/resumes/${selectedResume.id}/optimize`, {
        method: "POST",
        body: JSON.stringify({
          job_description: targetJobText.trim() || undefined,
          target_role: selectedResume.target_role,
        }),
      });
      setOptResult(res);
      setSelectedResume({ ...selectedResume, ats_score: res.ats_score });
      setActiveTab("ats");
      setMessage({ text: `ATS score updated to ${res.ats_score}% with keyword analysis!`, type: "success" });
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to optimize resume.", type: "error" });
    } finally {
      setOptimizing(false);
    }
  };

  const handleAddSkill = () => {
    if (!newSkill.trim() || !selectedResume) return;
    setSelectedResume({
      ...selectedResume,
      skills: [...selectedResume.skills, newSkill.trim()]
    });
    setNewSkill("");
  };

  const handleRemoveSkill = (idx: number) => {
    if (!selectedResume) return;
    const nextSkills = [...selectedResume.skills];
    nextSkills.splice(idx, 1);
    setSelectedResume({ ...selectedResume, skills: nextSkills });
  };

  const handleDownload = (format: "txt" | "markdown" | "html") => {
    if (!selectedResume) return;
    const token = typeof window !== "undefined" ? localStorage.getItem("copilot_token") : null;
    window.open(`http://127.0.0.1:8000/api/v1/resumes/${selectedResume.id}/export/${format}?token=${token}`, "_blank");
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />

        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="ATS Resume Studio & Optimizer" />

          <main className="flex-1 p-8 max-w-7xl w-full mx-auto space-y-6">
            {message && (
              <div className={`p-4 rounded-xl text-xs font-medium flex items-center gap-2.5 ${
                message.type === "success" 
                  ? "bg-emerald-500/10 border border-emerald-500/20 text-emerald-400"
                  : "bg-rose-500/10 border border-rose-500/20 text-rose-400"
              }`}>
                {message.type === "success" ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
                <span>{message.text}</span>
              </div>
            )}

            {/* Top Toolbar: Upload, Create, Select */}
            <div className="p-5 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <label className="cursor-pointer px-4 py-2.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 rounded-xl text-xs font-semibold flex items-center gap-2 transition-all">
                  <Upload className="w-4 h-4 text-indigo-400" />
                  <span>{uploading ? "Parsing Document..." : "Upload PDF / DOCX"}</span>
                  <input type="file" accept=".pdf,.docx,.txt" onChange={handleFileUpload} className="hidden" disabled={uploading} />
                </label>
                <button
                  onClick={handleCreateNew}
                  className="px-4 py-2.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 rounded-xl text-xs font-semibold flex items-center gap-2 transition-all"
                >
                  <Plus className="w-4 h-4 text-emerald-400" />
                  <span>New Blank Resume</span>
                </button>
              </div>

              {selectedResume && (
                <div className="flex items-center gap-2">
                  <div className="px-3.5 py-1.5 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center gap-2">
                    <span className="text-[11px] text-zinc-400">ATS Score:</span>
                    <span className="text-sm font-black text-emerald-400">{selectedResume.ats_score}%</span>
                  </div>
                  <button
                    onClick={handleSaveResume}
                    disabled={saving}
                    className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-all shadow-md shadow-indigo-600/20"
                  >
                    <Save className="w-3.5 h-3.5" />
                    <span>{saving ? "Saving..." : "Save Resume"}</span>
                  </button>
                </div>
              )}
            </div>

            {/* Layout: Sidebar Resumes + Main Workspace */}
            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
              {/* Resumes List */}
              <div className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">My Resumes ({resumes.length})</h3>
                {resumes.map((r) => {
                  const isSelected = selectedResume?.id === r.id;
                  return (
                    <div
                      key={r.id}
                      onClick={() => setSelectedResume(r)}
                      className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                        isSelected
                          ? "bg-indigo-600/15 border-indigo-500/40 text-white"
                          : "bg-[#0e0e12] border-zinc-800/80 text-zinc-400 hover:border-zinc-700"
                      }`}
                    >
                      <span className="text-xs font-semibold text-white block truncate">{r.title}</span>
                      <div className="flex items-center justify-between mt-1 text-[11px] text-zinc-500">
                        <span>{r.target_role || "Engineering"}</span>
                        <span className="font-bold text-emerald-400">{r.ats_score}% ATS</span>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Main Workspace */}
              <div className="lg:col-span-3 space-y-6">
                {selectedResume ? (
                  <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-6">
                    {/* Navigation Tabs */}
                    <div className="flex items-center justify-between pb-4 border-b border-zinc-800">
                      <div className="flex gap-2">
                        <button
                          onClick={() => setActiveTab("editor")}
                          className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                            activeTab === "editor" ? "bg-indigo-600 text-white" : "text-zinc-400 hover:text-white"
                          }`}
                        >
                          Structured Editor
                        </button>
                        <button
                          onClick={() => setActiveTab("ats")}
                          className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                            activeTab === "ats" ? "bg-indigo-600 text-white" : "text-zinc-400 hover:text-white"
                          }`}
                        >
                          ATS Keyword & Bullet Optimizer
                        </button>
                        <button
                          onClick={() => setActiveTab("history")}
                          className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                            activeTab === "history" ? "bg-indigo-600 text-white" : "text-zinc-400 hover:text-white"
                          }`}
                        >
                          Versions ({selectedResume.versions?.length || 1})
                        </button>
                      </div>

                      {/* Export Dropdown / Buttons */}
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => handleDownload("txt")}
                          className="px-2.5 py-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-[11px] rounded-lg flex items-center gap-1"
                        >
                          <Download className="w-3 h-3" /> TXT
                        </button>
                        <button
                          onClick={() => handleDownload("markdown")}
                          className="px-2.5 py-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-[11px] rounded-lg flex items-center gap-1"
                        >
                          <Download className="w-3 h-3" /> MD
                        </button>
                        <button
                          onClick={() => handleDownload("html")}
                          className="px-2.5 py-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-[11px] rounded-lg flex items-center gap-1"
                        >
                          <Download className="w-3 h-3" /> HTML / PDF
                        </button>
                      </div>
                    </div>

                    {/* TAB 1: STRUCTURED EDITOR */}
                    {activeTab === "editor" && (
                      <div className="space-y-6">
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                          <div>
                            <label className="block text-xs font-medium text-zinc-400 mb-1">Resume Title</label>
                            <input
                              type="text"
                              value={selectedResume.title}
                              onChange={(e) => setSelectedResume({ ...selectedResume, title: e.target.value })}
                              className="w-full bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-xl px-3 py-2 outline-none"
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-medium text-zinc-400 mb-1">Target Engineering Role</label>
                            <input
                              type="text"
                              value={selectedResume.target_role || ""}
                              onChange={(e) => setSelectedResume({ ...selectedResume, target_role: e.target.value })}
                              className="w-full bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-xl px-3 py-2 outline-none"
                            />
                          </div>
                        </div>

                        {/* Summary */}
                        <div>
                          <label className="block text-xs font-medium text-zinc-400 mb-1">Professional Summary</label>
                          <textarea
                            rows={3}
                            value={selectedResume.summary || ""}
                            onChange={(e) => setSelectedResume({ ...selectedResume, summary: e.target.value })}
                            className="w-full bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-xl p-3 outline-none"
                          />
                        </div>

                        {/* Skills */}
                        <div>
                          <label className="block text-xs font-medium text-zinc-400 mb-1">Technical Skills</label>
                          <div className="flex gap-2 mb-2">
                            <input
                              type="text"
                              placeholder="Add skill (e.g. Docker, TypeScript)"
                              value={newSkill}
                              onChange={(e) => setNewSkill(e.target.value)}
                              className="flex-1 bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-lg px-3 py-1.5 outline-none"
                            />
                            <button
                              type="button"
                              onClick={handleAddSkill}
                              className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium"
                            >
                              Add
                            </button>
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {selectedResume.skills.map((skill, idx) => (
                              <span key={idx} className="px-2.5 py-1 bg-zinc-900 border border-zinc-800 rounded-lg text-xs text-zinc-200 flex items-center gap-1.5">
                                {skill}
                                <button onClick={() => handleRemoveSkill(idx)} className="text-zinc-500 hover:text-rose-400">&times;</button>
                              </span>
                            ))}
                          </div>
                        </div>

                        {/* Experience Items */}
                        <div className="space-y-3">
                          <label className="block text-xs font-medium text-zinc-400">Professional Experience</label>
                          {selectedResume.experience_items.map((exp, idx) => (
                            <div key={idx} className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 space-y-2">
                              <div className="flex justify-between items-center text-xs font-semibold text-white">
                                <span>{exp.role} at {exp.company}</span>
                                <span className="text-zinc-500">{exp.duration}</span>
                              </div>
                              <div className="space-y-1.5">
                                {exp.bullets?.map((b, bIdx) => (
                                  <div key={bIdx} className="text-xs text-zinc-300 flex items-start gap-2">
                                    <span className="text-indigo-400">•</span>
                                    <span>{b}</span>
                                  </div>
                                ))}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* TAB 2: ATS KEYWORD & BULLET OPTIMIZER */}
                    {activeTab === "ats" && (
                      <div className="space-y-6">
                        <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800 space-y-3">
                          <h4 className="text-xs font-semibold text-white flex items-center gap-2">
                            <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
                            Target Job Description for ATS Match
                          </h4>
                          <textarea
                            rows={4}
                            placeholder="Paste the target job description to run keyword gap extraction and ATS density scoring..."
                            value={targetJobText}
                            onChange={(e) => setTargetJobText(e.target.value)}
                            className="w-full bg-zinc-950 border border-zinc-800 text-zinc-200 text-xs rounded-xl p-3 outline-none"
                          />
                          <button
                            onClick={handleOptimize}
                            disabled={optimizing}
                            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5"
                          >
                            {optimizing ? "Evaluating ATS Parameters..." : "Run ATS Optimization"}
                          </button>
                        </div>

                        {optResult && (
                          <div className="space-y-6">
                            {/* Score Card */}
                            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                              <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800">
                                <span className="text-[10px] text-zinc-500 uppercase font-semibold block">ATS Score</span>
                                <span className="text-2xl font-black text-emerald-400 mt-1 block">
                                  {optResult.ats_score}%
                                </span>
                              </div>
                              <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800">
                                <span className="text-[10px] text-zinc-500 uppercase font-semibold block">Keyword Coverage</span>
                                <span className="text-2xl font-black text-indigo-400 mt-1 block">
                                  {optResult.keyword_coverage_pct}%
                                </span>
                              </div>
                              <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800">
                                <span className="text-[10px] text-zinc-500 uppercase font-semibold block">Weak Bullets</span>
                                <span className="text-2xl font-black text-amber-400 mt-1 block">
                                  {optResult.weak_bullets_count}
                                </span>
                              </div>
                            </div>

                            {/* Missing Keywords */}
                            {optResult.missing_keywords.length > 0 && (
                              <div className="space-y-2">
                                <h4 className="text-xs font-semibold text-zinc-400">Missing ATS Keywords</h4>
                                <div className="flex flex-wrap gap-1.5">
                                  {optResult.missing_keywords.map((kw, i) => (
                                    <span key={i} className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-300 border border-rose-500/20 text-[11px]">
                                      + {kw}
                                    </span>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Bullet Improvements */}
                            <div className="space-y-3">
                              <h4 className="text-xs font-semibold text-zinc-400">Suggested High-Impact Bullet Rewrites</h4>
                              {optResult.bullet_improvements.map((item, i) => (
                                <div key={i} className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800 space-y-2 text-xs">
                                  <div className="flex items-center justify-between">
                                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30">
                                      {item.status_label}
                                    </span>
                                  </div>
                                  <div className="text-zinc-500 line-through">
                                    {item.original}
                                  </div>
                                  <div className="text-emerald-300 font-medium">
                                    {item.suggested}
                                  </div>
                                  <p className="text-[11px] text-zinc-500 italic">
                                    Rationale: {item.rationale}
                                  </p>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}

                    {/* TAB 3: VERSION HISTORY */}
                    {activeTab === "history" && (
                      <div className="space-y-3">
                        <h4 className="text-xs font-semibold text-zinc-400">Recorded Versions ({selectedResume.versions?.length})</h4>
                        <div className="divide-y divide-zinc-800">
                          {selectedResume.versions?.map((v) => (
                            <div key={v.id} className="py-3 flex items-center justify-between text-xs">
                              <div>
                                <span className="font-semibold text-white block">Version {v.version_number}</span>
                                <span className="text-zinc-500 text-[11px] block">{v.changelog || "Snapshot"} • {new Date(v.created_at).toLocaleString()}</span>
                              </div>
                              <span className="font-bold text-emerald-400">{v.ats_score}% ATS</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="p-12 text-center text-zinc-500 text-xs border border-dashed border-zinc-800 rounded-2xl">
                    Select a resume from the list or upload a document to begin editing.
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
