import { useCallback, useEffect, useState } from "react";
import { fetchDocuments } from "./api";
import "./App.css";
import ChatSection from "./components/ChatSection";
import DocumentUpload from "./components/DocumentUpload";

function App() {
    const [documents, setDocuments] = useState([]);
    const [totalChunks, setTotalChunks] = useState(0);
    const [isLoadingDocs, setIsLoadingDocs] = useState(true);
    const [docsError, setDocsError] = useState("");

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
                />
                <ChatSection />
            </main>
        </div>
    );
}

export default App;
