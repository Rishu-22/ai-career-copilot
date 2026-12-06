"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import {
  Bot,
  Play,
  CheckCircle2,
  AlertCircle,
  Send,
  Trash2,
  Award,
  Sparkles,
} from "lucide-react";

interface InterviewQuestion {
  id: number;
  question_text: string;
  category: string;
  difficulty: string;
  suggested_answer?: string;
  user_answer?: string;
  ai_evaluation?: string;
  score: number;
}

interface InterviewResult {
  overall_score: number;
  technical_depth_score: number;
  communication_score: number;
  problem_solving_score: number;
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
}

interface InterviewSession {
  id: number;
  role_title: string;
  interview_type: string;
  difficulty: string;
  status: string;
  score: number;
  feedback_summary?: string;
  created_at: string;
  questions: InterviewQuestion[];
  result?: InterviewResult;
}

export default function InterviewsPage() {
  const [sessions, setSessions] = useState<InterviewSession[]>([]);
  const [selected, setSelected] = useState<InterviewSession | null>(null);
  const [roleTitle, setRoleTitle] = useState("Full-Stack Engineer");
  const [interviewType, setInterviewType] = useState("Technical");
  const [difficulty, setDifficulty] = useState("Medium");
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [loading, setLoading] = useState(false);
  const [submittingId, setSubmittingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = async () => {
    try {
      const data = await fetchApi<InterviewSession[]>("/interviews");
      setSessions(data);
      if (data.length > 0 && !selected) {
        const detail = await fetchApi<InterviewSession>(`/interviews/${data[0].id}`);
        setSelected(detail);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load interviews.");
    }
  };

  useEffect(() => {
    loadSessions();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const created = await fetchApi<InterviewSession>("/interviews", {
        method: "POST",
        body: JSON.stringify({
          role_title: roleTitle,
          interview_type: interviewType,
          difficulty,
          num_questions: 3,
        }),
      });
      setSelected(created);
      await loadSessions();
    } catch (err: any) {
      setError(err.message || "Failed to start mock interview.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectSession = async (id: number) => {
    try {
      const detail = await fetchApi<InterviewSession>(`/interviews/${id}`);
      setSelected(detail);
    } catch (err: any) {
      setError(err.message || "Failed to load session.");
    }
  };

  const handleSubmitAnswer = async (questionId: number) => {
    if (!selected) return;
    const text = (answers[questionId] || "").trim();
    if (text.length < 5) {
      setError("Please enter at least 5 characters for your answer.");
      return;
    }
    setSubmittingId(questionId);
    setError(null);
    try {
      await fetchApi(`/interviews/${selected.id}/questions/${questionId}/answer`, {
        method: "POST",
        body: JSON.stringify({ user_answer: text, time_spent_seconds: 90 }),
      });
      const updated = await fetchApi<InterviewSession>(`/interviews/${selected.id}`);
      setSelected(updated);
    } catch (err: any) {
      setError(err.message || "Failed to evaluate answer.");
    } finally {
      setSubmittingId(null);
    }
  };

  const handleComplete = async () => {
    if (!selected) return;
    setLoading(true);
    setError(null);
    try {
      const updated = await fetchApi<InterviewSession>(`/interviews/${selected.id}/complete`, {
        method: "POST",
      });
      setSelected(updated);
      await loadSessions();
    } catch (err: any) {
      setError(err.message || "Failed to complete interview.");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await fetchApi(`/interviews/${id}`, { method: "DELETE" });
      if (selected?.id === id) setSelected(null);
      await loadSessions();
    } catch (err: any) {
      setError(err.message || "Failed to delete session.");
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />
        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="AI Mock Interviews & Question Bank" />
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

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              {/* Left: Start Session & History */}
              <div className="space-y-6">
                <form onSubmit={handleCreate} className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-4">
                  <div className="flex items-center gap-2.5">
                    <Bot className="w-5 h-5 text-indigo-400" />
                    <h2 className="text-sm font-semibold text-white">New Mock Interview</h2>
                  </div>

                  <div>
                    <label className="block text-xs text-zinc-400 mb-1.5">Target Role</label>
                    <input
                      type="text"
                      required
                      value={roleTitle}
                      onChange={(e) => setRoleTitle(e.target.value)}
                      className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1.5">Type</label>
                      <select
                        value={interviewType}
                        onChange={(e) => setInterviewType(e.target.value)}
                        className="w-full px-3 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                      >
                        <option value="Technical">Technical</option>
                        <option value="System Design">System Design</option>
                        <option value="Behavioral">Behavioral</option>
                        <option value="HR">HR</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1.5">Difficulty</label>
                      <select
                        value={difficulty}
                        onChange={(e) => setDifficulty(e.target.value)}
                        className="w-full px-3 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                      >
                        <option value="Easy">Easy</option>
                        <option value="Medium">Medium</option>
                        <option value="Hard">Hard</option>
                      </select>
                    </div>
                  </div>

                  <button
                    type="submit"
                    disabled={loading}
                    className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-medium flex items-center justify-center gap-2 transition-colors"
                  >
                    <Play className="w-3.5 h-3.5" />
                    {loading ? "Starting..." : "Start Mock Session"}
                  </button>
                </form>

                <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                    Past Sessions ({sessions.length})
                  </h3>
                  {sessions.length === 0 ? (
                    <p className="text-xs text-zinc-500">No mock interviews yet. Start one above.</p>
                  ) : (
                    <div className="space-y-2">
                      {sessions.map((s) => (
                        <div
                          key={s.id}
                          onClick={() => handleSelectSession(s.id)}
                          className={`p-3 rounded-xl border cursor-pointer flex items-center justify-between transition-colors ${
                            selected?.id === s.id
                              ? "bg-indigo-600/10 border-indigo-500/40"
                              : "bg-[#141418] border-zinc-800 hover:border-zinc-700"
                          }`}
                        >
                          <div>
                            <p className="text-xs font-medium text-white">{s.role_title}</p>
                            <p className="text-[11px] text-zinc-400">
                              {s.interview_type} · {s.difficulty} · {s.status}
                            </p>
                          </div>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDelete(s.id);
                            }}
                            className="text-zinc-500 hover:text-rose-400 p-1"
                            title="Delete session"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Right: Active Session Questions & Scorecard */}
              <div className="lg:col-span-2 space-y-6">
                {!selected ? (
                  <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-12 text-center">
                    <Sparkles className="w-8 h-8 text-indigo-400 mx-auto mb-3" />
                    <h3 className="text-sm font-semibold text-white">Ready to Practice</h3>
                    <p className="text-xs text-zinc-400 mt-1">
                      Start a mock interview on the left to answer AI-generated questions and get rubric feedback.
                    </p>
                  </div>
                ) : (
                  <>
                    <div className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 flex items-center justify-between">
                      <div>
                        <h2 className="text-base font-semibold text-white">{selected.role_title}</h2>
                        <p className="text-xs text-zinc-400 mt-0.5">
                          {selected.interview_type} · {selected.difficulty} · Status:{" "}
                          <span className="text-indigo-400 font-medium">{selected.status}</span>
                        </p>
                      </div>
                      {selected.status !== "completed" && (
                        <button
                          onClick={handleComplete}
                          disabled={loading}
                          className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl text-xs font-medium flex items-center gap-2"
                        >
                          <CheckCircle2 className="w-4 h-4" />
                          Finish & Score
                        </button>
                      )}
                    </div>

                    {selected.result && (
                      <div className="bg-[#0e0e11] border border-emerald-500/30 rounded-2xl p-6 space-y-4">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <Award className="w-5 h-5 text-emerald-400" />
                            <h3 className="text-sm font-semibold text-white">Interview Scorecard</h3>
                          </div>
                          <span className="text-lg font-bold text-emerald-400">
                            {Math.round(selected.result.overall_score)}%
                          </span>
                        </div>
                        <div className="grid grid-cols-3 gap-3 text-center">
                          <div className="p-3 bg-[#141418] rounded-xl border border-zinc-800">
                            <p className="text-[11px] text-zinc-400">Technical</p>
                            <p className="text-sm font-semibold text-white">{Math.round(selected.result.technical_depth_score)}%</p>
                          </div>
                          <div className="p-3 bg-[#141418] rounded-xl border border-zinc-800">
                            <p className="text-[11px] text-zinc-400">Communication</p>
                            <p className="text-sm font-semibold text-white">{Math.round(selected.result.communication_score)}%</p>
                          </div>
                          <div className="p-3 bg-[#141418] rounded-xl border border-zinc-800">
                            <p className="text-[11px] text-zinc-400">Problem Solving</p>
                            <p className="text-sm font-semibold text-white">{Math.round(selected.result.problem_solving_score)}%</p>
                          </div>
                        </div>
                      </div>
                    )}

                    <div className="space-y-4">
                      {selected.questions.map((q, idx) => (
                        <div key={q.id} className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-3">
                          <div className="flex items-center justify-between">
                            <span className="text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                              Q{idx + 1} · {q.category}
                            </span>
                            {q.score > 0 && (
                              <span className="text-xs font-semibold text-emerald-400">Score: {Math.round(q.score)}%</span>
                            )}
                          </div>
                          <p className="text-sm font-medium text-white">{q.question_text}</p>

                          {q.user_answer ? (
                            <div className="space-y-2 pt-2 border-t border-zinc-800/80">
                              <p className="text-xs text-zinc-300">
                                <span className="text-zinc-500 font-medium">Your answer:</span> {q.user_answer}
                              </p>
                              {q.ai_evaluation && (
                                <p className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 rounded-xl p-3">
                                  {q.ai_evaluation}
                                </p>
                              )}
                            </div>
                          ) : (
                            <div className="space-y-2 pt-2">
                              <textarea
                                rows={3}
                                value={answers[q.id] || ""}
                                onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })}
                                placeholder="Type your structured answer here..."
                                className="w-full p-3 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-indigo-500"
                              />
                              <button
                                onClick={() => handleSubmitAnswer(q.id)}
                                disabled={submittingId === q.id}
                                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-medium inline-flex items-center gap-2"
                              >
                                <Send className="w-3.5 h-3.5" />
                                {submittingId === q.id ? "Evaluating..." : "Submit Answer"}
                              </button>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </>
                )}
              </div>
            </div>
          </main>
        </div>
      </div>
    </ProtectedRoute>
  );
}
