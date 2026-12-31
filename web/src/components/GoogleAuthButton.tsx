import { GoogleLogin } from "@react-oauth/google";
import { useState } from "react";

import { useGoogleLoginMutation } from "../api";
import { useCompleteAuth } from "../features/auth/useCompleteAuth";

export default function GoogleAuthButton() {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
  const [googleLogin, { isError }] = useGoogleLoginMutation();
  const [googleError, setGoogleError] = useState(false);
  const completeAuth = useCompleteAuth();

  if (!clientId) return null;

  return (
    <>
      <div style={{ display: "flex", alignItems: "center", gap: 8, margin: "1rem 0" }}>
        <hr style={{ flex: 1 }} />
        <span>or</span>
        <hr style={{ flex: 1 }} />
      </div>
      <GoogleLogin
        onSuccess={async (r) => {
          if (!r.credential) {
            setGoogleError(true);
            return;
          }
          setGoogleError(false);
          try {
            const tokens = await googleLogin({ credential: r.credential }).unwrap();
            completeAuth(tokens);
          } catch {
            // isError renders the alert below
          }
        }}
        onError={() => setGoogleError(true)}
      />
      {(googleError || isError) && <p role="alert">Google sign-in failed.</p>}
    </>
  );
}
