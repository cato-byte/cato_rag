import { useState, type FormEvent } from "react";
import { api, type KnownAnswer, type Measure } from "./api";
import { useAction } from "./hooks";

/** Compare the indexes on questions whose answer is known. The browser remembers the questions. */
export function Evaluation({ collection }: { collection: string }) {
  const storage = `cato-rag-questions-${collection}`;
  const [questions, setQuestions] = useState<KnownAnswer[]>(() =>
    JSON.parse(localStorage.getItem(storage) ?? "[]"),
  );
  const [measures, setMeasures] = useState<Measure[]>([]);
  const { busy, error, run } = useAction();

  function save(changed: KnownAnswer[]) {
    localStorage.setItem(storage, JSON.stringify(changed));
    setQuestions(changed);
    setMeasures([]); // they described the previous questions
  }

  function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    const question = String(fields.get("question"));
    save([...questions, { question, document: String(fields.get("document")) }]);
    form.reset();
  }

  const compare = () => run(async () => setMeasures(await api.evaluate(collection, questions)));

  return (
    <div className="card">
      <h2>Which model finds the right document?</h2>
      <p>Write questions as people ask them, with the document that answers each one.</p>
      <form className="question" onSubmit={add}>
        <input name="question" aria-label="Question" placeholder="Question" required />
        <input name="document" aria-label="Document" placeholder="Document name" required />
        <button>Add</button>
      </form>
      <ul className="known-answers">
        {questions.map((known, position) => (
          <li key={position}>
            {known.question} <small>→ {known.document}</small>
            <button
              className="quiet"
              aria-label={`Remove: ${known.question}`}
              onClick={() => save(questions.filter((_, other) => other !== position))}
            >
              ×
            </button>
          </li>
        ))}
      </ul>
      <button className="primary" onClick={compare} disabled={busy || questions.length === 0}>
        Compare the models
      </button>
      {error && <p role="alert">{error}</p>}
      {measures.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Model</th>
              <th>Found in the first 5</th>
              <th title="1 if the right document always comes first">Mean reciprocal rank</th>
            </tr>
          </thead>
          <tbody>
            {measures.map((measure) => (
              <tr key={measure.model}>
                <td>{measure.model}</td>
                <td>{Math.round(measure.recall_at_5 * 100)}%</td>
                <td>{measure.mean_reciprocal_rank.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
