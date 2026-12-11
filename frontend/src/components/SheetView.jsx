import Rich from "./Rich";
import SourceLinks from "./SourceLinks";
import Sources from "./Sources";

const asMath = (expression) => (expression.includes("$") ? expression : `$${expression}$`);

function SheetView({ content }) {
    return (
        <article className="sheet">
            <div className="toolbar no-print">
                <button className="btn btn-ghost" onClick={() => window.print()}>Print</button>
            </div>

            {content.overview.length > 0 && (
                <section className="sheet-glance">
                    <h2>At a glance</h2>
                    <ul>
                        {content.overview.map((line, i) => (
                            <li key={i}><Rich inline>{line}</Rich></li>
                        ))}
                    </ul>
                </section>
            )}

            {content.sections.map((section, i) => (
                <section className="sheet-section" key={i}>
                    <h2>
                        <span className="sheet-no">{String(i + 1).padStart(2, "0")}</span>
                        <Rich inline>{section.heading}</Rich>
                    </h2>

                    <ul className="sheet-points">
                        {section.key_points.map((point, j) => (
                            <li key={j}><Rich inline>{point}</Rich></li>
                        ))}
                    </ul>

                    {section.terms.length > 0 && (
                        <div className="sheet-block">
                            <h3>Key terms</h3>
                            <dl>
                                {section.terms.map((item, j) => (
                                    <div key={j}>
                                        <dt><Rich inline>{item.term}</Rich></dt>
                                        <dd><Rich inline>{item.meaning}</Rich></dd>
                                    </div>
                                ))}
                            </dl>
                        </div>
                    )}

                    {section.formulas.length > 0 && (
                        <div className="sheet-block">
                            <h3>Formulas and rules</h3>
                            {section.formulas.map((item, j) => (
                                <div className="sheet-formula" key={j}>
                                    <span>{item.name}</span>
                                    <code><Rich inline>{asMath(item.expression)}</Rich></code>
                                    {item.note && <small><Rich inline>{item.note}</Rich></small>}
                                </div>
                            ))}
                        </div>
                    )}

                    {section.pitfalls.length > 0 && (
                        <div className="sheet-block sheet-warn">
                            <h3>Watch out</h3>
                            <ul>
                                {section.pitfalls.map((item, j) => (
                                    <li key={j}><Rich inline>{item}</Rich></li>
                                ))}
                            </ul>
                        </div>
                    )}

                    <SourceLinks ids={section.source_ids} sources={content.sources} />
                </section>
            ))}

            {content.self_check.length > 0 && (
                <section className="sheet-check">
                    <h2>Test yourself</h2>
                    <ol>
                        {content.self_check.map((line, i) => (
                            <li key={i}><Rich inline>{line}</Rich></li>
                        ))}
                    </ol>
                </section>
            )}

            <div className="no-print">
                <Sources sources={content.sources} />
            </div>
        </article>
    );
}

export default SheetView;
