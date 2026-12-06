"use client";

import { useEffect, useState } from "react";
import ProtectedRoute from "@/components/ProtectedRoute";
import Sidebar from "@/components/Sidebar";
import Navbar from "@/components/Navbar";
import { fetchApi } from "@/lib/api";
import { auth } from "@/lib/auth";
import {
  Settings,
  Heart,
  Shield,
  Download,
  Trash2,
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  Upload,
  Lock,
} from "lucide-react";

interface UserSettings {
  id: number;
  email: string;
  full_name: string;
  is_admin: boolean;
  theme: string;
  email_job_alerts: boolean;
  email_interview_reminders: boolean;
  profile_visibility: string;
}

interface DonationConfig {
  title: string;
  description: string;
  donation_url: string;
  qr_image_url: string;
}

function formatError(err: any, fallback: string): string {
  const msg = err?.message ?? err?.detail ?? fallback;
  if (typeof msg === "string") return msg;
  try {
    return JSON.stringify(msg);
  } catch {
    return fallback;
  }
}

export default function SettingsPage() {
  const [settingsData, setSettingsData] = useState<UserSettings | null>(null);
  const [donation, setDonation] = useState<DonationConfig | null>(null);

  // Admin Donation Editor State
  const [donTitle, setDonTitle] = useState("");
  const [donDesc, setDonDesc] = useState("");
  const [donUrl, setDonUrl] = useState("");
  const [donQrUrl, setDonQrUrl] = useState("");
  const [uploadingQr, setUploadingQr] = useState(false);

  // User Settings State
  const [fullName, setFullName] = useState("");
  const [emailAlerts, setEmailAlerts] = useState(true);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteConfirm, setDeleteConfirm] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      const [s, d] = await Promise.all([
        fetchApi<UserSettings>("/settings"),
        fetchApi<DonationConfig>("/donations/config"),
      ]);
      setSettingsData(s);
      setFullName(s.full_name);
      setEmailAlerts(s.email_job_alerts);

      setDonation(d);
      setDonTitle(d.title);
      setDonDesc(d.description);
      setDonUrl(d.donation_url);
      setDonQrUrl(d.qr_image_url);
    } catch (err: any) {
      setError(formatError(err, "Failed to load settings."));
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSaveDonationConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      const updated = await fetchApi<DonationConfig>("/donations/config", {
        method: "PUT",
        body: JSON.stringify({
          title: donTitle,
          description: donDesc,
          donation_url: donUrl,
          qr_image_url: donQrUrl,
        }),
      });
      setDonation(updated);
      setMessage("Donation QR code and payment link updated.");
    } catch (err: any) {
      setError(formatError(err, "Failed to update donation settings."));
    }
  };

  const handleUploadQrFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingQr(true);
    setMessage(null);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const updated = await fetchApi<DonationConfig>("/donations/upload-qr", {
        method: "POST",
        body: formData,
      });
      setDonation(updated);
      setDonQrUrl(updated.qr_image_url);
      setMessage("Donation QR image uploaded successfully.");
    } catch (err: any) {
      setError(formatError(err, "Failed to upload QR image."));
    } finally {
      setUploadingQr(false);
    }
  };

  const handleSavePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await fetchApi("/settings/preferences", {
        method: "PUT",
        body: JSON.stringify({ full_name: fullName, email_job_alerts: emailAlerts }),
      });
      setMessage("Preferences saved.");
      await loadAll();
    } catch (err: any) {
      setError(formatError(err, "Failed to save preferences."));
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await fetchApi("/settings/password", {
        method: "PUT",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setMessage("Password updated successfully.");
    } catch (err: any) {
      setError(formatError(err, "Failed to change password."));
    }
  };

  const handleExportData = async () => {
    try {
      const data = await fetchApi("/settings/export-data");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "ai-career-copilot-gdpr-export.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(formatError(err, "Failed to export data."));
    }
  };

  const handleDeleteAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await fetchApi("/settings/account", {
        method: "DELETE",
        body: JSON.stringify({ password: deletePassword, confirmation: deleteConfirm }),
      });
      auth.logout();
    } catch (err: any) {
      setError(formatError(err, "Failed to delete account."));
    }
  };

  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-[#09090b] flex">
        <Sidebar />
        <div className="flex-1 ml-64 flex flex-col">
          <Navbar title="Settings, Support & Privacy" />
          <main className="flex-1 p-8 max-w-5xl w-full mx-auto space-y-8">
            {error && (
              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
            {message && (
              <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{message}</span>
              </div>
            )}

            {/* Support / Donation QR Code & Payment Link */}
            <section className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-2.5">
                  <Heart className="w-5 h-5 text-rose-400" />
                  <div>
                    <h2 className="text-sm font-semibold text-white">
                      {donation?.title || "Support AI Career Copilot"}
                    </h2>
                    <p className="text-xs text-zinc-400 mt-0.5">
                      {donation?.description || "100% free to use. Support development via QR code or payment link."}
                    </p>
                  </div>
                </div>
                {donation?.donation_url && (
                  <a
                    href={donation.donation_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-medium inline-flex items-center gap-2 transition-colors"
                  >
                    Donate / Support
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-6 p-4 bg-[#141418] border border-zinc-800 rounded-xl">
                {donation?.qr_image_url ? (
                  <img
                    src={donation.qr_image_url}
                    alt="Donation QR Code"
                    className="w-40 h-40 object-contain rounded-xl bg-white p-2 border border-zinc-700"
                  />
                ) : (
                  <div className="w-40 h-40 rounded-xl bg-[#0e0e11] border border-dashed border-zinc-700 flex items-center justify-center text-center p-3">
                    <p className="text-[11px] text-zinc-500">
                      No QR image configured yet. Admins can upload one below.
                    </p>
                  </div>
                )}
                <div className="space-y-2 text-xs">
                  <p className="text-zinc-300 font-medium">Payment / Donation Link:</p>
                  <p className="text-indigo-400 break-all">{donation?.donation_url || "Not set"}</p>
                  <p className="text-zinc-500">
                    Scan the QR code with any payment app or click the Donate button above.
                  </p>
                </div>
              </div>

              {/* Admin-Only Donation Configuration */}
              {settingsData?.is_admin && (
                <form onSubmit={handleSaveDonationConfig} className="pt-5 border-t border-zinc-800 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
                      Admin: Update Donation QR Code & Link
                    </h3>
                    <span className="text-[11px] text-zinc-400 inline-flex items-center gap-1">
                      <Lock className="w-3 h-3" />
                      User account details remain private
                    </span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">Banner Title</label>
                      <input
                        type="text"
                        required
                        value={donTitle}
                        onChange={(e) => setDonTitle(e.target.value)}
                        className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">Donation Payment URL</label>
                      <input
                        type="url"
                        required
                        value={donUrl}
                        onChange={(e) => setDonUrl(e.target.value)}
                        placeholder="https://buymeacoffee.com/yourname"
                        className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs text-zinc-400 mb-1">Description</label>
                    <input
                      type="text"
                      value={donDesc}
                      onChange={(e) => setDonDesc(e.target.value)}
                      className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white"
                    />
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-end">
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">QR Image URL (or upload a file)</label>
                      <input
                        type="text"
                        value={donQrUrl}
                        onChange={(e) => setDonQrUrl(e.target.value)}
                        placeholder="https://... or upload below"
                        className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white"
                      />
                    </div>
                    <div>
                      <label className="inline-flex items-center gap-2 px-4 py-2 bg-[#141418] hover:bg-zinc-800 border border-zinc-700 rounded-xl text-xs text-white cursor-pointer">
                        <Upload className="w-3.5 h-3.5" />
                        {uploadingQr ? "Uploading..." : "Upload QR Image (.png/.jpg)"}
                        <input
                          type="file"
                          accept=".png,.jpg,.jpeg,.webp,.svg"
                          onChange={handleUploadQrFile}
                          className="hidden"
                        />
                      </label>
                    </div>
                  </div>

                  <button
                    type="submit"
                    className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-medium"
                  >
                    Save Donation Settings
                  </button>
                </form>
              )}
            </section>

            {/* Account Preferences & Password */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <form onSubmit={handleSavePrefs} className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-4">
                <div className="flex items-center gap-2">
                  <Settings className="w-5 h-5 text-indigo-400" />
                  <h2 className="text-sm font-semibold text-white">Account Preferences</h2>
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Email</label>
                  <input
                    type="text"
                    disabled
                    value={settingsData?.email || ""}
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-zinc-500"
                  />
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Full Name</label>
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                  />
                </div>
                <label className="flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={emailAlerts}
                    onChange={(e) => setEmailAlerts(e.target.checked)}
                    className="rounded border-zinc-700"
                  />
                  Receive job alerts & interview reminders
                </label>
                <button type="submit" className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-medium">
                  Save Preferences
                </button>
              </form>

              <form onSubmit={handleChangePassword} className="bg-[#0e0e11] border border-zinc-800 rounded-2xl p-6 space-y-4">
                <div className="flex items-center gap-2">
                  <Shield className="w-5 h-5 text-indigo-400" />
                  <h2 className="text-sm font-semibold text-white">Change Password</h2>
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">Current Password</label>
                  <input
                    type="password"
                    required
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1.5">New Password</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full px-3.5 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-sm text-white"
                  />
                </div>
                <button type="submit" className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-medium">
                  Update Password
                </button>
              </form>
            </div>

            {/* GDPR Export & Account Deletion */}
            <section className="bg-[#0e0e11] border border-rose-500/20 rounded-2xl p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h2 className="text-sm font-semibold text-white">GDPR Data Export & Account Erasure</h2>
                  <p className="text-xs text-zinc-400 mt-0.5">Download all your data as JSON or permanently delete your account.</p>
                </div>
                <button
                  onClick={handleExportData}
                  className="px-4 py-2 bg-[#141418] hover:bg-zinc-800 border border-zinc-700 text-white rounded-xl text-xs font-medium inline-flex items-center gap-2"
                >
                  <Download className="w-3.5 h-3.5" />
                  Export My Data (JSON)
                </button>
              </div>

              <form onSubmit={handleDeleteAccount} className="pt-4 border-t border-zinc-800 flex flex-wrap items-end gap-3">
                <div className="flex-1 min-w-[180px]">
                  <label className="block text-xs text-zinc-400 mb-1">Password</label>
                  <input
                    type="password"
                    required
                    value={deletePassword}
                    onChange={(e) => setDeletePassword(e.target.value)}
                    className="w-full px-3 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white"
                  />
                </div>
                <div className="w-44">
                  <label className="block text-xs text-zinc-400 mb-1">Type DELETE to confirm</label>
                  <input
                    type="text"
                    required
                    value={deleteConfirm}
                    onChange={(e) => setDeleteConfirm(e.target.value)}
                    placeholder="DELETE"
                    className="w-full px-3 py-2 bg-[#141418] border border-zinc-800 rounded-xl text-xs text-white"
                  />
                </div>
                <button
                  type="submit"
                  className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded-xl text-xs font-medium inline-flex items-center gap-1.5"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Delete Account
                </button>
              </form>
            </section>
          </main>
        </div>
      </div>
    </ProtectedRoute>
  );
}
