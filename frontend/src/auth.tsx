import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, tokenStore } from "./api";
import type { Business } from "./types";

interface TokenResponse {
  access_token: string;
  business: Business;
}

export interface RegisterInput {
  business_name: string;
  slug?: string;
  phone: string;
  email: string;
  password: string;
}

interface AuthState {
  business: Business | null;
  email: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (input: RegisterInput) => Promise<void>;
  logout: () => void;
  setBusiness: (b: Business) => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [business, setBusiness] = useState<Business | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!tokenStore.get()) {
      setLoading(false);
      return;
    }
    api<{ email: string; business: Business }>("/auth/me")
      .then((me) => {
        setBusiness(me.business);
        setEmail(me.email);
      })
      .catch(() => tokenStore.clear())
      .finally(() => setLoading(false));
  }, []);

  const accept = useCallback((r: TokenResponse, mail: string) => {
    tokenStore.set(r.access_token);
    setBusiness(r.business);
    setEmail(mail);
  }, []);

  const login = useCallback(
    async (mail: string, password: string) => {
      accept(await api<TokenResponse>("/auth/login", { method: "POST", body: { email: mail, password }, auth: false }), mail);
    },
    [accept],
  );

  const register = useCallback(
    async (input: RegisterInput) => {
      accept(await api<TokenResponse>("/auth/register", { method: "POST", body: input, auth: false }), input.email);
    },
    [accept],
  );

  const logout = useCallback(() => {
    tokenStore.clear();
    setBusiness(null);
    setEmail(null);
  }, []);

  return (
    <AuthContext.Provider value={{ business, email, loading, login, register, logout, setBusiness }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
