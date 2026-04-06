import { create } from "zustand"
import type { Session } from "@supabase/supabase-js"

interface ClientAuthState {
  session: Session | null
  isAuthenticated: boolean
  isLoading: boolean
  setSession: (session: Session | null) => void
  setLoading: (loading: boolean) => void
  logout: () => void
}

export const useClientAuthStore = create<ClientAuthState>((set) => ({
  session: null,
  isAuthenticated: false,
  isLoading: true,
  setSession: (session) =>
    set({ session, isAuthenticated: !!session, isLoading: false }),
  setLoading: (isLoading) => set({ isLoading }),
  logout: () => set({ session: null, isAuthenticated: false, isLoading: false }),
}))
