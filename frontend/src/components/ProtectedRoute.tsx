import React from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import type { AuthUser } from "../types/campus";

interface ProtectedRouteProps {
  allowedRoles: AuthUser["role"][];
  children: React.ReactNode;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ allowedRoles, children }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="text-sm font-semibold text-slate-600">Verifying campus session…</div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (!allowedRoles.includes(user.role)) {
    const target = user.role === "admin" ? "/admin" : user.role === "faculty" ? "/faculty" : "/student";
    return <Navigate to={target} replace />;
  }

  return <>{children}</>;
};
