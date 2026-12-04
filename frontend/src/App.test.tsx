import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("App", () => {
  it("빈 화면을 그린다: 본문 영역에 글자도 자식 요소도 없다", () => {
    render(<App />);

    const main = screen.getByRole("main");
    expect(main.textContent).toBe("");
    expect(main.childElementCount).toBe(0);
  });

  it("그릴 때 서버를 호출하지 않는다", () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");

    render(<App />);

    expect(fetchSpy).not.toHaveBeenCalled();
  });
});
