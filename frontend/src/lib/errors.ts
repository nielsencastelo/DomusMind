import { ApiError } from "@/lib/api";
import type { TranslationKey } from "@/hooks/useI18n";

const CODES: Record<string, TranslationKey> = {
  history_disabled: "history.disabled",
  no_source: "error.no_source",
  bad_cursor: "error.bad_cursor",
  source_unavailable: "error.source_unavailable",
  forbidden_area: "access.denied",
  share_not_confirmed: "error.share",
  secret: "error.secret",
  memory_full: "error.memory_full",
  stale_version: "error.stale",
  already_decided: "error.decided",
  expired: "error.expired",
  blocked: "error.blocked",
  consent_required: "error.consent",
};

/** Texto traduzido de uma falha, pelo código estável do servidor. */
export function errorKey(e: unknown, invalid: TranslationKey = "error.invalid"): TranslationKey {
  if (!(e instanceof ApiError)) return "history.offline";
  return CODES[e.code] ?? (e.status === 403 ? "access.denied" : e.status === 422 ? invalid : e.status === 404 ? "error.gone" : "history.offline");
}
