"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import { 
  User, 
  Briefcase, 
  GraduationCap, 
  Wrench, 
  Save, 
  Plus, 
  Trash2, 
  Sparkles, 
  AlertCircle,
  CheckCircle2,
  ExternalLink
} from "lucide-react";

interface SkillItem {
  id: number;
  skill_id: number;
  skill_name: string;
  category: string;
  proficiency_level: string;
  years_of_experience: number;
}

interface EducationItem {
  id: number;
  institution: string;
  degree: string;
  field_of_study?: string;
  start_date?: string;
  end_date?: string;
}

interface ExperienceItem {
  id: number;
  company: string;
  role: string;
  start_date?: string;
  end_date?: string;
  description?: string;
}

interface ProfileData {
  id: number;
  headline?: string;
  current_role?: string;
  target_role?: string;
  phone?: string;
  location?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  bio?: string;
  years_of_experience: number;
  career_readiness_score: number;
  ats_readiness_score: number;
  interview_readiness_score: number;
  skills: SkillItem[];
  educations: EducationItem[];
  experiences: ExperienceItem[];
}

export default function ProfilePage() {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ text: string; type: "success" | "error" } | null>(null);

  // New skill form state
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillCategory, setNewSkillCategory] = useState("Backend");
  const [newSkillLevel, setNewSkillLevel] = useState("Intermediate");

  // New education form state
  const [newInst, setNewInst] = useState("");
  const [newDegree, setNewDegree] = useState("");

  // New experience form state
  const [newCompany, setNewCompany] = useState("");
  const [newRole, setNewRole] = useState("");
  const [newExpDesc, setNewExpDesc] = useState("");

  useEffect(() => {
    loadProfile();
  }, []);

  const loadProfile = async () => {
    try {
      setLoading(true);
      const res = await fetchApi<ProfileData>("/profiles/me");
      setProfile(res);
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to load profile.", type: "error" });
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSaving(true);
    setMessage(null);

    try {
      const res = await fetchApi<ProfileData>("/profiles/me", {
        method: "PUT",
        body: JSON.stringify({
          headline: profile.headline,
          current_role: profile.current_role,
          target_role: profile.target_role,
          phone: profile.phone,
          location: profile.location,
          linkedin_url: profile.linkedin_url,
          github_url: profile.github_url,
          portfolio_url: profile.portfolio_url,
          bio: profile.bio,
          years_of_experience: profile.years_of_experience,
        }),
      });
      setProfile(res);
      setMessage({ text: "Career profile updated and readiness scores recalculated!", type: "success" });
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to save profile changes.", type: "error" });
    } finally {
      setSaving(false);
    }
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkillName.trim()) return;

    try {
      await fetchApi("/profiles/skills", {
        method: "POST",
        body: JSON.stringify({
          skill_name: newSkillName.trim(),
          category: newSkillCategory,
          proficiency_level: newSkillLevel,
          years_of_experience: 1.0,
        }),
      });
      setNewSkillName("");
      loadProfile();
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to add skill.", type: "error" });
    }
  };

  const handleDeleteSkill = async (id: number) => {
    try {
      await fetchApi(`/profiles/skills/${id}`, { method: "DELETE" });
      loadProfile();
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to remove skill.", type: "error" });
    }
  };

  const handleAddEducation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newInst.trim() || !newDegree.trim()) return;

    try {
      await fetchApi("/profiles/education", {
        method: "POST",
        body: JSON.stringify({
          institution: newInst.trim(),
          degree: newDegree.trim(),
        }),
      });
      setNewInst("");
      setNewDegree("");
      loadProfile();
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to add education.", type: "error" });
    }
  };

  const handleDeleteEducation = async (id: number) => {
    try {
      await fetchApi(`/profiles/education/${id}`, { method: "DELETE" });
      loadProfile();
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to remove education.", type: "error" });
    }
  };

  const handleAddExperience = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCompany.trim() || !newRole.trim()) return;

    try {
      await fetchApi("/profiles/experience", {
        method: "POST",
        body: JSON.stringify({
          company: newCompany.trim(),
          role: newRole.trim(),
          description: newExpDesc.trim(),
        }),
      });
      setNewCompany("");
      setNewRole("");
      setNewExpDesc("");
      loadProfile();
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to add experience.", type: "error" });
    }
  };

  const handleDeleteExperience = async (id: number) => {
    try {
      await fetchApi(`/profiles/experience/${id}`, { method: "DELETE" });
      loadProfile();
    } catch (err: any) {
      setMessage({ text: err.message || "Failed to remove experience.", type: "error" });
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />

        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="Career Profile & Skill Matrix" />

          <main className="flex-1 p-8 max-w-6xl w-full mx-auto space-y-8">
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

            {loading ? (
              <div className="h-64 bg-zinc-900/40 rounded-2xl animate-pulse border border-zinc-800"></div>
            ) : profile ? (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Left 2 Cols: Main Details Form */}
                <div className="lg:col-span-2 space-y-6">
                  <form onSubmit={handleUpdateProfile} className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-4">
                    <div className="flex items-center justify-between pb-4 border-b border-zinc-800">
                      <div>
                        <h3 className="text-base font-semibold text-white">General Information</h3>
                        <p className="text-xs text-zinc-400">Target role and contact links used for ATS matching</p>
                      </div>
                      <button
                        type="submit"
                        disabled={saving}
                        className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-all shadow-md shadow-indigo-600/20"
                      >
                        <Save className="w-3.5 h-3.5" />
                        <span>{saving ? "Saving..." : "Save Profile"}</span>
                      </button>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">Professional Headline</label>
                        <input
                          type="text"
                          value={profile.headline || ""}
                          onChange={(e) => setProfile({ ...profile, headline: e.target.value })}
                          placeholder="e.g. Full Stack Cloud & AI Engineer"
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">Target Engineering Role</label>
                        <input
                          type="text"
                          value={profile.target_role || ""}
                          onChange={(e) => setProfile({ ...profile, target_role: e.target.value })}
                          placeholder="e.g. Senior Backend / Platform Engineer"
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">Years Experience</label>
                        <input
                          type="number"
                          step="0.5"
                          value={profile.years_of_experience || 0}
                          onChange={(e) => setProfile({ ...profile, years_of_experience: parseFloat(e.target.value) || 0 })}
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">Phone Number</label>
                        <input
                          type="text"
                          value={profile.phone || ""}
                          onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                          placeholder="+1-555-0100"
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">Location</label>
                        <input
                          type="text"
                          value={profile.location || ""}
                          onChange={(e) => setProfile({ ...profile, location: e.target.value })}
                          placeholder="San Francisco, CA"
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">LinkedIn URL</label>
                        <input
                          type="url"
                          value={profile.linkedin_url || ""}
                          onChange={(e) => setProfile({ ...profile, linkedin_url: e.target.value })}
                          placeholder="https://linkedin.com/in/..."
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">GitHub URL</label>
                        <input
                          type="url"
                          value={profile.github_url || ""}
                          onChange={(e) => setProfile({ ...profile, github_url: e.target.value })}
                          placeholder="https://github.com/..."
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-zinc-300 mb-1">Portfolio URL</label>
                        <input
                          type="url"
                          value={profile.portfolio_url || ""}
                          onChange={(e) => setProfile({ ...profile, portfolio_url: e.target.value })}
                          placeholder="https://myportfolio.dev"
                          className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl px-3.5 py-2.5 outline-none"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-zinc-300 mb-1">Professional Bio / Executive Summary</label>
                      <textarea
                        rows={4}
                        value={profile.bio || ""}
                        onChange={(e) => setProfile({ ...profile, bio: e.target.value })}
                        placeholder="Proven software engineer specializing in high-throughput cloud architectures and generative AI workflows..."
                        className="w-full bg-zinc-900 border border-zinc-800 focus:border-indigo-500 text-zinc-200 text-xs rounded-xl p-3 outline-none"
                      />
                    </div>
                  </form>

                  {/* Experience Section */}
                  <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-4">
                    <h3 className="text-base font-semibold text-white flex items-center gap-2">
                      <Briefcase className="w-4 h-4 text-indigo-400" />
                      Work Experience
                    </h3>

                    {profile.experiences.length > 0 && (
                      <div className="space-y-3">
                        {profile.experiences.map((exp) => (
                          <div key={exp.id} className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/60 flex items-start justify-between">
                            <div>
                              <h4 className="text-sm font-semibold text-white">{exp.role}</h4>
                              <span className="text-xs text-indigo-400">{exp.company}</span>
                              {exp.description && <p className="text-xs text-zinc-400 mt-1">{exp.description}</p>}
                            </div>
                            <button
                              onClick={() => handleDeleteExperience(exp.id)}
                              className="text-zinc-500 hover:text-rose-400 p-1"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}

                    <form onSubmit={handleAddExperience} className="pt-2 border-t border-zinc-800 grid grid-cols-1 sm:grid-cols-3 gap-2">
                      <input
                        type="text"
                        placeholder="Company"
                        value={newCompany}
                        onChange={(e) => setNewCompany(e.target.value)}
                        className="bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-lg px-3 py-2 outline-none"
                      />
                      <input
                        type="text"
                        placeholder="Role / Title"
                        value={newRole}
                        onChange={(e) => setNewRole(e.target.value)}
                        className="bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-lg px-3 py-2 outline-none"
                      />
                      <button
                        type="submit"
                        className="bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-300 border border-indigo-500/30 text-xs font-medium py-2 rounded-lg flex items-center justify-center gap-1.5"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        Add Experience
                      </button>
                    </form>
                  </div>

                  {/* Education Section */}
                  <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-4">
                    <h3 className="text-base font-semibold text-white flex items-center gap-2">
                      <GraduationCap className="w-4 h-4 text-emerald-400" />
                      Education
                    </h3>

                    {profile.educations.length > 0 && (
                      <div className="space-y-3">
                        {profile.educations.map((edu) => (
                          <div key={edu.id} className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/60 flex items-start justify-between">
                            <div>
                              <h4 className="text-sm font-semibold text-white">{edu.degree}</h4>
                              <span className="text-xs text-zinc-400">{edu.institution}</span>
                            </div>
                            <button
                              onClick={() => handleDeleteEducation(edu.id)}
                              className="text-zinc-500 hover:text-rose-400 p-1"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}

                    <form onSubmit={handleAddEducation} className="pt-2 border-t border-zinc-800 grid grid-cols-1 sm:grid-cols-3 gap-2">
                      <input
                        type="text"
                        placeholder="Institution"
                        value={newInst}
                        onChange={(e) => setNewInst(e.target.value)}
                        className="bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-lg px-3 py-2 outline-none"
                      />
                      <input
                        type="text"
                        placeholder="Degree / Major"
                        value={newDegree}
                        onChange={(e) => setNewDegree(e.target.value)}
                        className="bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-lg px-3 py-2 outline-none"
                      />
                      <button
                        type="submit"
                        className="bg-emerald-600/30 hover:bg-emerald-600/50 text-emerald-300 border border-emerald-500/30 text-xs font-medium py-2 rounded-lg flex items-center justify-center gap-1.5"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        Add Education
                      </button>
                    </form>
                  </div>
                </div>

                {/* Right Col: Skills Matrix & Readiness Breakdown */}
                <div className="space-y-6">
                  {/* Readiness Metrics Card */}
                  <div className="p-6 rounded-2xl bg-gradient-to-b from-[#12121a] to-[#0e0e12] border border-zinc-800/80 space-y-4">
                    <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-indigo-400" />
                      Dynamic Readiness Index
                    </h3>

                    <div className="space-y-3">
                      <div>
                        <div className="flex justify-between text-xs text-zinc-400 mb-1">
                          <span>Overall Career Readiness</span>
                          <span className="font-bold text-indigo-400">{profile.career_readiness_score}%</span>
                        </div>
                        <div className="w-full bg-zinc-800 h-1.5 rounded-full overflow-hidden">
                          <div className="bg-indigo-500 h-1.5 rounded-full" style={{ width: `${profile.career_readiness_score}%` }}></div>
                        </div>
                      </div>

                      <div>
                        <div className="flex justify-between text-xs text-zinc-400 mb-1">
                          <span>ATS Parsing Readiness</span>
                          <span className="font-bold text-emerald-400">{profile.ats_readiness_score}%</span>
                        </div>
                        <div className="w-full bg-zinc-800 h-1.5 rounded-full overflow-hidden">
                          <div className="bg-emerald-500 h-1.5 rounded-full" style={{ width: `${profile.ats_readiness_score}%` }}></div>
                        </div>
                      </div>

                      <div>
                        <div className="flex justify-between text-xs text-zinc-400 mb-1">
                          <span>Interview Readiness</span>
                          <span className="font-bold text-purple-400">{profile.interview_readiness_score}%</span>
                        </div>
                        <div className="w-full bg-zinc-800 h-1.5 rounded-full overflow-hidden">
                          <div className="bg-purple-500 h-1.5 rounded-full" style={{ width: `${profile.interview_readiness_score}%` }}></div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Skills Section */}
                  <div className="p-6 rounded-2xl bg-[#0e0e12] border border-zinc-800/80 space-y-4">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                        <Wrench className="w-4 h-4 text-indigo-400" />
                        Skills Matrix ({profile.skills.length})
                      </h3>
                    </div>

                    <form onSubmit={handleAddSkill} className="space-y-2">
                      <input
                        type="text"
                        placeholder="Skill Name (e.g. Docker, Python)"
                        value={newSkillName}
                        onChange={(e) => setNewSkillName(e.target.value)}
                        className="w-full bg-zinc-900 border border-zinc-800 text-zinc-200 text-xs rounded-lg px-3 py-2 outline-none"
                      />
                      <div className="grid grid-cols-2 gap-2">
                        <select
                          value={newSkillCategory}
                          onChange={(e) => setNewSkillCategory(e.target.value)}
                          className="bg-zinc-900 border border-zinc-800 text-zinc-300 text-xs rounded-lg px-2.5 py-2 outline-none"
                        >
                          <option value="Backend">Backend</option>
                          <option value="Frontend">Frontend</option>
                          <option value="AI/ML">AI / ML</option>
                          <option value="Cloud">Cloud / DevOps</option>
                          <option value="Database">Database</option>
                          <option value="IoT">IoT / Embedded</option>
                        </select>
                        <select
                          value={newSkillLevel}
                          onChange={(e) => setNewSkillLevel(e.target.value)}
                          className="bg-zinc-900 border border-zinc-800 text-zinc-300 text-xs rounded-lg px-2.5 py-2 outline-none"
                        >
                          <option value="Beginner">Beginner</option>
                          <option value="Intermediate">Intermediate</option>
                          <option value="Advanced">Advanced</option>
                          <option value="Expert">Expert</option>
                        </select>
                      </div>
                      <button
                        type="submit"
                        className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold py-2 rounded-lg flex items-center justify-center gap-1.5 transition-all shadow-md shadow-indigo-600/20"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        Add Skill
                      </button>
                    </form>

                    <div className="pt-2 flex flex-wrap gap-2">
                      {profile.skills.length === 0 ? (
                        <p className="text-xs text-zinc-500">No skills added yet.</p>
                      ) : (
                        profile.skills.map((s) => (
                          <div
                            key={s.id}
                            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-200"
                          >
                            <span>{s.skill_name}</span>
                            <span className="text-[10px] text-zinc-500">({s.proficiency_level})</span>
                            <button
                              onClick={() => handleDeleteSkill(s.id)}
                              className="text-zinc-500 hover:text-rose-400 ml-1"
                            >
                              &times;
                            </button>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ) : null}
          </main>
        </div>
      </div>
    </ProtectedRoute>
  );
}
