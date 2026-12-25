"use client";

import { createContext, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { ApiError, request } from "@/lib/api";
import { useI18n } from "@/hooks/useI18n";
import { useDomusStore } from "@/lib/store";
import type { components } from "@/types/events.generated";

type Status = components["schemas"]["AuthStatus"];
const Session = createContext<Status>({required:true, user:null});
export const useAccess = () => useContext(Session);
const status = () => request<Status>("/api/v1/auth/status");
function changed() {
  if ("BroadcastChannel" in window) {
    const channel = new BroadcastChannel("domus-session");
    channel.postMessage("changed");
    channel.close();
  }
  location.reload();
}

function Language() {
  const {locale} = useI18n();
  const set = useDomusStore(s => s.setLocale);
  return <select className="control max-w-24" aria-label="Idioma / Language" value={locale}
    onChange={e => set(e.target.value as typeof locale)}>
    <option value="pt">PT</option><option value="en">EN</option><option value="es">ES</option>
  </select>;
}

export function AccountBar() {
  const {user} = useAccess();
  const {t} = useI18n();
  const [failed, setFailed] = useState(false);
  async function logout() {
    try {
      await request("/api/v1/auth/logout", {method:"POST"});
      changed();
    } catch { setFailed(true); }
  }
  return <div className="mb-3 flex flex-wrap items-center justify-end gap-3">
    <span className="lg:hidden"><Language /></span>
    {user && <><bdi>{user.name}</bdi>
      <button className="btn btn-secondary" onClick={logout}>{t("access.logout")}</button></>}
    {failed && <span role="alert">{t("access.logoutFailed")}</span>}
  </div>;
}

export function Access({children}: {children:ReactNode}) {
  const [session,setSession] = useState<Status>();
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  const {t,locale} = useI18n();
  useEffect(() => { document.documentElement.lang = locale === "pt" ? "pt-BR" : locale; },[locale]);
  useEffect(() => {
    let active = true;
    const reload = () => {
      useDomusStore.getState().clearMessages();
      location.reload();
    };
    const channel = "BroadcastChannel" in window ? new BroadcastChannel("domus-session") : null;
    if (channel) channel.onmessage = reload;
    const restore = (event:PageTransitionEvent) => { if (event.persisted) reload(); };
    window.addEventListener("pageshow", restore);
    window.addEventListener("domus-expired",reload);
    status().then(s => { if (active) setSession(s); })
      .catch(() => { if (active) setError("offline"); });
    return () => {
      active = false;
      window.removeEventListener("domus-expired",reload);
      channel?.close();
      window.removeEventListener("pageshow", restore);
    };
  },[]);
  useEffect(() => {
    if (!session?.user) return;
    let active = true;
    async function revalidate() {
      try {
        const next = await status();
        if (active && JSON.stringify(next) !== JSON.stringify(session)) location.reload();
      } catch {
        if (active) {
          useDomusStore.getState().clearMessages();
          setSession(undefined);
          setError("offline");
        }
      }
    }
    const timer = setInterval(revalidate,30000);
    window.addEventListener("focus",revalidate);
    window.addEventListener("domus-verify",revalidate);
    return () => {
      active = false;
      clearInterval(timer);
      window.removeEventListener("focus",revalidate);
      window.removeEventListener("domus-verify",revalidate);
    };
  },[session]);

  async function login(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    event.currentTarget.reset();
    setBusy(true);
    setError("");
    try {
      await request("/api/v1/auth/login", {method:"POST",body:JSON.stringify(Object.fromEntries(data))});
      if (!(await status()).user) throw Error();
      changed();
    } catch (e) {
      setError(e instanceof ApiError && e.status === 401 ? "invalid" :
        e instanceof ApiError && e.status === 429 ? "wait" : "offline");
      setBusy(false);
    }
  }
  if (session && (!session.required || session.user))
    return <Session.Provider value={session}>{children}</Session.Provider>;
  return <main className="mx-auto grid max-w-sm gap-4 p-6 pt-24">
    <Language /><h1 className="text-2xl font-bold">DomusMind</h1>
    {session ? <form onSubmit={login} className="grid gap-4">
      <label>{t("access.name")}<input className="control" name="name" required autoComplete="username" /></label>
      <label>{t("access.password")}<input className="control" type="password" name="password" required autoComplete="current-password" /></label>
      <button className="btn btn-primary" disabled={busy}>{t("access.login")}</button>
    </form> : !error ? <p role="status">{t("history.loading")}</p> :
      <button className="btn btn-secondary" onClick={() => location.reload()}>{t("history.retry")}</button>}
    {error && <p role="alert">{t(error === "invalid" ? "access.invalid" : error === "wait" ? "access.wait" : "history.offline")}</p>}
  </main>;
}
