import { useCallback, useEffect, useState } from "react";
import { fetchDocuments } from "./api";
import "./App.css";
import ChatSection from "./components/ChatSection";
import DocumentUpload from "./components/DocumentUpload";

function getInitialTheme() {
    try {
        const saved = localStorage.getItem("theme");
        if (saved === "light" || saved === "dark") {
            return saved;
        }
    } catch {
        // Ignore storage access errors
    }
    return window.matchMedia?.("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light";
}

function App() {
    const [theme, setTheme] = useState(getInitialTheme);
    const [documents, setDocuments] = useState([]);
    const [totalChunks, setTotalChunks] = useState(0);
    const [isLoadingDocs, setIsLoadingDocs] = useState(true);
    const [docsError, setDocsError] = useState("");

    useEffect(() => {
        document.documentElement.setAttribute("data-theme", theme);
        try {
            localStorage.setItem("theme", theme);
        } catch {
            // Ignore storage access errors
        }
    }, [theme]);

    const refreshDocuments = useCallback(async () => {
        try {
            const data = await fetchDocuments();
            setDocsError("");
            setDocuments(Array.isArray(data.documents) ? data.documents : []);
            setTotalChunks(typeof data.total_chunks === "number" ? data.total_chunks : 0);
        } catch (error) {
            setDocsError(error.message || "Failed to load indexed documents.");
        } finally {
            setIsLoadingDocs(false);
        }
    }, []);

    useEffect(() => {
        let cancelled = false;

        fetchDocuments()
            .then((data) => {
                if (cancelled) return;
                setDocsError("");
                setDocuments(Array.isArray(data.documents) ? data.documents : []);
                setTotalChunks(
                    typeof data.total_chunks === "number" ? data.total_chunks : 0
                );
            })
            .catch((error) => {
                if (cancelled) return;
                setDocsError(error.message || "Failed to load indexed documents.");
            })
            .finally(() => {
                if (!cancelled) {
                    setIsLoadingDocs(false);
                }
            });

        return () => {
            cancelled = true;
        };
    }, []);

    return (
        <div className="app-container">
            <header className="app-header">
                <h1>AskMyDocs</h1>
                <button
                    type="button"
                    className="theme-toggle"
                    aria-label={
                        theme === "dark"
                            ? "Switch to light mode"
                            : "Switch to dark mode"
                    }
                    onClick={() =>
                        setTheme((current) =>
                            current === "dark" ? "light" : "dark"
                        )
                    }
                >
                    {theme === "dark" ? "☀️ Light" : "🌙 Dark"}
                </button>
            </header>

            <main className="main-content">
                <section className="welcome-section">
                    <h2>Chat with Your Documents</h2>
                    <p>
                        Ask questions about your PDF documents and get grounded answers with source citations.
                    </p>
                </section>

                <DocumentUpload
                    documents={documents}
                    totalChunks={totalChunks}
                    isLoadingDocs={isLoadingDocs}
                    docsError={docsError}
                    onUploadSuccess={refreshDocuments}
                    onDeleteSuccess={refreshDocuments}
                />
                <ChatSection />
            </main>
        </div>
    );
}

export default App;
