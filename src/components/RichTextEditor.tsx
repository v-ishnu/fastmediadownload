"use client";

import { useEffect, useRef, useState } from "react";
import {
  AlignCenter,
  AlignJustify,
  AlignLeft,
  AlignRight,
  Bold,
  Eye,
  Italic,
  Link2,
  List,
  ListOrdered,
  Minus,
  PencilLine,
  Quote,
  Redo2,
  Table2,
  Underline,
  Undo2,
} from "@/components/icons/VuesaxIcon";

import { RichContentRenderer } from "./RichContentRenderer";

interface RichTextEditorProps {
  value: string;
  onChange: (html: string) => void;
}

export function RichTextEditor({ value, onChange }: RichTextEditorProps) {
  const editorRef = useRef<HTMLDivElement | null>(null);
  const [previewMode, setPreviewMode] = useState(false);

  // Sync incoming value when switching pages or resetting editor
  useEffect(() => {
    if (!previewMode && editorRef.current && editorRef.current.innerHTML !== value) {
      editorRef.current.innerHTML = value || "";
    }
  }, [value, previewMode]);

  const exec = (command: string, commandValue?: string) => {
    if (previewMode) return;
    editorRef.current?.focus();
    document.execCommand(command, false, commandValue);
    if (editorRef.current) {
      onChange(editorRef.current.innerHTML);
    }
  };

  const handleLink = () => {
    const raw = window.prompt("Enter URL (https://..., http://..., mailto:..., or /path):");
    if (!raw) return;
    const trimmed = raw.trim();
    const compact = trimmed.replace(/[\x00-\x20\x7f]+/g, "").toLowerCase();
    if (
      !compact.startsWith("https://") &&
      !compact.startsWith("http://") &&
      !compact.startsWith("mailto:") &&
      !compact.startsWith("/")
    ) {
      window.alert("Only http, https, mailto, or relative '/' links are allowed.");
      return;
    }
    exec("createLink", trimmed);
  };

  const handleInsertTable = () => {
    const tableHtml =
      "<table><thead><tr><th>Column 1</th><th>Column 2</th><th>Column 3</th></tr></thead>" +
      "<tbody><tr><td>Value</td><td>Value</td><td>Value</td></tr>" +
      "<tr><td>Value</td><td>Value</td><td>Value</td></tr></tbody></table><p><br></p>";
    exec("insertHTML", tableHtml);
  };

  const btnClass =
    "inline-flex h-8 w-8 items-center justify-center rounded-md border border-transparent text-[var(--fg-muted)] transition-colors hover:border-[var(--border)] hover:bg-[var(--surface)] hover:text-[var(--fg)] disabled:opacity-40";

  return (
    <div className="overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)]">
      {/* Editor Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] bg-[var(--surface-muted)] px-2.5 py-2">
        <div className="flex flex-wrap items-center gap-0.5">
          <button type="button" title="Undo" disabled={previewMode} onClick={() => exec("undo")} className={btnClass}>
            <Undo2 className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Redo" disabled={previewMode} onClick={() => exec("redo")} className={btnClass}>
            <Redo2 className="h-3.5 w-3.5" />
          </button>

          <span className="mx-1 h-4 w-px bg-[var(--border)]" />

          <select
            aria-label="Block format"
            disabled={previewMode}
            defaultValue="P"
            onChange={(e) => {
              exec("formatBlock", e.target.value);
              e.target.value = "P";
            }}
            className="h-8 rounded-md border border-[var(--border)] bg-[var(--surface)] px-2 text-xs font-medium text-[var(--fg)] focus:border-[var(--border-strong)] focus:outline-none disabled:opacity-40"
          >
            <option value="P">Paragraph</option>
            <option value="H1">Heading 1</option>
            <option value="H2">Heading 2</option>
            <option value="H3">Heading 3</option>
            <option value="H4">Heading 4</option>
            <option value="H5">Heading 5</option>
            <option value="H6">Heading 6</option>
          </select>

          <button type="button" title="Heading 1" disabled={previewMode} onClick={() => exec("formatBlock", "H1")} className={btnClass}>
            <span className="text-[11px] font-semibold leading-none tracking-tight">H1</span>
          </button>
          <button type="button" title="Heading 2" disabled={previewMode} onClick={() => exec("formatBlock", "H2")} className={btnClass}>
            <span className="text-[11px] font-semibold leading-none tracking-tight">H2</span>
          </button>
          <button type="button" title="Heading 3" disabled={previewMode} onClick={() => exec("formatBlock", "H3")} className={btnClass}>
            <span className="text-[11px] font-semibold leading-none tracking-tight">H3</span>
          </button>

          <span className="mx-1 h-4 w-px bg-[var(--border)]" />

          <button type="button" title="Bold" disabled={previewMode} onClick={() => exec("bold")} className={btnClass}>
            <Bold className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Italic" disabled={previewMode} onClick={() => exec("italic")} className={btnClass}>
            <Italic className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Underline" disabled={previewMode} onClick={() => exec("underline")} className={btnClass}>
            <Underline className="h-3.5 w-3.5" />
          </button>

          <span className="mx-1 h-4 w-px bg-[var(--border)]" />

          <button type="button" title="Bulleted list" disabled={previewMode} onClick={() => exec("insertUnorderedList")} className={btnClass}>
            <List className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Numbered list" disabled={previewMode} onClick={() => exec("insertOrderedList")} className={btnClass}>
            <ListOrdered className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Blockquote" disabled={previewMode} onClick={() => exec("formatBlock", "BLOCKQUOTE")} className={btnClass}>
            <Quote className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Insert link" disabled={previewMode} onClick={handleLink} className={btnClass}>
            <Link2 className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Insert table" disabled={previewMode} onClick={handleInsertTable} className={btnClass}>
            <Table2 className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Horizontal separator" disabled={previewMode} onClick={() => exec("insertHorizontalRule")} className={btnClass}>
            <Minus className="h-3.5 w-3.5" />
          </button>

          <span className="mx-1 h-4 w-px bg-[var(--border)]" />

          <button type="button" title="Align left" disabled={previewMode} onClick={() => exec("justifyLeft")} className={btnClass}>
            <AlignLeft className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Align center" disabled={previewMode} onClick={() => exec("justifyCenter")} className={btnClass}>
            <AlignCenter className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Align right" disabled={previewMode} onClick={() => exec("justifyRight")} className={btnClass}>
            <AlignRight className="h-3.5 w-3.5" />
          </button>
          <button type="button" title="Justify" disabled={previewMode} onClick={() => exec("justifyFull")} className={btnClass}>
            <AlignJustify className="h-3.5 w-3.5" />
          </button>
        </div>

        <button
          type="button"
          onClick={() => setPreviewMode((p) => !p)}
          className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors ${
            previewMode
              ? "border-[var(--accent)] bg-[var(--accent)] text-[var(--accent-fg)]"
              : "border-[var(--border)] bg-[var(--surface)] text-[var(--fg)] hover:border-[var(--border-strong)]"
          }`}
        >
          {previewMode ? <PencilLine className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
          {previewMode ? "Edit" : "Preview"}
        </button>
      </div>

      {/* Editor / Preview Area */}
      {previewMode ? (
        <div className="min-h-[340px] bg-[var(--surface)] p-6">
          <RichContentRenderer html={value} />
        </div>
      ) : (
        <div
          ref={editorRef}
          contentEditable
          suppressContentEditableWarning
          onInput={() => {
            if (editorRef.current) onChange(editorRef.current.innerHTML);
          }}
          className="min-h-[340px] bg-[var(--surface)] p-6 text-sm leading-relaxed text-[var(--fg)] focus:outline-none [&_h1]:text-2xl [&_h1]:font-bold [&_h2]:mt-5 [&_h2]:text-base [&_h2]:font-semibold [&_h3]:mt-4 [&_h3]:text-sm [&_h3]:font-semibold [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_a]:underline [&_blockquote]:border-l-2 [&_blockquote]:border-[var(--border-strong)] [&_blockquote]:pl-4 [&_blockquote]:italic [&_hr]:my-4 [&_hr]:border-[var(--border)] [&_table]:my-3 [&_table]:w-full [&_table]:border-collapse [&_th]:border [&_th]:border-[var(--border)] [&_th]:bg-[var(--surface-muted)] [&_th]:px-3 [&_th]:py-2 [&_td]:border [&_td]:border-[var(--border)] [&_td]:px-3 [&_td]:py-2"
        />
      )}
    </div>
  );
}
