"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import {
  Cpu,
  Sparkles,
  FolderTree,
  FileCode2,
  Plus,
  Trash2,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  AlertTriangle,
  ChevronRight,
  ChevronDown,
  BookOpen,
  Zap,
  Shield,
  CircuitBoard,
  ClipboardCopy,
  ExternalLink,
  Search,
  X,
  FileText,
  Layers,
} from "lucide-react";

/* ─────────── Types ─────────── */

interface ProjectFile {
  id: number;
  project_id: number;
  file_path: string;
  content: string;
  language: string;
  is_entrypoint: boolean;
  created_at: string;
  updated_at: string;
}

interface Project {
  id: number;
  user_id: number;
  title: string;
  slug: string;
  tagline: string | null;
  description: string;
  category: string;
  difficulty: string;
  estimated_hours: number;
  tech_stack: string[];
  architecture_overview: string | null;
  features: string[];
  is_iot: boolean;
  hardware_components: Array<{ component: string; quantity: number; role: string }>;
  pin_configuration: Array<Record<string, string>>;
  wiring_table: Array<{ from: string; to: string; type: string }>;
  circuit_diagram_ascii: string | null;
  simulation_notes: string | null;
  resume_bullets: string[];
  interview_talking_points: string[];
  interview_qa: Array<{ question: string; answer: string }>;
  validation_status: string;
  validation_report: Record<string, any>;
  created_at: string;
  updated_at: string;
  files: ProjectFile[];
}

interface LibraryItem {
  id: string;
  title: string;
  category: string;
  difficulty: string;
  estimated_hours: number;
  tech_stack: string[];
  description: string;
  resume_value: string;
  interview_value: string;
  is_iot: boolean;
}

interface ValidationReport {
  structure_valid: boolean;
  imports_valid: boolean;
  dependencies_valid: boolean;
  configuration_valid: boolean;
  secrets_detected: number;
  status: string;
  errors: string[];
  warnings: string[];
}

/* ─────────── Constants ─────────── */

const CATEGORY_OPTIONS = [
  "Web", "API", "Full Stack", "AI/ML", "Data Science",
  "Embedded", "IoT", "Cloud", "DevOps", "Mobile",
  "Security", "Blockchain", "Game Dev",
];

const DIFFICULTY_OPTIONS = ["Beginner", "Intermediate", "Advanced"];

/* ─────────── Helpers ─────────── */

function langColor(lang: string): string {
  const map: Record<string, string> = {
    python: "text-yellow-400",
    typescript: "text-blue-400",
    javascript: "text-amber-400",
    cpp: "text-pink-400",
    c: "text-slate-300",
    json: "text-emerald-400",
    markdown: "text-zinc-300",
    text: "text-zinc-500",
    yaml: "text-orange-400",
    html: "text-rose-400",
    css: "text-sky-400",
  };
  return map[lang] || "text-zinc-400";
}

