import { useEffect, useState } from "react";
import { Check, Database, Lock, ScrollText, ShieldCheck, Users } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { api } from "../services/api";
import type {
  AllowedObjectItem,
  AuditLogItem,
  DataSource,
  User,
  UserRole,
} from "../types";

export default function AdminPage() {
  const [tab, setTab] = useState<"allowlist" | "sources" | "users" | "audit">("allowlist");
  const [allowedObjects, setAllowedObjects] = useState<AllowedObjectItem[]>([]);
  const [dataSources, setDataSources] = useState<DataSource[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [banner, setBanner] = useState("");

  // Add Data Source form
  const [dsName, setDsName] = useState("");
  const [dsDesc, setDsDesc] = useState("");
  const [dsType, setDsType] = useState<"sqlite" | "postgresql">("postgresql");
  const [dsHostRef, setDsHostRef] = useState("env:ANALYTICS_DATABASE_URL");
  const [dsDbName, setDsDbName] = useState("dlite_analytics");

  const loadAll = async () => {
    const [objs, srcs, usrs, logs] = await Promise.all([
      api.adminGetAllowedObjects(),
      api.adminGetDataSources(),
      api.adminGetUsers(),
      api.adminGetAuditLogs(),
    ]);
    setAllowedObjects(objs.items);
    setDataSources(srcs.items);
    setUsers(usrs.items);
    setAuditLogs(logs.items);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const toggleObject = async (obj: AllowedObjectItem) => {
    const updated = await api.adminToggleAllowedObject(obj.id, !obj.is_allowed);
    setAllowedObjects((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
    setBanner(
      `Table '${updated.table_name}' is now ${updated.is_allowed ? "ALLOWED" : "BLOCKED"}.`
    );
    const logs = await api.adminGetAuditLogs();
    setAuditLogs(logs.items);
  };

  const updateUserRole = async (u: User, role: UserRole) => {
    const updated = await api.adminUpdateUser(u.id, { role });
    setUsers((prev) => prev.map((x) => (x.id === updated.id ? { ...x, role: updated.role } : x)));
    setBanner(`Updated ${u.email} role to '${role}'.`);
    const logs = await api.adminGetAuditLogs();
    setAuditLogs(logs.items);
  };

  const toggleUserActive = async (u: User) => {
    const updated = await api.adminUpdateUser(u.id, { is_active: !u.is_active });
    setUsers((prev) =>
      prev.map((x) => (x.id === updated.id ? { ...x, is_active: updated.is_active } : x))
    );
    setBanner(`${u.email} is now ${updated.is_active ? "active" : "disabled"}.`);
    const logs = await api.adminGetAuditLogs();
    setAuditLogs(logs.items);
  };

  const handleSaveDataSource = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.adminSaveDataSource({
      name: dsName,
      description: dsDesc,
      db_type: dsType,
      host_ref: dsHostRef,
      database_name: dsDbName,
      is_active: true,
    });
    setDsName("");
    setDsDesc("");
    setBanner("Data source saved and audited.");
    await loadAll();
  };

  return (
    <AppShell>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <div className="bg-[#171e19] text-white border-2 border-black rounded-2xl p-6 neo-shadow-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-block bg-[#ffe17c] text-black text-xs font-bold uppercase px-3 py-0.5 rounded-full border border-black mb-2">
              Admin Governance Console
            </span>
            <h1 className="font-display text-3xl sm:text-4xl font-extrabold tracking-tighter">
              Data Sources, Allow-Lists &amp; Audit Trail
            </h1>
          </div>

          <div className="flex flex-wrap gap-2">
            {[
              { id: "allowlist", label: "Table Allow-List", icon: ShieldCheck },
              { id: "sources", label: "Data Sources", icon: Database },
              { id: "users", label: "Users & Roles", icon: Users },
              { id: "audit", label: "Audit Logs", icon: ScrollText },
            ].map((t) => {
              const Icon = t.icon;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id as typeof tab)}
                  className={`neo-btn-4 px-4 py-2 text-xs font-bold inline-flex items-center gap-1.5 ${
                    tab === t.id ? "bg-[#ffe17c] text-black" : "bg-white text-black"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{t.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {banner && (
          <div className="bg-[#ffe17c] border-2 border-black rounded-xl px-4 py-3 font-bold text-sm flex items-center justify-between">
            <span>{banner}</span>
            <button onClick={() => setBanner("")} className="underline text-xs">
              Dismiss
            </button>
          </div>
        )}

        {/* Tab 1: Allow-List */}
        {tab === "allowlist" && (
          <div className="bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4 space-y-4">
            <h2 className="font-display text-2xl font-extrabold tracking-tighter">
              Schema / Table Allow-List
            </h2>
            <p className="text-sm font-medium text-black/75">
              Only tables marked ALLOWED are shared with the AI model and
              permitted by the SQLGlot validator. Try toggling{" "}
              <code className="bg-[#f4f4f5] px-1.5 py-0.5 rounded border border-black">
                payroll_restricted
              </code>{" "}
              to test policy enforcement.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {allowedObjects.map((obj) => (
                <div
                  key={obj.id}
                  className={`border-2 border-black rounded-2xl p-4 flex items-center justify-between gap-4 ${
                    obj.is_allowed ? "bg-[#b7c6c2]/40" : "bg-[#f4f4f5]"
                  }`}
                >
                  <div>
                    <div className="font-display font-extrabold text-lg">
                      {obj.schema_name}.{obj.table_name}
                    </div>
                    <div className="text-xs font-medium text-black/75">
                      {obj.description}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => toggleObject(obj)}
                    className={`neo-btn-4 px-3.5 py-2 text-xs font-bold inline-flex items-center gap-1.5 shrink-0 ${
                      obj.is_allowed
                        ? "bg-[#ffe17c] text-black"
                        : "bg-[#171e19] text-white"
                    }`}
                  >
                    {obj.is_allowed ? (
                      <>
                        <Check className="w-3.5 h-3.5" /> ALLOWED
                      </>
                    ) : (
                      <>
                        <Lock className="w-3.5 h-3.5" /> BLOCKED
                      </>
                    )}
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 2: Data Sources */}
        {tab === "sources" && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4 space-y-4">
              <h2 className="font-display text-2xl font-extrabold tracking-tighter">
                Configured Data Sources
              </h2>
              <div className="space-y-3">
                {dataSources.map((ds) => (
                  <div
                    key={ds.id}
                    className="border-2 border-black rounded-xl p-4 bg-[#f4f4f5]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-display font-extrabold text-lg">
                        {ds.name}
                      </span>
                      <span className="text-xs font-bold bg-[#ffe17c] border-2 border-black rounded-md px-2 py-0.5 uppercase">
                        {ds.db_type}
                      </span>
                    </div>
                    <p className="text-xs font-medium mt-1">{ds.description}</p>
                    <div className="text-xs font-bold text-black/70 mt-2">
                      DB: {ds.database_name} · Secret Ref: {ds.host_ref}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-5 bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4">
              <h2 className="font-display text-2xl font-extrabold tracking-tighter mb-4">
                Register Data Source
              </h2>
              <form onSubmit={handleSaveDataSource} className="space-y-3">
                <input
                  required
                  value={dsName}
                  onChange={(e) => setDsName(e.target.value)}
                  placeholder="Source Name (e.g. EU Sales Replica)"
                  className="w-full border-2 border-black rounded-xl px-3 py-2 text-sm font-medium"
                />
                <input
                  value={dsDesc}
                  onChange={(e) => setDsDesc(e.target.value)}
                  placeholder="Description"
                  className="w-full border-2 border-black rounded-xl px-3 py-2 text-sm font-medium"
                />
                <select
                  value={dsType}
                  onChange={(e) => setDsType(e.target.value as "sqlite" | "postgresql")}
                  className="w-full border-2 border-black rounded-xl px-3 py-2 text-sm font-bold bg-[#ffe17c]"
                >
                  <option value="postgresql">PostgreSQL (Read-Only)</option>
                  <option value="sqlite">SQLite (Read-Only)</option>
                </select>
                <input
                  required
                  value={dsHostRef}
                  onChange={(e) => setDsHostRef(e.target.value)}
                  placeholder="Secret Reference (env:ANALYTICS_DATABASE_URL)"
                  className="w-full border-2 border-black rounded-xl px-3 py-2 text-sm font-medium"
                />
                <input
                  required
                  value={dsDbName}
                  onChange={(e) => setDsDbName(e.target.value)}
                  placeholder="Database Name"
                  className="w-full border-2 border-black rounded-xl px-3 py-2 text-sm font-medium"
                />
                <button
                  type="submit"
                  className="w-full neo-btn-4 bg-black text-[#ffe17c] py-2.5 text-sm font-bold"
                >
                  Save Data Source
                </button>
              </form>
            </div>
          </div>
        )}

        {/* Tab 3: Users & Roles */}
        {tab === "users" && (
          <div className="bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4 overflow-x-auto">
            <h2 className="font-display text-2xl font-extrabold tracking-tighter mb-4">
              Users &amp; Role-Based Access Control
            </h2>
            <table className="w-full text-left border-collapse text-sm">
              <thead className="bg-[#171e19] text-[#ffe17c]">
                <tr>
                  <th className="p-3 font-display uppercase text-xs">Name</th>
                  <th className="p-3 font-display uppercase text-xs">Email</th>
                  <th className="p-3 font-display uppercase text-xs">Role</th>
                  <th className="p-3 font-display uppercase text-xs">Status</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b border-black/15">
                    <td className="p-3 font-bold">{u.name}</td>
                    <td className="p-3 font-medium">{u.email}</td>
                    <td className="p-3">
                      <select
                        value={u.role}
                        onChange={(e) => updateUserRole(u, e.target.value as UserRole)}
                        className="border-2 border-black rounded-lg px-2.5 py-1 text-xs font-bold bg-[#ffe17c]"
                      >
                        <option value="business_user">business_user</option>
                        <option value="analyst">analyst</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                    <td className="p-3">
                      <button
                        type="button"
                        onClick={() => toggleUserActive(u)}
                        className={`neo-btn-4 px-3 py-1 text-xs font-bold ${
                          u.is_active ? "bg-[#b7c6c2]" : "bg-[#171e19] text-white"
                        }`}
                      >
                        {u.is_active ? "Active" : "Disabled"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Tab 4: Audit Logs */}
        {tab === "audit" && (
          <div className="bg-white border-2 border-black rounded-2xl p-6 neo-shadow-4 overflow-x-auto">
            <h2 className="font-display text-2xl font-extrabold tracking-tighter mb-4">
              Security &amp; Execution Audit Trail
            </h2>
            <table className="w-full text-left border-collapse text-xs sm:text-sm">
              <thead className="bg-[#171e19] text-[#ffe17c]">
                <tr>
                  <th className="p-3 font-display uppercase text-xs">Timestamp</th>
                  <th className="p-3 font-display uppercase text-xs">Actor</th>
                  <th className="p-3 font-display uppercase text-xs">Action</th>
                  <th className="p-3 font-display uppercase text-xs">Resource</th>
                  <th className="p-3 font-display uppercase text-xs">Metadata</th>
                </tr>
              </thead>
              <tbody>
                {auditLogs.map((log) => (
                  <tr key={log.id} className="border-b border-black/15">
                    <td className="p-3 whitespace-nowrap font-medium">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="p-3 font-bold">{log.actor_email}</td>
                    <td className="p-3">
                      <span className="bg-[#ffe17c] border border-black rounded px-2 py-0.5 text-xs font-bold">
                        {log.action}
                      </span>
                    </td>
                    <td className="p-3 font-medium">
                      {log.resource_type} #{log.resource_id}
                    </td>
                    <td className="p-3 font-mono text-xs text-black/80">
                      {JSON.stringify(log.metadata)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
