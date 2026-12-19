import { useRef, useState } from "react";
import { uploadPdf } from "../api";

const MAX_UPLOAD_MB = 50;
const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024;

export default function DocumentUpload({
    documents = [],
    totalChunks = 0,
    isLoadingDocs = false,
    docsError = "",
    onUploadSuccess,
}) {
    const fileInputRef = useRef(null);
    const [selectedFile, setSelectedFile] = useState(null);
    const [isUploading, setIsUploading] = useState(false);
    const [isDragOver, setIsDragOver] = useState(false);
    const [status, setStatus] = useState({ message: "", type: "info" });

    async function validatePdfFile(fileToUpload) {
        if (!fileToUpload) {
            return "Please select a PDF first.";
        }

        if (!fileToUpload.name.toLowerCase().endsWith(".pdf")) {
            return "Only PDF files are allowed.";
        }

        if (fileToUpload.size === 0) {
            return "The selected PDF file is empty.";
        }

        if (fileToUpload.size > MAX_UPLOAD_BYTES) {
            return `PDF exceeds maximum allowed size of ${MAX_UPLOAD_MB} MB.`;
        }

        const headerText = await fileToUpload.slice(0, 32).text();
        if (!headerText.trimStart().startsWith("%PDF-")) {
            return "Invalid PDF file. Please select a valid PDF document.";
        }

        return null;
    }

    async function handleUpload(fileToUpload) {
        const validationError = await validatePdfFile(fileToUpload);
        if (validationError) {
            setStatus({ message: validationError, type: "error" });
            return;
        }

        setIsUploading(true);
        setStatus({
            message: `Uploading and processing ${fileToUpload.name}...`,
            type: "info",
        });

        try {
            const result = await uploadPdf(fileToUpload);
            setStatus({
                message: `Successfully processed ${result.filename} (${result.total_chunks} chunks).`,
                type: "success",
            });
            setSelectedFile(null);
            if (fileInputRef.current) {
                fileInputRef.current.value = "";
            }
            if (onUploadSuccess) {
                await onUploadSuccess();
            }
        } catch (error) {
            setStatus({ message: `Error: ${error.message}`, type: "error" });
        } finally {
            setIsUploading(false);
        }
    }

    function handleFileChange(event) {
        const file = event.target.files?.[0] || null;
        setSelectedFile(file);
        if (file) {
            setStatus({ message: "", type: "info" });
        }
    }

    function handleDragOver(event) {
        event.preventDefault();
        setIsDragOver(true);
    }

    function handleDragLeave() {
        setIsDragOver(false);
    }

    function handleDrop(event) {
        event.preventDefault();
        setIsDragOver(false);

        if (isUploading) {
            return;
        }

        const droppedFile = event.dataTransfer.files?.[0];
        if (droppedFile) {
            setSelectedFile(droppedFile);
            handleUpload(droppedFile);
        }
    }

    return (
        <section className="document-section">
            <h3>Your Documents</h3>

            <div
                className={`upload-area${isDragOver ? " drag-over" : ""}`}
                id="upload-area"
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
            >
                <div className="upload-icon" aria-hidden="true">
                    📄
                </div>

                <h4>Upload your document</h4>

                <p className="upload-hint">
                    Choose a PDF file (up to {MAX_UPLOAD_MB} MB) or drag and drop it here.
                </p>

                <div className="upload-controls">
                    <input
                        ref={fileInputRef}
                        type="file"
                        id="file-input"
                        accept=".pdf,application/pdf"
                        aria-label="Choose a PDF file"
                        disabled={isUploading}
                        onChange={handleFileChange}
                    />

                    <button
                        type="button"
                        id="upload-button"
                        className="primary-button"
                        disabled={isUploading}
                        onClick={() => handleUpload(selectedFile)}
                    >
                        {isUploading ? "Uploading..." : "Upload PDF"}
                    </button>
                </div>

                <p
                    id="upload-status"
                    className={`upload-status status-${status.type}`}
                    aria-live="polite"
                >
                    {status.message}
                </p>
            </div>

            <div className="indexed-documents" id="indexed-documents">
                <div className="documents-header">
                    <h4>Indexed Documents</h4>
                    {!isLoadingDocs && !docsError && (
                        <span className="documents-summary">
                            {documents.length}{" "}
                            {documents.length === 1 ? "file" : "files"} ·{" "}
                            {totalChunks} {totalChunks === 1 ? "chunk" : "chunks"}
                        </span>
                    )}
                </div>

                {isLoadingDocs ? (
                    <p className="documents-empty">Loading indexed documents...</p>
                ) : docsError ? (
                    <p className="documents-error">{docsError}</p>
                ) : documents.length === 0 ? (
                    <p className="documents-empty">
                        No documents indexed yet. Upload a PDF above to get started.
                    </p>
                ) : (
                    <ul className="documents-list">
                        {documents.map((doc) => (
                            <li key={doc.filename} className="document-item">
                                <span className="document-name">{doc.filename}</span>
                                <span className="document-chunks">
                                    {doc.chunk_count}{" "}
                                    {doc.chunk_count === 1 ? "chunk" : "chunks"}
                                </span>
                            </li>
                        ))}
                    </ul>
                )}
            </div>
        </section>
    );
}