function validationBadge(status: string) {
  if (status === "VALIDATED") return { color: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20", icon: CheckCircle2, label: "Validated" };
  if (status === "WARNING") return { color: "text-amber-400 bg-amber-500/10 border-amber-500/20", icon: AlertTriangle, label: "Warning" };
  return { color: "text-rose-400 bg-rose-500/10 border-rose-500/20", icon: AlertCircle, label: "Failed" };
}

/* ─────────── Page ─────────── */

export default function ProjectsPage() {
  // Project list
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Generator modal
  const [showGenerator, setShowGenerator] = useState(false);
  const [generating, setGenerating] = useState(false);

  // Generator form fields
  const [genTitle, setGenTitle] = useState("");
  const [genDesc, setGenDesc] = useState("");
  const [genCategory, setGenCategory] = useState("Full Stack");
  const [genDifficulty, setGenDifficulty] = useState("Intermediate");
  const [genSkills, setGenSkills] = useState("");
  const [genIsIot, setGenIsIot] = useState(false);
  const [genHardware, setGenHardware] = useState("");

  // Library
  const [library, setLibrary] = useState<LibraryItem[]>([]);
  const [libFilter, setLibFilter] = useState("");
  const [showLibrary, setShowLibrary] = useState(false);

  // File viewer
  const [activeFileId, setActiveFileId] = useState<number | null>(null);
  const [editedContent, setEditedContent] = useState<string>("");
  const [saving, setSaving] = useState(false);

  // View tab
  const [viewTab, setViewTab] = useState<"code" | "hardware" | "resume" | "interview">("code");

  // Validation
  const [validating, setValidating] = useState(false);
  const [validationResult, setValidationResult] = useState<ValidationReport | null>(null);

  useEffect(() => {
    loadProjects();
    loadLibrary();
  }, []);

  const loadProjects = async () => {
    try {
      setLoading(true);
      const res = await fetchApi<Project[]>("/projects");
      setProjects(res);
      if (res.length > 0 && !selectedProject) {
        setSelectedProject(res[0]);
        if (res[0].files.length > 0) {
          setActiveFileId(res[0].files[0].id);
          setEditedContent(res[0].files[0].content);
        }
      }
    } catch (err: any) {
      setError(err.message || "Failed to load projects.");
    } finally {
      setLoading(false);
    }
  };

  const loadLibrary = async () => {
    try {
      const res = await fetchApi<LibraryItem[]>("/projects/library");
      setLibrary(res);
    } catch {
      // Library is optional, fail silently
    }
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!genTitle.trim() || !genDesc.trim()) return;

    setGenerating(true);
    setError(null);

    try {
      const res = await fetchApi<Project>("/projects/generate", {
        method: "POST",
        body: JSON.stringify({
          title: genTitle.trim(),
          description: genDesc.trim(),
          category: genCategory,
          difficulty: genDifficulty,
          target_skills: genSkills
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          is_iot: genIsIot,
          hardware_target: genHardware.trim() || undefined,
        }),
      });

      setShowGenerator(false);
      setGenTitle("");
      setGenDesc("");
      setGenSkills("");
      setGenHardware("");
      setGenIsIot(false);

      await loadProjects();
      setSelectedProject(res);
      if (res.files.length > 0) {
        setActiveFileId(res.files[0].id);
        setEditedContent(res.files[0].content);
      }
      setViewTab("code");
    } catch (err: any) {
      setError(err.message || "Failed to generate project.");
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerateFromLibrary = (item: LibraryItem) => {
    setGenTitle(item.title);
    setGenDesc(item.description);
    setGenCategory(item.category);
    setGenDifficulty(item.difficulty);
    setGenSkills(item.tech_stack.join(", "));
    setGenIsIot(item.is_iot);
    setShowLibrary(false);
    setShowGenerator(true);
  };

  const selectFile = (file: ProjectFile) => {
    setActiveFileId(file.id);
    setEditedContent(file.content);
  };

  const handleSaveFile = async () => {
    if (!selectedProject || !activeFileId) return;
    setSaving(true);
    try {
      await fetchApi(`/projects/${selectedProject.id}/files/${activeFileId}`, {
        method: "PUT",
        body: JSON.stringify({ content: editedContent }),
      });
      // Reload project to get updated version
      const updated = await fetchApi<Project>(`/projects/${selectedProject.id}`);
      setSelectedProject(updated);
      // Update in list
      setProjects((prev) =>
        prev.map((p) => (p.id === updated.id ? updated : p))
      );
    } catch (err: any) {
      setError(err.message || "Failed to save file.");
    } finally {
      setSaving(false);
    }
  };

  const handleValidate = async () => {
    if (!selectedProject) return;
    setValidating(true);
    try {
      const res = await fetchApi<ValidationReport>(
        `/projects/${selectedProject.id}/validate`,
        { method: "POST" }
      );
      setValidationResult(res);
      // Reload project to get updated status
      const updated = await fetchApi<Project>(`/projects/${selectedProject.id}`);
      setSelectedProject(updated);
      setProjects((prev) =>
        prev.map((p) => (p.id === updated.id ? updated : p))
      );
    } catch (err: any) {
      setError(err.message || "Validation failed.");
    } finally {
      setValidating(false);
    }
  };

  const handleDeleteProject = async (projectId: number) => {
    try {
      await fetchApi(`/projects/${projectId}`, { method: "DELETE" });
      if (selectedProject?.id === projectId) {
        setSelectedProject(null);
        setActiveFileId(null);
      }
      loadProjects();
    } catch (err: any) {
      setError(err.message || "Failed to delete project.");
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  const activeFile = selectedProject?.files.find((f) => f.id === activeFileId);

  // Build file tree structure
  const buildFileTree = (files: ProjectFile[]) => {
    const tree: Record<string, ProjectFile[]> = {};
    files.forEach((f) => {
      const parts = f.file_path.split("/");
      const dir = parts.length > 1 ? parts.slice(0, -1).join("/") : ".";
      if (!tree[dir]) tree[dir] = [];
      tree[dir].push(f);
    });
    return tree;
  };

  const fileTree = selectedProject ? buildFileTree(selectedProject.files) : {};

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />

        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="AI Project Studio" />

          <main className="flex-1 p-8 max-w-7xl w-full mx-auto space-y-6">
            {error && (
              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
                <button onClick={() => setError(null)} className="text-zinc-500 hover:text-white">&times;</button>
              </div>
            )}

            {/* Action Bar */}
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
                  <Cpu className="w-5 h-5 text-indigo-400" />
                  Project Studio
                </h2>
                <p className="text-xs text-zinc-400 mt-0.5">
                  Generate complete production projects with AI. Browse files, edit code, validate, and export to resume.
                </p>
              </div>
              <div className="flex items-center gap-3">
                <button
                  onClick={() => setShowLibrary(true)}
                  className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded-xl text-xs font-medium flex items-center gap-2 transition-colors border border-zinc-700/50"
                >
                  <BookOpen className="w-3.5 h-3.5" />
                  Project Library
                </button>
                <button
                  onClick={() => setShowGenerator(true)}
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold flex items-center gap-2 transition-all shadow-md shadow-indigo-600/20"
                >
                  <Plus className="w-4 h-4" />
                  Generate Project
                </button>
              </div>
            </div>

            {/* Main Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6" style={{ minHeight: "65vh" }}>
              {/* Left: Project List */}
              <div className="lg:col-span-3 space-y-3">
                <h3 className="text-sm font-semibold text-white flex items-center justify-between">
                  <span>My Projects ({projects.length})</span>
                  <button onClick={loadProjects} className="text-zinc-500 hover:text-white p-1">
                    <RefreshCw className="w-3.5 h-3.5" />
                  </button>
                </h3>

                {loading ? (
                  <div className="space-y-2">
                    {[1, 2, 3].map((i) => (
                      <div key={i} className="h-20 bg-zinc-900/40 rounded-xl animate-pulse" />
                    ))}
                  </div>
                ) : projects.length === 0 ? (
                  <div className="p-8 text-center text-zinc-500 text-xs border border-dashed border-zinc-800 rounded-xl">
                    <Cpu className="w-8 h-8 mx-auto mb-3 text-zinc-700" />
                    No projects yet. Click &quot;Generate Project&quot; to build your first one.
                  </div>
                ) : (
                  <div className="space-y-2 max-h-[60vh] overflow-y-auto pr-1">
                    {projects.map((proj) => {
                      const isSelected = selectedProject?.id === proj.id;
                      const badge = validationBadge(proj.validation_status);
                      const BadgeIcon = badge.icon;
                      return (
                        <div
                          key={proj.id}
                          onClick={() => {
                            setSelectedProject(proj);
                            setViewTab("code");
                            setValidationResult(null);
                            if (proj.files.length > 0) {
                              setActiveFileId(proj.files[0].id);
                              setEditedContent(proj.files[0].content);
                            } else {
                              setActiveFileId(null);
                            }
                          }}
                          className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                            isSelected
                              ? "bg-indigo-600/10 border-indigo-500/30 shadow-sm"
                              : "bg-[#0e0e12] border-zinc-800/80 hover:border-zinc-700"
                          }`}
                        >
                          <div className="flex items-start justify-between">
                            <div className="min-w-0 flex-1 pr-2">
                              <span className="text-xs font-semibold text-white block truncate">{proj.title}</span>
                              <div className="flex items-center gap-2 mt-1">
                                <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400">{proj.category}</span>
                                <span className="text-[10px] text-zinc-500">{proj.difficulty}</span>
                                {proj.is_iot && (
                                  <CircuitBoard className="w-3 h-3 text-emerald-400" />
                                )}
                              </div>
                            </div>
                            <div className="flex items-center gap-1.5 shrink-0">
                              <BadgeIcon className={`w-3.5 h-3.5 ${badge.color.split(" ")[0]}`} />
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  handleDeleteProject(proj.id);
                                }}
                                className="text-zinc-600 hover:text-rose-400 p-0.5"
                              >
                                <Trash2 className="w-3 h-3" />
                              </button>
                            </div>
                          </div>
                          <div className="flex flex-wrap gap-1 mt-2">
                            {proj.tech_stack.slice(0, 3).map((t, i) => (
                              <span key={i} className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-900 text-zinc-400 border border-zinc-800/60">
                                {t}
                              </span>
                            ))}
                            {proj.tech_stack.length > 3 && (
                              <span className="text-[10px] text-zinc-600">+{proj.tech_stack.length - 3}</span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Right: Project Details / Editor */}
              <div className="lg:col-span-9">
                {selectedProject ? (
                  <div className="rounded-2xl bg-[#0e0e12] border border-zinc-800/80 overflow-hidden flex flex-col" style={{ minHeight: "60vh" }}>
                    {/* Project Header */}
                    <div className="p-5 border-b border-zinc-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-base font-bold text-white tracking-tight">{selectedProject.title}</h3>
                          {selectedProject.is_iot && (
                            <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/25 font-medium">
                              IoT / Embedded
                            </span>
                          )}
                          {(() => {
                            const badge = validationBadge(selectedProject.validation_status);
                            const BadgeIcon = badge.icon;
                            return (
                              <span className={`text-[10px] px-2 py-0.5 rounded-full border font-medium ${badge.color}`}>
                                <BadgeIcon className="w-3 h-3 inline mr-1" />
                                {badge.label}
                              </span>
                            );
                          })()}
                        </div>
                        <p className="text-xs text-zinc-400 mt-1 max-w-2xl">{selectedProject.tagline || selectedProject.description}</p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <button
                          onClick={handleValidate}
                          disabled={validating}
                          className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs rounded-lg flex items-center gap-1.5 transition-colors"
                        >
                          {validating ? (
                            <div className="w-3 h-3 border-2 border-zinc-400 border-t-transparent rounded-full animate-spin" />
                          ) : (
                            <Shield className="w-3.5 h-3.5" />
                          )}
                          Validate
                        </button>
                      </div>
                    </div>

                    {/* Tab Nav */}
                    <div className="flex border-b border-zinc-800 px-5">
                      {[
                        { key: "code", label: "Code Explorer", icon: FileCode2 },
                        ...(selectedProject.is_iot
                          ? [{ key: "hardware", label: "Hardware & Wiring", icon: CircuitBoard }]
                          : []),
                        { key: "resume", label: "Resume Bullets", icon: FileText },
                        { key: "interview", label: "Interview Prep", icon: BookOpen },
                      ].map((tab) => {
                        const TabIcon = tab.icon;
                        return (
                          <button
                            key={tab.key}
                            onClick={() => setViewTab(tab.key as any)}
                            className={`px-4 py-2.5 text-xs font-medium flex items-center gap-1.5 border-b-2 transition-colors ${
                              viewTab === tab.key
                                ? "border-indigo-500 text-indigo-400"
                                : "border-transparent text-zinc-500 hover:text-zinc-300"
                            }`}
                          >
                            <TabIcon className="w-3.5 h-3.5" />
                            {tab.label}
                          </button>
                        );
                      })}
                    </div>

                    {/* Tab Content */}
                    <div className="flex-1 overflow-hidden">
                      {/* Code Explorer Tab */}
                      {viewTab === "code" && (
                        <div className="flex h-full" style={{ minHeight: "45vh" }}>
                          {/* File Tree */}
                          <div className="w-56 border-r border-zinc-800 p-3 overflow-y-auto bg-zinc-950/40 shrink-0">
                            <div className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                              <FolderTree className="w-3 h-3" />
                              Files ({selectedProject.files.length})
                            </div>
                            {Object.entries(fileTree).map(([dir, files]) => (
                              <div key={dir} className="mb-2">
                                {dir !== "." && (
                                  <div className="text-[10px] text-zinc-500 font-medium mb-1 flex items-center gap-1">
                                    <ChevronDown className="w-3 h-3" />
                                    {dir}/
                                  </div>
                                )}
                                {files.map((file) => {
                                  const fileName = file.file_path.split("/").pop();
                                  const isActive = file.id === activeFileId;
                                  return (
                                    <button
                                      key={file.id}
                                      onClick={() => selectFile(file)}
                                      className={`w-full text-left px-2 py-1.5 rounded-lg text-xs flex items-center gap-2 transition-colors ${
                                        isActive
                                          ? "bg-indigo-600/15 text-indigo-300 border border-indigo-500/25"
                                          : "text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800/50"
                                      }`}
                                      style={{ paddingLeft: dir !== "." ? "1.25rem" : undefined }}
                                    >
                                      <FileCode2 className={`w-3 h-3 shrink-0 ${langColor(file.language)}`} />
                                      <span className="truncate">{fileName}</span>
                                      {file.is_entrypoint && (
                                        <Zap className="w-2.5 h-2.5 text-amber-400 shrink-0" />
                                      )}
                                    </button>
                                  );
                                })}
                              </div>
                            ))}
                          </div>

                          {/* Code Viewer / Editor */}
                          <div className="flex-1 flex flex-col overflow-hidden">
                            {activeFile ? (
                              <>
                                <div className="flex items-center justify-between px-4 py-2 border-b border-zinc-800 bg-zinc-950/30">
                                  <div className="flex items-center gap-2">
                                    <FileCode2 className={`w-3.5 h-3.5 ${langColor(activeFile.language)}`} />
                                    <span className="text-xs text-zinc-300 font-medium">{activeFile.file_path}</span>
                                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-500">{activeFile.language}</span>
                                    {activeFile.is_entrypoint && (
                                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">entry</span>
                                    )}
                                  </div>
                                  <div className="flex items-center gap-2">
                                    <button
                                      onClick={() => copyToClipboard(editedContent)}
                                      className="text-zinc-500 hover:text-zinc-300 p-1"
                                      title="Copy to clipboard"
                                    >
                                      <ClipboardCopy className="w-3.5 h-3.5" />
                                    </button>
                                    <button
                                      onClick={handleSaveFile}
                                      disabled={saving || editedContent === activeFile.content}
                                      className="px-3 py-1 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-30 disabled:cursor-not-allowed text-white rounded-lg text-[11px] font-semibold transition-colors"
                                    >
                                      {saving ? "Saving..." : "Save"}
                                    </button>
                                  </div>
                                </div>
                                <textarea
                                  value={editedContent}
                                  onChange={(e) => setEditedContent(e.target.value)}
                                  className="flex-1 w-full bg-[#0a0a0c] text-zinc-200 text-xs font-mono p-4 outline-none resize-none leading-relaxed"
                                  spellCheck={false}
                                />
                              </>
                            ) : (
                              <div className="flex-1 flex items-center justify-center text-zinc-600 text-xs">
                                Select a file from the tree to view its content.
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Hardware & Wiring Tab (IoT) */}
                      {viewTab === "hardware" && selectedProject.is_iot && (
                        <div className="p-6 space-y-6 overflow-y-auto" style={{ maxHeight: "55vh" }}>
                          {/* Components */}
                          <div>
                            <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                              <CircuitBoard className="w-3.5 h-3.5 text-emerald-400" />
                              Hardware Components
                            </h4>
                            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                              {selectedProject.hardware_components.map((hw, i) => (
                                <div key={i} className="p-3.5 rounded-xl bg-zinc-900/60 border border-zinc-800/60">
                                  <span className="text-xs font-semibold text-white block">{hw.component}</span>
                                  <span className="text-[10px] text-zinc-400 block mt-0.5">Qty: {hw.quantity} — {hw.role}</span>
                                </div>
                              ))}
                            </div>
                          </div>

                          {/* Wiring Table */}
                          {selectedProject.wiring_table.length > 0 && (
                            <div>
                              <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3">
                                Wiring Connections
                              </h4>
                              <div className="overflow-x-auto">
                                <table className="w-full text-xs">
                                  <thead>
                                    <tr className="border-b border-zinc-800">
                                      <th className="text-left py-2 px-3 text-zinc-500 font-medium">From</th>
                                      <th className="text-left py-2 px-3 text-zinc-500 font-medium">To</th>
                                      <th className="text-left py-2 px-3 text-zinc-500 font-medium">Type</th>
                                    </tr>
                                  </thead>
                                  <tbody>
                                    {selectedProject.wiring_table.map((w, i) => (
                                      <tr key={i} className="border-b border-zinc-800/50">
                                        <td className="py-2 px-3 text-emerald-300 font-mono">{w.from}</td>
                                        <td className="py-2 px-3 text-indigo-300 font-mono">{w.to}</td>
                                        <td className="py-2 px-3 text-zinc-400">{w.type}</td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            </div>
                          )}

                          {/* Circuit Diagram */}
                          {selectedProject.circuit_diagram_ascii && (
                            <div>
                              <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3">
                                Circuit Diagram
                              </h4>
                              <pre className="p-4 rounded-xl bg-zinc-900/80 border border-zinc-800/60 text-xs font-mono text-emerald-300 overflow-x-auto whitespace-pre">
                                {selectedProject.circuit_diagram_ascii}
                              </pre>
                            </div>
                          )}

                          {/* Simulation Notes */}
                          {selectedProject.simulation_notes && (
                            <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs text-indigo-200">
                              <span className="font-semibold block mb-1">Simulation Notes</span>
                              {selectedProject.simulation_notes}
                            </div>
                          )}
                        </div>
                      )}

                      {/* Resume Bullets Tab */}
                      {viewTab === "resume" && (
                        <div className="p-6 space-y-5 overflow-y-auto" style={{ maxHeight: "55vh" }}>
                          <div>
                            <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                              <FileText className="w-3.5 h-3.5 text-indigo-400" />
                              Resume-Ready Bullet Points
                            </h4>
                            <p className="text-[11px] text-zinc-500 mb-3">
                              Copy these directly into your resume. Each bullet is optimized for ATS keyword parsing.
                            </p>
                            <div className="space-y-2">
                              {selectedProject.resume_bullets.map((bullet, i) => (
                                <div
                                  key={i}
                                  className="p-3 rounded-xl bg-zinc-900/60 border border-zinc-800/60 flex items-start justify-between gap-3"
                                >
                                  <span className="text-xs text-zinc-200 leading-relaxed">• {bullet}</span>
                                  <button
                                    onClick={() => copyToClipboard(bullet)}
                                    className="text-zinc-500 hover:text-indigo-400 p-1 shrink-0"
                                  >
                                    <ClipboardCopy className="w-3 h-3" />
                                  </button>
                                </div>
                              ))}
                            </div>
                          </div>

                          <div>
                            <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3">
                              Tech Stack
                            </h4>
                            <div className="flex flex-wrap gap-2">
                              {selectedProject.tech_stack.map((t, i) => (
                                <span key={i} className="px-2.5 py-1 rounded-lg bg-zinc-800 text-zinc-200 text-xs border border-zinc-700/50">
                                  {t}
                                </span>
                              ))}
                            </div>
                          </div>

                          <div>
                            <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3">
                              Features
                            </h4>
                            <ul className="space-y-1.5">
                              {selectedProject.features.map((f, i) => (
                                <li key={i} className="text-xs text-zinc-400 flex items-start gap-2">
                                  <CheckCircle2 className="w-3 h-3 text-emerald-400 mt-0.5 shrink-0" />
                                  {f}
                                </li>
                              ))}
                            </ul>
                          </div>
                        </div>
                      )}

                      {/* Interview Prep Tab */}
                      {viewTab === "interview" && (
                        <div className="p-6 space-y-5 overflow-y-auto" style={{ maxHeight: "55vh" }}>
                          <div>
                            <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                              <BookOpen className="w-3.5 h-3.5 text-purple-400" />
                              Interview Talking Points
                            </h4>
                            <div className="space-y-2">
                              {selectedProject.interview_talking_points.map((tp, i) => (
                                <div key={i} className="p-3 rounded-xl bg-purple-500/5 border border-purple-500/15 text-xs text-purple-200">
                                  {tp}
                                </div>
                              ))}
                            </div>
                          </div>

                          {selectedProject.interview_qa.length > 0 && (
                            <div>
                              <h4 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider mb-3">
                                Probable Q&amp;A
                              </h4>
                              <div className="space-y-3">
                                {selectedProject.interview_qa.map((qa, i) => (
                                  <div key={i} className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/60 space-y-2">
                                    <p className="text-xs text-white font-semibold">Q: {qa.question}</p>
                                    <p className="text-xs text-zinc-400 leading-relaxed">A: {qa.answer}</p>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Validation Result Footer */}
                    {validationResult && (
                      <div className="border-t border-zinc-800 p-4 space-y-2 bg-zinc-950/50">
                        <div className="flex items-center gap-2 text-xs font-semibold">
                          {validationResult.status === "VALIDATED" ? (
                            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                          ) : validationResult.status === "WARNING" ? (
                            <AlertTriangle className="w-4 h-4 text-amber-400" />
                          ) : (
                            <AlertCircle className="w-4 h-4 text-rose-400" />
                          )}
                          <span className="text-white">Validation: {validationResult.status}</span>
                          <span className="text-zinc-500 font-normal">
                            | Structure: {validationResult.structure_valid ? "✓" : "✗"}
                            | Imports: {validationResult.imports_valid ? "✓" : "✗"}
                            | Deps: {validationResult.dependencies_valid ? "✓" : "✗"}
                            | Config: {validationResult.configuration_valid ? "✓" : "✗"}
                            | Secrets: {validationResult.secrets_detected}
                          </span>
                        </div>
                        {validationResult.errors.length > 0 && (
                          <div className="space-y-1">
                            {validationResult.errors.map((e, i) => (
                              <p key={i} className="text-[11px] text-rose-400">✗ {e}</p>
                            ))}
                          </div>
                        )}
                        {validationResult.warnings.length > 0 && (
                          <div className="space-y-1">
                            {validationResult.warnings.map((w, i) => (
                              <p key={i} className="text-[11px] text-amber-400">⚠ {w}</p>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="rounded-2xl bg-[#0e0e12] border border-dashed border-zinc-800 flex items-center justify-center" style={{ minHeight: "60vh" }}>
                    <div className="text-center space-y-3">
                      <Cpu className="w-12 h-12 mx-auto text-zinc-700" />
                      <p className="text-sm text-zinc-500">Select a project or generate a new one</p>
                      <button
                        onClick={() => setShowGenerator(true)}
                        className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold inline-flex items-center gap-2 transition-all"
                      >
                        <Sparkles className="w-4 h-4" />
                        Generate Your First Project
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </main>
        </div>
      </div>

      {/* ─── Generator Modal ─── */}
      {showGenerator && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="w-full max-w-xl bg-[#0e0e12] border border-zinc-800 rounded-2xl shadow-2xl overflow-hidden">
            <div className="p-5 border-b border-zinc-800 flex items-center justify-between">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-400" />
                AI Project Generator
              </h3>
              <button onClick={() => setShowGenerator(false)} className="text-zinc-500 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleGenerate} className="p-5 space-y-4">
              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1">Project Title *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Real-Time Sensor Dashboard"
                  value={genTitle}
                  onChange={(e) => setGenTitle(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1">Description *</label>
                <textarea
                  rows={3}
                  required
                  placeholder="Describe the project's purpose, users, and core functionality..."
                  value={genDesc}
                  onChange={(e) => setGenDesc(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl p-3 outline-none"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1">Category</label>
                  <select
                    value={genCategory}
                    onChange={(e) => setGenCategory(e.target.value)}
                    className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3 py-2.5 outline-none"
                  >
                    {CATEGORY_OPTIONS.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-zinc-300 mb-1">Difficulty</label>
                  <select
                    value={genDifficulty}
                    onChange={(e) => setGenDifficulty(e.target.value)}
                    className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3 py-2.5 outline-none"
                  >
                    {DIFFICULTY_OPTIONS.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1">Target Skills (comma-separated)</label>
                <input
                  type="text"
                  placeholder="Python, FastAPI, Docker, React"
                  value={genSkills}
                  onChange={(e) => setGenSkills(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                />
              </div>
              <div className="flex items-center gap-4">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={genIsIot}
                    onChange={(e) => setGenIsIot(e.target.checked)}
                    className="accent-indigo-500 w-3.5 h-3.5"
                  />
                  <span className="text-xs text-zinc-300">Embedded / IoT Project</span>
                </label>
                {genIsIot && (
                  <input
                    type="text"
                    placeholder="Hardware target (ESP32, Arduino...)"
                    value={genHardware}
                    onChange={(e) => setGenHardware(e.target.value)}
                    className="flex-1 bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2 outline-none"
                  />
                )}
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowGenerator(false)}
                  className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded-xl text-xs font-medium transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={generating}
                  className="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-2 transition-all shadow-md shadow-indigo-600/20"
                >
                  {generating ? (
                    <>
                      <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      <span>Generating Architecture &amp; Code...</span>
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4" />
                      <span>Generate Full Project</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ─── Library Modal ─── */}
      {showLibrary && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="w-full max-w-3xl bg-[#0e0e12] border border-zinc-800 rounded-2xl shadow-2xl overflow-hidden max-h-[85vh] flex flex-col">
            <div className="p-5 border-b border-zinc-800 flex items-center justify-between shrink-0">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-indigo-400" />
                Project Library — Curated Templates
              </h3>
              <button onClick={() => setShowLibrary(false)} className="text-zinc-500 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Filter */}
            <div className="px-5 py-3 border-b border-zinc-800/60 shrink-0">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Filter by name, category, or tech..."
                  value={libFilter}
                  onChange={(e) => setLibFilter(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl pl-9 pr-3 py-2 outline-none"
                />
              </div>
            </div>

            {/* Grid */}
            <div className="flex-1 overflow-y-auto p-5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {library
                  .filter((item) => {
                    if (!libFilter) return true;
                    const q = libFilter.toLowerCase();
                    return (
                      item.title.toLowerCase().includes(q) ||
                      item.category.toLowerCase().includes(q) ||
                      item.tech_stack.some((t) => t.toLowerCase().includes(q))
                    );
                  })
                  .map((item) => (
                    <div
                      key={item.id}
                      className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/60 hover:border-zinc-700 transition-colors flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-xs font-semibold text-white">{item.title}</span>
                          {item.is_iot && <CircuitBoard className="w-3.5 h-3.5 text-emerald-400" />}
                        </div>
                        <div className="flex items-center gap-2 mb-2">
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400">{item.category}</span>
                          <span className="text-[10px] text-zinc-500">{item.difficulty}</span>
                          <span className="text-[10px] text-zinc-600">~{item.estimated_hours}h</span>
                        </div>
                        <p className="text-[11px] text-zinc-400 leading-relaxed mb-2 line-clamp-2">{item.description}</p>
                        <div className="flex flex-wrap gap-1">
                          {item.tech_stack.slice(0, 4).map((t, i) => (
                            <span key={i} className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800/80 text-zinc-400 border border-zinc-700/40">
                              {t}
                            </span>
                          ))}
                        </div>
                      </div>
                      <button
                        onClick={() => handleGenerateFromLibrary(item)}
                        className="mt-3 w-full px-3 py-1.5 bg-indigo-600/15 hover:bg-indigo-600/25 text-indigo-400 border border-indigo-500/20 rounded-lg text-[11px] font-semibold transition-colors flex items-center justify-center gap-1.5"
                      >
                        <Sparkles className="w-3 h-3" />
                        Use Template
                      </button>
                    </div>
                  ))}
              </div>
              {library.length === 0 && (
                <div className="text-center text-zinc-500 text-xs py-12">
                  Loading project library...
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </ProtectedRoute>
  );
}
