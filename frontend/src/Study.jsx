import {useState} from "react";
export function Plan({plan, save, choose,file,read}) {
    const topics = plan || [];
    const done = topics.filter(t=>t.done).length;
    return <details className="study" open={!!file?.lines}>
        <summary>Course plan · {topics.length ? Math.round(done*100/topics.length)+"%" : "Set up"}</summary>
        {file && <button onClick={read}>{file.filename}</button>}
        <p>Upload only the latest PDF. A new plan replaces the previous PDF. Edit the checklist to keep one topic per line.</p>
        <form onSubmit={e=>{
            e.preventDefault();
            const names = [...new Set(e.target.elements.plan.value.split("\n").map(x=>x.trim()).filter(Boolean))];
            save(names.map(name=>topics.find(t=>t.name===name) || {name,done:false}));
        }}>
            <textarea name="plan" aria-label="Syllabus" rows="5" defaultValue={file?.lines?.join("\n") ?? topics.map(t=>t.name).join("\n")} />
            <button>Save plan</button>
        </form>
        {topics.length>0 && <p>{done} of {topics.length} topics completed</p>}
        {topics.map(t=><div key={t.name}>
            <input aria-label={"Complete "+t.name} type="checkbox" checked={t.done} onChange={()=>save(topics.map(x=>x===t?{...x,done:!x.done}:x))}/>
            <button onClick={()=>choose(t.name)}>{t.name}</button>
        </div>)}
    </details>
}

export function Activity({message:m,open,rate,cards,now}) {
    const [finished,setFinished]=useState(false);
    const exam=m.mode==="Mock exam";
    return <section className="study">
        <small>{m.mode} · {m.level}</small>
        {exam && <h3>30 minutes · 20 marks</h3>}
        {m.items.map((item,i)=>{
            const {front,back,relation,cite}=item;
            const source=m.sources.find(s=>s.id===cite);
            const link=<button title={source.filename+" · "+source.page} onClick={()=>open(source)}>[{cite}]</button>;
            const card=m.mode==="Flashcards";
            const saved=cards.find(c=>c.id===item.id);
            const answer=<div>{back} {link}</div>;
            if(m.mode==="Concept map") return <div key={i} className="edge"><b>{front}</b><span>→ {relation} →</span><b>{back}</b>{link}</div>;
            return <article key={i}>
                <strong>{front}</strong>
                {(exam || m.mode==="Quiz") && <textarea aria-label={"Response "+(i+1)} placeholder="Your answer" />}
                {exam ? finished && answer : card || ["Quiz","Socratic"].includes(m.mode) ?
                    <details><summary>{card?"Flip card":m.mode==="Socratic"?"Show hint":"Check answer"}</summary>
                        {answer}
                        {card && (saved?.due>now? <p>Next review {new Date(saved.due).toLocaleString()}</p> :
                            ["Again","Hard","Good","Easy"].map((label,n)=><button key={label} onClick={()=>rate(item,source,n)}>{label}</button>))}
                    </details> : answer}
            </article>
        })}
        {exam && <button onClick={()=>setFinished(!finished)}>{finished?"Hide marking guide":"Finish and review"}</button>}
    </section>
}
