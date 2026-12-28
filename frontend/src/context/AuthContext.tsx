import React, { createContext, useContext, useEffect, useState } from "react";
import type { AuthUser, LanguageCode } from "../types/campus";
import { api, clearAuth, getStoredToken, getStoredUser, saveAuth } from "../services/api";

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  language: LanguageCode;
  isEnglishLocked: boolean;
  setLanguage: (lang: LanguageCode) => void;
  login: (identifier: string, password: string, expectedRole?: string) => Promise<AuthUser>;
  register: (payload: {
    username: string;
    email: string;
    full_name: string;
    password: string;
    role: "student" | "faculty";
    department: string;
    reg_no: string;
  }) => Promise<AuthUser>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(() => getStoredUser());
  const [loading, setLoading] = useState<boolean>(!!getStoredToken());
  const [language, setLanguageState] = useState<LanguageCode>(() => {
    const saved = localStorage.getItem("pu_cc3d_lang");
    if (saved && ["en", "kn", "hi", "ta", "te", "ml"].includes(saved)) {
      return saved as LanguageCode;
    }
    return "en";
  });

  const isEnglishLocked = Boolean(user && (user.role === "student" || user.role === "faculty"));
  const effectiveLanguage: LanguageCode = isEnglishLocked ? "en" : language;

  const setLanguage = (lang: LanguageCode) => {
    if (isEnglishLocked) return;
    setLanguageState(lang);
    localStorage.setItem("pu_cc3d_lang", lang);
  };

  const refreshUser = async () => {
    if (!getStoredToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.getMe();
      setUser(res.user);
      const token = getStoredToken();
      if (token) saveAuth(token, res.user);
    } catch {
      clearAuth();
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (identifier: string, password: string, expectedRole?: string) => {
    const res = await api.login(identifier, password, expectedRole);
    saveAuth(res.access_token, res.user);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload: {
    username: string;
    email: string;
    full_name: string;
    password: string;
    role: "student" | "faculty";
    department: string;
    reg_no: string;
  }) => {
    const res = await api.register(payload);
    saveAuth(res.access_token, res.user);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    clearAuth();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, language: effectiveLanguage, isEnglishLocked, setLanguage, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
