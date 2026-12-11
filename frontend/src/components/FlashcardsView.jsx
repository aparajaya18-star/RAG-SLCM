import { useRef, useState } from "react";

import { errorMessage, submitAttempt } from "../api";
import { useAttempts } from "../useAttempts";
import { formatDate } from "../utils";
import Rich from "./Rich";
import SourceLinks from "./SourceLinks";

const inOrder = (count) => Array.from({ length: count }, (_, index) => index);

function shuffled(count) {
    const order = inOrder(count);
    for (let i = order.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [order[i], order[j]] = [order[j], order[i]];
    }
    return order;
}

function FlashcardsView({ assessmentId, content }) {
    const cards = content.cards;
    const [view, setView] = useState("study");
    const [queue, setQueue] = useState(() => inOrder(cards.length));
    const [position, setPosition] = useState(0);
    const [flipped, setFlipped] = useState(false);
    const [known, setKnown] = useState(() => new Set());
    const [saveState, setSaveState] = useState("");
    const [attempts, refreshAttempts] = useAttempts(assessmentId);
    const cardRef = useRef(null);

    const finished = position >= queue.length;
    const index = queue[position];
    const card = finished ? null : cards[index];
    const missed = cards.map((_, i) => i).filter((i) => !known.has(i));
    const reviewing = queue.length < cards.length;

    function begin(order, reset) {
        setQueue(order);
        setPosition(0);
        setFlipped(false);
        setSaveState("");
        if (reset) setKnown(new Set());
        setTimeout(() => cardRef.current?.focus(), 0);
    }

    async function save(set) {
        setSaveState("saving");
        try {
            await submitAttempt(assessmentId, { known: [...set] });
            setSaveState("saved");
            refreshAttempts();
        } catch (err) {
            setSaveState(errorMessage(err, "Could not save this round."));
        }
    }

    function answer(gotIt) {
        if (finished) return;
        const next = new Set(known);
        if (gotIt) next.add(index);
        else next.delete(index);
        setKnown(next);
        setFlipped(false);
        setPosition(position + 1);
        if (position + 1 >= queue.length) save(next);
        else setTimeout(() => cardRef.current?.focus(), 0);
    }

    function onCardKey(event) {
        if (event.key === " " || event.key === "Enter") {
            event.preventDefault();
            setFlipped(!flipped);
        } else if (event.key === "ArrowRight") {
            event.preventDefault();
            answer(true);
        } else if (event.key === "ArrowLeft") {
            event.preventDefault();
            answer(false);
        }
    }

    const toggle = (
        <div className="segmented no-print">
            <button type="button" className={view === "study" ? "active" : ""} onClick={() => setView("study")}>
                Study
            </button>
            <button type="button" className={view === "list" ? "active" : ""} onClick={() => setView("list")}>
                All cards
            </button>
        </div>
    );

    if (view === "list") {
        return (
            <div className="deck">
                <div className="toolbar no-print">
                    {toggle}
                    <button className="btn btn-ghost" onClick={() => window.print()}>Print</button>
                </div>
                <ol className="deck-list">
                    {cards.map((item, i) => (
                        <li className="card" key={i}>
                            <strong><Rich inline>{item.front}</Rich></strong>
                            <p><Rich inline>{item.back}</Rich></p>
                            <SourceLinks ids={item.source_ids} sources={content.sources} />
                        </li>
                    ))}
                </ol>
            </div>
        );
    }

    return (
        <div className="deck">
            <div className="toolbar no-print">
                {toggle}
                {!finished && (
                    <button className="btn btn-ghost" onClick={() => begin(shuffled(cards.length), true)}>
                        Shuffle and restart
                    </button>
                )}
            </div>

            {finished ? (
                <>
                    <div className="card score">
                        <div>
                            <h2>
                                {known.size} / {cards.length}
                            </h2>
                            <p>
                                {missed.length === 0
                                    ? "You know every card. Come back later to keep it fresh."
                                    : `${missed.length} still to learn.`}
                            </p>
                            <p className="deck-save" role="status">
                                {saveState === "saving" && "Saving this round..."}
                                {saveState === "saved" && "Round saved."}
                                {saveState && saveState !== "saving" && saveState !== "saved" && saveState}
                            </p>
                        </div>
                        <div className="toolbar">
                            {missed.length > 0 && (
                                <button className="btn" onClick={() => begin(missed, false)}>
                                    Review {missed.length} missed
                                </button>
                            )}
                            <button className="btn" onClick={() => begin(inOrder(cards.length), true)}>
                                Start over
                            </button>
                        </div>
                    </div>
                </>
            ) : (
                <>
                    <div className="deck-meter">
                        <span>
                            {reviewing ? "Review" : "Card"} {position + 1} / {queue.length}
                        </span>
                        <span>
                            Got it {known.size} · Learning {cards.length - known.size}
                        </span>
                    </div>

                    <div
                        ref={cardRef}
                        className={flipped ? "flip flipped" : "flip"}
                        role="button"
                        tabIndex={0}
                        aria-label={flipped ? "Showing the answer. Press space to see the question." : "Showing the question. Press space to see the answer."}
                        onClick={() => setFlipped(!flipped)}
                        onKeyDown={onCardKey}
                    >
                        <div className="flip-inner">
                            <div className="face front" aria-hidden={flipped}>
                                <span className="face-label">Question</span>
                                <p><Rich inline>{card.front}</Rich></p>
                                <span className="face-hint">Click or press space to flip</span>
                            </div>
                            <div className="face back" aria-hidden={!flipped}>
                                <span className="face-label">Answer</span>
                                <p><Rich inline>{card.back}</Rich></p>
                            </div>
                        </div>
                    </div>

                    <div className="deck-actions no-print">
                        <button className="btn" onClick={() => answer(false)}>Still learning</button>
                        <button className="btn btn-primary" onClick={() => answer(true)}>Got it</button>
                    </div>
                    <p className="fineprint no-print">Left arrow: still learning. Right arrow: got it.</p>

                    {flipped && <SourceLinks ids={card.source_ids} sources={content.sources} />}
                </>
            )}

            {attempts.length > 0 && (
                <section className="stack no-print">
                    <h2 className="section-title">Your rounds</h2>
                    {attempts.map((attempt) => (
                        <div className="attempt-row" key={attempt.attempt_id} style={{ alignSelf: "stretch" }}>
                            <strong>
                                {attempt.score} / {attempt.total} known
                            </strong>
                            <span className="muted small">{formatDate(attempt.created_at)}</span>
                        </div>
                    ))}
                </section>
            )}
        </div>
    );
}

export default FlashcardsView;
