import { useRef, useEffect, ReactNode } from "react";
import {
  UserRoundCheck,
  FileCheck2,
  FileMinus2,
  ShieldCheck,
  Wallet,
  Headset,
  KeyRound,
  Wrench,
  UsersRound,
  X,
  Mail,
  MessagesSquare,
  Globe,
  ChevronDown,
} from "lucide-react";
import { Ticket } from "../api/types";
import { rank } from "../core";
export function Urgency({ t }: { t: Ticket }) {
  const idx = rank.indexOf(t.urgency);
  return (
    <span className={"urgency u" + idx}>
      <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden>
        {[0, 1, 2, 3].map((i) => (
          <rect
            key={i}
            x={i * 4}
            width="2.8"
            y={11 - 3 * i}
            height={4 + 3 * i}
            rx=".85"
            fill={i < 4 - idx ? "currentColor" : "#ced5df"}
          />
        ))}
      </svg>
      {t.urgency}
    </span>
  );
}
export function Status({ t }: { t: Ticket }) {
  const n = t.triggers.length ? 0 : t.state === "Draft ready" ? 1 : 2;
  const Icon = [UserRoundCheck, FileCheck2, FileMinus2][n];
  return (
    <span className={"status s" + n}>
      <Icon size={15} />
      {t.state}
    </span>
  );
}
export function Team({ t }: { t: Ticket }) {
  const Icon =
    (
      {
        Security: ShieldCheck,
        Billing: Wallet,
        Access: KeyRound,
        Technical: Wrench,
        General: Headset,
      } as Record<string, typeof Wallet>
    )[t.queue] || UsersRound;
  return (
    <span className="team">
      <Icon size={17} />
      {t.queue}
    </span>
  );
}
export function Channel({ t }: { t: Ticket }) {
  const Icon =
    t.channel === "email" ? Mail : t.channel === "web" ? Globe : MessagesSquare;
  return (
    <span className={"channel " + t.channel} title={t.channel}>
      <Icon size={17} aria-label={t.channel} />
    </span>
  );
}
export function Modal({
  children,
  exit,
  heading,
  small = false,
}: {
  children: ReactNode;
  exit: () => void;
  heading: string;
  small?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    let el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      ref={ref}
      className={small ? "small" : ""}
      onCancel={exit}
      aria-label={heading}
      onClick={(e) => {
        if (e.target === ref.current) exit();
      }}
    >
      <div className="modalInner">
        <div className="modalTop">
          <strong>{heading}</strong>
          <button className="icon" aria-label="Dismiss" onClick={exit}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
export function Select({
  label,
  value,
  set,
  options,
  all = false,
}: {
  label: string;
  value: string;
  set: (value: string) => void;
  options: string[];
  all?: boolean;
}) {
  return (
    <label>
      {label}
      <span className="selectWrap">
        <select value={value} onChange={(e) => set(e.target.value)}>
          {all && <option value="">All</option>}
          {options.map((x) => (
            <option key={x} value={x}>
              {x === "draft_status" ? "Draft status" : x || "Select an option"}
            </option>
          ))}
        </select>
        <ChevronDown size={15} />
      </span>
    </label>
  );
}
export type Action = (
  path: string,
  body: unknown,
  msg: string,
) => Promise<void>;
