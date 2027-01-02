import { Navigate, Outlet } from "react-router-dom";

import { useMeQuery } from "../api";
import { useAppSelector } from "../hooks";
import { useOrgSocket } from "../useOrgSocket";
import AppLayout from "./AppLayout";

function Realtime() {
  const { data: me } = useMeQuery();
  useOrgSocket(me?.organizations[0]?.id);
  return null;
}

export default function ProtectedRoute() {
  const signedIn = useAppSelector((s) => Boolean(s.auth.accessToken || s.auth.refreshToken));
  if (!signedIn) return <Navigate to="/login" replace />;
  return (
    <>
      <Realtime />
      <AppLayout>
        <Outlet />
      </AppLayout>
    </>
  );
}
