"use client";

import { useCallback, useEffect, useState } from "react";
import { useAccess } from "./access";
import { Confirm, Notice, useAction, useTime } from "./common";
import { useI18n } from "@/hooks/useI18n";
import { request } from "@/lib/api";
import type { components } from "@/types/events.generated";

type Settings = components["schemas"]["HistorySettings"];
type Integration = components["schemas"]["Integration"];

export function HistorySettings() {
  const { user } = useAccess();
  const { t } = useI18n();
  const time = useTime();
  const { run, busy, notice } = useAction();
  const [settings, setSettings] = useState<Settings>();
  const [days, setDays] = useState(7);
  const [sources, setSources] = useState<Integration[]>([]);
  const admin = user?.role === "admin";
  const load = useCallback(async () => {
    const [next, status] = await Promise.all([
      request<Settings>("/api/v1/events/settings"), request<Integration[]>("/api/v1/integrations/status"),
    ]);
    setSettings(next);
    setDays(next.retention_days);
    setSources(status);
  }, []);
  useEffect(() => { if (admin) void run(load); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [admin]);
  if (!admin) return null;
  const save = (enabled: boolean) => run(async () => {
    await request("/api/v1/events/settings", { method: "PUT", body: JSON.stringify({ enabled, retention_days: days }) });
    await load();
    return "common.saved";
  });
  return <section className="panel mt-5 grid gap-4 p-4" aria-labelledby="history-settings">
    <h2 id="history-settings" className="text-xl font-semibold">{t("history.settings")}</h2>
    {settings && <>
      <p>{t(settings.enabled ? "history.on" : "history.off")}</p>
      <form className="flex flex-wrap items-end gap-3" onSubmit={e => { e.preventDefault(); void save(settings.enabled); }}>
        <label>{t("history.retention")}
          <input className="control" type="number" min={1} max={90} required value={days} onChange={e => setDays(Number(e.target.value))} /></label>
        <button className="btn btn-secondary" disabled={busy}>{t("common.save")}</button>
        <button type="button" className="btn" disabled={busy} onClick={() => save(!settings.enabled)}>
          {t(settings.enabled ? "history.turnOff" : "history.turnOn")}</button>
      </form>
      <p className="text-sm text-[var(--muted)]">{t("history.stored")}</p>
      <ul>{sources.map(s => <li key={s.name}><strong>{s.name}</strong> · {t(`source.${s.state}`)} · {s.message}
        {s.last_sync_at && <> · {time(s.last_sync_at)}</>}</li>)}</ul>
      <Confirm label={t("history.erase")} warning={t("history.eraseWarning")} disabled={busy} onConfirm={() => run(async () => {
        await request("/api/v1/events", { method: "DELETE" });
        await load();
        return "history.erased";
      })} />
    </>}
    <Notice value={notice} />
  </section>;
}
