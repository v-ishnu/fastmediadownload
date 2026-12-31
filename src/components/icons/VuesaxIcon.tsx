import type { HTMLAttributes, SVGProps } from "react";

/**
 * Centralized Vuesax Linear icon system exported from Figma
 * (file: NxV0pG3jFoV3KfZObxsRtx, page: 2898:35492 Linear).
 *
 * Custom 24x24 SVGs matching Vuesax Linear 1.5px stroke styling:
 * - List, ListOrdered, Table2, Wrench
 * - Loader2 is a CSS animated spinner matching Linear stroke weight.
 * - Heading1/2/3 are rendered as H1/H2/H3 text labels in RichTextEditor.
 */

export interface VuesaxIconProps extends Omit<SVGProps<SVGSVGElement>, "name"> {
  strokeWidth?: number;
}

export type VuesaxIconName =
  | "AlertCircle"
  | "AlignCenter"
  | "AlignJustify"
  | "AlignLeft"
  | "AlignRight"
  | "ArrowDownToLine"
  | "ArrowRight"
  | "ArrowUp"
  | "Bold"
  | "Check"
  | "CheckCircle2"
  | "ChevronDown"
  | "ChevronRight"
  | "ClipboardPaste"
  | "Clock"
  | "Cpu"
  | "Download"
  | "ExternalLink"
  | "Eye"
  | "FileAudio"
  | "FileText"
  | "FileVideo"
  | "FolderArchive"
  | "Gauge"
  | "Image"
  | "Italic"
  | "Layers"
  | "Link2"
  | "List"
  | "ListOrdered"
  | "Lock"
  | "LogOut"
  | "Menu"
  | "Minus"
  | "Monitor"
  | "Moon"
  | "PencilLine"
  | "Quote"
  | "Redo2"
  | "RefreshCw"
  | "RotateCcw"
  | "Save"
  | "Search"
  | "Send"
  | "Settings2"
  | "Shield"
  | "ShieldCheck"
  | "SlidersHorizontal"
  | "Sparkles"
  | "Sun"
  | "Table2"
  | "Trash2"
  | "Underline"
  | "Undo2"
  | "UserCircle2"
  | "Wrench"
  | "X";

