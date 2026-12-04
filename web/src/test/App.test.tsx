import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "../app/App";
import fixture from "./fixture.json";

function mockFetch(impl: () => Promise<Response>) {
  vi.stubGlobal("fetch", vi.fn(impl));
}
const ok = (body: unknown) => Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));

afterEach(() => vi.unstubAllGlobals());

describe("console states", () => {
  it("shows a skeleton while loading", () => {
    mockFetch(() => new Promise(() => {}));
    render(<App />);
    expect(screen.getByLabelText("Loading the report")).toHaveAttribute("aria-busy", "true");
  });

  it("explains how to fix a failed load and retries", async () => {
    let calls = 0;
    mockFetch(() => (++calls === 1 ? Promise.resolve(new Response("", { status: 404 })) : ok(fixture)));
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent("report.json returned 404");
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("What changed")).toBeInTheDocument();
  });

  it("says what to run when there are no results", async () => {
    mockFetch(() => ok({}));
    render(<App />);
    expect(await screen.findByText("No held-out results yet")).toBeInTheDocument();
  });
});

describe("console with the held-out report", () => {
  it("lists every error kind in the ledger and flags the one no check can see", async () => {
    mockFetch(() => ok(fixture));
    render(<App />);
    const ledger = (await screen.findByText("Days wrong, by kind of error")).closest("section")!;
    expect(within(ledger).getAllByRole("listitem")).toHaveLength(Object.keys(fixture.kinds).length);
    expect(within(ledger).getByText("no check can see it")).toBeInTheDocument();
  });

  it("switches apps with the tabs", async () => {
    mockFetch(() => ok(fixture));
    render(<App />);
    await userEvent.click(await screen.findByRole("tab", { name: "Builder kit" }));
    expect(await screen.findByRole("heading", { name: /Blocked/ })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("tab", { name: "Eval contract" }));
    const holds = await screen.findAllByText("holds");
    expect(holds.length).toBe(fixture.contract.filter((c) => c.passed).length);
  });
});
