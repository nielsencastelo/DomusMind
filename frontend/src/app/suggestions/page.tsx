"use client";

import { useAccess } from "@/components/access";
import { Alerts } from "@/components/alerts";
import { Proposals } from "@/components/proposals";
import { useI18n } from "@/hooks/useI18n";

export default function SuggestionsPage() {
  const { t } = useI18n();
  const { user } = useAccess();
  return <div className="grid min-w-0 grid-cols-1 gap-8"><h1 className="page-title">{t("nav.suggestions")}</h1>
    {user ? <><Proposals /><Alerts /></> : <p role="alert">{t("access.denied")}</p>}</div>;
}
