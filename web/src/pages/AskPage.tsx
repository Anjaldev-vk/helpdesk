import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { useAskMutation } from "../aiApi";
import { useMeQuery } from "../api";
import { errorText } from "../errors";

interface Turn {
  question: string;
  answer?: string;
  found?: boolean;
  sources?: string[];
  error?: string;
}

export default function AskPage() {
  const { data: me } = useMeQuery();
  const org = me?.organizations[0];
  const [ask, { isLoading }] = useAskMutation();
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);

  async function onAsk(event: FormEvent) {
    event.preventDefault();
    const text = question.trim();
    if (!org || text.length < 3) return;
    const index = turns.length;
    setTurns((t) => [...t, { question: text }]);
    setQuestion("");
    try {
      const result = await ask({ orgId: org.id, question: text }).unwrap();
      setTurns((t) => t.map((x, i) => (i === index ? { ...x, ...result } : x)));
    } catch (error) {
      setTurns((t) => t.map((x, i) => (i === index ? { ...x, error: errorText(error) } : x)));
    }
  }

  if (!org) return <p>Loading...</p>;

  return (
    <main style={{ maxWidth: 720, margin: "2rem auto" }}>
      <p><Link to="/tickets">Back to tickets</Link> | <Link to="/documents">Documents</Link></p>
      <h1>Ask your documents</h1>

      {turns.map((turn, i) => (
        <section key={i} style={{ margin: "16px 0" }}>
          <p><strong>{turn.question}</strong></p>
          {turn.error && <p role="alert">{turn.error}</p>}
          {!turn.error && turn.answer === undefined && <p>Thinking...</p>}
          {turn.answer !== undefined && (
            <>
              {/* Model output is untrusted: always plain text, never HTML */}
              <p style={{ whiteSpace: "pre-wrap" }}>{turn.answer}</p>
              {turn.found && <p><small>Sources: {turn.sources?.join(", ")}</small></p>}
              {turn.found === false && <p><Link to="/tickets">Create a ticket instead</Link></p>}
            </>
          )}
        </section>
      ))}

      <form onSubmit={onAsk}>
        <input
          style={{ width: "70%" }}
          placeholder="Ask a question about company procedures"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />{" "}
        <button disabled={isLoading || question.trim().length < 3}>Ask</button>
      </form>
    </main>
  );
}
