const CHAR = 8;
const LABEL_CHAR = 6.8;
const LINE_HEIGHT = 18;
const PAD_X = 14;
const PAD_Y = 9;
const WRAP = 20;
const GAP_Y = 26;
const MIN_GAP_X = 130;
const MAX_GAP_X = 240;
const MARGIN = 36;
const SWEEPS = 4;

export function wrapLabel(text) {
    const lines = [];
    let line = "";

    for (const word of text.split(/\s+/)) {
        if (line && `${line} ${word}`.length > WRAP) {
            lines.push(line);
            line = word;
        } else {
            line = line ? `${line} ${word}` : word;
        }
    }

    if (line) lines.push(line);
    return lines;
}

function depths(content) {
    const links = new Map(content.nodes.map((node) => [node.id, []]));
    const out = new Map(content.nodes.map((node) => [node.id, []]));

    for (const edge of content.edges) {
        links.get(edge.source)?.push(edge.target);
        links.get(edge.target)?.push(edge.source);
        out.get(edge.source)?.push(edge.target);
    }

    const state = new Map();
    const post = [];
    const back = new Set();

    const visit = (id) => {
        state.set(id, "open");
        for (const next of out.get(id) ?? []) {
            if (state.get(next) === "open") back.add(`${id}>${next}`);
            else if (!state.has(next)) visit(next);
        }
        state.set(id, "done");
        post.push(id);
    };
    visit(content.root);

    const depth = new Map([[content.root, 0]]);
    for (const id of post.reverse()) {
        for (const next of out.get(id) ?? []) {
            if (!back.has(`${id}>${next}`)) depth.set(next, Math.max(depth.get(next) ?? 0, depth.get(id) + 1));
        }
    }

    const order = [...depth.keys()];
    for (let i = 0; i < order.length; i++) {
        for (const next of links.get(order[i]) ?? []) {
            if (!depth.has(next)) {
                depth.set(next, depth.get(order[i]) + 1);
                order.push(next);
            }
        }
    }

    return { depth, order: order.sort((a, b) => depth.get(a) - depth.get(b)), links };
}

function sweep(columns, rows, links, depth, direction) {
    const indices = direction > 0 ? columns.keys() : [...columns.keys()].reverse();

    for (const rank of indices) {
        const reference = rank - direction;
        if (!columns[reference]) continue;

        const score = new Map();
        for (const id of columns[rank]) {
            const near = (links.get(id) ?? []).filter((other) => depth.get(other) === reference);
            score.set(
                id,
                near.length ? near.reduce((sum, other) => sum + rows.get(other), 0) / near.length : rows.get(id)
            );
        }

        columns[rank].sort((a, b) => score.get(a) - score.get(b));
        columns[rank].forEach((id, index) => rows.set(id, index));
    }
}

function spread(ids, wanted, boxes) {
    const placed = [];
    let previous = null;

    for (const id of ids) {
        const half = boxes.get(id).h / 2;
        const y = previous === null ? wanted.get(id) : Math.max(wanted.get(id), previous.y + previous.half + GAP_Y + half);
        previous = { y, half };
        placed.push(y);
    }

    const drift = ids.reduce((sum, id, i) => sum + (wanted.get(id) - placed[i]), 0) / ids.length;
    return placed.map((y) => y + drift);
}

function cubicAt(t, p0, p1, p2, p3) {
    const u = 1 - t;
    const mix = (a, b, c, d) => u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c + t * t * t * d;
    return { x: mix(p0.x, p1.x, p2.x, p3.x), y: mix(p0.y, p1.y, p2.y, p3.y) };
}

