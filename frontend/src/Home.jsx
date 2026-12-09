import ChatRow from "./ChatRow";
import {useRef, useState} from "react";
import "./Home.css";

export default function Home({folders,label,documents,owner,sessions,plans,cards,now,enter,launch,deleteChat,accountControls,addSubject,current,loading,upload,error}) {
    const [subject,select] = useState(current);
    const picker = useRef(null);
    const count = name => documents.filter(doc=>owner(doc)===name).length;
    const due = name => cards.filter(card=>card.folder===name && card.due<=now).length;
    const latest = name => sessions.find(chat=>chat.folder===name);
    const ready = count(subject)>0;
    return <main className="dashboard">
        <header><b>RAG-SLCM</b>{accountControls}</header>
        <section className={"greeting"+(!folders.length?" first-subject":"")}>
            <div>
                
                <h1>{folders.length ? "Study desk" : "Create your first subject"}</h1>
                <p>{!folders.length ? "Give your course a home for readings, lecture slides and study chats." : loading ? "Loading your library…" : documents.length ?
                    `${documents.length} sources · ${sessions.length} chats · ${folders.length} subjects` :
                    "Upload your first source to ask questions and practise from your notes."}</p>
                {!folders.length && <button className="add-subject" onClick={addSubject}>Add subject</button>}
            </div>
            <svg viewBox="0 0 300 210" aria-hidden="true">
                <circle cx="155" cy="102" r="94" fill="#f9e5af"/>
                <ellipse cx="150" cy="185" rx="135" ry="10" fill="#243f3220"/>
                <g stroke="#214638" strokeWidth="3" strokeLinejoin="round">
                    {["#34715b","#da784f","#96b3a2"].map((fill,i)=>
                        <g key={fill} transform={`translate(${[33,53,42][i]} ${145-i*42}) rotate(${-i*i} 100 40)`}>
                            <path fill={fill} d="M218 0H20a20 20 0 0 0 0 40h198Z"/>
                            <path fill="#fff9e9" d="M218 6H51a14 14 0 0 0 0 28h167q-7-14 0-28Z"/>
                            <path d="M63 16h128M74 25h126" opacity=".25" strokeWidth="1.5"/>
                        </g>)}
                    <path fill="#e9ab41" d="m176 74 22-2 4 49-12-9-10 11Z"/>
                    <path fill="#fffdf4" d="m55 20 5 15 15 5-15 5-5 15-5-15-15-5 15-5Z"/>
                </g>
            </svg>
        </section>
        {error && <p role="alert">{error}</p>}
        {folders.length > 0 && <><div className="desk-heading"><h2>Quick actions</h2>
            <select aria-label="Subject for quick actions" value={subject} onChange={e=>select(e.target.value)}>
                {folders.map(name=><option key={name} value={name}>{label(name)}</option>)}
            </select>
        </div>
        <input hidden ref={picker} type="file" multiple accept=".pdf,.docx,.pptx" onChange={e=>{
            if(e.target.files.length) upload([...e.target.files],subject);
            e.target.value="";
        }}/>
        <section className="desk-actions">
            <button disabled={loading} onClick={()=>picker.current.click()}>Upload material<span>PDF, Word or PowerPoint</span></button>
            <button onClick={()=>enter(subject,latest(subject))}>{latest(subject)?"Continue studying":"Ask a question"}<span>{latest(subject)?"Resume your latest chat":"Open the tutor"}</span></button>
            <button disabled={!ready} onClick={()=>launch("Quiz",subject)}>Practice<span>{ready?"Start a topic quiz":"Add a source to start"}</span></button>
            <button disabled={!due(subject)} onClick={()=>launch("review",subject)}>Review flashcards<span>{due(subject)} due for review</span></button>
        </section>
        <div className="desk-lists">
            <section><h2>My subjects</h2>
                {folders.map(name=>{
                    const topics = Object.hasOwn(plans,name)?plans[name]:[];
                    return <button key={name} onClick={()=>enter(name,latest(name))}>{label(name)}
                        <span>{count(name)} sources · {topics.length ? Math.round(100*topics.filter(t=>t.done).length/topics.length)+"% complete":"No course plan"} · {due(name)} due</span>
                    </button>
                })}
            </section>
            <section><h2>Recent chats</h2>
                {!sessions.length && <p>Your conversations will appear here.</p>}
                {sessions.slice(0,5).map(chat=><ChatRow key={chat.id} chat={chat} open={()=>enter(chat.folder,chat)} remove={deleteChat}><span>{label(chat.folder)} · {chat.messages.length} messages</span></ChatRow>)}
            </section>
        </div>
        </>}
    </main>
}
