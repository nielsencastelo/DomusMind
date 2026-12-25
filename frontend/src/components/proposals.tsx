"use client";

import { useCallback, useEffect, useState } from "react";
import { useAccess } from "./access";
import { Notice, useAction, useTime } from "./common";
import { useI18n } from "@/hooks/useI18n";
import { request } from "@/lib/api";
import type { components } from "@/types/events.generated";

type Proposal = components["schemas"]["ProposalOut"];
type Simulation = components["schemas"]["Simulation"];
type Export = components["schemas"]["Export"];

function Card({ item, reload }: { item: Proposal; reload: () => Promise<void> }) {
  const { t } = useI18n();
  const time = useTime();
  const { run, busy, notice } = useAction();
  const [simulation, setSimulation] = useState<Simulation>();
  const [file, setFile] = useState<Export>();
  const url = "/api/v1/proposals/" + item.id;
  const failed = () => void reload().catch(() => undefined);
  const decide = (decision: "approve" | "reject") => run(async () => {
    await request(url + "/decision", { method: "POST", body: JSON.stringify({ version: item.version, decision }) });
    await reload();
    return decision === "approve" ? "proposals.approvedNote" : "proposals.rejectedNote";
  }, failed);
  const off = item.rule.actions.every(a => a.service.endsWith("turn_off"));
  const on = (state: string | null) => t(state === "on" ? "proposals.on" : state === "off" ? "proposals.off" : "proposals.unknown");
  return <article className="panel grid min-w-0 grid-cols-1 gap-3 p-4 [overflow-wrap:anywhere]">
    <h3 className="font-semibold">{item.rule.title}</h3>
    <p><strong>{t(`proposals.${item.state}`)}</strong> · v{item.version} · {t("facts.until")} {time(item.valid_until)}</p>
    <p>{item.reason}</p>
    <dl className="grid gap-1">
      <div><dt className="inline font-medium">{t("proposals.when")} </dt><dd className="inline">{t(`proposals.${item.rule.trigger.type}`)}</dd></div>
      <div><dt className="inline font-medium">{t("proposals.if")} </dt><dd className="inline">{t(item.rule.conditions[0]?.state === "off" ? "proposals.anyOff" : "proposals.anyOn")}</dd></div>
      <div><dt className="inline font-medium">{t("proposals.then")} </dt><dd className="inline">{t(off ? "proposals.turnOff" : "proposals.turnOn")}</dd></div>
    </dl>
    <ul className="list-disc pl-5">{item.rule.devices.map(d => <li key={d.entity_id}>{d.name} · {d.area} · {d.entity_id}</li>)}</ul>
    <div className="flex flex-wrap gap-2">
      <button className="btn btn-secondary" disabled={busy} onClick={() => run(async () => {
        setSimulation(await request<Simulation>(url + "/simulate", { method: "POST", body: JSON.stringify({ version: item.version }) }));
      }, failed)}>{t("proposals.simulate")}</button>
      {item.state === "pending" && <>
        <button className="btn" disabled={busy} onClick={() => decide("approve")}>{t("proposals.approve")}</button>
        <button className="btn btn-secondary" disabled={busy} onClick={() => decide("reject")}>{t("proposals.reject")}</button></>}
      {item.state === "approved" && <button className="btn" disabled={busy} onClick={() => run(async () => {
        setFile(await request<Export>(`${url}/export?version=${item.version}`));
      }, failed)}>{t("proposals.export")}</button>}
    </div>
    <Notice value={notice} />
    {simulation && <div role="status">
      <p><strong>{t("proposals.simulated")}</strong></p>
      {simulation.source === "unavailable" && <p>{t("proposals.noStates")}</p>}
      <ul>{simulation.effects.map(e => <li key={e.entity_id}>{e.name}: {on(e.current)} → {on(e.after)}</li>)}</ul>
    </div>}
    {file && <div><p>{t("proposals.exportNote")}</p>
      <pre tabIndex={0} aria-label={file.filename} className="control h-auto overflow-x-auto whitespace-pre text-xs">{file.content}</pre></div>}
    {item.state === "approved" && <p>{t("proposals.notExecuted")}</p>}
  </article>;
}

export function Proposals() {
  const { user } = useAccess();
  const { t } = useI18n();
  const { run, busy, notice } = useAction();
  const [items, setItems] = useState<Proposal[]>();
  const admin = user?.role === "admin";
  const load = useCallback(async () => setItems(await request<Proposal[]>("/api/v1/proposals")), []);
  useEffect(() => { if (admin) void run(load); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [admin]);
  if (!admin) return null;
  return <section className="grid min-w-0 grid-cols-1 gap-4" aria-labelledby="proposals-title">
    <h2 id="proposals-title" className="text-xl font-semibold">{t("proposals.title")}</h2>
    <p className="text-sm text-[var(--muted)]">{t("proposals.help")}</p>
    <button className="btn btn-secondary w-fit" disabled={busy} onClick={() => run(async () => {
      setItems(await request<Proposal[]>("/api/v1/proposals/suggest", { method: "POST" }));
    })}>{t("proposals.search")}</button>
    <Notice value={notice} />
    {items && !items.length && <p>{t("proposals.empty")}</p>}
    {items?.map(p => <Card key={`${p.id}:${p.version}`} item={p} reload={load} />)}
  </section>;
}