export function layoutMap(content) {
    const { depth, order, links } = depths(content);
    const nodes = content.nodes.filter((node) => depth.has(node.id));
    const boxes = new Map();

    for (const node of nodes) {
        const lines = wrapLabel(node.label);
        const longest = Math.max(...lines.map((line) => line.length));
        boxes.set(node.id, { lines, w: longest * CHAR + PAD_X * 2, h: lines.length * LINE_HEIGHT + PAD_Y * 2 });
    }

    const columns = [];
    for (const id of order) {
        const rank = depth.get(id);
        (columns[rank] ??= []).push(id);
    }

    const rows = new Map();
    columns.forEach((ids) => ids.forEach((id, index) => rows.set(id, index)));
    for (let i = 0; i < SWEEPS; i++) {
        sweep(columns, rows, links, depth, 1);
        sweep(columns, rows, links, depth, -1);
    }

    const widths = columns.map((ids) => Math.max(...ids.map((id) => boxes.get(id).w)));
    const labelNeed = columns.map(() => MIN_GAP_X);
    for (const edge of content.edges) {
        const a = depth.get(edge.source);
        const b = depth.get(edge.target);
        if (a === undefined || b === undefined || Math.abs(a - b) !== 1) continue;
        const rank = Math.min(a, b);
        labelNeed[rank] = Math.min(MAX_GAP_X, Math.max(labelNeed[rank], edge.label.length * LABEL_CHAR + 50));
    }

    const left = [];
    let cursor = MARGIN;
    columns.forEach((_, rank) => {
        left.push(cursor);
        cursor += widths[rank] + labelNeed[rank];
    });

    const centre = new Map();
    columns.forEach((ids, rank) => {
        const wanted = new Map();
        ids.forEach((id) => {
            const parents = (links.get(id) ?? []).filter((other) => depth.get(other) === rank - 1 && centre.has(other));
            wanted.set(id, parents.length ? parents.reduce((sum, other) => sum + centre.get(other), 0) / parents.length : 0);
        });
        const ys = spread(ids, wanted, boxes);
        ids.forEach((id, i) => centre.set(id, ys[i]));
    });

    const top = Math.min(...nodes.map((node) => centre.get(node.id) - boxes.get(node.id).h / 2));
    const shift = MARGIN + 30 - top;

    const placed = nodes.map((node) => {
        const box = boxes.get(node.id);
        const rank = depth.get(node.id);
        const x = left[rank] + (widths[rank] - box.w) / 2;
        const y = centre.get(node.id) + shift - box.h / 2;
        return { ...node, ...box, x, y, depth: rank };
    });
    const byId = new Map(placed.map((node) => [node.id, node]));

    const middle = (Math.min(...placed.map((node) => node.y)) + Math.max(...placed.map((node) => node.y + node.h))) / 2;
    let crossings = 0;

    const edges = content.edges
        .filter((edge) => byId.has(edge.source) && byId.has(edge.target))
        .map((edge) => {
            const from = byId.get(edge.source);
            const to = byId.get(edge.target);
            const span = Math.abs(from.depth - to.depth);
            const cross = span !== 1;
            let p0;
            let p1;
            let p2;
            let p3;

            if (!cross) {
                const forward = from.depth < to.depth;
                p0 = { x: forward ? from.x + from.w : from.x, y: from.y + from.h / 2 };
                p3 = { x: forward ? to.x : to.x + to.w, y: to.y + to.h / 2 };
                const pull = Math.abs(p3.x - p0.x) / 2;
                p1 = { x: p0.x + (forward ? pull : -pull), y: p0.y };
                p2 = { x: p3.x + (forward ? -pull : pull), y: p3.y };
            } else if (span === 0) {
                p0 = { x: from.x + from.w, y: from.y + from.h / 2 };
                p3 = { x: to.x + to.w, y: to.y + to.h / 2 };
                const bulge = 46 + 14 * crossings++;
                p1 = { x: Math.max(p0.x, p3.x) + bulge, y: p0.y };
                p2 = { x: Math.max(p0.x, p3.x) + bulge, y: p3.y };
            } else {
                const forward = from.depth < to.depth;
                p0 = { x: forward ? from.x + from.w : from.x, y: from.y + from.h / 2 };
                p3 = { x: forward ? to.x : to.x + to.w, y: to.y + to.h / 2 };
                const up = (p0.y + p3.y) / 2 < middle ? -1 : 1;
                const lift = up * (70 + 26 * span + 12 * crossings++);
                const reach = Math.abs(p3.x - p0.x) / 3;
                p1 = { x: p0.x + (forward ? reach : -reach), y: p0.y + lift };
                p2 = { x: p3.x + (forward ? -reach : reach), y: p3.y + lift };
            }

            const mid = cubicAt(cross ? 0.5 : 0.68, p0, p1, p2, p3);
            const path = `M${p0.x},${p0.y} C${p1.x},${p1.y} ${p2.x},${p2.y} ${p3.x},${p3.y}`;
            const xs = [p0.x, p1.x, p2.x, p3.x];
            const ys = [p0.y, p1.y, p2.y, p3.y];
            return {
                ...edge,
                cross,
                path,
                labelX: mid.x,
                labelY: mid.y,
                labelW: edge.label.length * LABEL_CHAR + 12,
                maxX: Math.max(...xs),
                minY: Math.min(...ys),
                maxY: Math.max(...ys),
            };
        });

    const minY = Math.min(...placed.map((node) => node.y), ...edges.map((edge) => edge.minY));
    const maxY = Math.max(...placed.map((node) => node.y + node.h), ...edges.map((edge) => edge.maxY));
    const maxX = Math.max(...placed.map((node) => node.x + node.w), ...edges.map((edge) => edge.maxX));
    const offsetY = MARGIN - minY;

    return {
        width: maxX + MARGIN,
        height: maxY + offsetY + MARGIN,
        offsetY,
        nodes: placed,
        edges,
    };
}
