"use client";

import { FormEvent, useEffect, useState } from "react";
import { FilePlus, RefreshCw } from "lucide-react";
import { api, Memory } from "@/lib/api";
import { useI18n } from "@/hooks/useI18n";
import { FactsPanel } from "@/components/facts";
import { useAccess } from "@/components/access";

export default function MemoryPage() {
  const { t } = useI18n();
  const { user } = useAccess();
  return <div className="grid min-w-0 grid-cols-1 gap-8"><h1 className="page-title">{t("memory.title")}</h1>
    <FactsPanel />{(!user || user.role === "admin") && <Documents />}</div>;
}

function Documents() {
  const [memories, setMemories] = useState<Memory[]>([]);
  const [filename, setFilename] = useState("");
  const [content, setContent] = useState("");
  const [message, setMessage] = useState("");
  const [state,setState] = useState<"loading" | "failed" | "ready">("loading");
  const { t,locale } = useI18n();

  async function load() {
    setState("loading");
    try {
      setMemories(await api.memories());
      setState("ready");
    } catch {
      setMemories([]);
      setState("failed");
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setMessage("");
    try {
      await api.createDocument(filename || "nota.txt", content);
      setFilename("");
      setContent("");
      setMessage("Documento indexado.");
      await load();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Falha ao indexar documento.");
    }
  }

  return (
    <section className="grid gap-5 lg:grid-cols-[1fr_24rem]">
      <div className="space-y-5">
        <div className="flex justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold">{t("memory.common")}</h2>
            <p className="mt-2 text-sm text-[var(--muted)]">{t("memory.commonHelp")}</p>
          </div>
          <button className="btn btn-secondary h-fit" onClick={load} disabled={state==="loading"} aria-label={t("history.retry")}>
            <RefreshCw size={16} />
          </button>
        </div>
        <div className="space-y-3">
          {memories.map((memory) => (
            <article key={memory.id} className="panel p-4">
              <div className="mb-2 flex items-center justify-between gap-3 text-sm">
                <strong>{memory.title || memory.source}</strong>
                <span className="text-xs text-[var(--muted)]">{new Date(memory.created_at).toLocaleString(locale)}</span>
              </div>
              <p className="text-sm leading-6 text-[var(--muted)]">{memory.content}</p>
            </article>
          ))}
          {state === "loading" && <p role="status">{t("history.loading")}</p>}
          {state === "failed" && <p role="alert">{t("history.offline")}</p>}
          {state === "ready" && memories.length === 0 && <div className="panel p-6 text-sm text-[var(--muted)]">{t("memory.noMemories")}</div>}
        </div>
      </div>

      <aside className="panel h-fit p-4">
        <h2 className="mb-4 font-semibold">{t("memory.upload")}</h2>
        <form onSubmit={submit} className="space-y-3">
          <label>
            <span className="label">{t("memory.filename")}</span>
            <input className="control" value={filename} onChange={(event) => setFilename(event.target.value)} placeholder="manual-ar.txt" />
          </label>
          <label>
            <span className="label">{t("memory.content")}</span>
            <textarea className="control min-h-44" value={content} onChange={(event) => setContent(event.target.value)} />
          </label>
          <button className="btn w-full" disabled={!content.trim()}>
            <FilePlus size={16} />
            {t("memory.save")}
          </button>
          {message && <p className="text-sm text-[var(--muted)]">{message}</p>}
        </form>
      </aside>
    </section>
  );
}
