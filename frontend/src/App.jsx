import ChatRow from "./ChatRow";
import {chatTitle, distinctTitle} from "./chatTitle";
import Icon from "./Icon";
import Home from "./Home";
import {Modes} from "./Modes";
import {deletePlan,uploadPlan} from "./api";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import {
    uploadDocument,
    getDocuments,
    deleteDocument,
    askQuestion,
} from "./api";

import "./App.css";
import {Activity,Plan} from "./Study";

import {useSaved} from "./useSaved";

function App({accountControls}) {
    const [home, setHome] = useState(true);
    const [documents, setDocuments] = useState([]);

    const [activity,setActivity]=useState("");
    const [uploading, setUploading] = useState(false);
    const [loadingDocuments, setLoadingDocuments] = useState(true);
    const [deletingId, setDeletingId] = useState(null);

    const [question, setQuestion] = useState("");
    const [messages, setMessages] = useState([]);
    const [asking, setAsking] = useState(false);

    const [error, setError] = useState("");

    const [mode,setMode]=useState("Tutor");
    const [level,setLevel]=useState("Intermediate");
    const [viewer,setViewer]=useState(null);
    const [panels,setPanels]=useSaved("studyPanels",{});
    const [tabs,setTabs]=useState([]);
    function open(pdf){
        if(!pdf) return setViewer(null);
        if (!pdf.plan && !documents.some(doc => doc.document_id === pdf.document_id)) {
            setError("This source is no longer in your library.");
            return;
        }
        setPanels(prev=>({...prev,rightHidden:false}));
        const id=pdf.plan?pdf.id:pdf.document_id;
        const tab={...pdf,tabId:id};
        setTabs(prev=>prev.some(t=>t.tabId===id)
            ? prev.map(t=>t.tabId===id?tab:t)
            : [...prev,tab]);
        setViewer(id);
    }
    function closeTab(id){
        const index=tabs.findIndex(t=>t.tabId===id);
        if(viewer===id) setViewer(tabs[index+1]?.tabId??tabs[index-1]?.tabId??null);
        setTabs(prev=>prev.filter(t=>t.tabId!==id));
    }
    function panelButton(side,name){
        const key=side+"Hidden";
        const title=(panels[key]?"Show ":"Hide ")+name;
        return <button className="panel-toggle" title={title} aria-label={title}
            aria-expanded={!panels[key]} onClick={()=>setPanels({...panels,[key]:!panels[key]})}>
            {side==="left"?"RAG-SLCM":"Sources"}
        </button>;
    }
    function divider(side){
        if(panels[side+"Hidden"]) return null;
        const left=side==="left";
        const key=!left && viewer?"reader":side;
        function resize(x){
            const width=left?x:document.documentElement.clientWidth-x;
            setPanels(prev=>({...prev,[key]:Math.max(165,Math.min(width,window.innerWidth-280))}));
        }
        return <div className={"divider "+side} role="separator" aria-orientation="vertical"
            aria-label={left?"Resize subjects":"Resize sources"} tabIndex={0}
            onPointerDown={e=>e.currentTarget.setPointerCapture(e.pointerId)}
            onPointerMove={e=>{if(e.currentTarget.hasPointerCapture(e.pointerId)) resize(e.clientX)}}
            onKeyDown={e=>{
                if(!["ArrowLeft","ArrowRight"].includes(e.key)) return;
                e.preventDefault();
                resize(e.currentTarget.getBoundingClientRect().left+5+(e.key==="ArrowLeft"?-16:16));
            }}/>;
    }
    const [stage,report]=useState("");
    const [folders,setFolders]=useSaved("subjects",[]);
    const [places,move]=useSaved("locations",{});
    // Keep the original keys stable across renames, including the General fallback.
    const [labels,setLabels]=useSaved("subjectLabels",{});
    const [editing,setEditing]=useState(null);
    const label=id=>Object.hasOwn(labels,id)?labels[id]:id;
    const taken=(value,except)=>folders.some(id=>id!==except && label(id).toLowerCase()===value.toLowerCase());
    const [folder,setFolder]=useState(folders[0]);
    const [expanded,expand]=useState([folders[0]]);
    const [subjectMenu,setSubjectMenu]=useState(null);
    const [removing,setRemoving]=useState(false);
    const [plans,setPlans]=useSaved("plans",{});
    const [sessions,save]=useSaved("sessions",[]);
    const [session,setSession]=useState(()=>crypto.randomUUID());
    const [cards,setCards]=useSaved("reviews",[]);
    const [now,tick]=useState(Date.now);
    useEffect(()=>{
        const timer=setInterval(()=>tick(Date.now()),30000);
        return ()=>clearInterval(timer);
    },[]);
    const [planFiles,setPlanFiles]=useSaved("planFiles",{});
    const planFile=Object.hasOwn(planFiles,folder)?planFiles[folder]:null;
    const [menu,setMenu]=useState(null);
    async function replacePlan(file){
        if(!file || uploading) return;
        if(!window.confirm("Upload only the latest course plan for "+label(folder)+". "+(planFile?"This replaces the previous PDF. ":"")+"Review the extracted lines before saving your checklist.")) return;
        setUploading(true);
        report("Reading course plan…");
        try{
            const id=planFile?.id || crypto.randomUUID();
            const lines=await uploadPlan(id,file);
            closeTab(id);
            setPlanFiles(prev=>({...prev,[folder]:{id,filename:file.name,lines,version:Date.now()}}));
        }catch(err){setError(err.response?.data?.detail || "Could not upload course plan.")}
        finally{setUploading(false)}
    }
    const due=cards.filter(c=>c.folder===folder && c.due<=now);
    const owner=d=>places[d.document_id] || folders[0];
    const library=documents.filter(d=>owner(d)===folder);

    async function removeSubject(id){
        document.getElementById("subjectMenu").hidePopover();
        if(removing || uploading || asking || deletingId || !folders.includes(id)) return;
        let sources;
        try {
            setRemoving(true);
            const latest=await getDocuments();
            sources=latest.filter(d=>owner(d)===id);
            if(sources.some(d=>!documents.some(old=>old.document_id===d.document_id))){
                setDocuments(latest);
                setError("The source list changed. Review the updated PDFs before deleting this subject.");
                return;
            }
            const remaining=folders.filter(f=>f!==id);
            const warning=remaining.length?"":" You can add a new subject from Home.";
            if(!window.confirm('Delete “'+label(id)+'” and its '+sources.length+
                ' source(s), chats, course plan and review cards? This cannot be undone.'+warning)) return;
            for(const doc of sources){
                const key=doc.document_id;
                try { await deleteDocument(key); }
                catch(err){ if(err.response?.status!==404) throw err; }
                setDocuments(prev=>prev.filter(d=>d.document_id!==key));
                move(prev=>{
                    const next={...prev};
                    delete next[key];
                    return next;
                });
                setTabs(prev=>prev.filter(t=>t.tabId!==key));
                setViewer(prev=>prev===key?null:prev);
            }
            if(Object.hasOwn(planFiles,id)) await deletePlan(planFiles[id].id);
            const withoutSubject=prev=>{
                const next={...prev};
                delete next[id];
                return next;
            };
            setPlans(withoutSubject);
            setPlanFiles(withoutSubject);
            setLabels(withoutSubject);
            save(prev=>prev.filter(c=>c.folder!==id));
            setCards(prev=>prev.filter(c=>c.folder!==id));
            const next=remaining;
            if (!next.length) setHome(true);
            setFolders(next);
            expand(prev=>prev.filter(f=>f!==id));
            if(folder===id){
                setTabs([]);
                switchFolder(next[0],sessions.find(c=>c.folder===next[0]));
            }
        } catch {
            setError("Could not finish deleting the subject. Some PDFs may already have been removed. Check the server and retry.");
        } finally {
            setRemoving(false);
        }
    }
    const selectedDocumentIds=library.map(d=>d.document_id);
    function rate(item,source,n){
        const old=cards.find(c=>c.id===item.id);
        const days=n===0?0:Math.max(1,Math.round((old?.days||1)*[0,1.2,2,4][n]));
        setCards(prev=>[...prev.filter(c=>c.id!==item.id),{...item,source,folder,days,due:Date.now()+(days?days*86400000:600000)}]);
    }
    function switchFolder(name,chat){
        startNewChat();
        if(name!==folder) setTabs([]);
        setFolder(name);
        expand(prev=>[...new Set([...prev,name])]);
        setMode("Tutor");
        if(chat){
            setSession(chat.id);
            setMessages(chat.messages);
            setLevel(chat.level);
            setMode(chat.mode);
        }
    }
    // Load the document library when the application starts.
    useEffect(() => {
        async function loadDocuments() {
            try {
                const result = await getDocuments();

                setDocuments(result);

            } catch (err) {
                setError(
                    err.response?.data?.detail ||
                        "Could not load your document library. Make sure the backend is running."
                );
            } finally {
                setLoadingDocuments(false);
            }
        }

        loadDocuments();
    }, []);

    // Upload a new PDF.
    async function handleUpload(files,target) {
        if (!files.length || uploading) return;
        setUploading(true);
        setError("");
        const failures=[];
        for(const file of files){
          try {
            report("Uploading…");
            const result = await uploadDocument(file,report);
            move(prev=>({...prev,[result.document_id]:target}));

            setDocuments((previous) => [
                ...previous,
                {
                    document_id: result.document_id,
                    filename: result.filename,
                    pages: result.pages,
                    chunks: result.chunks,
                },
            ]);

          } catch(err) {
              failures.push(file.name+": "+(err.response?.data?.detail || "Upload failed"));
          }
        }
        setError(failures.join(" · "));
        setUploading(false);
    }

    // Delete a document and its stored chunks.
    async function handleDelete(documentId) {
        if (deletingId) return;

        const confirmed = window.confirm(
            "Delete this document? Its stored chunks will also be removed."
        );

        if (!confirmed) return;

        setDeletingId(documentId);
        setError("");

        try {
            await deleteDocument(documentId);
            closeTab(documentId);

            setDocuments((previous) =>
                previous.filter(
                    (document) => document.document_id !== documentId
                )
            );

        } catch (err) {
            setError(
                err.response?.data?.detail || "Could not delete document."
            );
        } finally {
            setDeletingId(null);
        }
    }

    // Ask a question using the selected documents.
    function handleAsk(event) {
        event.preventDefault();
        send(question.trim(),mode,session,messages);
    }

    async function send(currentQuestion,mode,session,messages) {
        if (!currentQuestion || asking) return;

        if (selectedDocumentIds.length === 0) {
            setError("Add a source to this subject first.");
            return;
        }

        setError("");

        setMessages([
            ...messages,
            { role: "user", content: currentQuestion },
        ]);

        setQuestion("");
        setAsking(true);
        expand(prev=>[...new Set([...prev,folder])]);

        try {
            const result = await askQuestion(
                currentQuestion,
                selectedDocumentIds,mode,level,messages.slice(-4).map(m=>m.role+": "+m.content.slice(0,1200))
            );
            const items=result.items?.map(item=>({...item,id:crypto.randomUUID()}));
            const updated=[...messages,{role:"user",content:currentQuestion},
                {role:"assistant",content:result.answer,items,mode,level,sources:result.sources,insufficient:result.insufficient}];
            setMessages(updated);
            save(previous => {
                const chat = {id:session, folder, level, mode, ids:selectedDocumentIds, messages:updated};
                const others = previous.filter(item => item.id !== session);
                chat.title = previous.find(item => item.id === session)?.title ||
                    distinctTitle(chat, new Set(others.map(item => chatTitle(item).toLowerCase())));
                return [chat, ...others];
            });
            if(mode==="Flashcards" && items) setCards(prev=>[...prev,...items.map(item=>({...item,folder,due:0,source:result.sources.find(s=>s.id===item.cite)}))]);
        } catch (err) {
            setError(
                err.response?.data?.detail || "Could not generate an answer."
            );
        } finally {
            setAsking(false);
        }
    }

    function deleteChat(chat) {
        if (!window.confirm('Delete the chat “' + chatTitle(chat) + '”?')) return;
        save(previous => previous.filter(item => item.id !== chat.id));
        if (session === chat.id) startNewChat();
    }

    function startNewChat() {
        if (asking) return;

        setSession(crypto.randomUUID());
        open(null);
        setMessages([]);
        setQuestion("");
        setError("");
    }

    function enter(name, chat) {
        if (name !== folder || chat?.id !== session) switchFolder(name, chat);
        setHome(false);
    }

    function launch(action, name) {
        enter(name);
        setViewer(null);
        setPanels(prev => ({...prev, rightHidden:false}));
        if (action === "Quiz") setActivity(action);
        requestAnimationFrame(() => {
            if (action === "Quiz") document.getElementById("portion").showModal();
            if (action === "review") {
                const review = document.getElementById("reviews");
                review.open = true;
                review.scrollIntoView();
            }
        });
    }

    const activeTitle = chatTitle(sessions.find(item => item.id === session) || {messages,mode});
    return <>
            <dialog id="createSubject">
                <form onSubmit={e=>{
                    e.preventDefault();
                    const form=e.currentTarget;
                    const name=form.elements.subject.value.trim();
                    if(!name||taken(name)) return window.alert("Enter a unique subject name.");
                    const id=crypto.randomUUID();
                    setLabels({...labels,[id]:name});
                    setFolders([...folders,id]);
                    switchFolder(id);
                    setHome(false);
                    handleUpload([...form.elements.pdfs.files],id);
                    form.closest("dialog").close();
                    form.reset();
                }}>
                    <h2>New subject</h2>
                    <label>Subject name<input required name="subject" maxLength={64}/></label>
                    <label>Add sources (PDF, DOCX or PPTX)<input name="pdfs" type="file" multiple accept=".pdf,.docx,.pptx"/></label>
                    <button type="button" onClick={e=>{e.target.form.reset();e.target.closest("dialog").close()}}>Cancel</button>
                    <button>Create subject</button>
                </form>
            </dialog>
        {home && <Home {...{folders, label, documents, owner, sessions, plans, cards, now, enter, launch, deleteChat, error}}
            accountControls={accountControls} addSubject={()=>document.getElementById("createSubject").showModal()} current={folder} loading={loadingDocuments}
            upload={(files,name)=>{launch("upload",name); handleUpload(files,name)}} />}
        <div hidden={home}>
        <div inert={removing} aria-busy={removing} className={"app-layout"+(viewer?" reading":"")+(panels.leftHidden?" hide-left":"")+(panels.rightHidden?" hide-right":"")}
            style={{"--left-size":panels.left?panels.left+"px":undefined,
                    "--right-size":viewer?(panels.reader?panels.reader+"px":"39vw"):panels.right?panels.right+"px":undefined}}>

            {/* Sidebar */}
            <aside className="sidebar">

                <div className="brand">
                    <div className="brand-icon">R</div>
                    <div>
                        {panelButton("left","subjects")}

                    </div>
                </div>

                <fieldset className="study tools" disabled={asking||uploading||loadingDocuments}>
                    <div className="subjectRow"><strong>Subjects</strong>
                        <button className="hoverAction" aria-label="Add subject" onClick={()=>document.getElementById("createSubject").showModal()}>+</button>
                    </div>
                    {folders.map(name=>{
                        const shown=expanded.includes(name);
                        return <section key={name}>
                            <div className={"subjectRow "+(folder===name?"current":"")}>
                                <button className="subjectName" aria-expanded={shown}
                                    onClick={()=>{
                                        if (folder !== name) switchFolder(name, sessions.find(chat=>chat.folder===name));
                                        else expand(prev=>prev.includes(name)?prev.filter(id=>id!==name):[...prev,name]);
                                    }}
                                    onContextMenu={e=>{
                                        e.preventDefault();
                                        if(asking||uploading||deletingId||loadingDocuments)return;
                                        setSubjectMenu({id:name,x:e.clientX,y:e.clientY});
                                        document.getElementById("subjectMenu").showPopover();
                                    }}>
                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6"><path d="M2 19V5h8l3 3h8v3M2 19l4-8h17l-4 8Z"/></svg>
                                    <span title={label(name)}>{label(name)}</span>
                                </button>
                                <button className="hoverAction" aria-label={"New chat in "+label(name)} title={"New chat in "+label(name)} onClick={()=>switchFolder(name)}>＋</button>
                                <button className="hoverAction" title={"Rename "+label(name)} aria-label={"Rename "+label(name)}
                                    onClick={()=>setEditing(name)}>✎</button>
                            </div>
                            {shown && sessions.filter(c=>c.folder===name).map(c=><ChatRow key={c.id} chat={c} current={session===c.id} open={()=>switchFolder(name,c)} remove={deleteChat}/>)}
                        </section>
                    })}
                </fieldset>
            </aside>

            {/* Main workspace */}
            <main className="main-workspace">

                <div className="divider-anchor">{divider("left")}{divider("right")}</div>
                    <button className="home-link" title="Home" aria-label="Home" disabled={asking||uploading||removing||!!deletingId} onClick={()=>setHome(true)}><Icon name="home"/></button>
                <header className="topbar">

                    <div className="ribbon-start">{panels.leftHidden && panelButton("left","subjects")}</div>
                    <span className="ribbon-title" title={activeTitle}>{activeTitle}</span>
                    <div className="ribbon-end">{panels.rightHidden && panelButton("right","sources")}{accountControls}</div>
                </header>
                <section className="chat-container">

                    {/* Messages */}
                    <div className="messages">

                        {messages.length === 0 && (
                            <div className="welcome-screen">
                                <svg aria-hidden="true" width="104" height="72" viewBox="0 0 104 72" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round">
                                    <path fill="#dce5d9" d="M5 16h94v47H5z"/>
                                    <path fill="#fffdf7" d="M52 60Q35 49 11 56V9Q35 2 52 13Q69 2 93 9V56Q69 49 52 60Z"/>
                                    <path d="M52 13v47M19 20q13-3 25 2M19 28q13-3 25 2M19 36q13-3 20 0M60 22q12-5 25-2M60 30q12-5 25-2"/>
                                    <path fill="#bc562e" stroke="none" d="M72 6h8v36l-4-4-4 4z"/>
                                </svg>
                                <h2>{selectedDocumentIds.length ? "Ask about your reading" : "Study from your sources"}</h2>
                                <p>{loadingDocuments ? "Loading your library…" : !library.length
                                    ? "Upload a PDF, Word document or slide deck to ask questions and see the passages behind each answer."
                                    : !selectedDocumentIds.length ? "Select a source in your library to begin."
                                    : "Ask for an explanation, a summary, or a comparison of key ideas."}</p>
                            </div>
                        )}

                        {messages.map((message, index) => (
                            <div
                                key={session+index}
                                className={`message-row ${message.role}`}
                            >
                                <div className="message-body" role="group" aria-label={message.role === "user" ? "Your message" : "Assistant reply"}>
                                    {message.items ? <Activity now={now} message={message} open={open} rate={rate} cards={cards}/> :
                                    <div className="markdown-content">
                                        {message.insufficient && <strong>Insufficient evidence</strong>}
                                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                            {message.content}
                                        </ReactMarkdown>
                                    </div>}

                                    {message.sources?.length > 0 && (
                                        <details className="sources-panel">
                                            <summary>
                                                Sources · {message.sources.length} passages
                                            </summary>

                                            <div className="sources-list">
                                                {message.sources.map((source) => (
                                                    <div
                                                        className="source-item"
                                                        key={source.id}
                                                    >
                                                        <div className="source-heading">
                                                            <button onClick={()=>open(source)} className="source-id">
                                                                {source.id}
                                                            </button>

                                                            <strong>
                                                                {source.filename}
                                                            </strong>

                                                            <span>
                                                                Page {source.page}
                                                            </span>
                                                        </div>

                                                        {source.excerpt && (
                                                            <p>{source.excerpt}</p>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        </details>
                                    )}
                                    {message.role === "assistant" && <footer className="reply-meta">
                                        {[message.mode || "Tutor", message.level || "Intermediate"].join(" · ")}
                                    </footer>}
                                </div>
                            </div>
                        ))}

                        {asking && (
                            <div className="message-row assistant">
                                <div className="message-body">
                                    <p className="thinking-indicator">
                                        Finding relevant passages and generating an answer...
                                    </p>
                                </div>
                            </div>
                        )}

                    </div>

                    {/* Error display */}
                    {error && (
                        <div className="error-message">
                            {error}
                            <button onClick={() => setError("")}>×</button>
                        </div>
                    )}

                    {/* Question input */}
                    <form className="chat-input-area" onSubmit={handleAsk}>
                        <textarea aria-label="Question"
                            value={question}
                            onChange={(event) => setQuestion(event.target.value)}
                            onKeyDown={(event) => {
                                if (
                                    event.key === "Enter" &&
                                    !event.shiftKey
                                ) {
                                    event.preventDefault();
                                    handleAsk(event);
                                }
                            }}
                            placeholder={mode==="Tutor"?"Ask a question…":"Enter a topic for "+mode.toLowerCase()+"…"}
                            rows={2}
                            disabled={asking}
                        />

                        <div className="input-bottom">
                        <Modes mode={mode} disabled={asking} choose={next=>{
                            if(["Quiz","Flashcards"].includes(next)){
                                setActivity(next);
                                document.getElementById("portion").showModal();
                            } else if (next !== mode) {
                                startNewChat();
                                setMode(next);
                            }
                        }}/>
                        <label>Explanation depth
                        <select aria-label="Explanation depth" value={level} disabled={asking} onChange={e=>setLevel(e.target.value)}>
                            {["Beginner","Intermediate","Advanced"].map(l=><option key={l}>{l}</option>)}
                        </select></label>
                            <button aria-label="Send" title="Send"
                                type="submit"
                                disabled={
                                    asking ||
                                    !question.trim() ||
                                    selectedDocumentIds.length === 0
                                }
                            >
                                <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2"><path d="M10 17V3M4 9l6-6 6 6"/></svg>
                            </button>
                        </div>
                    </form>

                </section>

            </main>
            {editing!==null && <dialog ref={node=>{if(node && !node.open) node.showModal()}}
                onCancel={()=>setEditing(null)} aria-label="Rename subject">
                <form onSubmit={e=>{
                    e.preventDefault();
                    const input=e.currentTarget.elements.subject;
                    const value=input.value.trim();
                    if(!value || taken(value,editing)){
                        input.setCustomValidity(value?"That subject already exists.":"Enter a subject name.");
                        input.reportValidity();
                        return;
                    }
                    setLabels({...labels,[editing]:value});
                    setEditing(null);
                }}>
                    <h2>Rename subject</h2>
                    <label>Subject name<input name="subject" required maxLength={64}
                        defaultValue={label(editing)} onFocus={e=>e.target.select()}
                        onChange={e=>e.target.setCustomValidity("")}/></label>
                    <button type="button" onClick={()=>setEditing(null)}>Cancel</button>
                    <button>Save</button>
                </form>
            </dialog>}

            <dialog id="portion">
                <form onSubmit={e=>{
                    e.preventDefault();
                    const topic=e.target.elements.topic.value.trim();
                    if(!topic)return;
                    const id=crypto.randomUUID();
                    setSession(id);
                    setMode(activity);
                    open(null);
                    e.target.closest("dialog").close();
                    e.target.reset();
                    send("Create "+(activity==="Quiz"?"a quiz":"flashcards")+" on "+topic,activity,id,[]);
                }}>
                    <h2>{activity} · {label(folder)}</h2>
                    <label>Which topics or chapters should this cover?<input required name="topic" placeholder="e.g. Chapter 2, sorting algorithms"/></label>
                    {!library.length && <p>Add a source to this subject first.</p>}
                    <button type="button" onClick={e=>{e.target.form.reset();e.target.closest("dialog").close()}}>Cancel</button>
                    <button disabled={!library.length}>Send in new chat</button>
                </form>
            </dialog>
            <div id="subjectMenu" popover="auto" style={{
                left:Math.max(0,Math.min(subjectMenu?.x||0,window.innerWidth-160)),
                top:Math.max(0,Math.min(subjectMenu?.y||0,window.innerHeight-60))}}>
                <button onClick={()=>removeSubject(subjectMenu.id)}>Delete subject</button>
            </div>
            <div id="sourceMenu" popover="auto" style={{left:Math.max(0,(menu?.x||0)-185),top:Math.max(0,Math.min(menu?.y||0,window.innerHeight-260))}}
                >
                {menu && <>
                    <button onClick={e=>{
                        e.currentTarget.parentElement.hidePopover();
                        open({...menu.doc,page:1});
                    }}>Read source</button>
                    <button aria-expanded={!!menu.moving} onClick={()=>setMenu({...menu,moving:!menu.moving})}>Move to</button>
                    {menu.moving && <div className="destinations">
                        {folders.filter(f=>f!==folder).map(f=>
                            <button key={f} disabled={asking} onClick={()=>{
                                document.getElementById("sourceMenu").hidePopover();
                                closeTab(menu.doc.document_id);
                                move({...places,[menu.doc.document_id]:f});
                            }}>{label(f)}</button>)}
                        {folders.length===1 && <small>Create another subject first.</small>}
                    </div>}
                </>}
            </div>
            <aside className={viewer?"sources reader":"sources"}>
                <div className="source-title">{panelButton("right","sources")}
                    <label className="add-file" title="Add sources">+<input type="file" multiple accept=".pdf,.docx,.pptx" aria-label="Add sources" disabled={uploading||asking} onChange={e=>{handleUpload([...e.target.files],folder);e.target.value=""}}/></label>
                </div>
                {tabs.length>0 && <nav className="pdf-tabs" aria-label="Open sources">
                    <button aria-pressed={!viewer} onClick={()=>setViewer(null)}>All sources</button>
                    {tabs.map(t=><div key={t.tabId}>
                        <button title={t.filename} aria-pressed={viewer===t.tabId}
                            ref={node=>{if(node && viewer===t.tabId){const strip=node.closest("nav");strip.scrollLeft+=node.getBoundingClientRect().left-strip.getBoundingClientRect().left-70;}}}
                            onClick={()=>setViewer(t.tabId)}>{t.filename}</button>
                        <button aria-label={"Close "+t.filename} onClick={()=>closeTab(t.tabId)}>×</button>
                    </div>)}
                </nav>}
                {uploading && <small>{stage}</small>}
                <div hidden={!!viewer}>
                <p>{label(folder)}</p>
                {library.map(d=><div className="pdfRow" key={d.document_id}>
                    <button onContextMenu={e=>{
                        e.preventDefault();
                        setMenu({doc:d,x:e.clientX,y:e.clientY});
                        document.getElementById("sourceMenu").showPopover();
                    }} title={d.filename} onClick={()=>open({...d,page:1})}><small>{d.filename.split(".").pop().toUpperCase()}</small> {d.filename}</button>
                    <button className="delete-source" title={"Delete "+d.filename} aria-label={"Delete "+d.filename} disabled={!!deletingId||asking} onClick={()=>handleDelete(d.document_id)}><Icon name="bin"/></button>
                </div>)}
<div className="study">                    <hr/>
                    <div className="plan-wrap">
                    <label className="add-file" title="Upload only your latest plan. A new PDF replaces the old one.">+
                        <input type="file" accept=".pdf" aria-label="Upload course plan" disabled={uploading} onChange={e=>{replacePlan(e.target.files[0]);e.target.value=""}}/>
                    </label>
                    <Plan key={folder+planFile?.version} file={planFile} read={()=>open({...planFile,page:1,plan:true})} plan={Object.hasOwn(plans,folder)?plans[folder]:[]} save={topics=>{
                        setPlans({...plans,[folder]:topics});
                        if(planFile)setPlanFiles({...planFiles,[folder]:{...planFile,lines:null}});
                    }} choose={setQuestion}/>
                    </div>
                    <details id="reviews"><summary>Review · {due.length} due</summary>
                        {due.map(c=><Activity now={now} key={c.id} cards={cards} rate={rate} open={open} message={{items:[c],sources:[c.source],mode:"Flashcards"}}/>)}
                        {cards.filter(c=>c.folder===folder && c.due>now).sort((a,b)=>a.due-b.due).slice(0,1).map(c=><p key={c.id}>Next review {new Date(c.due).toLocaleString()}</p>)}
                    </details>
</div>
                </div>
                {tabs.map(t=><iframe key={t.tabId+":"+t.page} hidden={viewer!==t.tabId}
                    title={t.filename} src={t.plan?"/api/course-plans/"+t.id+"?v="+t.version:
                    "/api/documents/"+t.document_id+"/pdf#page="+t.page}/>)}
            </aside>

        </div>
        </div>
    </>
}

export default App;