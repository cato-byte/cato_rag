import { useCallback, type ChangeEvent } from "react";
import { api, type Document } from "./api";
import { useAction, useData } from "./hooks";

interface Props {
  collection: string;
  canEdit: boolean;
  onChange: () => Promise<unknown>;
}

const isWaiting = (documents: Document[]) => documents.some(({ status }) => status === "waiting");

export function DocumentsPage({ collection, canEdit, onChange }: Props) {
  const load = useCallback(() => api.documents(collection), [collection]);
  const { data: documents, error: loadError, refresh } = useData(load, isWaiting);
  const { busy, error, run } = useAction();

  const change = (action: () => Promise<unknown>) =>
    run(async () => {
      try {
        await action();
      } finally {
        await Promise.all([refresh(), onChange()]);
      }
    });

  function add(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    event.target.value = ""; // so that the same file can be chosen again
    void change(async () => {
      for (const file of files) await api.addDocument(collection, file);
    });
  }

  function remove(name: string) {
    if (confirm(`Delete ${name}?`)) void change(() => api.deleteDocument(collection, name));
  }

  return (
    <section>
      <div className="title-row">
        <h1>Documents</h1>
        {canEdit && (
          <label className="button primary">
            {busy ? "Sending…" : "Add documents"}
            <input type="file" accept=".txt,.md,.csv,.pdf,.docx" multiple onChange={add} />
          </label>
        )}
      </div>
      {(error ?? loadError) && <p role="alert">{error ?? loadError}</p>}
      {documents?.length === 0 && <p>This collection is empty.</p>}
      {documents && documents.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>State</th>
              <th>Passages</th>
              <th>Last change</th>
              {canEdit && <th aria-label="Actions" />}
            </tr>
          </thead>
          <tbody>
            {documents.map((document) => (
              <tr key={document.name}>
                <td>{document.name}</td>
                <td>
                  <span className={`state ${document.status}`}>{document.status}</span>
                  {document.error && <small>{document.error}</small>}
                </td>
                <td>{document.passages}</td>
                <td>{new Date(document.updated_at).toLocaleString()}</td>
                {canEdit && (
                  <td>
                    <button onClick={() => remove(document.name)} disabled={busy}>
                      Delete
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
