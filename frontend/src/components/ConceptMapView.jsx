import { useMemo, useState } from "react";

import { layoutMap } from "../mapLayout";
import Rich from "./Rich";
import SourceLinks from "./SourceLinks";
import Sources from "./Sources";

const ZOOMS = [0.6, 0.8, 1, 1.25, 1.5];

function ConceptMapView({ content }) {
    const layout = useMemo(() => layoutMap(content), [content]);
    const [selected, setSelected] = useState(null);
    const [zoom, setZoom] = useState(2);

    const node = layout.nodes.find((item) => item.id === selected);
    const touching = (edge) => edge.source === selected || edge.target === selected;
    const connected = new Set(
        layout.edges.filter(touching).flatMap((edge) => [edge.source, edge.target])
    );
    const scale = ZOOMS[zoom];

    return (
        <article className="map-view">
            <div className="toolbar no-print">
                <button className="btn btn-ghost" disabled={zoom === 0} onClick={() => setZoom(zoom - 1)}>
                    Zoom out
                </button>
                <button className="btn btn-ghost" disabled={zoom === ZOOMS.length - 1} onClick={() => setZoom(zoom + 1)}>
                    Zoom in
                </button>
                <button className="btn btn-ghost" onClick={() => window.print()}>Print</button>
                <span className="muted small">Select a concept to see what it means and where to revise it.</span>
            </div>

            <div className="map-scroll">
                <svg
                    className="map-svg"
                    viewBox={`0 0 ${layout.width} ${layout.height}`}
                    style={{
                        width: `${layout.width * scale}px`,
                        minWidth: `${layout.width * scale * 0.75}px`,
                        maxWidth: scale <= 1 ? "100%" : "none",
                    }}
                    role="img"
                    aria-label="Concept map"
                >
                    <defs>
                        <marker id="map-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
                            <path d="M0,1 L9,5 L0,9 z" className="map-arrowhead" />
                        </marker>
                    </defs>
                    <g transform={`translate(0, ${layout.offsetY})`}>
                        {layout.edges.map((edge, index) => {
                            const dim = selected && !touching(edge);
                            return (
                                <g key={index} className={`map-edge ${edge.cross ? "cross" : ""} ${dim ? "dim" : ""} ${selected && !dim ? "lit" : ""}`}>
                                    <path d={edge.path} markerEnd="url(#map-arrow)" />
                                    <rect x={edge.labelX - edge.labelW / 2} y={edge.labelY - 9} width={edge.labelW} height={18} />
                                    <text x={edge.labelX} y={edge.labelY + 4} textAnchor="middle">{edge.label}</text>
                                </g>
                            );
                        })}

                        {layout.nodes.map((item) => {
                            const dim = selected && item.id !== selected && !connected.has(item.id);
                            const level = item.depth === 0 ? "root" : item.depth === 1 ? "branch" : "leaf";
                            return (
                                <g
                                    key={item.id}
                                    className={`map-node ${level} ${item.id === selected ? "selected" : ""} ${dim ? "dim" : ""}`}
                                    onClick={() => setSelected(item.id === selected ? null : item.id)}
                                    onKeyDown={(event) => {
                                        if (event.key === "Enter" || event.key === " ") {
                                            event.preventDefault();
                                            setSelected(item.id === selected ? null : item.id);
                                        }
                                    }}
                                    tabIndex={0}
                                    role="button"
                                    aria-label={item.label}
                                >
                                    <rect className="shadow" x={item.x + 4} y={item.y + 4} width={item.w} height={item.h} />
                                    <rect className="body" x={item.x} y={item.y} width={item.w} height={item.h} />
                                    <text textAnchor="middle">
                                        {item.lines.map((line, i) => (
                                            <tspan key={i} x={item.x + item.w / 2} y={item.y + 9 + 18 * (i + 1) - 4}>{line}</tspan>
                                        ))}
                                    </text>
                                </g>
                            );
                        })}
                    </g>
                </svg>
            </div>

            {node && (
                <section className="map-detail card">
                    <h2>{node.label}</h2>
                    {node.note && <p><Rich inline>{node.note}</Rich></p>}
                    <SourceLinks ids={node.source_ids} sources={content.sources} />
                </section>
            )}

            <div className="no-print">
                <Sources sources={content.sources} />
            </div>
        </article>
    );
}

export default ConceptMapView;
