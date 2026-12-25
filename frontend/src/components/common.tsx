"use client";

import { useRef, useState } from "react";
import { useI18n, type TranslationKey } from "@/hooks/useI18n";
import { errorKey } from "@/lib/errors";

/** Uma ação por vez: o segundo clique é ignorado enquanto a primeira não termina. */
export function useAction() {
  const running = useRef(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<{ text: TranslationKey; bad: boolean }>();
  async function run(work: () => Promise<TranslationKey | void>, failed?: () => void) {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setNotice(undefined);
    try {
      const text = await work();
      if (text) setNotice({ text, bad: false });
    } catch (e) {
      setNotice({ text: errorKey(e), bad: true });
      failed?.();
    } finally {
      running.current = false;
      setBusy(false);
    }
  }
  return { run, busy, notice };
}

export function Notice({ value }: { value: { text: TranslationKey; bad: boolean } | undefined }) {
  const { t } = useI18n();
  return value ? <p role={value.bad ? "alert" : "status"}>{t(value.text)}</p> : null;
}

/** Botão que pede confirmação no próprio lugar. */
export function Confirm({ label, warning, disabled, onConfirm }: {
  label: string; warning: string; disabled?: boolean; onConfirm: () => void;
}) {
  const { t } = useI18n();
  const [asking, setAsking] = useState(false);
  if (!asking) return <button type="button" className="btn btn-secondary" disabled={disabled} onClick={() => setAsking(true)}>{label}</button>;
  return <span role="group" aria-label={label} className="flex flex-wrap items-center gap-2">
    <span>{warning}</span>
    <button type="button" className="btn" autoFocus disabled={disabled} onClick={() => { setAsking(false); onConfirm(); }}>{t("common.confirm")}</button>
    <button type="button" className="btn btn-secondary" onClick={() => setAsking(false)}>{t("common.cancel")}</button>
  </span>;
}

export function useTime() {
  const { locale } = useI18n();
  return (time: string) => new Date(time).toLocaleString(locale, { dateStyle: "short", timeStyle: "short", hourCycle: "h23" });
}
