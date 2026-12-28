import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderAt } from "../test/utils";
import { Login, Register, ResetPassword, validatePassword } from "../pages/Auth";
import { authApi } from "../services/endpoints";

vi.mock("../services/endpoints", () => ({
  authApi: { register: vi.fn(), login: vi.fn(), me: vi.fn(), resendVerification: vi.fn(), resetPassword: vi.fn(), logout: vi.fn() },
}));
const m = vi.mocked(authApi);
beforeEach(() => vi.clearAllMocks());

describe("password rules", () => {
  it("requires length, a letter and a number", () => {
    expect(validatePassword("short1")).toMatch(/8/);
    expect(validatePassword("lettersonly")).toMatch(/number/);
    expect(validatePassword("Secret123")).toBeNull();
  });
});

describe("Register form", () => {
  it("shows client-side validation errors and does not call the API", async () => {
    renderAt("/register", [{ path: "/register", element: <Register /> }]);
    await userEvent.type(screen.getByLabelText("E-mail"), "bad");
    await userEvent.type(screen.getByLabelText("Password"), "abc");
    await userEvent.type(screen.getByLabelText("Confirm password"), "xyz");
    await userEvent.click(screen.getByRole("button", { name: "Create account" }));
    expect(screen.getByText("Enter your full name")).toBeInTheDocument();
    expect(screen.getByText("Enter a valid e-mail address")).toBeInTheDocument();
    expect(screen.getByText("At least 8 characters")).toBeInTheDocument();
    expect(screen.getByText("Passwords do not match")).toBeInTheDocument();
    expect(m.register).not.toHaveBeenCalled();
  });

  it("submits and honestly reports development mode (no e-mail sent)", async () => {
    m.register.mockResolvedValue({ message: "ok", email_sent: false, dev_mode: true, dev_token: "tok_1234567890", dev_link: null });
    renderAt("/register", [{ path: "/register", element: <Register /> }]);
    await userEvent.type(screen.getByLabelText("Full name"), "Asha Rao");
    await userEvent.type(screen.getByLabelText("E-mail"), "asha@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "Secret123");
    await userEvent.type(screen.getByLabelText("Confirm password"), "Secret123");
    await userEvent.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText(/no e-mail was sent/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Open link/ })).toHaveAttribute("href", "/verify-email?token=tok_1234567890");
    expect(m.register).toHaveBeenCalledWith({ full_name: "Asha Rao", email: "asha@example.com", password: "Secret123", confirm_password: "Secret123" });
  });
});

describe("Login form", () => {
  it("logs in and redirects to the dashboard", async () => {
    m.login.mockResolvedValue({ access_token: "jwt", user: { id: 1, full_name: "A", email: "a@example.com" } as never });
    renderAt("/login", [{ path: "/login", element: <Login /> }, { path: "/dashboard", element: <div>dashboard-page</div> }]);
    await userEvent.type(screen.getByLabelText("E-mail"), "a@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "Secret123");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("dashboard-page")).toBeInTheDocument();
    expect(localStorage.getItem("mp_token")).toBe("jwt");
  });

  it("shows server errors", async () => {
    const err = Object.assign(new Error("x"), { isAxiosError: true, response: { status: 401, data: { detail: "Incorrect e-mail or password." } } });
    m.login.mockRejectedValue(err);
    renderAt("/login", [{ path: "/login", element: <Login /> }]);
    await userEvent.type(screen.getByLabelText("E-mail"), "a@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "wrong");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect e-mail or password.");
  });
});

describe("Reset password", () => {
  it("validates matching passwords before calling the API", async () => {
    renderAt("/reset-password?token=abcdefghijkl", [{ path: "/reset-password", element: <ResetPassword /> }]);
    await userEvent.type(screen.getByLabelText("New password"), "Secret123");
    await userEvent.type(screen.getByLabelText("Confirm new password"), "Secret124");
    await userEvent.click(screen.getByRole("button", { name: "Update password" }));
    expect(screen.getByText("Passwords do not match")).toBeInTheDocument();
    expect(m.resetPassword).not.toHaveBeenCalled();
    await userEvent.clear(screen.getByLabelText("Confirm new password"));
    await userEvent.type(screen.getByLabelText("Confirm new password"), "Secret123");
    m.resetPassword.mockResolvedValue({ message: "Password updated." });
    await userEvent.click(screen.getByRole("button", { name: "Update password" }));
    await waitFor(() => expect(m.resetPassword).toHaveBeenCalledWith("abcdefghijkl", "Secret123", "Secret123"));
  });
});
