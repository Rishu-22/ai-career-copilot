import { fetchApi } from "./api";

export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  is_admin: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export const auth = {
  getToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem("copilot_token");
  },

  getUser(): User | null {
    if (typeof window === "undefined") return null;
    const userStr = localStorage.getItem("copilot_user");
    if (!userStr) return null;
    try {
      return JSON.parse(userStr);
    } catch {
      return null;
    }
  },

  saveSession(token: string, user: User) {
    if (typeof window === "undefined") return;
    localStorage.setItem("copilot_token", token);
    localStorage.setItem("copilot_user", JSON.stringify(user));
  },

  clearSession() {
    if (typeof window === "undefined") return;
    localStorage.removeItem("copilot_token");
    localStorage.removeItem("copilot_user");
  },

  isAuthenticated(): boolean {
    return Boolean(this.getToken());
  },

  async login(email: string, password: string): Promise<AuthResponse> {
    const data = await fetchApi<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    this.saveSession(data.access_token, data.user);
    return data;
  },

  async register(full_name: string, email: string, password: string): Promise<AuthResponse> {
    const data = await fetchApi<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name, email, password }),
    });
    this.saveSession(data.access_token, data.user);
    return data;
  },

  async logout(): Promise<void> {
    try {
      await fetchApi("/auth/logout", { method: "POST" });
    } catch {
      // Ignored if network fails
    } finally {
      this.clearSession();
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
    }
  },
};
