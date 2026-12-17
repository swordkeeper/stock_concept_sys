import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

import { ConceptColumn } from "../components/ConceptColumn";
import { useConceptSources } from "../hooks/useConceptSources";
import type { ConceptEndpoint, ConceptItem, ConceptLink } from "../types/concept";
import "../styles/concept-board.css";

// 数字位当前统一占位为 1，后续由匹配结果填充
const PLACEHOLDER_VALUE = 1;

const SOURCE_COLORS: Record<string, string> = {
  ths: "#7fb4dd",
  tdx: "#7cc4a5",
  kaipanla: "#d2ac6b",
};

interface LinkGeometry {
  id: string;
  path: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  midX: number;
  midY: number;
  startColor: string;
  endColor: string;
}

export function ConceptBoard() {
  const { sources, loading, error } = useConceptSources();
  const [links, setLinks] = useState<ConceptLink[]>([]);
  const [selected, setSelected] = useState<ConceptEndpoint | null>(null);
  const [hoveredLinkId, setHoveredLinkId] = useState<string | null>(null);
  const [linkGeometries, setLinkGeometries] = useState<LinkGeometry[]>([]);
  const [layoutTick, setLayoutTick] = useState(0);
  const columnsRef = useRef<HTMLElement | null>(null);
  const linkIdRef = useRef(0);
  const total = sources.reduce((sum, group) => sum + group.count, 0);

  const requestLayoutUpdate = useCallback(() => {
    setLayoutTick((tick) => tick + 1);
  }, []);

  useEffect(() => {
    window.addEventListener("resize", requestLayoutUpdate);
    return () => window.removeEventListener("resize", requestLayoutUpdate);
  }, [requestLayoutUpdate]);

  useLayoutEffect(() => {
    const container = columnsRef.current;
    if (!container) return;
    const containerRect = container.getBoundingClientRect();
    const sourceOrder = new Map(sources.map((group, index) => [group.source, index]));
    const next: LinkGeometry[] = [];

    for (const link of links) {
      const fromEl = container.querySelector<HTMLElement>(
        `[data-pill-key="${CSS.escape(`${link.from.source}::${link.from.code}`)}"]`
      );
      const toEl = container.querySelector<HTMLElement>(
        `[data-pill-key="${CSS.escape(`${link.to.source}::${link.to.code}`)}"]`
      );
      if (!fromEl || !toEl) continue;

      const fromList = fromEl.closest<HTMLElement>(".concept-column__list");
      const toList = toEl.closest<HTMLElement>(".concept-column__list");
      if (!fromList || !toList) continue;

      const fromRect = fromEl.getBoundingClientRect();
      const toRect = toEl.getBoundingClientRect();
      const fromListRect = fromList.getBoundingClientRect();
      const toListRect = toList.getBoundingClientRect();
      const fromVisible = fromRect.bottom > fromListRect.top && fromRect.top < fromListRect.bottom;
      const toVisible = toRect.bottom > toListRect.top && toRect.top < toListRect.bottom;
      if (!fromVisible || !toVisible) continue;

      const fromIsLeft =
        (sourceOrder.get(link.from.source) ?? 0) <= (sourceOrder.get(link.to.source) ?? 0);
      const leftSource = fromIsLeft ? link.from.source : link.to.source;
      const rightSource = fromIsLeft ? link.to.source : link.from.source;
      const leftRect = fromIsLeft ? fromRect : toRect;
      const rightRect = fromIsLeft ? toRect : fromRect;

      const x1 = leftRect.right - containerRect.left;
      const y1 = leftRect.top + leftRect.height / 2 - containerRect.top;
      const x2 = rightRect.left - containerRect.left;
      const y2 = rightRect.top + rightRect.height / 2 - containerRect.top;
      const curve = Math.max(60, Math.abs(x2 - x1) * 0.42);
      const c1x = x1 + curve;
      const c2x = x2 - curve;

      next.push({
        id: link.id,
        path: `M ${x1} ${y1} C ${c1x} ${y1}, ${c2x} ${y2}, ${x2} ${y2}`,
        x1,
        y1,
        x2,
        y2,
        midX: (x1 + 3 * c1x + 3 * c2x + x2) / 8,
        midY: (y1 + y2) / 2,
        startColor: SOURCE_COLORS[leftSource] ?? "#9fb4cc",
        endColor: SOURCE_COLORS[rightSource] ?? "#9fb4cc",
      });
    }

    setLinkGeometries(next);
  }, [links, sources, layoutTick]);

  const handleSelect = (source: string, concept: ConceptItem) => {
    const endpoint: ConceptEndpoint = { source, code: concept.code };

    if (!selected) {
      setSelected(endpoint);
      return;
    }

    if (selected.source === source) {
      setSelected(selected.code === concept.code ? null : endpoint);
      return;
    }

    const exists = links.some((link) => {
      const forward =
        link.from.source === selected.source &&
        link.from.code === selected.code &&
        link.to.source === source &&
        link.to.code === concept.code;
      const backward =
        link.to.source === selected.source &&
        link.to.code === selected.code &&
        link.from.source === source &&
        link.from.code === concept.code;
      return forward || backward;
    });

    if (!exists) {
      linkIdRef.current += 1;
      setLinks((current) => [
        ...current,
        { id: `link-${linkIdRef.current}`, from: selected, to: endpoint },
      ]);
    }
    setSelected(null);
  };

  const handleDeleteLink = (linkId: string) => {
    setLinks((current) => current.filter((link) => link.id !== linkId));
    setHoveredLinkId((current) => (current === linkId ? null : current));
  };

  const selectedGroup = selected
    ? sources.find((group) => group.source === selected.source)
    : undefined;
  const selectedConcept = selected
    ? selectedGroup?.concepts.find((concept) => concept.code === selected.code)
    : undefined;

  return (
    <main className="concept-board">
      <header className="concept-board__header">
        <div>
          <p className="concept-board__eyebrow">CONCEPT MATRIX · 三源对照</p>
          <h1>概念板块对照视图</h1>
          <p className="concept-board__subtitle">
            同花顺 · 通达信 · 开盘啦 —— 仅展示经过筛选规则处理后的概念
          </p>
        </div>
        {!loading && !error && (
          <div className="concept-board__summary">
            <span className="concept-board__summary-label">筛选后概念总数</span>
            <strong>{total}</strong>
          </div>
        )}
      </header>

      {loading && <p className="concept-board__status">加载概念数据中...</p>}
      {error && <p className="concept-board__status concept-board__status--error">{error}</p>}

      {!loading && !error && (
        <section className="concept-board__columns" ref={columnsRef}>
          {sources.map((group, index) => (
            <ConceptColumn
              key={group.source}
              group={group}
              index={index}
              value={PLACEHOLDER_VALUE}
              selected={selected}
              onSelect={handleSelect}
              onLayoutChange={requestLayoutUpdate}
            />
          ))}
          {linkGeometries.length > 0 && (
            <svg className="concept-links" aria-hidden="true">
              <defs>
                {linkGeometries.map((geometry) => (
                  <linearGradient
                    key={geometry.id}
                    id={`concept-link-${geometry.id}`}
                    gradientUnits="userSpaceOnUse"
                    x1={geometry.x1}
                    y1={geometry.y1}
                    x2={geometry.x2}
                    y2={geometry.y2}
                  >
                    <stop offset="0%" stopColor={geometry.startColor} />
                    <stop offset="100%" stopColor={geometry.endColor} />
                  </linearGradient>
                ))}
              </defs>
              {linkGeometries.map((geometry) => {
                const hovered = hoveredLinkId === geometry.id;
                return (
                  <g
                    key={geometry.id}
                    className={hovered ? "concept-link concept-link--hovered" : "concept-link"}
                  >
                    <path
                      className="concept-link__line"
                      d={geometry.path}
                      stroke={`url(#concept-link-${geometry.id})`}
                    />
                    <path
                      className="concept-link__hit"
                      d={geometry.path}
                      onMouseEnter={() => setHoveredLinkId(geometry.id)}
                      onMouseLeave={() =>
                        setHoveredLinkId((current) => (current === geometry.id ? null : current))
                      }
                      onDoubleClick={() => handleDeleteLink(geometry.id)}
                    />
                    {hovered && (
                      <g
                        className="concept-link__badge"
                        transform={`translate(${geometry.midX} ${geometry.midY})`}
                      >
                        <circle r={9} />
                        <path d="M -3.5 -3.5 L 3.5 3.5 M 3.5 -3.5 L -3.5 3.5" />
                      </g>
                    )}
                  </g>
                );
              })}
            </svg>
          )}
        </section>
      )}

      <footer className="concept-board__footer">
        {selected && selectedGroup && selectedConcept ? (
          <span className="concept-board__hint">
            已选择「{selectedGroup.source_name} · {selectedConcept.name}」，请点击另一列的气泡完成连线（再次点击可取消）
          </span>
        ) : (
          <>点击任意气泡，再点击另一列的气泡即可手动连线 · 悬停线段后双击可删除 · 数据已按各数据源筛选规则处理 · 仅供研究参考，不构成投资建议</>
        )}
      </footer>
    </main>
  );
}
