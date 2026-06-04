import { useState } from "react";

type Json = unknown;

interface Props {
  data: Json;
  rootLabel?: string;
}

/** Lightweight collapsible, syntax-highlighted JSON viewer. */
export default function JsonView({ data, rootLabel = "" }: Props) {
  return (
    <div className="text-[13px] font-mono leading-relaxed json-scroll overflow-auto max-h-[680px] p-4 bg-slate-50 rounded-xl border border-slate-200">
      <Node value={data} name={rootLabel} depth={0} isLast />
    </div>
  );
}

function Node({
  value,
  name,
  depth,
  isLast,
}: {
  value: Json;
  name: string;
  depth: number;
  isLast: boolean;
}) {
  const [open, setOpen] = useState(depth < 2);
  const pad = { paddingLeft: depth * 12 };

  if (value === null) return <Line pad={pad} name={name} body={<span className="text-slate-400">null</span>} isLast={isLast} />;
  if (typeof value === "string")
    return <Line pad={pad} name={name} body={<span className="text-emerald-700">"{value}"</span>} isLast={isLast} />;
  if (typeof value === "number")
    return <Line pad={pad} name={name} body={<span className="text-indigo-600">{value}</span>} isLast={isLast} />;
  if (typeof value === "boolean")
    return <Line pad={pad} name={name} body={<span className="text-fuchsia-600">{String(value)}</span>} isLast={isLast} />;

  const isArr = Array.isArray(value);
  const entries = isArr
    ? (value as unknown[]).map((v, i) => [String(i), v] as const)
    : Object.entries(value as Record<string, unknown>);
  const open_b = isArr ? "[" : "{";
  const close_b = isArr ? "]" : "}";

  return (
    <div>
      <div style={pad} className="flex items-start gap-1">
        <button
          onClick={() => setOpen(!open)}
          className="select-none w-4 text-slate-400 hover:text-slate-700"
          aria-label="toggle"
        >
          {open ? "▾" : "▸"}
        </button>
        {name && <span className="text-slate-600">"{name}":</span>}
        <span className="text-slate-500">{open_b}</span>
        {!open && (
          <span className="text-slate-400 italic ml-1">
            {entries.length} {isArr ? "items" : "keys"}
          </span>
        )}
        {!open && <span className="text-slate-500">{close_b}{isLast ? "" : ","}</span>}
      </div>
      {open && (
        <>
          {entries.map(([k, v], idx) => (
            <Node key={k} value={v} name={isArr ? "" : k} depth={depth + 1} isLast={idx === entries.length - 1} />
          ))}
          <div style={pad} className="text-slate-500">
            <span className="inline-block w-4" />
            {close_b}
            {isLast ? "" : ","}
          </div>
        </>
      )}
    </div>
  );
}

function Line({
  pad,
  name,
  body,
  isLast,
}: {
  pad: React.CSSProperties;
  name: string;
  body: React.ReactNode;
  isLast: boolean;
}) {
  return (
    <div style={pad} className="flex items-start gap-1">
      <span className="inline-block w-4" />
      {name && <span className="text-slate-600">"{name}":</span>}
      <span>{body}</span>
      {!isLast && <span className="text-slate-400">,</span>}
    </div>
  );
}
