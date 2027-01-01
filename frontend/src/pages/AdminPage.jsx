import { useState } from "react";
import { Users, Plug, Shield, FileText } from "lucide-react";
import TeamManagementCard from "../components/TeamManagementCard";
import DatabaseIntegrationCard from "../components/DatabaseIntegrationCard";

// Admin sidebar navigation items
const ADMIN_TABS = [
  {
    id: "team",
    label: "Team Management",
    description: "Add & manage staff roles",
    icon: Users,
  },
  {
    id: "connectors",
    label: "Add Connector",
    description: "Connect external databases",
    icon: Plug,
  },
];

export default function AdminPage() {
  const [activeTab, setActiveTab] = useState("team");

  return (
    <div className="min-h-[calc(100vh-68px)] bg-slate-50 flex flex-col md:flex-row">
      {/* Admin Operations Sidebar */}
      <aside className="w-full md:w-64 bg-slate-900 text-slate-100 border-b md:border-b-0 md:border-r border-slate-800 p-4 shrink-0">
        <div className="flex items-center gap-2.5 px-2 pb-4 mb-3 border-b border-slate-800">
          <div className="p-1.5 bg-blue-600 text-white rounded-lg">
            <Shield className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white">Admin Console</h2>
            <p className="text-xs text-slate-400">Organization settings</p>
          </div>
        </div>

        <nav className="flex md:flex-col gap-1.5 overflow-x-auto">
          {ADMIN_TABS.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-left transition cursor-pointer shrink-0 ${
                  isActive
                    ? "bg-blue-600 text-white shadow-sm"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                <Icon
                  className={`w-4 h-4 shrink-0 ${
                    isActive ? "text-white" : "text-slate-400"
                  }`}
                />
                <div>
                  <div className="text-sm font-semibold leading-tight">
                    {tab.label}
                  </div>
                  <div
                    className={`text-xs hidden md:block mt-0.5 ${
                      isActive ? "text-blue-100" : "text-slate-400"
                    }`}
                  >
                    {tab.description}
                  </div>
                </div>
              </button>
            );
          })}
        </nav>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 p-6 sm:p-8 overflow-y-auto">
        <div className="max-w-5xl mx-auto space-y-6">
          {activeTab === "team" && (
            <>
              <div>
                <h1 className="text-2xl font-bold text-slate-900">
                  Team Management
                </h1>
                <p className="mt-1 text-sm text-slate-500">
                  Invite Employees, Managers, and Admins to your organization.
                </p>
                </div>
              <TeamManagementCard />
            </>
          )}

          {activeTab === "connectors" && (
            <DatabaseIntegrationCard autoOpenIfDisconnected />
          )}
        </div>
      </main>
    </div>
  );
}
