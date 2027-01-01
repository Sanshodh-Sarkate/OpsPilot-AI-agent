import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  RefreshCw,
  Trash2,
  Link2,
  Plus,
  X,
  ShieldCheck,
  ArrowLeft,
  Search,
} from "lucide-react";
import {
  getDbIntegrationApi,
  connectDbApi,
  updateDbApi,
  deleteDbApi,
} from "../api/adminApi";

// Custom PostgreSQL Elephant-inspired SVG icon
function PostgresIcon({ className = "w-6 h-6" }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <path d="M12 3c-4.5 0-7.5 2.5-7.5 6.5 0 2.5 1.2 4.5 3 5.7v4.3a1.5 1.5 0 0 0 3 0v-2.2c.5.1 1 .2 1.5.2s1-.1 1.5-.2v2.2a1.5 1.5 0 0 0 3 0v-4.3c1.8-1.2 3-3.2 3-5.7C19.5 5.5 16.5 3 12 3Z" />
      <circle cx="9.5" cy="8.5" r="0.8" fill="currentColor" />
      <circle cx="14.5" cy="8.5" r="0.8" fill="currentColor" />
      <path d="M12 11.5v4" />
    </svg>
  );
}

// Connector catalog items shown in the Connectors Directory modal
const CONNECTORS = [
  {
    id: "postgresql",
    name: "PostgreSQL",
    description:
      "Connect to a PostgreSQL database (pgAdmin, local, or cloud) to run queries and auto-discover tables.",
    available: true,
    iconBg: "bg-blue-50 text-blue-600 border-blue-200",
    renderIcon: () => <PostgresIcon className="w-5 h-5" />,
  },
];

