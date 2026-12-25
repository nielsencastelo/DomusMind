"use client";
import Link from "next/link";
import { Avatar } from "@/components/avatar";
import { HistoryPanel } from "@/components/history";
import { useAccess } from "@/components/access";

import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Mic, MicOff, Send, Trash2, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import { useDomusStore } from "@/lib/store";
import { useWebSocket } from "@/hooks/useWebSocket";
import { useI18n } from "@/hooks/useI18n";
import type { StreamEvent } from "@/types";

export default function ChatPage() {
  const sessionId = useMemo(() => crypto.randomUUID(), []);
  const [input, setInput] = useState("");
  const [meta, setMeta] = useState("");
  const [busy, setBusy] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const [failed, setFailed] = useState(false);
  const messages = useDomusStore((state) => state.messages);
  const setSessionId = useDomusStore((state) => state.setSessionId);
  const addMessage = useDomusStore((state) => state.addMessage);
  const appendAssistantToken = useDomusStore((state) => state.appendAssistantToken);
  const setRunMeta = useDomusStore((state) => state.setRunMeta);
  const provider = useDomusStore(state => state.lastProvider);
  const intent = useDomusStore(state => state.lastIntent);
  const { avatar, setAvatar } = useDomusStore();
  const { user } = useAccess();
  const clearMessages = useDomusStore((state) => state.clearMessages);
  const { t,locale } = useI18n();
  const active = useRef(true);
  const playback = useRef<HTMLAudioElement | null>(null);
  const [opening, setOpening] = useState(false);
  function stopAudio() {
    const player = playback.current;
    playback.current = null;
    if (player) {
      player.pause();
      URL.revokeObjectURL(player.src);
    }
    setSpeaking(false);
  }

  useEffect(() => {
    setSessionId(sessionId);
  }, [sessionId, setSessionId]);

  useEffect(() => {
    active.current = true;
    return () => {
      active.current = false;
      stopAudio();
      const recorder = recorderRef.current;
      if (recorder && recorder.state !== "inactive") {
        recorder.onstop = null;
        recorder.stop();
      }
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const handleStreamEvent = useCallback(
    (payload: StreamEvent) => {
      if (payload.type === "token") appendAssistantToken(payload.data);
      if (payload.type === "done") {
        const intent = payload.data.intent || "outro";
        const provider = payload.data.provider || "n/d";
        setBusy(false);
        setRunMeta(intent, provider);
        setMeta("");
      }
      if (payload.type === "error") {
        setBusy(false);
        setFailed(true);
        setMeta(payload.data);
      }
    },
    [appendAssistantToken, setRunMeta],
  );

  const socket = useWebSocket({ sessionId, onEvent: handleStreamEvent });

  useEffect(() => {
    if (socket.error) {
      setBusy(false);
      setMeta("");
    }
  }, [socket.error]);

  const sendText = useCallback(
    (text: string) => {
      const clean = text.trim();
      if (!clean || busy) return;
      addMessage({ role: "user", content: clean });
      addMessage({ role: "assistant", content: "" });
      setInput("");
      setBusy(true);
      setFailed(false);
      setMeta("");
      try { socket.send(clean); } catch { setBusy(false); setMeta(t("voice.offline")); }
    },
    [addMessage, busy, socket, t],
  );

  function send(event: FormEvent) {
    event.preventDefault();
    const text = input.trim();
    if (!text || busy || opening || transcribing || recording) return;
    sendText(text);
  }

  async function toggleRecording() {
    if (recording) {
      recorderRef.current?.stop();
      setRecording(false);
      setTranscribing(true);
      return;
    }

    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setMeta(t("voice.error"));
      return;
    }

    try {
      setOpening(true);
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!active.current) return stream.getTracks().forEach(track => track.stop());
      streamRef.current = stream;
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };

      recorder.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        streamRef.current?.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        setTranscribing(true);
        try {
          const result = await api.transcribeAudio(blob, locale);
          if (!active.current) return;
          if (!result.text.trim()) {
            setMeta(t("voice.error"));
            return;
          }
          setInput(result.text);

          sendText(result.text);
        } catch (err) {
          setMeta(t("voice.error"));
        } finally {
          setTranscribing(false);
        }
      };

      recorder.start();
      setRecording(true);
      setMeta("");
    } catch (err) {
      streamRef.current?.getTracks().forEach(track => track.stop());
      setMeta(t("voice.error"));
    } finally {
      setOpening(false);
    }
  }

  async function speakLastResponse() {
    const lastAssistant = [...messages].reverse().find((message) => message.role === "assistant" && message.content.trim());
    if (playback.current) return stopAudio();
    if (!lastAssistant || speaking || preparing) return;
    setPreparing(true);
    try {
      const blob = await api.speechAudio(lastAssistant.content);
      if (!active.current) return;
      const audio = new Audio(URL.createObjectURL(blob));
      playback.current = audio;
      setSpeaking(true);
      audio.onended = stopAudio;
      audio.onerror = () => { stopAudio(); setMeta(t("voice.error")); };
      await audio.play();
    } catch {
      stopAudio();
      setMeta(t("voice.error"));
    } finally {
      setPreparing(false);
    }
  }

  const where = !provider ? undefined : ["historico", "memoria", "atalho"].includes(provider) ? "voice.rules" as const :
    provider === "local" ? "voice.local" as const : ["gemini", "openai", "claude"].includes(provider) ? "voice.cloud" as const : undefined;
  const phase = recording ? "listening" : busy || transcribing || opening || preparing ? "processing" : speaking ? "speaking" :
    socket.error || failed || meta === t("voice.error") ? "error" : "ready";

  return (
    <section className="grid grid-cols-1 min-h-[calc(100vh-3rem)] gap-4 lg:grid-cols-[minmax(0,1fr)_18rem]">
      <div className="flex min-w-0 min-h-[34rem] flex-col border border-[var(--line)] bg-[var(--panel)]">
        <div className="border-b border-[var(--line)] px-4 py-3">
          <h1 className="text-xl font-semibold">{t("chat.title")}</h1>
          <p role="status" data-phase={phase} className={`flex items-center gap-2 text-sm ${phase === "error" ? "text-[var(--bad)]" : "text-[var(--muted)]"}`}>
            <span aria-hidden="true" className="h-2.5 w-2.5 rounded-full" style={{ background: phase === "error" ? "var(--bad)" :
              phase === "listening" ? "var(--good)" : phase === "ready" ? "var(--muted)" : "var(--accent)" }} />
            {recording ? t("voice.listening") : busy || transcribing || opening || preparing ? t("voice.processing") :
              speaking ? t("voice.speaking") : socket.error ? t("voice.offline") : meta || t("voice.ready")}
          </p>
        </div>
        <HistoryPanel chat />
        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {messages.map((message, index) => (
            <div key={index} className={message.role === "user" ? "ml-auto max-w-[80%]" : "mr-auto max-w-[80%]"}>
              <div className={`px-3 py-2 text-sm ${message.role === "user" ? "bg-[var(--ink)] text-[var(--surface)]" : "bg-[var(--soft)]"}`}>
                {message.content || " "}
              </div>
            </div>
          ))}
          {messages.length === 0 && <div className="text-sm text-[var(--muted)]">{t("chat.empty")}</div>}
        </div>
        {user && (intent === "historico" || intent === "memoria") && !busy && <p className="px-4 pb-2 text-sm">
          <Link className="underline" href={intent === "historico" ? "/history" : "/memory"}>{t(intent === "historico" ? "chat.seeHistory" : "chat.seeMemory")}</Link></p>}
        <form onSubmit={send} className="flex gap-2 border-t border-[var(--line)] p-3">
          <input className="control min-w-0" aria-label={t("chat.placeholder")} value={input} onChange={(event) => setInput(event.target.value)} placeholder={t("chat.placeholder")} />
          <button
            type="button"
            className={`btn btn-secondary ${recording ? "border-red-400 text-red-300" : ""}`}
            onClick={toggleRecording}
            disabled={transcribing || opening || busy || speaking || preparing}
            aria-label={recording ? t("voice.stop") : t("voice.start")}
          >
            {recording ? <MicOff size={16} /> : <Mic size={16} />}
          </button>
          <button className="btn" disabled={busy || recording || transcribing || opening} aria-label={t("chat.send")}>
            <Send size={16} />
          </button>
        </form>
      </div>

      <aside className="panel p-4">
        <h2 className="mb-3 font-semibold">{t("voice.session")}</h2>
        <p className="mb-3 text-sm">{t("voice.paths")}</p>
        {provider && <p>{t("voice.provider")} · {provider}</p>}
        {where && <p className="mb-3 text-sm">{t(where)}</p>}
        {user && <p className="mb-3 text-sm"><Link className="underline" href="/memory">{t("chat.fixMemory")}</Link></p>}
        <label className="mb-3 block text-sm">{t("avatar.label")}
          <select className="control" value={avatar} disabled={speaking} onChange={(event) => setAvatar(event.target.value as typeof avatar)}>
            <option value="off">{t("avatar.off")}</option><option value="on">{t("avatar.on")}</option><option value="still">{t("avatar.still")}</option>
          </select></label>
        {avatar !== "off" && <Avatar state={phase} audio={playback.current} label={t("avatar.label")}
          still={avatar === "still" || matchMedia("(prefers-reduced-motion: reduce)").matches} />}
        <p className="break-all text-xs text-[var(--muted)]">{sessionId}</p>
        <button className="btn btn-secondary mt-5 w-full" onClick={clearMessages}>
          <Trash2 size={16} />
          {t("chat.clear")}
        </button>
        <button className="btn btn-secondary mt-2 w-full" onClick={speakLastResponse} disabled={busy || opening || preparing || recording || transcribing || !messages.some((message) => message.role === "assistant" && message.content.trim())}>
          <Volume2 size={16} />
          {speaking ? t("voice.stop") : t("chat.speak")}
        </button>
      </aside>
    </section>
  );
}
