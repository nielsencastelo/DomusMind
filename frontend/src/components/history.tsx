"use client";

import { useEffect, useRef, useState } from "react";
import { useAccess } from "./access";
import { useI18n } from "@/hooks/useI18n";
import { ApiError, request } from "@/lib/api";
import { errorKey } from "@/lib/errors";
import type { components } from "@/types/events.generated";

type Schema = components["schemas"];
type Result = Schema["EventPage"] | Schema["EventAnswer"];

function local(hours: number) {
  const date = new Date(Date.now() - hours * 3600000);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0,16);
}

function Results({result, refine}: {result:Result; refine:(extra:string)=>void}) {
  const {t,locale} = useI18n();
  const format = (time:string) => new Date(time).toLocaleString(locale, {dateStyle:"short", timeStyle:"medium", hourCycle:"h23"});
  const events = "items" in result ? result.items : result.evidence;
  const range = "items" in result ? result : result.interval;
  return <div className="grid min-w-0 gap-3 [overflow-wrap:anywhere]">
    <div role="status">
      {range && <p>{format(range.from)} – {format(range.to)}</p>}
      {"answer" in result && <p className="my-2 font-medium">{result.answer}</p>}
      {"needs" in result && result.needs ? <div className="flex flex-wrap gap-2">
        {(result.needs === "area" ? result.options : [t("history.last2h"), t("history.last24h")]).map(option =>
          <button key={option} type="button" className="btn btn-secondary" onClick={() => refine(option.replaceAll("_", " "))}>{option.replaceAll("_", " ")}</button>)}
      </div> : <>
        <strong>{t(result.coverage === "complete" ? "history.complete" :
          result.coverage === "partial" ? "history.partial" : "history.unknown")}</strong>
        {!events.length && <p>{t(result.coverage === "complete" ? "history.empty" : "history.uncertain")}</p>}
      </>}
    </div>
    {events.map(item => <details key={item.id} className="rounded-xl border border-[var(--line)] p-3">
      <summary className="cursor-pointer">
        {item.simulated && <strong className="mr-2 text-amber-300">{t("history.simulated")}</strong>}
        <time dateTime={item.occurred_at}>{format(item.occurred_at)}</time> · {item.area} · {item.label} · {item.source}
      </summary>
      <p className="my-2">{item.summary}</p>
      <p>{item.camera} · {item.source_event_id}</p>
      {item.ended_at && <p>{t("history.end")} {format(item.ended_at)}</p>}
    </details>)}
  </div>;
}

export function HistoryPanel({chat=false}: {chat?:boolean}) {
  const {t,locale} = useI18n();
  const {user} = useAccess();
  const [from,setFrom] = useState(() => local(2));
  const [to,setTo] = useState(() => local(0));
  const [area,setArea] = useState("");
  const [question,setQuestion] = useState("");
  const [result,setResult] = useState<Result>();
  const [failure,setFailure] = useState<Parameters<typeof t>[0]>();
  const [busy,setBusy] = useState(false);
  const current = useRef<AbortController | null>(null);
  useEffect(() => () => current.current?.abort(), []);
  function clear() {
    current.current?.abort();
    setResult(undefined);
    setFailure(undefined);
    setBusy(false);
  }
  async function search(cursor?:string, asked = question) {
    clear();
    setBusy(true);
    const controller = new AbortController();
    current.current = controller;
    const {signal} = controller;
    try {
      const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
      const params = new URLSearchParams();
      if (!chat) {
        if (new Date(from) >= new Date(to)) throw new ApiError(422,"bad_range","",null);
        params.set("from",new Date(from).toISOString());
        params.set("to",new Date(to).toISOString());
        if (area.trim()) params.set("area",area.trim());
        if (cursor) params.set("cursor",cursor);
        params.set("limit","20");
      }
      const data = chat ? await request<Schema["EventAnswer"]>("/api/v1/events/query", {
        method:"POST", signal, body:JSON.stringify({question:asked.trim(),timezone,language:locale})
      }) : await request<Schema["EventPage"]>("/api/v1/events?" + params, {signal});
      if (!signal.aborted) setResult(data);
    } catch (e) {
      if (!signal.aborted) setFailure(errorKey(e, "history.invalid"));
    } finally {
      if (!signal.aborted) setBusy(false);
    }
  }
  if (!user) return chat ? null : <p role="alert">{t("access.denied")}</p>;
  return <section className="grid min-w-0 gap-4 rounded-xl border border-[var(--line)] bg-[var(--panel)] p-4">
    {chat ? <h2 className="text-xl font-semibold">{t("history.ask")}</h2> :
      <h1 className="text-xl font-semibold">{t("nav.history")}</h1>}
    <form onSubmit={e => {e.preventDefault(); void search();}} onChange={clear} className="flex min-w-0 flex-wrap items-end gap-3">
      {chat ? <label className="min-w-0 flex-1 basis-56">{t("history.question")}
        <input className="control" required maxLength={400} value={question} onChange={e=>setQuestion(e.target.value)} /></label>
      : <>
        <label className="min-w-0">{t("history.start")}<input className="control" type="datetime-local" value={from} required onChange={e=>setFrom(e.target.value)} /></label>
        <label className="min-w-0">{t("history.end")}<input className="control" type="datetime-local" value={to} required onChange={e=>setTo(e.target.value)} /></label>
        <label className="min-w-0">{t("history.area")}<input className="control" maxLength={100} value={area} onChange={e=>setArea(e.target.value)} /></label>
      </>}
      <button className="btn btn-primary" disabled={chat && !question.trim()}>{t("history.search")}</button>
    </form>
    {busy && <p role="status">{t("history.loading")}</p>}
    {failure && <p role="alert">{t(failure)}</p>}
    {result && <Results result={result} refine={extra => {
      const next = `${question.trim().replace(/[?.!]+$/, "")} ${extra}?`.slice(0,400);
      setQuestion(next);
      void search(undefined, next);
    }} />}
    {result && "next_cursor" in result && result.next_cursor &&
      <button className="btn btn-secondary" onClick={()=>search(result.next_cursor!)}>{t("history.next")}</button>}
  </section>;
}
