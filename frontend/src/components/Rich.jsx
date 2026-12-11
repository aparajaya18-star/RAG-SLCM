import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import "katex/dist/katex.min.css";

const PLUGINS = [remarkGfm, [remarkMath, { singleDollarTextMath: true }]];
const INLINE = { p: ({ children }) => <>{children}</> };

function normalise(text) {
    return String(text ?? "")
        .replace(/\\\[([\s\S]+?)\\\]/g, (_, math) => `\n$$${math}$$\n`)
        .replace(/\\\(([\s\S]+?)\\\)/g, (_, math) => `$${math}$`);
}

function Rich({ children, inline = false }) {
    return (
        <ReactMarkdown
            remarkPlugins={PLUGINS}
            rehypePlugins={[[rehypeKatex, { throwOnError: false, strict: false }]]}
            components={inline ? INLINE : undefined}
        >
            {normalise(children)}
        </ReactMarkdown>
    );
}

export default Rich;
