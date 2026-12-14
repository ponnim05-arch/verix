import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ConfirmDelete } from "./ConfirmDelete";

const setup = (over: Partial<React.ComponentProps<typeof ConfirmDelete>> = {}) => {
  const onConfirm = vi.fn(), onOpenChange = vi.fn();
  render(<ConfirmDelete open title="Delete this document?" body="This permanently removes it." confirmLabel="Delete document" onConfirm={onConfirm} onOpenChange={onOpenChange} {...over} />);
  return { onConfirm, onOpenChange };
};

describe("ConfirmDelete", () => {
  it("names the action in words and explains the consequence", () => {
    setup();
    expect(screen.getByRole("dialog", { name: "Delete this document?" })).toBeInTheDocument();
    expect(screen.getByText("This permanently removes it.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete document" })).toBeInTheDocument();
  });
  it("Cancel closes without deleting", async () => {
    const { onConfirm, onOpenChange } = setup();
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onConfirm).not.toHaveBeenCalled();
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });
  it("Confirm calls once", async () => {
    const { onConfirm } = setup();
    await userEvent.click(screen.getByRole("button", { name: "Delete document" }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });
  it("while busy the buttons are disabled so it cannot be sent twice", () => {
    setup({ busy: true });
    expect(screen.getByRole("button", { name: "Delete document" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeDisabled();
  });
});
