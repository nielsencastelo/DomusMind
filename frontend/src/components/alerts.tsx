"use client";

import { useCallback, useEffect, useState } from "react";
import { useAccess } from "./access";
import { Confirm, Notice, useAction, useTime } from "./common";
import { useI18n } from "@/hooks/useI18n";
import { request } from "@/lib/api";
import type { components } from "@/types/events.generated";

type Settings = components["schemas"]["AlertSettings"];
type Alert = components["schemas"]["AlertOut"];
type Preview = components["schemas"]["Preview"];
type Summary = components["schemas"]["Summary"];

export function Alerts() {
  const { user } = useAccess();
  const { t, locale } = useI18n();
  const time = useTime();
  const { run, busy, notice } = useAction();
  const [settings, setSettings] = useState<Settings>();
  const [active, setActive] = useState(false);
  const [consent, setConsent] = useState(false);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [preview, setPreview] = useState<Preview>();
  const [summary, setSummary] = useState<Summary>();
  const load = useCallback(async () => {
    const [conf, list] = await Promise.all([request<Settings>("/api/v1/alerts/settings"), request<Alert[]>("/api/v1/alerts")]);
    setSettings(conf);
    setActive(conf.enabled);
    setAlerts(list);
    setSummary(undefined);
  }, []);
  useEffect(() => { if (user) void run(load); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [user]);
  if (!user) return null;
  const set = (change: Partial<Settings>) => setSettings(s => s && { ...s, ...change });
  const send = (method: string, path: string) => run(async () => {
    await request("/api/v1/alerts" + path, { method });
    await load();
  });
  return <section className="grid min-w-0 grid-cols-1 gap-4" aria-labelledby="alerts-title">
    <h2 id="alerts-title" className="text-xl font-semibold">{t("alerts.title")}</h2>
    <p className="text-sm text-[var(--muted)]">{t("alerts.help")}</p>
    {settings && <form className="panel grid min-w-0 grid-cols-1 gap-3 p-4 [overflow-wrap:anywhere]" onSubmit={e => { e.preventDefault(); void run(async () => {
      await request("/api/v1/alerts/settings", { method: "PUT", body: JSON.stringify({ ...settings, consent }) });
      setConsent(false);
      await load();
      return "common.saved";
    }); }}>
      <label className="flex items-center gap-2"><input type="checkbox" checked={settings.enabled}
        onChange={e => set({ enabled: e.target.checked })} />{t("alerts.enabled")}</label>
      {settings.enabled && !active && <label className="flex items-center gap-2"><input type="checkbox" required checked={consent}
        onChange={e => setConsent(e.target.checked)} />{t("alerts.consent")}</label>}
      <label className="flex items-center gap-2"><input type="checkbox" checked={settings.person_seen}
        onChange={e => set({ person_seen: e.target.checked })} />{t("alerts.person")}</label>
      <div className="flex flex-wrap gap-3">
        <label>{t("alerts.hours")}<input className="control" type="number" min={1} max={48} required value={settings.light_hours}
          onChange={e => set({ light_hours: Number(e.target.value) })} /></label>
        <label>{t("alerts.quietStart")}<input className="control" type="time" required value={settings.quiet_start}
          onChange={e => set({ quiet_start: e.target.value })} /></label>
        <label>{t("alerts.quietEnd")}<input className="control" type="time" required value={settings.quiet_end}
          onChange={e => set({ quiet_end: e.target.value })} /></label>
        <label>{t("alerts.limit")}<input className="control" type="number" min={1} max={50} required value={settings.max_per_day}
          onChange={e => set({ max_per_day: Number(e.target.value) })} /></label>
      </div>
      <div className="flex flex-wrap gap-2"><button className="btn" disabled={busy}>{t("common.save")}</button>
        <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => run(async () => {
          setPreview(await request<Preview>("/api/v1/alerts/preview", { method: "POST" }));
        })}>{t("alerts.preview")}</button></div>
    </form>}
    <Notice value={notice} />
    {preview && <div role="status" className="panel p-4"><strong>{t("alerts.previewNote")}</strong>
      {preview.items.map((p, i) => <p key={i}>{p.message}{p.held && <> · {t(`alerts.held.${p.held}`)}</>}</p>)}</div>}
    {settings && !alerts.length && <p>{t("alerts.empty")}</p>}
    {alerts.some(a => !a.seen_at) && <button className="btn btn-secondary w-fit" disabled={busy} onClick={() => run(async () => {
      setSummary(await request<Summary>("/api/v1/alerts/summary", { method: "POST", body: JSON.stringify({ language: locale }) }));
    })}>{t("alerts.summarize")}</button>}
    {summary && <div role="status" className="panel p-4"><p>{summary.text}</p>
      {summary.source === "local_ai" && <p className="text-sm text-[var(--muted)]">{t("alerts.summaryNote")}</p>}</div>}
    {alerts.map(a => <article key={a.id} className="panel flex flex-wrap items-center justify-between gap-3 p-4">
      <p className={a.seen_at ? "text-[var(--muted)]" : "font-medium"}>{a.message} <time dateTime={a.created_at}>{time(a.created_at)}</time></p>
      {!a.seen_at && <button className="btn btn-secondary" disabled={busy} onClick={() => send("POST", `/${a.id}/seen`)}>{t("alerts.seen")}</button>}
    </article>)}
    {!!alerts.length && <Confirm label={t("alerts.clear")} warning={t("alerts.clearWarning")} disabled={busy} onConfirm={() => send("DELETE", "")} />}
  </section>;
}
