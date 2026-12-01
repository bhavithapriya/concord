"use client";

import { useCallback, useEffect, useState } from "react";
import { Modal } from "@/components/ui/Modal";
import { Status } from "@/components/ui/Status";
import {
  createAdminUser,
  listAdminUsers,
  resetAdminUserPassword,
  updateAdminUserProfile,
  updateAdminUserRole,
  updateAdminUserStatus,
  type AdminUserRecord,
} from "@/lib/api";

const ROLES: AdminUserRecord["role"][] = [
  "Administrator",
  "Clinical Reviewer",
  "Interoperability Operator",
  "Auditor",
];

type Dlg =
  | { kind: "create" }
  | { kind: "edit"; user: AdminUserRecord }
  | { kind: "role"; user: AdminUserRecord }
  | { kind: "status"; user: AdminUserRecord }
  | { kind: "reset"; user: AdminUserRecord }
  | null;

export function UserManagementSection({ currentUserEmail }: { currentUserEmail?: string }) {
  const [users, setUsers] = useState<AdminUserRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [dlg, setDlg] = useState<Dlg>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [role, setRole] = useState<AdminUserRecord["role"]>("Clinical Reviewer");
  const [isActive, setIsActive] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setUsers(await listAdminUsers());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load users");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const activeAdminsCount = users.filter(
    (u) => u.is_active && u.role === "Administrator"
  ).length;

  const openCreate = () => {
    setEmail("");
    setPassword("");
    setConfirmPassword("");
    setRole("Clinical Reviewer");
    setIsActive(true);
    setDlg({ kind: "create" });
  };

  const openEdit = (u: AdminUserRecord) => {
    setEmail(u.email);
    setDlg({ kind: "edit", user: u });
  };

  const openRole = (u: AdminUserRecord) => {
    setRole(u.role);
    setDlg({ kind: "role", user: u });
  };

  const openStatus = (u: AdminUserRecord) => {
    setIsActive(!u.is_active);
    setDlg({ kind: "status", user: u });
  };

  const openReset = (u: AdminUserRecord) => {
    setPassword("");
    setConfirmPassword("");
    setDlg({ kind: "reset", user: u });
  };

  const handleConfirm = async () => {
    if (!dlg) return;
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      if (dlg.kind === "create") {
        await createAdminUser({
          email: email.trim(),
          password,
          role,
          is_active: isActive,
        });
        setPassword("");
        setSuccess("User created.");
      } else if (dlg.kind === "edit") {
        await updateAdminUserProfile(dlg.user.id, { email: email.trim() });
        setSuccess("User email updated.");
      } else if (dlg.kind === "role") {
        await updateAdminUserRole(dlg.user.id, role);
        setSuccess("User role updated.");
      } else if (dlg.kind === "status") {
        await updateAdminUserStatus(dlg.user.id, isActive);
        setSuccess(isActive ? "User activated." : "User deactivated.");
      } else if (dlg.kind === "reset") {
        await resetAdminUserPassword(dlg.user.id, password);
        setPassword("");
        setConfirmPassword("");
        setSuccess("Password reset successfully.");
      }
      setDlg(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Operation failed");
    } finally {
      setSaving(false);
    }
  };

  const isLastAdminTarget = (u: AdminUserRecord) =>
    u.is_active && u.role === "Administrator" && activeAdminsCount <= 1;

  return (
    <section className="panel">
      <div className="flex items-center justify-between border-b border-line p-3.5">
        <div>
          <h2 className="font-semibold">User Management</h2>
          <p className="text-xs text-mute">
            Administrator-only account provisioning, role assignment, status, and password resets.
          </p>
        </div>
        <button className="btn btn-primary" onClick={openCreate}>
          Create user
        </button>
      </div>

      {error && (
        <div role="alert" className="m-3 rounded border border-line bg-errbg p-3 text-sm text-err">
          {error}
        </div>
      )}
      {success && (
        <div role="status" className="m-3 rounded border border-line bg-infobg p-3 text-sm text-info">
          {success}
        </div>
      )}

      {loading ? (
        <div className="p-8 text-center text-sm text-mute">Loading users...</div>
      ) : users.length === 0 ? (
        <div className="p-8 text-center text-sm text-mute">No users found.</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-[13px]">
            <thead>
              <tr>
                {["Email", "Role", "Status", "Created", "Actions"].map((h) => (
                  <th key={h} scope="col" className="th">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isSelf = u.email === currentUserEmail;
                return (
                  <tr key={u.id}>
                    <td className="td">
                      {u.email}
                      {isSelf && <span className="ml-2 text-xs text-mute">(you)</span>}
                    </td>
                    <td className="td">{u.role}</td>
                    <td className="td">
                      <Status tone={u.is_active ? "ok" : "warn"}>
                        {u.is_active ? "Active" : "Inactive"}
                      </Status>
                    </td>
                    <td className="td text-xs text-mute">
                      {u.created_at ? new Date(u.created_at).toLocaleDateString() : "—"}
                    </td>
                    <td className="td">
                      <div className="flex flex-wrap gap-1.5">
                        <button className="btn" onClick={() => openEdit(u)}>
                          Edit
                        </button>
                        <button className="btn" disabled={isSelf} onClick={() => openRole(u)}>
                          Change role
                        </button>
                        <button
                          className="btn"
                          disabled={isSelf && u.is_active}
                          onClick={() => openStatus(u)}
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                        <button className="btn" onClick={() => openReset(u)}>
                          Reset password
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <Modal
        open={!!dlg}
        onClose={() => setDlg(null)}
        title={
          dlg?.kind === "create"
            ? "Create user"
            : dlg?.kind === "edit"
            ? "Edit user email"
            : dlg?.kind === "role"
            ? "Confirm role change"
            : dlg?.kind === "status"
            ? isActive
              ? "Activate user?"
              : "Deactivate user?"
            : "Reset user password"
        }
        footer={
          <>
            <button className="btn" onClick={() => setDlg(null)}>
              Cancel
            </button>
            <button
              className="btn btn-primary"
              disabled={
                saving ||
                (dlg?.kind === "create" && (!email.trim() || password.length < 8)) ||
                (dlg?.kind === "edit" && !email.trim()) ||
                (dlg?.kind === "reset" && (password.length < 8 || password !== confirmPassword))
              }
              onClick={handleConfirm}
            >
              {saving ? "Saving..." : "Confirm"}
            </button>
          </>
        }
      >
        {dlg?.kind === "create" && (
          <div className="space-y-2">
            <label className="block text-mute">
              Email
              <input
                type="email"
                className="field"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label className="block text-mute">
              Temporary password (min 8 chars)
              <input
                type="password"
                className="field"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            <label className="block text-mute">
              Role
              <select
                className="field"
                value={role}
                onChange={(e) => setRole(e.target.value as AdminUserRecord["role"])}
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm text-mute">
              <input
                type="checkbox"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
              />
              Active account
            </label>
          </div>
        )}
        {dlg?.kind === "edit" && (
          <label className="block text-mute">
            Email
            <input
              type="email"
              className="field"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
        )}
        {dlg?.kind === "role" && (
          <div className="space-y-2">
            <p className="text-sm text-mute">
              Change role for <b>{dlg.user.email}</b>:
            </p>
            {isLastAdminTarget(dlg.user) && role !== "Administrator" && (
              <div role="alert" className="rounded bg-errbg p-2 text-xs text-err">
                Warning: Cannot demote the last active Administrator.
              </div>
            )}
            <select
              className="field"
              value={role}
              onChange={(e) => setRole(e.target.value as AdminUserRecord["role"])}
            >
              {ROLES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
        )}
        {dlg?.kind === "status" && (
          <div className="space-y-2">
            <p className="text-sm text-mute">
              {isActive ? "Activate" : "Deactivate"} account <b>{dlg.user.email}</b>?
            </p>
            {!isActive && isLastAdminTarget(dlg.user) && (
              <div role="alert" className="rounded bg-errbg p-2 text-xs text-err">
                Warning: Cannot deactivate the last active Administrator.
              </div>
            )}
          </div>
        )}
        {dlg?.kind === "reset" && (
          <div className="space-y-2">
            <p className="text-sm text-mute">
              Set a new password for <b>{dlg.user.email}</b>. Existing sessions will be revoked.
            </p>
            <label className="block text-mute">
              New password (min 8 chars)
              <input
                type="password"
                className="field"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            <label className="block text-mute">
              Confirm password
              <input
                type="password"
                className="field"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
              />
            </label>
          </div>
        )}
      </Modal>
    </section>
  );
}
