import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderAt } from "../test/utils";
import Resumes from "../pages/Resumes";
import { resumeApi } from "../services/endpoints";
import { validateResumeFile } from "../components/FileDropzone";

vi.mock("../services/endpoints", () => ({
  authApi: { me: vi.fn() },
  resumeApi: { list: vi.fn(), upload: vi.fn(), remove: vi.fn() },
}));
const m = vi.mocked(resumeApi);
beforeEach(() => { vi.clearAllMocks(); m.list.mockResolvedValue([]); });

describe("file validation", () => {
  it("rejects unsupported, empty and oversized files", () => {
    expect(validateResumeFile(new File(["x"], "cv.txt"))).toMatch(/PDF and DOCX/);
    expect(validateResumeFile(new File([], "cv.pdf"))).toMatch(/empty/);
    const big = new File(["x"], "cv.pdf"); Object.defineProperty(big, "size", { value: 6 * 1024 * 1024 });
    expect(validateResumeFile(big)).toMatch(/5 MB/);
    expect(validateResumeFile(new File(["%PDF"], "cv.pdf"))).toBeNull();
  });
});

describe("Resume upload", () => {
  it("shows an empty state, uploads a file and navigates to the parsed resume", async () => {
    m.upload.mockResolvedValue({ id: 42, title: "My CV", version: 1, skills: [{ name: "Python" }] } as never);
    renderAt("/resumes", [{ path: "/resumes", element: <Resumes /> }, { path: "/resumes/:id", element: <div>resume-detail-page</div> }]);
    expect(await screen.findByText("No resumes yet")).toBeInTheDocument();
    const file = new File(["%PDF-1.4 content"], "cv.pdf", { type: "application/pdf" });
    await userEvent.upload(screen.getByTestId("file-input"), file);
    await userEvent.type(screen.getByLabelText("Title (optional)"), "My CV");
    await userEvent.click(screen.getByRole("button", { name: "Upload & parse" }));
    await waitFor(() => expect(m.upload).toHaveBeenCalled());
    expect(m.upload.mock.calls[0][0]).toBe(file);
    expect(m.upload.mock.calls[0][1]).toEqual({ title: "My CV", replacesId: undefined });
    expect(await screen.findByText("resume-detail-page")).toBeInTheDocument();
  });

  it("shows invalid file errors without uploading", async () => {
    renderAt("/resumes", [{ path: "/resumes", element: <Resumes /> }]);
    await screen.findByText("No resumes yet");
    await userEvent.upload(screen.getByTestId("file-input"), new File(["hello"], "notes.txt", { type: "text/plain" }), { applyAccept: false });
    expect(await screen.findByText("Only PDF and DOCX files are supported.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Upload & parse" })).not.toBeInTheDocument();
  });

  it("surfaces server parsing errors (e.g. scanned PDFs)", async () => {
    m.upload.mockRejectedValue(Object.assign(new Error(), { isAxiosError: true, response: { status: 422, data: { detail: "No selectable text was found in this PDF." } } }));
    renderAt("/resumes", [{ path: "/resumes", element: <Resumes /> }]);
    await screen.findByText("No resumes yet");
    await userEvent.upload(screen.getByTestId("file-input"), new File(["%PDF"], "scan.pdf", { type: "application/pdf" }));
    await userEvent.click(screen.getByRole("button", { name: "Upload & parse" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("No selectable text");
  });
});
