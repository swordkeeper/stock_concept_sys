import { useEffect, useState } from "react";
import type { DragEvent } from "react";

import type { ConceptEndpoint, ConceptItem, ConceptSourceGroup } from "../types/concept";
import { ConceptPill } from "./ConceptPill";

interface ConceptColumnProps {
  group: ConceptSourceGroup;
  index: number;
  value: number;
  selected: ConceptEndpoint | null;
  onSelect: (source: string, concept: ConceptItem) => void;
  onLayoutChange: () => void;
}

export function ConceptColumn({
  group,
  index,
  value,
  selected,
  onSelect,
  onLayoutChange,
}: ConceptColumnProps) {
  const [concepts, setConcepts] = useState<ConceptItem[]>(group.concepts);
  const [dragIndex, setDragIndex] = useState<number | null>(null);
  const [dropIndex, setDropIndex] = useState<number | null>(null);

  useEffect(() => {
    setConcepts(group.concepts);
  }, [group.concepts]);

  useEffect(() => {
    onLayoutChange();
  }, [concepts, onLayoutChange]);

  const handleDragStart = (event: DragEvent<HTMLDivElement>, itemIndex: number) => {
    setDragIndex(itemIndex);
    setDropIndex(null);
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", String(itemIndex));
  };

  const handleDragOver = (event: DragEvent<HTMLDivElement>, itemIndex: number) => {
    if (dragIndex === null) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    const rect = event.currentTarget.getBoundingClientRect();
    const insertBefore = event.clientY > rect.top + rect.height / 2 ? itemIndex + 1 : itemIndex;
    setDropIndex(insertBefore);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>, itemIndex: number) => {
    event.preventDefault();
    if (dragIndex === null) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const insertBefore = event.clientY > rect.top + rect.height / 2 ? itemIndex + 1 : itemIndex;
    setConcepts((current) => {
      const next = [...current];
      const [moved] = next.splice(dragIndex, 1);
      const targetIndex = dragIndex < insertBefore ? insertBefore - 1 : insertBefore;
      next.splice(targetIndex, 0, moved);
      return next;
    });
    setDragIndex(null);
    setDropIndex(null);
  };

  const handleDragEnd = () => {
    setDragIndex(null);
    setDropIndex(null);
  };

  const handlePillClick = (concept: ConceptItem) => {
    if (dragIndex !== null) return;
    onSelect(group.source, concept);
  };

  return (
    <article className={`concept-column concept-column--${group.source}`}>
      <header className="concept-column__head">
        <span className="concept-column__index">{String(index + 1).padStart(2, "0")}</span>
        <div className="concept-column__title">
          <h2>{group.source_name}</h2>
          <p>筛选后概念</p>
        </div>
        <span className="concept-column__count">{group.count}</span>
      </header>
      <div className="concept-column__list" onScroll={onLayoutChange}>
        {concepts.map((concept, itemIndex) => {
          let dropPosition: "before" | "after" | null = null;
          if (dragIndex !== null && dropIndex !== null) {
            if (dropIndex === itemIndex) {
              dropPosition = "before";
            } else if (dropIndex === concepts.length && itemIndex === concepts.length - 1) {
              dropPosition = "after";
            }
          }
          return (
            <ConceptPill
              key={concept.code}
              pillKey={`${group.source}::${concept.code}`}
              name={concept.name}
              value={value}
              selected={selected?.source === group.source && selected.code === concept.code}
              dragging={dragIndex === itemIndex}
              dropPosition={dropPosition}
              onClick={() => handlePillClick(concept)}
              onDragStart={(event) => handleDragStart(event, itemIndex)}
              onDragEnd={handleDragEnd}
              onDragOver={(event) => handleDragOver(event, itemIndex)}
              onDrop={(event) => handleDrop(event, itemIndex)}
            />
          );
        })}
      </div>
    </article>
  );
}
