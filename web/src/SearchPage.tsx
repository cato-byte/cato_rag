import { useEffect, useState, type FormEvent } from "react";
import { api, type Answer, type Passage } from "./api";
import { useAction } from "./hooks";

export function SearchPage({ collection, canAsk }: { collection: string; canAsk: boolean }) {
  const [question, setQuestion] = useState("");
  const [passages, setPassages] = useState<Passage[] | null>(null);
  const [answer, setAnswer] = useState<Answer | null>(null);
  const { busy, error, run } = useAction();

  function clear() {
    setPassages(null);
    setAnswer(null);
  }

  useEffect(clear, [collection]); // the results belong to the previous collection

  const search = () =>
    run(async () => {
      clear();
      setPassages(await api.search(collection, question));
    });

  const ask = () =>
    run(async () => {
      clear();
      setAnswer(await api.ask(collection, question));
    });

  function submit(event: FormEvent) {
    event.preventDefault();
    void search();
  }

  return (
    <section className="narrow">
      <h1>What are you looking for?</h1>
      <form className="question" onSubmit={submit}>
        <input
          aria-label="Question"
          placeholder="Ask in your own words, in any language"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          required
        />
        <button className={canAsk ? "" : "primary"} disabled={busy}>
          Find passages
        </button>
        {canAsk && (
          <button type="button" className="primary" onClick={ask} disabled={busy || !question}>
            Answer
          </button>
        )}
      </form>

      {busy && <p role="status">Searching…</p>}
      {error && <p role="alert">{error}</p>}
      {answer && <AnswerCard answer={answer} />}
      {passages?.length === 0 && <NothingFound />}
      {passages && <PassageList passages={passages} />}
    </section>
  );
}

function NothingFound() {
  return <p>This collection has no passage yet. Add a document first.</p>;
}

function AnswerCard({ answer }: { answer: Answer }) {
  if (answer.answer === null) return <NothingFound />;
  return (
    <>
      <div className="card answer">{answer.answer}</div>
      <h2>{answer.sources.length > 0 ? "Sources" : "This answer cites no source: check it."}</h2>
      <PassageList passages={answer.sources} />
    </>
  );
}

function PassageList({ passages }: { passages: (Passage & { citation?: number })[] }) {
  return (
    <ol className="passages">
      {passages.map((passage) => (
        <li key={`${passage.document} ${passage.number}`} className="card">
          <div className="passage-title">
            <strong>
              {passage.citation && `[${passage.citation}] `}
              {passage.document}
            </strong>
            <span>passage {passage.number}</span>
            <meter min={0} max={1} value={passage.score} title={passage.score.toFixed(3)} />
          </div>
          <p>{passage.content}</p>
        </li>
      ))}
    </ol>
  );
}
