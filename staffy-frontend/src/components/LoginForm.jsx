import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useContext } from "react";
import { AuthContext } from "../context/AuthContext";
import { getDemoAccounts } from "../services/authService";
import {
  UsersIcon,
  UserIcon,
  LockIcon,
  ArrowRightIcon,
  BriefcaseIcon,
  ShieldIcon,
  SparklesIcon,
} from "lucide-react";

const DEMO_ROLE_INFO = {
  EMPLOYEE: { label: "Employee", icon: UserIcon },
  MANAGER: { label: "Manager", icon: BriefcaseIcon },
  ADMIN: { label: "Admin", icon: ShieldIcon },
};

function LoginForm() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const { login, loginAsDemo } = useContext(AuthContext);

  const [errorMessage, setErrorMessage] = useState("");
  const [demoAccounts, setDemoAccounts] = useState([]);
  const [demoLoading, setDemoLoading] = useState(null);

  const navigate = useNavigate();

  // Demo mode: the backend lists the demo accounts (empty when demo mode is off).
  useEffect(() => {
    getDemoAccounts().then(setDemoAccounts);
  }, []);

  const handleDemoLogin = async (role) => {
    setErrorMessage("");
    setDemoLoading(role);
    try {
      await loginAsDemo(role);
      navigate("/dashboard");
    } catch {
      setErrorMessage("Demo login failed, please try again");
    } finally {
      setDemoLoading(null);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setErrorMessage("");

    try {
      const data = await login(username, password);

      console.log("Logged in: ", data);
      navigate("/dashboard");
    } catch (error) {
      setErrorMessage("Incorrect username or password");

      console.log(error);
    }
  };

  return (
    <div className="min-h-screen bg-gray-100 flex items-center justify-center p-8">
      <div className="bg-white border border-gray-200 rounded-2xl p-10 w-full max-w-sm shadow-sm">
        {/* Logo */}
        <div className="flex items-center justify-center gap-2.5 mb-1">
          <div className="w-9 h-9 rounded-xl bg-blue-700 flex items-center justify-center text-white">
            <UsersIcon size={18} />
          </div>
          <span className="text-2xl font-medium tracking-tight">Staffy</span>
        </div>
        <p className="text-center text-sm text-gray-500 mb-8">
          Sign in to your workspace
        </p>

        <form onSubmit={handleLogin}>
          {/* Username */}
          <div className="mb-4">
            <label className="block text-xs font-medium text-gray-500 mb-1.5">
              Username
            </label>
            <div className="relative">
              <UserIcon
                size={15}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
              />
              <input
                type="text"
                placeholder="Enter your username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full h-10 pl-9 pr-3 bg-gray-50 border border-gray-200 rounded-lg text-sm outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100 focus:bg-white transition"
              />
            </div>
          </div>

          {/* Password */}
          <div className="mb-1">
            <label className="block text-xs font-medium text-gray-500 mb-1.5">
              Password
            </label>
            <div className="relative">
              <LockIcon
                size={15}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
              />
              <input
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full h-10 pl-9 pr-3 bg-gray-50 border border-gray-200 rounded-lg text-sm outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100 focus:bg-white transition"
              />
            </div>
          </div>

          <div className="mb-5" />

          {errorMessage && (
            <p className="text-red-500 text-sm mb-2">{errorMessage}</p>
          )}

          {/* Login */}
          <button
            type="submit"
            className="w-full h-10 bg-blue-700 hover:bg-blue-800 text-white text-sm font-medium rounded-lg flex items-center justify-center gap-2 transition active:scale-[0.98]"
          >
            Sign in <ArrowRightIcon size={15} />
          </button>
        </form>

        {/* One-click demo login (only shown in demo mode) */}
        {demoAccounts.length > 0 && (
          <div className="mt-6 pt-5 border-t border-gray-200">
            <p className="flex items-center justify-center gap-1.5 text-xs font-medium text-gray-500 mb-3">
              <SparklesIcon size={13} className="text-blue-700" />
              Try the demo, no sign-up needed
            </p>
            <div className="grid grid-cols-3 gap-2">
              {demoAccounts.map((account) => {
                const info = DEMO_ROLE_INFO[account.role];
                const Icon = info?.icon ?? UserIcon;
                return (
                  <button
                    key={account.role}
                    type="button"
                    onClick={() => handleDemoLogin(account.role)}
                    disabled={demoLoading !== null}
                    title={`Sign in as ${account.name}`}
                    className="flex flex-col items-center gap-1 py-2.5 border border-gray-200 rounded-lg text-xs text-gray-700 hover:border-blue-600 hover:bg-blue-50 disabled:opacity-60 transition"
                  >
                    <Icon size={16} className="text-blue-700" />
                    {demoLoading === account.role
                      ? "Signing in…"
                      : (info?.label ?? account.role)}
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default LoginForm;
