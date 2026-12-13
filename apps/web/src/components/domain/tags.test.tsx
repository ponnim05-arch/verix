import { render, screen } from "@testing-library/react";
import { TooltipProvider } from "../primitives/Tooltip";
import { originLabel } from "./CandidateList";
import { DocumentTags } from "./DocumentTags";

describe("originLabel", () => {
  it("names recovery readings without exposing attempt ids", () => {
    expect(originLabel("att_ab12cd")).toBe("Recovery reading");
    expect(originLabel("initial_extraction")).toBe("First reading");
  });
});

describe("DocumentTags", () => {
  it("marks sample data and states the injected fault in words", () => {
    render(<TooltipProvider><DocumentTags d={{ is_sample: true, injected_fault: { fault: "blur", params: { sigma: 3.5 }, seed: 7, category: "F1" } }} /></TooltipProvider>);
    expect(screen.getByText("Sample data")).toBeInTheDocument();
    expect(screen.getByTestId("fault-tag")).toHaveTextContent("Fault added: Blurred");
  });
  it("renders nothing for an ordinary upload", () => {
    const { container } = render(<DocumentTags d={{ is_sample: false, injected_fault: null }} />);
    expect(container).toBeEmptyDOMElement();
  });
});
