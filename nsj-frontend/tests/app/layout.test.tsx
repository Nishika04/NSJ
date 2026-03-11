/**
 * Smoke test for the Next.js RootLayout component.
 * Ensures global providers render and children are present.
 */
import { render } from "@testing-library/react";
import RootLayout from "@/app/layout";

describe("RootLayout", () => {
  it("renders without crashing and provides children", () => {
    const { getByText } = render(
      <RootLayout>
        <div>Test Child</div>
      </RootLayout>
    );
    expect(getByText("Test Child")).toBeInTheDocument();
  });

  it("renders Toaster and children", () => {
    const { getByText, getByRole } = render(
      <RootLayout>
        <div>Providers Test</div>
      </RootLayout>
    );
    expect(getByText("Providers Test")).toBeInTheDocument();
    // Toaster should be present in the DOM by role/aria-label
    expect(getByRole("region", { name: /notifications/i })).toBeInTheDocument();
  });
});
