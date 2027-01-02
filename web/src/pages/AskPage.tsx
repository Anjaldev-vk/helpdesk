import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { useAskMutation } from "../aiApi";
import { useMeQuery } from "../api";
import { Button, Card, EmptyState, ErrorMessage, Input, Spinner } from "../components/ui";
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

  if (!org) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-500">
        <Spinner className="h-6 w-6" />
      </div>
    );
  }

  return (
    <main className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
          Ask your documents
        </h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Answers are grounded in {org.name}&apos;s uploaded knowledge base
        </p>
      </div>

      <Card>
        <form onSubmit={onAsk} className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="min-w-0 flex-1">
            <Input
              label="Question"
              placeholder="Ask a question about company procedures"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
          </div>
          <Button
            type="submit"
            loading={isLoading}
            disabled={isLoading || question.trim().length < 3}
            className="w-full sm:w-auto"
          >
            Ask
          </Button>
        </form>
      </Card>

      {turns.length === 0 ? (
        <EmptyState
          title="Ask a question above"
          description="Try asking about VPN setup, leave policies, payroll, or office procedures."
        />
      ) : (
        <div className="space-y-4">
          {turns.map((turn, i) => (
            <Card key={i} className="space-y-3">
              <p className="break-words text-sm font-semibold text-slate-900">{turn.question}</p>

              {turn.error && <ErrorMessage message={turn.error} />}

              {!turn.error && turn.answer === undefined && (
                <div className="flex items-center gap-2 text-sm text-slate-500">
                  <Spinner className="h-4 w-4" />
                  <span>Thinking...</span>
                </div>
              )}

              {turn.answer !== undefined && (
                <div className="space-y-3 border-t border-slate-100 pt-3">
                  {/* Model output is untrusted: always plain text, never HTML */}
                  <p className="whitespace-pre-wrap break-words text-sm text-slate-800">
                    {turn.answer}
                  </p>

                  {turn.found && turn.sources && turn.sources.length > 0 && (
                    <div className="space-y-1.5">
                      <p className="text-xs font-medium text-slate-500">Sources</p>
                      <div className="flex flex-wrap gap-2">
                        {turn.sources.map((src) => (
                          <span
                            key={src}
                            className="inline-flex max-w-full break-all items-center rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700"
                          >
                            {src}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {turn.found === false && (
                    <div className="rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-sm text-amber-900">
                      <p className="font-medium">No answer found in your documents.</p>
                      <p className="mt-1">
                        <Link
                          to="/tickets"
                          className="font-medium text-indigo-600 hover:text-indigo-500"
                        >
                          Create a ticket instead
                        </Link>
                      </p>
                    </div>
                  )}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </main>
  );
}
