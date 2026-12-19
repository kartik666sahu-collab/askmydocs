import { useEffect, useRef, useState } from "react";
import { deleteDocument, uploadPdf } from "../api";

const MAX_UPLOAD_MB = 50;
const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024;

export default function DocumentUpload({
    documents = [],
    totalChunks = 0,
    isLoadingDocs = false,
    docsError = "",
    onUploadSuccess,
    onDeleteSuccess,
}) {
    const fileInputRef = useRef(null);
    const cancelDialogBtnRef = useRef(null);
    const [selectedFile, setSelectedFile] = useState(null);
    const [isUploading, setIsUploading] = useState(false);
    const [isDragOver, setIsDragOver] = useState(false);
    const [status, setStatus] = useState({ message: "", type: "info" });
    const [pendingDeleteDoc, setPendingDeleteDoc] = useState(null);
    const [deletingFilename, setDeletingFilename] = useState(null);
    const [docActionStatus, setDocActionStatus] = useState({ message: "", type: "info" });

    useEffect(() => {
        if (pendingDeleteDoc) {
            cancelDialogBtnRef.current?.focus();
        }
    }, [pendingDeleteDoc]);

    useEffect(() => {
        if (!pendingDeleteDoc) {
            return;
        }

        function handleKeyDown(event) {
            if (event.key === "Escape" && deletingFilename === null) {
                setPendingDeleteDoc(null);
            }
        }

        window.addEventListener("keydown", handleKeyDown);
        return () => window.removeEventListener("keydown", handleKeyDown);
    }, [pendingDeleteDoc, deletingFilename]);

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

    async function handleDelete(filename) {
        if (isUploading || deletingFilename !== null) {
            return;
        }

        setDeletingFilename(filename);
        setDocActionStatus({ message: "", type: "info" });

        try {
            const result = await deleteDocument(filename);
            const removedChunks = result.deleted_chunks ?? 0;
            const chunkLabel = removedChunks === 1 ? "chunk" : "chunks";
            setPendingDeleteDoc(null);
            setDocActionStatus({
                message: `Removed ${result.filename} (${removedChunks} ${chunkLabel}).`,
                type: "success",
            });
            if (onDeleteSuccess) {
                await onDeleteSuccess();
            }
        } catch (error) {
            setPendingDeleteDoc(null);
            setDocActionStatus({
                message: `Error: ${error.message}`,
                type: "error",
            });
        } finally {
            setDeletingFilename(null);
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

        if (isUploading || deletingFilename !== null) {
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
                        disabled={isUploading || deletingFilename !== null}
                        onChange={handleFileChange}
                    />

                    <button
                        type="button"
                        id="upload-button"
                        className="primary-button"
                        disabled={isUploading || deletingFilename !== null}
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

                {docActionStatus.message && (
                    <p
                        className={`documents-action-status status-${docActionStatus.type}`}
                        aria-live="polite"
                    >
                        {docActionStatus.message}
                    </p>
                )}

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
                        {documents.map((doc) => {
                            const isDeleting = deletingFilename === doc.filename;
                            const isBusy = isUploading || deletingFilename !== null;

                            return (
                                <li key={doc.filename} className="document-item">
                                    <span className="document-name">{doc.filename}</span>
                                    <div className="document-actions">
                                        <span className="document-chunks">
                                            {doc.chunk_count}{" "}
                                            {doc.chunk_count === 1 ? "chunk" : "chunks"}
                                        </span>

                                        <button
                                            type="button"
                                            className="delete-document-button"
                                            aria-label={`Delete ${doc.filename}`}
                                            disabled={isBusy}
                                            onClick={() => {
                                                setDocActionStatus({ message: "", type: "info" });
                                                setPendingDeleteDoc(doc);
                                            }}
                                        >
                                            {isDeleting ? "Deleting..." : "Delete"}
                                        </button>
                                    </div>
                                </li>
                            );
                        })}
                    </ul>
                )}
            </div>

            {pendingDeleteDoc && (
                <div
                    className="confirm-dialog-backdrop"
                    onClick={() => {
                        if (deletingFilename === null) {
                            setPendingDeleteDoc(null);
                        }
                    }}
                >
                    <div
                        className="confirm-dialog"
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="delete-dialog-title"
                        aria-describedby="delete-dialog-description"
                        onClick={(event) => event.stopPropagation()}
                    >
                        <h4 id="delete-dialog-title" className="confirm-dialog-title">
                            Remove document?
                        </h4>
                        <p id="delete-dialog-description" className="confirm-dialog-message">
                            This will permanently remove{" "}
                            <strong className="confirm-dialog-filename">
                                {pendingDeleteDoc.filename}
                            </strong>{" "}
                            ({pendingDeleteDoc.chunk_count}{" "}
                            {pendingDeleteDoc.chunk_count === 1 ? "chunk" : "chunks"}) from
                            the search index and delete the uploaded PDF.
                        </p>
                        <div className="confirm-dialog-actions">
                            <button
                                ref={cancelDialogBtnRef}
                                type="button"
                                className="cancel-delete-button"
                                disabled={deletingFilename !== null}
                                onClick={() => setPendingDeleteDoc(null)}
                            >
                                Cancel
                            </button>
                            <button
                                type="button"
                                className="confirm-delete-button"
                                disabled={deletingFilename !== null}
                                onClick={() => handleDelete(pendingDeleteDoc.filename)}
                            >
                                {deletingFilename === pendingDeleteDoc.filename
                                    ? "Deleting..."
                                    : "Delete document"}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </section>
    );
}
