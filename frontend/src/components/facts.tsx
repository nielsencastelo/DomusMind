"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useAccess } from "./access";
import { Confirm, Notice, useAction, useTime } from "./common";
import { useI18n } from "@/hooks/useI18n";
import { request } from "@/lib/api";
import type { components } from "@/types/events.generated";

type Fact = components["schemas"]["FactOut"];

const field = (iso?: string | null) => {
  if (!iso) return "";
  const date = new Date(iso);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};

function Form({ fact, busy, save, cancel }: {
  fact?: Fact; busy: boolean; save: (body: object) => void; cancel?: () => void;
}) {
  const { t } = useI18n();
  const [content, setContent] = useState(fact?.content ?? "");
  const [scope, setScope] = useState(fact?.scope ?? "personal");
  const [agreed, setAgreed] = useState(false);
  const [until, setUntil] = useState(field(fact?.valid_until));
  const [expires, setExpires] = useState(field(fact?.expires_at));
  const sharing = scope === "shared" && fact?.scope !== "shared";
  function submit(event: FormEvent) {
    event.preventDefault();
    const iso = (value: string) => (value ? new Date(value).toISOString() : null);
    save({ content, scope, confirm_shared: sharing && agreed, valid_until: iso(until), expires_at: iso(expires) });
  }
  return <form onSubmit={submit} className="grid gap-3">
    <label>{t("facts.content")}
      <textarea className="control" required maxLength={500} value={content} onChange={e => setContent(e.target.value)} /></label>
    <div className="flex flex-wrap gap-3">
      <label>{t("facts.scope")}<select className="control" value={scope} disabled={fact && !fact.mine}
        onChange={e => { setScope(e.target.value as Fact["scope"]); setAgreed(false); }}>
        <option value="personal">{t("facts.personal")}</option><option value="shared">{t("facts.shared")}</option></select></label>
      <label>{t("facts.until")}<input className="control" type="datetime-local" value={until} onChange={e => setUntil(e.target.value)} /></label>
      <label>{t("facts.expires")}<input className="control" type="datetime-local" value={expires} onChange={e => setExpires(e.target.value)} /></label>
    </div>
    {sharing && <label className="flex items-center gap-2"><input type="checkbox" required checked={agreed}
      onChange={e => setAgreed(e.target.checked)} />{t("facts.confirmShare")}</label>}
    <div className="flex gap-2"><button className="btn" disabled={busy || !content.trim()}>{t("common.save")}</button>
      {cancel && <button type="button" className="btn btn-secondary" onClick={cancel}>{t("common.cancel")}</button>}</div>
  </form>;
}

export function FactsPanel() {
  const { user } = useAccess();
  const { t } = useI18n();
  const time = useTime();
  const { run, busy, notice } = useAction();
  const [facts, setFacts] = useState<Fact[]>();
  const [editing, setEditing] = useState("");
  const [round, setRound] = useState(0);
  const load = useCallback(async () => setFacts(await request<Fact[]>("/api/v1/facts")), []);
  useEffect(() => { if (user) void run(load); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [user]);
  if (!user) return <p>{t("facts.signin")}</p>;
  const send = (method: string, path: string, body?: object) => run(async () => {
    await request("/api/v1/facts" + path, { method, body: body && JSON.stringify(body) });
    setEditing("");
    setRound(n => n + 1);
    await load();
    return method === "DELETE" ? "facts.erased" : "common.saved";
  }, () => void load().catch(() => setFacts(undefined)));
  return <section className="grid min-w-0 gap-4 [overflow-wrap:anywhere]" aria-labelledby="facts-title">
    <h2 id="facts-title" className="text-xl font-semibold">{t("facts.title")}</h2>
    <p className="text-sm text-[var(--muted)]">{t("facts.help")}</p>
    <div className="panel p-4"><Form key={round} busy={busy} save={body => send("POST", "", body)} /></div>
    <Notice value={notice} />
    {facts && !facts.length && <p>{t("facts.empty")}</p>}
    {facts?.map(f => <article key={f.id} className="panel grid gap-2 p-4">
      {editing === f.id ? <Form fact={f} busy={busy} cancel={() => setEditing("")}
        save={body => send("PUT", "/" + f.id, { ...body, version: f.version })} /> : <>
        <p>{f.content}</p>
        <p className="text-sm text-[var(--muted)]">
          {t(f.scope === "shared" ? "facts.shared" : "facts.personal")} · {t(f.origin === "chat" ? "facts.fromChat" : "facts.fromPanel")} · {time(f.updated_at)}
          {f.valid_until && <> · {t(f.in_use ? "facts.until" : "facts.outdated")} {time(f.valid_until)}</>}
          {f.expires_at && <> · {t("facts.expires")} {time(f.expires_at)}</>}
        </p>
        {f.evidence && <details><summary>{t("facts.evidence")}</summary><q>{f.evidence}</q></details>}
        {f.editable && <div className="flex flex-wrap gap-2">
          <button className="btn btn-secondary" disabled={busy} onClick={() => setEditing(f.id)}>{t("facts.fix")}</button>
          <Confirm label={t("facts.erase")} warning={t("facts.eraseWarning")} disabled={busy} onConfirm={() => send("DELETE", "/" + f.id)} />
        </div>}
      </>}
    </article>)}
    {!!facts?.some(f => f.mine) && <Confirm label={t("facts.eraseAll")} warning={t("facts.eraseAllWarning")} disabled={busy}
      onConfirm={() => send("DELETE", "")} />}
  </section>;
}
