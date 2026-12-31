from prometheus_client import Counter

tickets_created_total = Counter(
    "tickets_created_total",
    "Total number of tickets created",
    ["priority"],
)
