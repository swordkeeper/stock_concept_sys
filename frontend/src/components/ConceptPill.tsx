import type { DragEvent } from "react";

interface ConceptPillProps {
  pillKey: string;
  name: string;
  value: number;
  selected?: boolean;
  dragging?: boolean;
  dropPosition?: "before" | "after" | null;
  onClick?: () => void;
  onDragStart?: (event: DragEvent<HTMLDivElement>) => void;
  onDragEnd?: () => void;
  onDragOver?: (event: DragEvent<HTMLDivElement>) => void;
  onDrop?: (event: DragEvent<HTMLDivElement>) => void;
}

export function ConceptPill({
  pillKey,
  name,
  value,
  selected = false,
  dragging = false,
  dropPosition = null,
  onClick,
  onDragStart,
  onDragEnd,
  onDragOver,
  onDrop,
}: ConceptPillProps) {
  const className = [
    "concept-pill",
    selected ? "concept-pill--selected" : "",
    dragging ? "concept-pill--dragging" : "",
    dropPosition ? `concept-pill--drop-${dropPosition}` : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div
      className={className}
      data-pill-key={pillKey}
      draggable
      onClick={onClick}
      onDragStart={onDragStart}
      onDragEnd={onDragEnd}
      onDragOver={onDragOver}
      onDrop={onDrop}
    >
      <span className="concept-pill__value">{value}</span>
      <span className="concept-pill__name">{name}</span>
    </div>
  );
}
