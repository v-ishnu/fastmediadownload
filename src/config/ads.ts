const rawClientId = (process.env.NEXT_PUBLIC_ADSENSE_CLIENT_ID || "").trim();
const rawEnabled = (process.env.NEXT_PUBLIC_ADSENSE_ENABLED || "false").trim().toLowerCase();

const VALID_CLIENT_ID_RE = /^ca-pub-\d{10,20}$/;

export const ADSENSE_CLIENT_ID = VALID_CLIENT_ID_RE.test(rawClientId) ? rawClientId : "";
export const ADSENSE_ENABLED = rawEnabled === "true" && ADSENSE_CLIENT_ID.length > 0;

export const AD_SLOTS = {
  homepageTop: (process.env.NEXT_PUBLIC_ADSENSE_SLOT_HOME_TOP || "").trim(),
  homepageMid: (process.env.NEXT_PUBLIC_ADSENSE_SLOT_HOME_MID || "").trim(),
  toolAfterIntro: (process.env.NEXT_PUBLIC_ADSENSE_SLOT_TOOL_INTRO || "").trim(),
  toolAfterResult: (process.env.NEXT_PUBLIC_ADSENSE_SLOT_TOOL_AFTER || "").trim(),
} as const;

export function isValidAdSlot(slotId: string | undefined): slotId is string {
  return Boolean(slotId && /^\d{6,20}$/.test(slotId));
}
