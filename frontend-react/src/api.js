export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

/**
 * Safely parse JSON from a fetch Response, falling back to HTTP status on non-JSON errors.
 */
async function parseResponseJson(response) {
    const rawText = await response.text();
    let data = null;

    if (rawText) {
        try {
            data = JSON.parse(rawText);
        } catch {
            if (!response.ok) {
                throw new Error(`Request failed (${response.status} ${response.statusText}).`);
            }
            throw new Error("Received an invalid response from the server.");
        }
    }

    if (!response.ok) {
        const detail =
            data && typeof data.detail === "string"
                ? data.detail
                : `Request failed (${response.status}).`;
        throw new Error(detail);
    }

    return data || {};
}

async function requestJson(url, options) {
    try {
        const response = await fetch(url, options);
        return await parseResponseJson(response);
    } catch (error) {
        if (error instanceof TypeError) {
            throw new Error(
                "Unable to reach the server. Please check that the API is running."
            );
        }
        throw error;
    }
}

/**
 * Fetch indexed documents and their chunk counts via GET /documents.
 */
export async function fetchDocuments() {
    return requestJson(`${API_URL}/documents`);
}

/**
 * Upload and index a PDF document via POST /upload.
 */
export async function uploadPdf(file) {
    const formData = new FormData();
    formData.append("file", file);

    return requestJson(`${API_URL}/upload`, {
        method: "POST",
        body: formData,
    });
}

/**
 * Delete an indexed document and its stored PDF via DELETE /documents/{filename}.
 */
export async function deleteDocument(filename) {
    return requestJson(`${API_URL}/documents/${encodeURIComponent(filename)}`, {
        method: "DELETE",
    });
}

/**
 * Submit a question about indexed documents via POST /ask.
 */
export async function askQuestion(question) {
    return requestJson(`${API_URL}/ask`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ question }),
    });
}
