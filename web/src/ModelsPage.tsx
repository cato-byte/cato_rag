import { useCallback, useEffect, useState } from "react";
import { api, type Index } from "./api";
import { Evaluation } from "./Evaluation";
import { useAction, useData } from "./hooks";

const isFilling = (indexes: Index[]) => indexes.some(({ missing }) => missing > 0);

export function ModelsPage({ collection, canEdit }: { collection: string; canEdit: boolean }) {
  const load = useCallback(() => api.indexes(), []);
  const { data: indexes, error: loadError, refresh } = useData(load, isFilling);
  const [models, setModels] = useState<string[]>([]);
  const { busy, error, run } = useAction();

  useEffect(() => void run(async () => setModels(await api.models())), [run]);

  const change = (action: () => Promise<unknown>) =>
    run(async () => {
      await action();
      await refresh();
    });

  const unused = models.filter((model) => !indexes?.some((index) => index.model === model));

  return (
    <section>
      <h1>Embedding models</h1>
      <p>
        A model turns text into vectors. To change it, build a second index, compare both, then
        activate the better one. The search keeps working all along.
      </p>
      {(error ?? loadError) && <p role="alert">{error ?? loadError}</p>}

      <div className="models">
        {indexes?.map((index) => (
          <article key={index.model} className="card">
            <h2>{index.model}</h2>
            <Progress index={index} />
            {canEdit && !index.active && (
              <div className="buttons">
                <button
                  className="primary"
                  disabled={busy || index.missing > 0}
                  onClick={() => change(() => api.activateIndex(index.model))}
                >
                  Activate
                </button>
                <button
                  disabled={busy}
                  onClick={() => change(() => api.deleteIndex(index.model))}
                >
                  Delete
                </button>
              </div>
            )}
          </article>
        ))}
        {canEdit &&
          unused.map((model) => (
            <article key={model} className="card empty">
              <h2>{model}</h2>
              <p>No index yet</p>
              <button disabled={busy} onClick={() => change(() => api.createIndex(model))}>
                Build an index
              </button>
            </article>
          ))}
      </div>

      {canEdit && <Evaluation key={collection} collection={collection} />}
    </section>
  );
}

function Progress({ index }: { index: Index }) {
  if (index.missing === 0) {
    return (
      <p>
        <span className={`state ${index.active ? "ready" : ""}`}>
          {index.active ? "in use" : "complete"}
        </span>
        {index.passages} passages
      </p>
    );
  }
  const total = index.passages + index.missing;
  return (
    <p>
      <progress value={index.passages} max={total} /> {index.passages} of {total} passages
    </p>
  );
}
