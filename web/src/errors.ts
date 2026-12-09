export function errorText(error: unknown): string {
  if (error && typeof error === "object" && "data" in error) {
    const data = (error as { data: unknown }).data;
    return typeof data === "string" ? data : JSON.stringify(data);
  }
  return "Something went wrong.";
}
