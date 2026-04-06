import { useEffect } from "react"
import { supabase } from "@/lib/supabase"
import { useClientAuthStore } from "@/stores/clientAuthStore"

export function useClientAuth() {
  const { setSession, setLoading } = useClientAuthStore()

  useEffect(() => {
    setLoading(true)

    // Check for existing session on mount
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session)
    })

    // Listen for auth state changes (login, logout, token refresh)
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session)
    })

    return () => subscription.unsubscribe()
  }, [setSession, setLoading])
}
