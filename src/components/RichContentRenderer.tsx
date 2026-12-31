"use client";

import { useMemo } from "react";

const ALLOWED_TAGS = new Set([
  "H1", "H2", "H3", "H4", "H5", "H6",
  "P", "BR", "HR",
  "STRONG", "B", "EM", "I", "U", "S",
  "BLOCKQUOTE", "CODE", "PRE",
  "UL", "OL", "LI",
  "A",
  "TABLE", "THEAD", "TBODY", "TR", "TH", "TD",
  "DIV", "SPAN",
]);

const DROP_TAGS = new Set(["SCRIPT", "STYLE", "IFRAME", "OBJECT", "EMBED", "SVG", "MATH", "NOSCRIPT"]);

function sanitizeHref(raw: string): string | null {
  const val = raw.trim();
  if (!val) return null;
  const compact = val.replace(/[\x00-\x20\x7f]+/g, "").toLowerCase();
  if (compact.startsWith("/") || compact.startsWith("#") || compact.startsWith("mailto:")) {
    return val;
  }
  try {
    const parsed = new URL(val);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") return val;
  } catch {
    return null;
  }
  return null;
}

export function sanitizeClientHtml(rawHtml: string): string {
  if (!rawHtml) return "";
  if (typeof window === "undefined" || typeof DOMParser === "undefined") {
    // SSR fallback: content is already strictly allowlist-sanitized by backend PageService.
    // Still strip any script/style/event-handler tokens defensively.
    return rawHtml
      .replace(/<(script|style|iframe|object|embed|svg)[\s\S]*?<\/\1>/gi, "")
      .replace(/\s+on[a-z]+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, "")
      .replace(/javascript\s*:/gi, "");
  }

  const doc = new DOMParser().parseFromString(rawHtml, "text/html");
  const cleanNode = (node: Node): void => {
    const children = Array.from(node.childNodes);
    for (const child of children) {
      if (child.nodeType !== Node.ELEMENT_NODE) continue;
      const el = child as Element;
      const tag = el.tagName.toUpperCase();
      if (DROP_TAGS.has(tag)) {
        el.remove();
        continue;
      }
      if (!ALLOWED_TAGS.has(tag)) {
        cleanNode(el);
        el.replaceWith(...Array.from(el.childNodes));
        continue;
      }
      for (const attr of Array.from(el.attributes)) {
        const name = attr.name.toLowerCase();
        if (name.startsWith("on")) {
          el.removeAttribute(attr.name);
        } else if (tag === "A" && name === "href") {
          const safe = sanitizeHref(attr.value);
          if (safe) el.setAttribute("href", safe);
          else el.removeAttribute("href");
        } else if (tag === "A" && name === "target" && attr.value === "_blank") {
          el.setAttribute("rel", "noopener noreferrer");
        } else if ((tag === "TD" || tag === "TH") && (name === "colspan" || name === "rowspan")) {
          if (!/^\d+$/.test(attr.value.trim())) el.removeAttribute(attr.name);
        } else if (name === "title") {
          // allowed
        } else if (name === "style") {
          const match = attr.value.match(/text-align\s*:\s*(left|center|right|justify)/i);
          if (match) el.setAttribute("style", `text-align: ${match[1].toLowerCase()}`);
          else el.removeAttribute("style");
        } else if (name !== "rel") {
          el.removeAttribute(attr.name);
        }
      }
      cleanNode(el);
    }
  };
  cleanNode(doc.body);
  return doc.body.innerHTML;
}

interface RichContentRendererProps {
  html: string;
  className?: string;
}

export function RichContentRenderer({ html, className = "" }: RichContentRendererProps) {
  const safeHtml = useMemo(() => sanitizeClientHtml(html), [html]);

  return (
    <div
      className={`cms-prose space-y-4 text-sm leading-relaxed text-[var(--fg-muted)] [&_h1]:text-2xl [&_h1]:font-bold [&_h1]:text-[var(--fg)] [&_h2]:mt-6 [&_h2]:text-base [&_h2]:font-semibold [&_h2]:text-[var(--fg)] [&_h3]:mt-4 [&_h3]:text-sm [&_h3]:font-semibold [&_h3]:text-[var(--fg)] [&_h4]:font-semibold [&_h4]:text-[var(--fg)] [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:space-y-1 [&_ol]:list-decimal [&_ol]:pl-5 [&_ol]:space-y-1 [&_a]:font-medium [&_a]:text-[var(--fg)] [&_a]:underline [&_a]:underline-offset-2 [&_blockquote]:border-l-2 [&_blockquote]:border-[var(--border-strong)] [&_blockquote]:pl-4 [&_blockquote]:italic [&_hr]:border-[var(--border)] [&_table]:w-full [&_table]:border-collapse [&_table]:text-left [&_th]:border [&_th]:border-[var(--border)] [&_th]:bg-[var(--surface-muted)] [&_th]:px-3 [&_th]:py-2 [&_th]:font-semibold [&_th]:text-[var(--fg)] [&_td]:border [&_td]:border-[var(--border)] [&_td]:px-3 [&_td]:py-2 ${className}`}
      dangerouslySetInnerHTML={{ __html: safeHtml }}
    />
  );
}