function renderPaths(name: VuesaxIconName, strokeWidth: number) {
  switch (name) {
    case "AlertCircle": // Figma 3195:832 (vuesax/linear/info-circle)
      return (
        <>
          <path d="M12 22C17.5 22 22 17.5 22 12C22 6.5 17.5 2 12 2C6.5 2 2 6.5 2 12C2 17.5 6.5 22 12 22Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12 8V13" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11.9945 16H12.0035" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "AlignCenter": // Figma 3195:949 (vuesax/linear/textalign-center)
      return (
        <>
          <path d="M3 4.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7.26001 9.5H16.74" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 14.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7.26001 19.5H16.74" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "AlignJustify": // Figma 3195:956 (vuesax/linear/textalign-justifycenter)
      return (
        <>
          <path d="M3 4.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 9.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 14.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 19.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "AlignLeft": // Figma 3195:947 (vuesax/linear/textalign-left)
      return (
        <>
          <path d="M3 4.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 9.5H12.47" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 14.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 19.5H12.47" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "AlignRight": // Figma 3195:951 (vuesax/linear/textalign-right)
      return (
        <>
          <path d="M3 4.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11.53 9.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 14.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11.53 19.5H21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ArrowDownToLine": // Figma 3195:982 (vuesax/linear/frame)
      return (
        <>
          <path d="M16.44 8.8999C20.04 9.2099 21.51 11.0599 21.51 15.1099V15.2399C21.51 19.7099 19.72 21.4999 15.25 21.4999H8.73998C4.26998 21.4999 2.47998 19.7099 2.47998 15.2399V15.1099C2.47998 11.0899 3.92998 9.2399 7.46998 8.9099" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12 2V14.88" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.35 12.6499L12 15.9999L8.65002 12.6499" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ArrowRight": // Figma 3195:962 (vuesax/linear/arrow-right)
      return (
        <>
          <path d="M14.4301 5.92993L20.5001 11.9999L14.4301 18.0699" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3.5 12H20.33" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ArrowUp": // Figma 3195:963 (vuesax/linear/arrow-up)
      return (
        <>
          <path d="M18.0701 9.57L12.0001 3.5L5.93005 9.57" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12 20.4999V3.66992" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Bold": // Figma 3195:948 (vuesax/linear/text-bold)
      return (
        <>
          <path d="M4.87988 4.5C4.87988 3.4 5.77988 2.5 6.87988 2.5H11.9999C14.6199 2.5 16.7499 4.63 16.7499 7.25C16.7499 9.87 14.6199 12 11.9999 12H4.87988V4.5Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M4.87988 12H14.3799C16.9999 12 19.1299 14.13 19.1299 16.75C19.1299 19.37 16.9999 21.5 14.3799 21.5H6.87988C5.77988 21.5 4.87988 20.6 4.87988 19.5V12V12Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Check": // Figma 3195:891 (vuesax/linear/check)
      return (
        <>
          <path d="M11.02 19.5H7.5C6.88 19.5 6.33 19.48 5.84 19.41C3.21 19.12 2.5 17.88 2.5 14.5V9.5C2.5 6.12 3.21 4.88 5.84 4.59C6.33 4.52 6.88 4.5 7.5 4.5H10.96" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.02 4.5H16.5C17.12 4.5 17.67 4.52 18.16 4.59C20.79 4.88 21.5 6.12 21.5 9.5V14.5C21.5 17.88 20.79 19.12 18.16 19.41C17.67 19.48 17.12 19.5 16.5 19.5H15.02" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15 2V22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8 8.5V15.5" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "CheckCircle2": // Figma 3195:827 (vuesax/linear/tick-circle)
      return (
        <>
          <path d="M12 22C17.5 22 22 17.5 22 12C22 6.5 17.5 2 12 2C6.5 2 2 6.5 2 12C2 17.5 6.5 22 12 22Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7.75 12L10.58 14.83L16.25 9.17004" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ChevronDown": // Figma 3195:968 (vuesax/linear/arrow-down)
      return (
        <>
          <path d="M19.9201 8.94995L13.4001 15.47C12.6301 16.24 11.3701 16.24 10.6001 15.47L4.08008 8.94995" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ChevronRight": // Figma 3195:971 (vuesax/linear/arrow-right)
      return (
        <>
          <path d="M8.91003 19.9201L15.43 13.4001C16.2 12.6301 16.2 11.3701 15.43 10.6001L8.91003 4.08008" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ClipboardPaste": // Figma 3195:664 (vuesax/linear/clipboard-import)
      return (
        <>
          <path d="M10 6H14C16 6 16 5 16 4C16 2 15 2 14 2H10C9 2 8 2 8 4C8 6 9 6 10 6Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M14 22H9C4 22 3 20 3 16V10C3 5.44002 4.67 4.20002 8 4.02002" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M16 4.02002C19.33 4.20002 21 5.43002 21 10V15" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M21 19V22H18" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15 16L20.96 21.96" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Clock": // Figma 3195:807 (vuesax/linear/clock)
      return (
        <>
          <path d="M12 9.66003V12.45L13.4 13.85" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M5.5 12C5.5 8.41 8.41 5.5 12 5.5C15.59 5.5 18.5 8.41 18.5 12C18.5 14.08 17.52 15.94 16 17.13H15.99C14.89 17.99 13.51 18.5 12 18.5C10.51 18.5 9.14 18 8.04 17.15H8.03C6.49 15.96 5.5 14.1 5.5 12Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8.03003 17.15H8.04003C9.14003 18 10.51 18.5 12 18.5C13.51 18.5 14.89 17.99 15.99 17.13H16L15.49 19.6C15 21.5 13.9 22 12.55 22H11.46C10.11 22 9.00003 21.5 8.52003 19.59L8.03003 17.15Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8.03003 6.85H8.04003C9.14003 6 10.51 5.5 12 5.5C13.51 5.5 14.89 6.01 15.99 6.87H16L15.49 4.4C15 2.5 13.9 2 12.55 2H11.46C10.11 2 9.00003 2.5 8.52003 4.41L8.03003 6.85Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Cpu": // Figma 3195:795 (vuesax/linear/cpu)
      return (
        <>
          <path d="M9.6 20H14.4C18.4 20 20 18.4 20 14.4V9.6C20 5.6 18.4 4 14.4 4H9.6C5.6 4 4 5.6 4 9.6V14.4C4 18.4 5.6 20 9.6 20Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M10.5 17H13.5C16 17 17 16 17 13.5V10.5C17 8 16 7 13.5 7H10.5C8 7 7 8 7 10.5V13.5C7 16 8 17 10.5 17Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8.01001 4V2" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12 4V2" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M16 4V2" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M20 8H22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M20 12H22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M20 16H22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M16 20V22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12.01 20V22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8.01001 20V22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M2 8H4" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M2 12H4" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M2 16H4" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Download": // Figma 3195:998 (vuesax/linear/import)
      return (
        <>
          <path d="M9.31995 11.6799L11.8799 14.2399L14.4399 11.6799" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11.88 4V14.17" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M20 12.1799C20 16.5999 17 20.1799 12 20.1799C7 20.1799 4 16.5999 4 12.1799" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ExternalLink": // Figma 3195:994 (vuesax/linear/export)
      return (
        <>
          <path d="M13 11L21.2 2.80005" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M22 6.8V2H17.2" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11 2H9C4 2 2 4 2 9V15C2 20 4 22 9 22H15C20 22 22 20 22 15V13" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Eye": // Figma 3195:895 (vuesax/linear/eye)
      return (
        <>
          <path d="M15.58 12C15.58 13.98 13.98 15.58 12 15.58C10.02 15.58 8.42004 13.98 8.42004 12C8.42004 10.02 10.02 8.42004 12 8.42004C13.98 8.42004 15.58 10.02 15.58 12Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12 20.27C15.53 20.27 18.82 18.19 21.11 14.59C22.01 13.18 22.01 10.81 21.11 9.39997C18.82 5.79997 15.53 3.71997 12 3.71997C8.46997 3.71997 5.17997 5.79997 2.88997 9.39997C1.98997 10.81 1.98997 13.18 2.88997 14.59C5.17997 18.19 8.46997 20.27 12 20.27Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "FileAudio": // Figma 3195:201 (vuesax/linear/music-square)
      return (
        <>
          <path d="M22 15V9C22 4 20 2 15 2H9C4 2 2 4 2 9V15C2 20 4 22 9 22H15C20 22 22 20 22 15Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M9.98999 15.54C9.98999 16.4071 9.28707 17.11 8.41998 17.11C7.5529 17.11 6.84998 16.4071 6.84998 15.54C6.84998 14.6729 7.5529 13.97 8.41998 13.97C9.28707 13.97 9.98999 14.6729 9.98999 15.54Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.75 14.49V8.34997C15.75 7.03997 14.93 6.86002 14.1 7.09002L10.96 7.95001C10.39 8.11001 10 8.56002 10 9.21002V10.31V11.05V15.55" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.75 14.4899C15.75 15.357 15.0471 16.0599 14.18 16.0599C13.3129 16.0599 12.61 15.357 12.61 14.4899C12.61 13.6228 13.3129 12.9199 14.18 12.9199C15.0471 12.9199 15.75 13.6228 15.75 14.4899Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M9.98999 11.04L15.75 9.46997" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "FileText": // Figma 3195:650 (vuesax/linear/document-text)
      return (
        <>
          <path d="M22 10V15C22 20 20 22 15 22H9C4 22 2 20 2 15V9C2 4 4 2 9 2H14" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M22 10H18C15 10 14 9 14 6V2L22 10Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7 13H13" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7 17H11" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "FileVideo": // Figma 3195:593 (vuesax/linear/video-square)
      return (
        <>
          <path d="M9 22H15C20 22 22 20 22 15V9C22 4 20 2 15 2H9C4 2 2 4 2 9V15C2 20 4 22 9 22Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M9.1001 12V10.52C9.1001 8.60999 10.4501 7.83999 12.1001 8.78999L13.3801 9.52999L14.6601 10.27C16.3101 11.22 16.3101 12.78 14.6601 13.73L13.3801 14.47L12.1001 15.21C10.4501 16.16 9.1001 15.38 9.1001 13.48V12Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "FolderArchive": // Figma 3195:867 (vuesax/linear/archive)
      return (
        <>
          <path d="M19.5 10.22V19C19.5 21 19 22 16.5 22H7.5C5 22 4.5 21 4.5 19V10.22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M5 2H19C21 2 22 3 22 5V7C22 9 21 10 19 10H5C3 10 2 9 2 7V5C2 3 3 2 5 2Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M10.18 14H13.82" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Gauge": // Figma 3195:408 (vuesax/linear/speedometer)
      return (
        <>
          <path d="M19.14 19.5C20.91 17.7 22 15.22 22 12.5C22 6.98 17.52 2.5 12 2.5C6.48 2.5 2 6.98 2 12.5C2 15.22 3.08 17.68 4.84 19.49" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.38 18.12C15.38 19.9867 13.8667 21.5 12 21.5C10.1333 21.5 8.62 19.9867 8.62 18.12C8.62 16.2533 10.1333 14.74 12 14.74C13.8667 14.74 15.38 16.2533 15.38 18.12Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.25 12H16C16.82 12 17.5 11.33 17.5 10.5C17.5 9.68 16.82 9 16 9C15.18 9 14.5 9.67 14.5 10.5V11.25C14.5 11.66 14.84 12 15.25 12Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Image": // Figma 3195:596 (vuesax/linear/gallery)
      return (
        <>
          <path d="M9 22H15C20 22 22 20 22 15V9C22 4 20 2 15 2H9C4 2 2 4 2 9V15C2 20 4 22 9 22Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11 8C11 9.10457 10.1046 10 9 10C7.89543 10 7 9.10457 7 8C7 6.89543 7.89543 6 9 6C10.1046 6 11 6.89543 11 8Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M2.67004 18.9501L7.60004 15.6401C8.39004 15.1101 9.53004 15.1701 10.24 15.7801L10.57 16.0701C11.35 16.7401 12.61 16.7401 13.39 16.0701L17.55 12.5001C18.33 11.8301 19.59 11.8301 20.37 12.5001L22 13.9001" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Italic": // Figma 3195:942 (vuesax/linear/text-italic)
      return (
        <>
          <path d="M9.62012 3H18.8701" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M5.12012 21H14.3701" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M14.25 3L9.75 21" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Layers": // Figma 3195:642 (vuesax/linear/layer)
      return (
        <>
          <path d="M13.01 2.92007L18.91 5.54007C20.61 6.29007 20.61 7.53007 18.91 8.28007L13.01 10.9001C12.34 11.2001 11.24 11.2001 10.57 10.9001L4.67 8.28007C2.97 7.53007 2.97 6.29007 4.67 5.54007L10.57 2.92007C11.24 2.62007 12.34 2.62007 13.01 2.92007Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 11C3 11.84 3.63 12.81 4.4 13.15L11.19 16.17C11.71 16.4 12.3 16.4 12.81 16.17L19.6 13.15C20.37 12.81 21 11.84 21 11" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 16C3 16.93 3.55 17.77 4.4 18.15L11.19 21.17C11.71 21.4 12.3 21.4 12.81 21.17L19.6 18.15C20.45 17.77 21 16.93 21 16" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Link2": // Figma 3195:952 (vuesax/linear/link-2)
      return (
        <>
          <path d="M13.0601 10.9399C15.3101 13.1899 15.3101 16.8299 13.0601 19.0699C10.8101 21.3099 7.17009 21.3199 4.93009 19.0699C2.69009 16.8199 2.68009 13.1799 4.93009 10.9399" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M10.59 13.4099C8.24996 11.0699 8.24996 7.26988 10.59 4.91988C12.93 2.56988 16.73 2.57988 19.08 4.91988C21.43 7.25988 21.42 11.0599 19.08 13.4099" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Lock": // Figma 3195:455 (vuesax/linear/lock)
      return (
        <>
          <path d="M6 10V8C6 4.69 7 2 12 2C17 2 18 4.69 18 8V10" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M17 22H7C3 22 2 21 2 17V15C2 11 3 10 7 10H17C21 10 22 11 22 15V17C22 21 21 22 17 22Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.9965 16H16.0054" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11.9955 16H12.0045" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7.99451 16H8.00349" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "LogOut": // Figma 3195:990 (vuesax/linear/logout)
      return (
        <>
          <path d="M8.90002 7.55999C9.21002 3.95999 11.06 2.48999 15.11 2.48999H15.24C19.71 2.48999 21.5 4.27999 21.5 8.74999V15.27C21.5 19.74 19.71 21.53 15.24 21.53H15.11C11.09 21.53 9.24002 20.08 8.91002 16.54" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15 12H3.62" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M5.85 8.6499L2.5 11.9999L5.85 15.3499" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Menu": // Figma 3195:859 (vuesax/linear/menu)
      return (
        <>
          <path d="M3 7H21" strokeWidth={strokeWidth} strokeLinecap="round" stroke="currentColor"/>
          <path d="M3 12H21" strokeWidth={strokeWidth} strokeLinecap="round" stroke="currentColor"/>
          <path d="M3 17H21" strokeWidth={strokeWidth} strokeLinecap="round" stroke="currentColor"/>
        </>
      );
    case "Minus": // Figma 3195:835 (vuesax/linear/minus)
      return (
        <>
          <path d="M6 12H18" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Monitor": // Figma 3195:796 (vuesax/linear/monitor)
      return (
        <>
          <path d="M6.44 2H17.55C21.11 2 22 2.89 22 6.44V12.77C22 16.33 21.11 17.21 17.56 17.21H6.44C2.89 17.22 2 16.33 2 12.78V6.44C2 2.89 2.89 2 6.44 2Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12 17.22V22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M2 13H22" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7.5 22H16.5" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Moon": // Figma 3195:926 (vuesax/linear/moon)
      return (
        <>
          <path d="M2.03009 12.42C2.39009 17.57 6.76009 21.76 11.9901 21.99C15.6801 22.15 18.9801 20.43 20.9601 17.72C21.7801 16.61 21.3401 15.87 19.9701 16.12C19.3001 16.24 18.6101 16.29 17.8901 16.26C13.0001 16.06 9.00009 11.97 8.98009 7.13996C8.97009 5.83996 9.24009 4.60996 9.73009 3.48996C10.2701 2.24996 9.62009 1.65996 8.37009 2.18996C4.41009 3.85996 1.70009 7.84996 2.03009 12.42Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "PencilLine": // Figma 3195:658 (vuesax/linear/edit-2)
      return (
        <>
          <path d="M13.26 3.59997L5.04997 12.29C4.73997 12.62 4.43997 13.27 4.37997 13.72L4.00997 16.96C3.87997 18.13 4.71997 18.93 5.87997 18.73L9.09997 18.18C9.54997 18.1 10.18 17.77 10.49 17.43L18.7 8.73997C20.12 7.23997 20.76 5.52997 18.55 3.43997C16.35 1.36997 14.68 2.09997 13.26 3.59997Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11.89 5.05005C12.32 7.81005 14.56 9.92005 17.34 10.2" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M3 22H21" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Quote": // Figma 3195:501 (vuesax/linear/quote-up)
      return (
        <>
          <path d="M2 12.3501H7.79999C9.32999 12.3501 10.38 13.5101 10.38 14.9301V18.1501C10.38 19.5701 9.32999 20.7301 7.79999 20.7301H4.58002C3.16002 20.7301 2 19.5701 2 18.1501V12.3501" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M2 12.35C2 6.29998 3.13003 5.30003 6.53003 3.28003" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M13.6299 12.3501H19.4299C20.9599 12.3501 22.0099 13.5101 22.0099 14.9301V18.1501C22.0099 19.5701 20.9599 20.7301 19.4299 20.7301H16.2099C14.7899 20.7301 13.6299 19.5701 13.6299 18.1501V12.3501" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M13.6299 12.35C13.6299 6.29998 14.7599 5.30003 18.1599 3.28003" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Redo2": // Figma 3195:977 (vuesax/linear/redo)
      return (
        <>
          <path d="M16.8701 18.3101H8.87012C6.11012 18.3101 3.87012 16.0701 3.87012 13.3101C3.87012 10.5501 6.11012 8.31006 8.87012 8.31006H19.8701" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M17.5701 10.8099L20.1301 8.24994L17.5701 5.68994" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "RefreshCw": // Figma 3195:1000 (vuesax/linear/refresh-2)
      return (
        <>
          <path d="M22 12C22 17.52 17.52 22 12 22C6.48 22 3.11 16.44 3.11 16.44M3.11 21.44V16.44H7.63M2 12C2 6.48 6.44 2 12 2C18.67 2 22 7.56 22 7.56M17.56 7.56H22V2.56" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "RotateCcw": // Figma 3195:981 (vuesax/linear/rotate-left)
      return (
        <>
          <path d="M9.11008 5.0799C9.98008 4.8199 10.9401 4.6499 12.0001 4.6499C16.7901 4.6499 20.6701 8.5299 20.6701 13.3199C20.6701 18.1099 16.7901 21.9899 12.0001 21.9899C7.21008 21.9899 3.33008 18.1099 3.33008 13.3199C3.33008 11.5399 3.87008 9.8799 4.79008 8.4999" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7.87012 5.32L10.7601 2" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M7.87012 5.32007L11.2401 7.78007" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Save": // Figma 3195:341 (vuesax/linear/save-2)
      return (
        <>
          <path d="M12.89 5.87988H5.10999C3.39999 5.87988 2 7.27987 2 8.98987V20.3499C2 21.7999 3.04 22.4199 4.31 21.7099L8.23999 19.5199C8.65999 19.2899 9.34 19.2899 9.75 19.5199L13.68 21.7099C14.95 22.4199 15.99 21.7999 15.99 20.3499V8.98987C16 7.27987 14.6 5.87988 12.89 5.87988Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M16 8.98987V20.3499C16 21.7999 14.96 22.4099 13.69 21.7099L9.76001 19.5199C9.34001 19.2899 8.65999 19.2899 8.23999 19.5199L4.31 21.7099C3.04 22.4099 2 21.7999 2 20.3499V8.98987C2 7.27987 3.39999 5.87988 5.10999 5.87988H12.89C14.6 5.87988 16 7.27987 16 8.98987Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M22 5.10999V16.47C22 17.92 20.96 18.53 19.69 17.83L16 15.77V8.98999C16 7.27999 14.6 5.88 12.89 5.88H8V5.10999C8 3.39999 9.39999 2 11.11 2H18.89C20.6 2 22 3.39999 22 5.10999Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Search": // Figma 3195:729 (vuesax/linear/search-normal)
      return (
        <>
          <path d="M20 11C20 15.9706 15.9706 20 11 20C6.02944 20 2 15.9706 2 11C2 6.02944 6.02944 2 11 2C15.9706 2 20 6.02944 20 11Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M18.9299 20.6898C19.4599 22.2898 20.6699 22.4498 21.5999 21.0498C22.4499 19.7698 21.8899 18.7198 20.3499 18.7198C19.2099 18.7098 18.5699 19.5998 18.9299 20.6898Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Send": // Figma 3195:842 (vuesax/linear/send-2)
      return (
        <>
          <path d="M7.39999 6.32003L15.89 3.49003C19.7 2.22003 21.77 4.30003 20.51 8.11003L17.68 16.6C15.78 22.31 12.66 22.31 10.76 16.6L9.91999 14.08L7.39999 13.24C1.68999 11.34 1.68999 8.23003 7.39999 6.32003Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M10.11 13.6501L13.69 10.0601" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Settings2": // Figma 3195:710 (vuesax/linear/setting-3)
      return (
        <>
          <path d="M9 22H15C20 22 22 20 22 15V9C22 4 20 2 15 2H9C4 2 2 4 2 9V15C2 20 4 22 9 22Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.5699 18.5001V14.6001" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M15.5699 7.45V5.5" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M18.17 10.05C18.17 11.4859 17.0059 12.65 15.57 12.65C14.134 12.65 12.97 11.4859 12.97 10.05C12.97 8.61401 14.134 7.44995 15.57 7.44995C17.0059 7.44995 18.17 8.61401 18.17 10.05Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8.43005 18.5V16.55" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8.43005 9.4V5.5" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M11.03 13.9501C11.03 15.386 9.8659 16.5501 8.42996 16.5501C6.99402 16.5501 5.82996 15.386 5.82996 13.9501C5.82996 12.5142 6.99402 11.3501 8.42996 11.3501C9.8659 11.3501 11.03 12.5142 11.03 13.9501Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Shield": // Figma 3195:898 (vuesax/linear/shield)
      return (
        <>
          <path d="M10.49 2.23006L5.50003 4.11006C4.35003 4.54006 3.41003 5.90006 3.41003 7.12006V14.5501C3.41003 15.7301 4.19003 17.2801 5.14003 17.9901L9.44003 21.2001C10.85 22.2601 13.17 22.2601 14.58 21.2001L18.88 17.9901C19.83 17.2801 20.61 15.7301 20.61 14.5501V7.12006C20.61 5.89006 19.67 4.53006 18.52 4.10006L13.53 2.23006C12.68 1.92006 11.32 1.92006 10.49 2.23006Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "ShieldCheck": // Figma 3195:903 (vuesax/linear/shield-tick)
      return (
        <>
          <path d="M10.49 2.23006L5.50003 4.11006C4.35003 4.54006 3.41003 5.90006 3.41003 7.12006V14.5501C3.41003 15.7301 4.19003 17.2801 5.14003 17.9901L9.44003 21.2001C10.85 22.2601 13.17 22.2601 14.58 21.2001L18.88 17.9901C19.83 17.2801 20.61 15.7301 20.61 14.5501V7.12006C20.61 5.89006 19.67 4.53006 18.52 4.10006L13.53 2.23006C12.68 1.92006 11.32 1.92006 10.49 2.23006Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M9.05005 11.8701L10.66 13.4801L14.96 9.18005" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "SlidersHorizontal": // Figma 3195:706 (vuesax/linear/setting-4)
      return (
        <>
          <path d="M22 6.5H16" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M6 6.5H2" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M13.5 6.5C13.5 8.433 11.933 10 10 10C8.067 10 6.5 8.433 6.5 6.5C6.5 4.567 8.067 3 10 3C11.933 3 13.5 4.567 13.5 6.5Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M22 17.5H18" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8 17.5H2" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M17.5 17.5C17.5 19.433 15.933 21 14 21C12.067 21 10.5 19.433 10.5 17.5C10.5 15.567 12.067 14 14 14C15.933 14 17.5 15.567 17.5 17.5Z" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Sparkles": // Figma 3195:390 (vuesax/linear/magic-star)
      return (
        <>
          <path d="M17.29 4.13999L17.22 7.92997C17.21 8.44997 17.54 9.13999 17.96 9.44999L20.44 11.33C22.03 12.53 21.77 14 19.87 14.6L16.64 15.61C16.1 15.78 15.53 16.37 15.39 16.92L14.62 19.86C14.01 22.18 12.49 22.41 11.23 20.37L9.46999 17.52C9.14999 17 8.39 16.61 7.79 16.64L4.45003 16.81C2.06003 16.93 1.38002 15.55 2.94002 13.73L4.92 11.43C5.29 11 5.46 10.2 5.29 9.65998L4.28005 6.42997C3.69005 4.52997 4.75004 3.47999 6.64004 4.09999L9.59005 5.06999C10.09 5.22999 10.84 5.11998 11.26 4.80998L14.34 2.58998C16 1.38998 17.33 2.08999 17.29 4.13999Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M21.91 22L18.88 18.97" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Sun": // Figma 3195:935 (vuesax/linear/sun)
      return (
        <>
          <path d="M18.5 12C18.5 15.5899 15.5899 18.5 12 18.5C8.41015 18.5 5.5 15.5899 5.5 12C5.5 8.41015 8.41015 5.5 12 5.5C15.5899 5.5 18.5 8.41015 18.5 12Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M19.14 19.14L19.01 19.01M19.01 4.99L19.14 4.86L19.01 4.99ZM4.86 19.14L4.99 19.01L4.86 19.14ZM12 2.08V2V2.08ZM12 22V21.92V22ZM2.08 12H2H2.08ZM22 12H21.92H22ZM4.99 4.99L4.86 4.86L4.99 4.99Z" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Trash2": // Figma 3195:817 (vuesax/linear/trash)
      return (
        <>
          <path d="M21 5.97998C17.67 5.64998 14.32 5.47998 10.98 5.47998C9 5.47998 7.02 5.57998 5.04 5.77998L3 5.97998" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M8.5 4.97L8.72 3.66C8.88 2.71 9 2 10.69 2H13.31C15 2 15.13 2.75 15.28 3.67L15.5 4.97" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M18.85 9.14001L18.2 19.21C18.09 20.78 18 22 15.21 22H8.79002C6.00002 22 5.91002 20.78 5.80002 19.21L5.15002 9.14001" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M10.33 16.5H13.66" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M9.5 12.5H14.5" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Underline": // Figma 3195:950 (vuesax/linear/text-underline)
      return (
        <>
          <path d="M5 21H19" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M5 3V10C5 13.87 8.13 17 12 17C15.87 17 19 13.87 19 10V3" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "Undo2": // Figma 3195:975 (vuesax/linear/undo)
      return (
        <>
          <path d="M7.12988 18.3101H15.1299C17.8899 18.3101 20.1299 16.0701 20.1299 13.3101C20.1299 10.5501 17.8899 8.31006 15.1299 8.31006H4.12988" strokeWidth={strokeWidth} strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M6.43012 10.8099L3.87012 8.24994L6.43012 5.68994" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "UserCircle2": // Figma 3195:1007 (vuesax/linear/profile-circle)
      return (
        <>
          <path d="M12.12 12.78C12.05 12.77 11.96 12.77 11.88 12.78C10.12 12.72 8.71997 11.28 8.71997 9.50998C8.71997 7.69998 10.18 6.22998 12 6.22998C13.81 6.22998 15.28 7.69998 15.28 9.50998C15.27 11.28 13.88 12.72 12.12 12.78Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M18.74 19.3801C16.96 21.0101 14.6 22.0001 12 22.0001C9.40001 22.0001 7.04001 21.0101 5.26001 19.3801C5.36001 18.4401 5.96001 17.5201 7.03001 16.8001C9.77001 14.9801 14.25 14.9801 16.97 16.8001C18.04 17.5201 18.64 18.4401 18.74 19.3801Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M22 12C22 17.5228 17.5228 22 12 22C6.47715 22 2 17.5228 2 12C2 6.47715 6.47715 2 12 2C17.5228 2 22 6.47715 22 12Z" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
        </>
      );
    case "X": // Figma 3195:834 (vuesax/linear/add)
      return (
        <>
          <g transform="rotate(45 12 12)">
          <path d="M6 12H18" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          <path d="M12 18V6" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" stroke="currentColor"/>
          </g>
        </>
      );
    case "List": // Custom Vuesax-Linear-matched SVG
      return (
        <>
          <path d="M9 6H20" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M9 12H20" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M9 18H20" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M4.5 6H4.51" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M4.5 12H4.51" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M4.5 18H4.51" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
        </>
      );
    case "ListOrdered": // Custom Vuesax-Linear-matched SVG
      return (
        <>
          <path d="M10 6H20" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M10 12H20" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M10 18H20" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M4 5L5.5 4V8" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M4 11C4 10.45 4.45 10 5 10C5.55 10 6 10.45 6 11C6 11.7 4 12.6 4 14H6" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M4 16.5C4.2 16.15 4.58 16 5 16C5.6 16 6 16.4 6 17C6 17.5 5.6 17.9 5.1 17.95C5.65 18 6 18.4 6 18.95C6 19.55 5.55 20 5 20C4.55 20 4.18 19.8 4 19.45" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
        </>
      );
    case "Table2": // Custom Vuesax-Linear-matched SVG
      return (
        <>
          <path d="M9 21H15C19 21 21 19 21 15V9C21 5 19 3 15 3H9C5 3 3 5 3 9V15C3 19 5 21 9 21Z" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M3 9H21" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M3 15H21" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
          <path d="M9 9V21" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
        </>
      );
    case "Wrench": // Custom Vuesax-Linear-matched SVG
      return (
        <>
          <path d="M14.7 6.3A1 1 0 0 0 14.7 7.7L16.3 9.3A1 1 0 0 0 17.7 9.3L21.07 5.93A6 6 0 0 1 13.13 13.87L6.22 20.78A2.12 2.12 0 1 1 3.22 17.78L10.13 10.87A6 6 0 0 1 18.07 2.93L14.7 6.3Z" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
        </>
      );
  }
}

export function VuesaxIcon({
  name,
  strokeWidth = 1.5,
  "aria-label": ariaLabel,
  "aria-hidden": ariaHidden,
  className,
  ...props
}: VuesaxIconProps & { name: VuesaxIconName }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      className={className}
      aria-label={ariaLabel}
      aria-hidden={ariaHidden ?? (ariaLabel ? undefined : true)}
      {...props}
    >
      {renderPaths(name, strokeWidth)}
    </svg>
  );
}

export type SpinnerProps = HTMLAttributes<HTMLSpanElement>;

/**
 * CSS animated spinner matching Vuesax Linear 1.5px stroke weight.
 */
export function Loader2({ className = "h-4 w-4", "aria-label": ariaLabel, ...props }: SpinnerProps) {
  return (
    <span
      role={ariaLabel ? "status" : undefined}
      aria-label={ariaLabel}
      aria-hidden={ariaLabel ? undefined : true}
      className={`inline-block shrink-0 rounded-full border-[1.5px] border-current border-t-transparent animate-spin ${className}`}
      {...props}
    />
  );
}

function createIcon(name: VuesaxIconName) {
  function IconComponent(props: VuesaxIconProps) {
    return <VuesaxIcon {...props} name={name} />;
  }
  IconComponent.displayName = name;
  return IconComponent;
}

export const AlertCircle = createIcon("AlertCircle");
export const AlignCenter = createIcon("AlignCenter");
export const AlignJustify = createIcon("AlignJustify");
export const AlignLeft = createIcon("AlignLeft");
export const AlignRight = createIcon("AlignRight");
export const ArrowDownToLine = createIcon("ArrowDownToLine");
export const ArrowRight = createIcon("ArrowRight");
export const ArrowUp = createIcon("ArrowUp");
export const Bold = createIcon("Bold");
export const Check = createIcon("Check");
export const CheckCircle2 = createIcon("CheckCircle2");
export const ChevronDown = createIcon("ChevronDown");
export const ChevronRight = createIcon("ChevronRight");
export const ClipboardPaste = createIcon("ClipboardPaste");
export const Clock = createIcon("Clock");
export const Cpu = createIcon("Cpu");
export const Download = createIcon("Download");
export const ExternalLink = createIcon("ExternalLink");
export const Eye = createIcon("Eye");
export const FileAudio = createIcon("FileAudio");
export const FileText = createIcon("FileText");
export const FileVideo = createIcon("FileVideo");
export const FolderArchive = createIcon("FolderArchive");
export const Gauge = createIcon("Gauge");
export const Image = createIcon("Image");
export const Italic = createIcon("Italic");
export const Layers = createIcon("Layers");
export const Link2 = createIcon("Link2");
export const List = createIcon("List");
export const ListOrdered = createIcon("ListOrdered");
export const Lock = createIcon("Lock");
export const LogOut = createIcon("LogOut");
export const Menu = createIcon("Menu");
export const Minus = createIcon("Minus");
export const Monitor = createIcon("Monitor");
export const Moon = createIcon("Moon");
export const PencilLine = createIcon("PencilLine");
export const Quote = createIcon("Quote");
export const Redo2 = createIcon("Redo2");
export const RefreshCw = createIcon("RefreshCw");
export const RotateCcw = createIcon("RotateCcw");
export const Save = createIcon("Save");
export const Search = createIcon("Search");
export const Send = createIcon("Send");
export const Settings2 = createIcon("Settings2");
export const Shield = createIcon("Shield");
export const ShieldCheck = createIcon("ShieldCheck");
export const SlidersHorizontal = createIcon("SlidersHorizontal");
export const Sparkles = createIcon("Sparkles");
export const Sun = createIcon("Sun");
export const Table2 = createIcon("Table2");
export const Trash2 = createIcon("Trash2");
export const Underline = createIcon("Underline");
export const Undo2 = createIcon("Undo2");
export const UserCircle2 = createIcon("UserCircle2");
export const Wrench = createIcon("Wrench");
export const X = createIcon("X");
