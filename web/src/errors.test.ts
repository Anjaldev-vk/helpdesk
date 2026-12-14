import { describe, expect, it } from "vitest";

import { errorText } from "./errors";

describe("errorText", () => {
  it("returns plain string bodies as they are", () => {
    expect(errorText({ status: 400, data: "Bad request" })).toBe("Bad request");
  });

  it("turns object bodies into JSON text", () => {
    expect(errorText({ status: 400, data: { email: ["Taken"] } })).toContain("Taken");
  });

  it("unwraps FastAPI detail strings", () => {
    expect(errorText({ status: 400, data: { detail: "Only .txt and .md files for now" } })).toBe(
      "Only .txt and .md files for now",
    );
  });

  it("falls back to a generic message", () => {
    expect(errorText(new Error("boom"))).toBe("Something went wrong.");
  });
});
