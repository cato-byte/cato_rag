import { useState, type FormEvent } from "react";

interface Props {
  problem: string | null;
  onSubmit: (key: string) => void;
}

export function SignIn({ problem, onSubmit }: Props) {
  const [key, setKey] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit(key);
  }

  return (
    <form className="sign-in card" onSubmit={submit}>
      <img src="/icon.svg" alt="" width="48" height="48" />
      <h1>Search your documents</h1>
      <label>
        Key
        <input
          type="password"
          value={key}
          onChange={(event) => setKey(event.target.value)}
          autoComplete="off"
          autoFocus
          required
        />
      </label>
      {problem && <p role="alert">{problem}</p>}
      <button className="primary">Open</button>
      <p className="hint">Your administrator chose this key when they started the service.</p>
    </form>
  );
}
