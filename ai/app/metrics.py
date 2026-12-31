from prometheus_client import Counter, Histogram

agent_run_duration_seconds = Histogram(
    "agent_run_duration_seconds",
    "Duration of LangGraph ticket agent runs in seconds",
    ["status"],
)

dlq_events_total = Counter(
    "dlq_events_total",
    "Events sent to the Kafka dead-letter topic",
    ["reason"],
)
