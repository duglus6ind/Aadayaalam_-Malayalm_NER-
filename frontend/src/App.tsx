import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

type Page =
  | "Dashboard"
  | "Upload"
  | "Documents"
  | "Entities";

interface DocumentInfo {
  document_id: number;
  filename: string;
  processing_status: string;
  uploaded_at?: string;
  extracted_text?: string;
}

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(API + path, options);

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));

    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : "Request failed"
    );
  }

  return response.json();
}

function App() {
  const [page, setPage] = useState<Page>("Dashboard");
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [selected, setSelected] = useState<DocumentInfo | null>(null);

  const [file, setFile] = useState<File | null>(null);
  const [pastedText, setPastedText] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function loadDocuments() {
    const data = await request<DocumentInfo[]>("/documents");
    setDocuments(data);
  }

  useEffect(() => {
    loadDocuments().catch((error) =>
      setMessage(error.message)
    );
  }, []);

  async function openDocument(id: number) {
    try {
      const data = await request<DocumentInfo>(
        `/documents/${id}`
      );

      setSelected(data);
      setPage("Documents");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Request failed"
      );
    }
  }

  async function uploadFile() {
    if (!file) {
      setMessage("Select a document first");
      return;
    }

    setBusy(true);
    setMessage("");

    try {
      const form = new FormData();
      form.append("file", file);

      const result = await request<DocumentInfo>(
        "/documents/upload",
        {
          method: "POST",
          body: form,
        }
      );

      await loadDocuments();
      await openDocument(result.document_id);

      setFile(null);
      setMessage("Document uploaded successfully");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Upload failed"
      );
    } finally {
      setBusy(false);
    }
  }

  async function submitText() {
    if (!pastedText.trim()) {
      setMessage("Enter Malayalam text");
      return;
    }

    setBusy(true);
    setMessage("");

    try {
      const result = await request<DocumentInfo>(
        "/documents/text",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            title: "Pasted Malayalam Text",
            content: pastedText,
          }),
        }
      );

      await loadDocuments();
      await openDocument(result.document_id);

      setPastedText("");
      setMessage("Text saved successfully");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Submission failed"
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="layout">

      <aside className="sidebar">
        <h2>Adayaalam</h2>

        {(["Dashboard", "Upload", "Documents", "Entities"] as Page[])
          .map((item) => (
            <button
              key={item}
              className={page === item ? "active" : ""}
              onClick={() => setPage(item)}
            >
              {item}
            </button>
          ))}

      </aside>

      <main>
        <h1>{page}</h1>

        {message && (
          <p className="message" role="status">
            {message}
          </p>
        )}

        {page === "Dashboard" && (
          <>
            <div className="stats">
              <div className="panel">
                <h3>Total Documents</h3>
                <strong>{documents.length}</strong>
              </div>

              <div className="panel">
                <h3>Awaiting NER</h3>
                <strong>
                  {documents.filter(
                    d => d.processing_status === "pending"
                  ).length}
                </strong>
              </div>
            </div>

            <h2>Recent Documents</h2>

            {documents.map((doc) => (
              <div className="panel document-row"
                   key={doc.document_id}>
                <span>{doc.filename}</span>

                <button
                  onClick={() => openDocument(doc.document_id)}
                >
                  View
                </button>
              </div>
            ))}
          </>
        )}

        {page === "Upload" && (
          <div className="panel">
            <h2>Upload a document</h2>

            <input
              type="file"
              accept=".txt,.pdf,.docx"
              onChange={(e) =>
                setFile(e.target.files?.[0] ?? null)
              }
            />

            <button
              disabled={!file || busy}
              onClick={uploadFile}
            >
              {busy ? "Processing..." : "Upload"}
            </button>

            <h2>Or paste Malayalam text</h2>

            <textarea
              value={pastedText}
              onChange={(e) =>
                setPastedText(e.target.value)
              }
              placeholder="മലയാളം ടെക്സ്റ്റ് ഇവിടെ നൽകുക..."
              rows={8}
            />

            <button
              disabled={busy || !pastedText.trim()}
              onClick={submitText}
            >
              Submit Text
            </button>
          </div>
        )}

        {page === "Documents" && (
          <>
            {documents.map((doc) => (
              <button
                className="document-button"
                key={doc.document_id}
                onClick={() => openDocument(doc.document_id)}
              >
                {doc.filename}
              </button>
            ))}

            {selected && (
              <div className="panel">
                <h2>{selected.filename}</h2>

                <p>
                  Status: {
                    selected.processing_status === "pending"
                      ? "Awaiting NER"
                      : selected.processing_status
                  }
                </p>

                <div className="malayalam-text" lang="ml">
                  {selected.extracted_text}
                </div>
              </div>
            )}
          </>
        )}

        {page === "Entities" && (
          <div className="panel">
            <h2>Entity Explorer</h2>
            <p>Entity extraction will be integrated in Phase 3.</p>
          </div>
        )}

      </main>
    </div>
  );
}

export default App;