export default function DatabaseIntegrationCard({ autoOpenIfDisconnected = false }) {
  const [integration, setIntegration] = useState(null);
  const [loading, setLoading] = useState(true);

  // Modal state: "directory" (Step 1) -> "form" (Step 2)
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalStep, setModalStep] = useState("directory");
  const [selectedConnector, setSelectedConnector] = useState(CONNECTORS[0]);
  const [searchQuery, setSearchQuery] = useState("");
  const hasAutoOpened = useRef(false);

  // Form states for connecting or updating the DB inside Step 2
  const [databaseUrl, setDatabaseUrl] = useState("");
  const [preferredTable, setPreferredTable] = useState("");

  // Action feedback states
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [modalError, setModalError] = useState("");
  const [success, setSuccess] = useState("");

  // Load existing database integration on mount (404 means not connected yet)
  const fetchIntegration = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getDbIntegrationApi();
      setIntegration(data);
    } catch (err) {
      if (err.response?.status === 404) {
        setIntegration(null);
        // First time clicking Add Connector tab with no DB connected -> open Connectors Directory
        if (autoOpenIfDisconnected && !hasAutoOpened.current) {
          hasAutoOpened.current = true;
          setModalStep("directory");
          setIsModalOpen(true);
        }
      } else {
        setError(err.response?.data?.detail || "Failed to load database integration.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIntegration();
  }, []);

  // Open Step 1 (Connectors Directory)
  const openDirectoryModal = () => {
    setModalError("");
    setSearchQuery("");
    setDatabaseUrl("");
    setPreferredTable("");
    setModalStep("directory");
    setIsModalOpen(true);
  };

  // Select an available connector in Step 1 -> go to Step 2
  const handleSelectConnector = (connector) => {
    if (!connector.available) return;
    setSelectedConnector(connector);
    setModalError("");
    setModalStep("form");
  };

  // Open Step 2 directly when updating an existing DB connection
  const openUpdateModal = () => {
    setSelectedConnector(CONNECTORS[0]);
    setModalError("");
    setDatabaseUrl("");
    setPreferredTable(integration?.table_name || "");
    setModalStep("form");
    setIsModalOpen(true);
  };

  const closeModal = () => {
    if (submitting) return;
    setIsModalOpen(false);
    setModalError("");
  };

  // Handle Connect (POST) or Update (PUT) from Step 2
  const handleSubmit = async (e) => {
    e.preventDefault();
    setModalError("");
    setError("");
    setSuccess("");
    setSubmitting(true);

    const payload = {
      database_url: databaseUrl.trim(),
      preferred_table: preferredTable.trim() || null,
    };

    try {
      const data = integration
        ? await updateDbApi(payload)
        : await connectDbApi(payload);

      setIntegration(data);
      setDatabaseUrl("");
      setPreferredTable("");
      setIsModalOpen(false);
      setSuccess(
        integration
          ? "Database connection updated and schema re-discovered!"
          : "Database connected and tables auto-discovered!"
      );
    } catch (err) {
      setModalError(
        err.response?.data?.detail || "Could not connect to database. Check your URL."
      );
    } finally {
      setSubmitting(false);
    }
  };

  // Handle Disconnect (DELETE)
  const handleDisconnect = async () => {
    if (!window.confirm("Are you sure you want to disconnect this database?")) {
      return;
    }

    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      await deleteDbApi();
      setIntegration(null);
      setSuccess("Database disconnected successfully.");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to disconnect database.");
    } finally {
      setSubmitting(false);
    }
  };

  // Filter connectors in the directory by search query
  const filteredConnectors = CONNECTORS.filter(
    (c) =>
      c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.description.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Helper to render key -> column mapping badges
  const renderMappingList = (mapping) => {
    const entries = Object.entries(mapping || {});
    if (entries.length === 0) {
      return <p className="text-xs text-slate-400 italic">No fields mapped</p>;
    }
    return (
      <div className="space-y-1.5">
        {entries.map(([logicalField, dbColumn]) => (
          <div
            key={logicalField}
            className="flex items-center justify-between text-xs bg-white px-2.5 py-1.5 rounded border border-slate-200"
          >
            <span className="font-medium text-slate-600">{logicalField}</span>
            <span className="font-mono text-slate-800 bg-slate-100 px-1.5 py-0.5 rounded">
              {dbColumn}
            </span>
          </div>
        ))}
      </div>
    );
  };

  return (
    <>
      {/* Top Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Connect Database
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Connect OpsPilot to the external database you already use.
          </p>
        </div>

        {!loading && !integration && (
          <button
            type="button"
            onClick={openDirectoryModal}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition cursor-pointer self-start sm:self-auto"
          >
            <Plus className="w-4 h-4" />
            Connect
          </button>
        )}
      </div>

      {/* Feedback Alerts */}
      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}
      {success && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-emerald-700">
          {success}
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center text-sm text-slate-500">
          Checking connected database...
        </div>
      )}

      {/* Empty State (shown when modal is closed and no DB is connected) */}
      {!loading && !integration && (
        <div className="bg-white border border-slate-200 rounded-2xl shadow-sm py-16 px-6 flex flex-col items-center justify-center text-center">
          <div className="p-3 bg-slate-100 text-slate-500 rounded-full mb-4">
            <Link2 className="w-6 h-6" />
          </div>
          <h3 className="text-base font-semibold text-slate-900">
            No database connected yet
          </h3>
          <p className="mt-1.5 max-w-md text-sm text-slate-500">
            Database connectors shape how OpsPilot works with you. Hook up your
            external database, and OpsPilot will query and automate work there.
          </p>
          <button
            type="button"
            onClick={openDirectoryModal}
            className="mt-5 px-4 py-2 text-sm font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-200 rounded-lg transition cursor-pointer"
          >
            Connect your first database
          </button>
        </div>
      )}

      {/* Connected View: Discovered Tables + Actions */}
      {!loading && integration && (
        <div className="bg-white border border-slate-200 rounded-2xl shadow-sm p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl border border-blue-200">
                <PostgresIcon className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  PostgreSQL Database
                </h3>
                <p className="text-xs text-slate-500">
                  Auto-discovered Order &amp; Payment tables
                </p>
              </div>
            </div>

            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200 self-start sm:self-auto">
              <CheckCircle2 className="w-3.5 h-3.5" />
              Connected ({integration.connector_type})
            </span>
          </div>

          {/* Side-by-side Auto-Discovered Order & Payment Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Order Table
                </span>
                <span className="text-xs font-mono font-semibold text-blue-700 bg-blue-50 px-2 py-0.5 rounded border border-blue-200">
                  {integration.table_name}
                </span>
              </div>
              {renderMappingList(integration.field_mapping)}
            </div>

            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Payment Table
                </span>
                {integration.payment_table_name ? (
                  <span className="text-xs font-mono font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                    {integration.payment_table_name}
                  </span>
                ) : (
                  <span className="text-xs text-slate-400 italic">Not detected</span>
                )}
              </div>
              {renderMappingList(integration.payment_field_mapping)}
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center gap-3 pt-1">
            <button
              type="button"
              onClick={openUpdateModal}
              className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 transition cursor-pointer"
            >
              <RefreshCw className="w-4 h-4" />
              Update DB
            </button>

            <button
              type="button"
              onClick={handleDisconnect}
              disabled={submitting}
              className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium text-red-600 bg-white border border-red-200 rounded-lg hover:bg-red-50 transition disabled:opacity-50 cursor-pointer"
            >
              <Trash2 className="w-4 h-4" />
              {submitting ? "Disconnecting..." : "Disconnect"}
            </button>
          </div>
        </div>
      )}

      {/* Connectors Directory & Connection Settings Modal */}
      {isModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/55 backdrop-blur-xs p-4"
          onClick={closeModal}
        >
          <div
            className="w-full max-w-2xl bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 bg-slate-50">
              <div className="flex items-center gap-2.5">
                {modalStep === "form" && !integration && (
                  <button
                    type="button"
                    onClick={() => {
                      setModalStep("directory");
                      setModalError("");
                    }}
                    className="p-1.5 text-slate-500 hover:text-slate-800 rounded-lg hover:bg-slate-200/70 transition cursor-pointer"
                    title="Back to Connectors Directory"
                  >
                    <ArrowLeft className="w-4 h-4" />
                  </button>
                )}
                <h4 className="text-base font-semibold text-slate-900">
                  {modalStep === "directory"
                    ? "Connectors Directory"
                    : integration
                    ? "Update PostgreSQL Connection"
                    : `Connect ${selectedConnector.name}`}
                </h4>
              </div>
              <button
                type="button"
                onClick={closeModal}
                className="p-1 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-200/60 transition cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Step 1: Connectors Directory (matches first reference image) */}
            {modalStep === "directory" && (
              <div className="p-6 space-y-4">
                {/* Search Input */}
                <div className="relative">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search database connectors — postgres..."
                    className="w-full pl-10 pr-4 py-2.5 text-sm border border-blue-400 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>

                {/* 2-Column Connector Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-[380px] overflow-y-auto pr-1">
                  {filteredConnectors.map((connector) => (
                    <button
                      key={connector.id}
                      type="button"
                      disabled={!connector.available}
                      onClick={() => handleSelectConnector(connector)}
                      className={`flex items-start gap-3.5 p-4 rounded-xl border text-left transition ${
                        connector.available
                          ? "border-slate-200 bg-white hover:border-blue-400 hover:bg-blue-50/30 cursor-pointer shadow-xs"
                          : "border-slate-200 bg-slate-50 opacity-65 cursor-not-allowed"
                      }`}
                    >
                      <div
                        className={`p-2.5 rounded-xl border shrink-0 ${connector.iconBg}`}
                      >
                        {connector.renderIcon()}
                      </div>
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-slate-900">
                            {connector.name}
                          </span>
                          {!connector.available && (
                            <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-slate-200 text-slate-600">
                              Soon
                            </span>
                          )}
                        </div>
                        <p className="mt-1 text-xs text-slate-500 leading-relaxed">
                          {connector.description}
                        </p>
                      </div>
                    </button>
                  ))}

                  {filteredConnectors.length === 0 && (
                    <p className="col-span-2 text-center text-sm text-slate-400 py-8">
                      No connectors match &quot;{searchQuery}&quot;
                    </p>
                  )}
                </div>
              </div>
            )}

            {/* Step 2: Connection Settings Form */}
            {modalStep === "form" && (
              <form onSubmit={handleSubmit} className="p-6 space-y-4">
                {modalError && (
                  <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
                    {modalError}
                  </div>
                )}

                <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <div className={`p-2 rounded-lg border ${selectedConnector.iconBg}`}>
                    {selectedConnector.renderIcon()}
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-slate-900">
                      {selectedConnector.name}
                    </div>
                    <div className="text-xs text-slate-500">
                      PostgreSQL protocol connection
                    </div>
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    PostgreSQL Connection URL
                  </label>
                  <input
                    type="text"
                    required
                    value={databaseUrl}
                    onChange={(e) => setDatabaseUrl(e.target.value)}
                    placeholder="postgresql://user:password@host:5432/dbname"
                    className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 font-mono"
                  />
                  <p className="mt-1 text-xs text-slate-500">
                    Works with pgAdmin, Render, Neon, Supabase, or any reachable PostgreSQL server.
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    Preferred Order Table{" "}
                    <span className="text-slate-400 font-normal">(Optional)</span>
                  </label>
                  <input
                    type="text"
                    value={preferredTable}
                    onChange={(e) => setPreferredTable(e.target.value)}
                    placeholder="e.g. client_sales_orders (leave blank to auto-detect)"
                    className="w-full px-3.5 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>

                {/* Security Notice */}
                <div className="flex items-start gap-2 p-3 rounded-lg bg-blue-50/70 border border-blue-100 text-xs text-blue-800">
                  <ShieldCheck className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
                  <span>
                    Your connection string is encrypted with Fernet before saving. OpsPilot
                    will automatically inspect and map your Order &amp; Payment tables.
                  </span>
                </div>

                {/* Modal Footer */}
                <div className="flex items-center justify-end gap-3 pt-2">
                  <button
                    type="button"
                    onClick={closeModal}
                    disabled={submitting}
                    className="px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 transition cursor-pointer"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition disabled:opacity-50 cursor-pointer"
                  >
                    <Link2 className="w-4 h-4" />
                    {submitting
                      ? "Connecting..."
                      : integration
                      ? "Save & Re-discover"
                      : "Connect & Discover"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
}
