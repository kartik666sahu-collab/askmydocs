import { useEffect, useRef, useState } from "react";
import { askQuestion } from "../api";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const NOT_FOUND_PREFIX = "i could not find this information in the provided document";

function hasValidQuestionText(text) {
    return /[\p{L}\p{N}]/u.test(text);
}

export default function ChatSection() {
    const [messages, setMessages] = useState([]);
    const [question, setQuestion] = useState("");
    const [isAsking, setIsAsking] = useState(false);
    const [copiedMessageId, setCopiedMessageId] = useState(null);

    const chatMessagesRef = useRef(null);
    const inputRef = useRef(null);

    useEffect(() => {
        if (chatMessagesRef.current) {
            chatMessagesRef.current.scrollTop = chatMessagesRef.current.scrollHeight;
        }
    }, [messages]);

    useEffect(() => {
        if (!isAsking && messages.length > 0) {
            inputRef.current?.focus();
        }
    }, [isAsking, messages.length]);

    async function handleCopy(text, messageId) {
        try {
            await navigator.clipboard.writeText(text);
            setCopiedMessageId(messageId);

            setTximeout(() => {
                setCopiedMessageId((current) =>
                    current === messageId ? null : current
                );
            }, 2000);
        } catch (error) {
            console.error("Failed to copy answer:", error);
        }
    }

    function handleClearChat() {
        if (isAsking) return;

        setMessages([]);
        setQuestion("");
        inputRef.current?.focus();
    }

    async function handleSubmit(event) {
        event.preventDefault();

        const trimmed = question.trim();
        if (!trimmed || isAsking) {
            inputRef.current?.focus();
            return;
        }

        const userMsgId = crypto.randomUUID();
        const assistantMsgId = crypto.randomUUID();

        if (!hasValidQuestionText(trimmed)) {
            setMessages((prev) => [
                ...prev,
                {
                    id: userMsgId,
                    role: "user",
                    text: trimmed,
                    timestamp: new Date().toISOString(),
                },
                {
                    id: assistantMsgId,
                    role: "assistant",
                    text: "Error: Please enter a valid question.",
                    timestamp: new Date().toISOString(),
                    sources: [],
                    isLoading: false,
                    isError: true,
                },
            ]);
            setQuestion("");
            inputRef.current?.focus();
            return;
        }

        setMessages((prev) => [
            ...prev,
            {
                id: userMsgId,
                role: "user",
                text: trimmed,
                timestamp: new Date().toISOString(),
            },
            {
                id: assistantMsgId,
                role: "assistant",
                text: "Searching your document and generating answer...",
                timestamp: new Date().toISOString(),
                sources: [],
                isLoading: true,
                isError: false,
            },
        ]);
        setQuestion("");
        setIsAsking(true);

        try {
            const result = await askQuestion(trimmed);
            const answerText = result.answer || "No answer returned.";
            const isNotFound = answerText
                .trim()
                .toLowerCase()
                .startsWith(NOT_FOUND_PREFIX);
            const sources =
                !isNotFound && Array.isArray(result.sources) ? result.sources : [];

            setMessages((prev) =>
                prev.map((msg) =>
                    msg.id === assistantMsgId
                        ? {
                              ...msg,
                              text: answerText,
                              sources,
                              isLoading: false,
                              isError: false,
                          }
                        : msg
                )
            );
        } catch (error) {
            setMessages((prev) =>
                prev.map((msg) =>
                    msg.id === assistantMsgId
                        ? {
                              ...msg,
                              text: `Error: ${error.message}`,
                              sources: [],
                              isLoading: false,
                              isError: true,
                          }
                        : msg
                )
            );
        } finally {
            setIsAsking(false);
        }
    }

    return (
        <section className="chat-section">
            <div className="chat-section-header">
                <h3>Ask a Question</h3>

                {messages.length > 0 && (
                    <button
                        type="button"
                        className="clear-chat-button"
                        onClick={handleClearChat}
                        disabled={isAsking}
                    >
                        Clear chat
                    </button>
                )}
            </div>

            <div
                ref={chatMessagesRef}
                className="chat-messages"
                id="chat-messages"
                role="log"
                aria-live="polite"
            >
                {messages.length === 0 ? (
                    <div className="welcome-message" id="welcome-message">
                        <p>Your document assistant is ready.</p>
                        <p>Upload a document and ask your first question.</p>
                    </div>
                ) : (
                    messages.map((msg) => {
                        const classes = [
                            "message",
                            msg.role === "user" ? "user-message" : "assistant-message",
                            msg.isLoading ? "loading" : "",
                            msg.isError ? "error" : "",
                        ]
                            .filter(Boolean)
                            .join(" ");

                        return (
                            <div key={msg.id} className={classes}>
                               <div className="message-text">
                                    {msg.isLoading ? (
                                        <div className="typing-indicator" aria-label="Generating answer">
                                            <span></span>
                                            <span></span>
                                            <span></span>
                                        </div>
                                    ) : msg.role === "assistant" && !msg.isError ? (
                                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                            {msg.text}
                                        </ReactMarkdown>
                                    ) : (
                                        msg.text
                                    )}
                                </div>

                                {msg.timestamp && (
                                    <div className="message-timestamp">
                                        {new Date(msg.timestamp).toLocaleTimeString([], {
                                            hour: "numeric",
                                            minute: "2-digit",
                                        })}
                                    </div>
                                )}
                                {msg.role === "assistant" && !msg.isLoading && !msg.isError && (
                                    <button
                                        type="button"
                                        className="copy-answer-button"
                                        onClick={() => handleCopy(msg.text, msg.id)}
                                     >
                                        {copiedMessageId === msg.id ? "Copied!" : "Copy answer"}
                                    </button>
                                )}

                                {msg.sources && msg.sources.length > 0 && (
                                    <div className="sources-container">
                                        <div className="sources-title">
                                            Sources ({msg.sources.length})
                                        </div>

                                        {msg.sources.map((source, index) => {
                                            const docName = source.document || "Document";
                                            const pageLabel =
                                                source.page !== undefined && source.page !== null
                                                    ? ` — Page ${source.page}`
                                                    : "";

                                            return (
                                                <details
                                                    key={`${msg.id}-src-${index}`}
                                                    className="source-item"
                                                >
                                                    <summary>
                                                        {`Source ${index + 1}: ${docName}${pageLabel}`}
                                                    </summary>
                                                    <div className="source-text">
                                                        {source.text || ""}
                                                    </div>
                                                </details>
                                            );
                                        })}
                                    </div>
                                )}
                            </div>
                        );
                    })
                )}
            </div>

            <form className="chat-input-area" id="chat-form" onSubmit={handleSubmit}>
                <input
                    ref={inputRef}
                    type="text"
                    id="question-input"
                    placeholder="Ask something about your document..."
                    aria-label="Ask a question about your document"
                    autoComplete="off"
                    value={question}
                    disabled={isAsking}
                    onChange={(event) => setQuestion(event.target.value)}
                />

                <button
                    type="submit"
                    id="send-button"
                    className="primary-button"
                    disabled={isAsking}
                >
                    Send
                </button>
            </form>
        </section>
    );
}
