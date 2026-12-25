"use client";

import { useCallback, useEffect, useState } from "react";
import { useAccess } from "@/components/access";
import { Confirm, Notice, useAction, useTime } from "@/components/common";
import { useI18n } from "@/hooks/useI18n";
import { api, request, type Room } from "@/lib/api";
import type { components } from "@/types/events.generated";

type Session = components["schemas"]["SessionOut"];
type Terminal = components["schemas"]["TerminalOut"];
type Created = components["schemas"]["TerminalCreated"];

function Sessions() {
  const { t } = useI18n();
  const time = useTime();
  const { run, busy, notice } = useAction();
  const [items, setItems] = useState<Session[]>([]);
  const load = useCallback(async () => setItems(await request<Session[]>("/api/v1/auth/sessions")), []);
  useEffect(() => { void run(load); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, []);
  return <section className="grid gap-3" aria-labelledby="sessions"><h2 id="sessions" className="text-xl font-semibold">{t("account.sessions")}</h2>
    <Notice value={notice} />
    {items.map(s => <article key={s.id} className="panel flex flex-wrap items-center justify-between gap-3 p-4 [overflow-wrap:anywhere]">
      <p>{s.name} · {time(s.created_at)}{s.current && <strong> · {t("account.current")}</strong>}</p>
      {!s.current && <Confirm label={t("account.end")} warning={t("account.endWarning")} disabled={busy} onConfirm={() => run(async () => {
        await request("/api/v1/auth/sessions/" + s.id, { method: "DELETE" });
        await load();
      })} />}
    </article>)}
  </section>;
}

function Terminals() {
  const { t } = useI18n();
  const time = useTime();
  const { run, busy, notice } = useAction();
  const [items, setItems] = useState<Terminal[]>([]);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [name, setName] = useState("");
  const [areas, setAreas] = useState<string[]>([]);
  const [created, setCreated] = useState<Created>();
  const load = useCallback(async () => {
    const [list, known] = await Promise.all([request<Terminal[]>("/api/v1/auth/terminals"), api.rooms()]);
    setItems(list);
    setRooms(known);
  }, []);
  useEffect(() => { void run(load); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, []);
  return <section className="grid gap-3" aria-labelledby="terminals"><h2 id="terminals" className="text-xl font-semibold">{t("account.terminals")}</h2>
    <p className="text-sm text-[var(--muted)]">{t("account.terminalHelp")}</p>
    <form className="panel grid gap-3 p-4" onSubmit={e => { e.preventDefault(); void run(async () => {
      setCreated(await request<Created>("/api/v1/auth/terminals", { method: "POST", body: JSON.stringify({ name, areas }) }));
      setName("");
      setAreas([]);
      await load();
    }); }}>
      <label>{t("account.terminalName")}<input className="control" required maxLength={60} value={name} onChange={e => setName(e.target.value)} /></label>
      <fieldset className="flex flex-wrap gap-3"><legend>{t("account.areas")}</legend>
        {rooms.map(r => <label key={r.id} className="flex items-center gap-1"><input type="checkbox" checked={areas.includes(r.name)}
          onChange={e => setAreas(a => e.target.checked ? [...a, r.name] : a.filter(x => x !== r.name))} />{r.friendly_name || r.name}</label>)}
      </fieldset>
      <button className="btn w-fit" disabled={busy || !name.trim()}>{t("common.add")}</button>
    </form>
    {created && <div role="status" className="panel grid gap-2 p-4"><strong>{t("account.tokenOnce")}</strong>
      <code className="select-all [overflow-wrap:anywhere]">{created.token}</code>
      <button className="btn btn-secondary w-fit" onClick={() => setCreated(undefined)}>{t("common.close")}</button></div>}
    <Notice value={notice} />
    {items.map(s => <article key={s.id} className="panel flex flex-wrap items-center justify-between gap-3 p-4">
      <p>{s.name} · {s.areas.join(", ") || t("account.noAreas")} · {time(s.created_at)}</p>
      <Confirm label={t("account.revoke")} warning={t("account.revokeWarning")} disabled={busy} onConfirm={() => run(async () => {
        await request("/api/v1/auth/terminals/" + s.id, { method: "DELETE" });
        await load();
      })} />
    </article>)}
  </section>;
}

export default function AccountPage() {
  const { t } = useI18n();
  const { user } = useAccess();
  if (!user) return <p role="alert">{t("access.denied")}</p>;
  return <div className="grid min-w-0 grid-cols-1 gap-8"><h1 className="page-title">{t("nav.account")}</h1>
    <Sessions />{user.role === "admin" && <Terminals />}</div>;
}
