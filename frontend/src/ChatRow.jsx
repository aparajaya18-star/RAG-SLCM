import Icon from "./Icon";

import {chatTitle} from "./chatTitle";

export default function ChatRow({chat, current, open, remove, children}) {
    const title = chatTitle(chat);
    return <div className="chat-row">
        <button className={"thread"+(current?" current":"")} title={title} onClick={open}>{title}{children}</button>
        <button className="delete-chat" title="Delete chat" aria-label={"Delete chat: "+title} onClick={()=>remove(chat)}><Icon name="bin"/></button>
    </div>;
}
