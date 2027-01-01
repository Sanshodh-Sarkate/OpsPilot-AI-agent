import { useEffect, useState } from "react";
import { createUserApi, listUsersApi, updateUserApi } from "../api/adminApi";
import { useAuth } from "../context/AuthContext";
import { Component } from "lucide-react";

// Admin card to create, list, and manage organization team members
export default function TeamManagementCard() {
    const { user: currentUser } = useAuth();

const [users, setUsers] = useState([]);
const [loading, setLoading] = useState(true);
const [error, setError] = useState("");
const [success, setSuccess] = useState("");


const [form, setForm] = useState({
  name: "",
  email: "",
  password: "",
  role: "Employee",
});

const [creating, setCreating] = useState(false);


// fetch all user hat admin create 
const fetchUsers  = async() => {
   try {
      const data  =  await  listUsersApi();
      setUsers(data);
   }catch(err){
     setError(err.response?.data?.detail || "Failed to load users.");       
   }finally {
    setLoading(false)
   }
}

// run this use effect when Component loaded   
useEffect(()=> {
    fetchUsers()
} , [])


// handle the  create user  function  
const handleCreate = async (e) =>{
    e.preventDefault();
    setError("")
    setSuccess("")
    setCreating(true)

    try{
        const newUser =  await createUserApi(form)
        setUsers((prev) => [newUser , ...prev])
        setForm({ name: "", email: "", password: "", role: "Employee" });
        setSuccess(`User ${newUser.name} (${newUser.role}) created.`);
    } catch (err) {
        setError(err.response?.data?.detail || "Could not create user.");
    } finally {
        setCreating(false);
    }
};




  const handleRoleChange = async (userId, newRole) => {
    setError("");
    setSuccess("");
    try {
      const updated = await updateUserApi(userId, { role: newRole });
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
      setSuccess(`Updated ${updated.name}'s role to ${updated.role}.`);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update role.");
    }
  };

  const handleToggleActive = async (targetUser) => {
    setError("");
    setSuccess("");
    try {
      const updated = await updateUserApi(targetUser.id, {
        is_active: !targetUser.is_active,
      });
      setUsers((prev) => prev.map((u) => (u.id === targetUser.id ? updated : u)));
      setSuccess(
        `${updated.name} is now ${updated.is_active ? "Active" : "Disabled"}.`
      );
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update status.");
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">Team & User Management</h3>
          <p className="text-sm text-slate-500">Add Employees and Managers to your organization.</p>
        </div>
        <span className="text-xs font-medium bg-slate-100 text-slate-700 px-3 py-1 rounded-full">
          {users.length} Users
        </span>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 px-4 py-2.5 text-sm text-red-700">
          {error}
        </div>
      )}
      {success && (
        <div className="mb-4 rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-sm text-emerald-700">
          {success}
        </div>
      )}

      {/* Add Team Member Form */}
      <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-5 gap-3 mb-6">
        <input
          type="text"
          required
          minLength={2}
          placeholder="Full Name"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <input
          type="email"
          required
          placeholder="Email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <input
          type="password"
          required
          minLength={8}
          placeholder="Password (8+ chars)"
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <select
          value={form.role}
          onChange={(e) => setForm({ ...form, role: e.target.value })}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="Employee">Employee</option>
          <option value="Manager">Manager</option>
          <option value="Admin">Admin</option>
        </select>
        <button
          type="submit"
          disabled={creating}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-semibold rounded-lg cursor-pointer"
        >
          {creating ? "Adding..." : "Add User"}
        </button>
      </form>

      {/* Users Table */}
      {loading ? (
        <p className="text-sm text-slate-500">Loading team members...</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2.5 px-3">Name</th>
                <th className="py-2.5 px-3">Email</th>
                <th className="py-2.5 px-3">Role</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3">Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isSelf = u.id === currentUser?.id;
                return (
                  <tr key={u.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="py-3 px-3 font-medium text-slate-900">
                      {u.name} {isSelf && <span className="text-xs text-slate-400">(You)</span>}
                    </td>
                    <td className="py-3 px-3 text-slate-600">{u.email}</td>
                    <td className="py-3 px-3">
                      <select
                        disabled={isSelf}
                        value={u.role}
                        onChange={(e) => handleRoleChange(u.id, e.target.value)}
                        className="px-2.5 py-1 border border-slate-300 rounded-md text-xs bg-white disabled:bg-slate-100"
                      >
                        <option value="Employee">Employee</option>
                        <option value="Manager">Manager</option>
                        <option value="Admin">Admin</option>
                      </select>
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                          u.is_active
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-red-100 text-red-800"
                        }`}
                      >
                        {u.is_active ? "Active" : "Disabled"}
                      </span>
                    </td>
                    <td className="py-3 px-3">
                      <button
                        type="button"
                        disabled={isSelf}
                        onClick={() => handleToggleActive(u)}
                        className="px-3 py-1 text-xs font-medium border border-slate-300 rounded-md hover:bg-slate-100 disabled:opacity-40 cursor-pointer"
                      >
                        {u.is_active ? "Disable" : "Enable"}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}