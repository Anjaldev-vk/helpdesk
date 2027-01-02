import { GoogleLogin } from "@react-oauth/google";
import { useState } from "react";

import { useGoogleLoginMutation } from "../api";
import { useCompleteAuth } from "../features/auth/useCompleteAuth";
import { ErrorMessage } from "./ui";

export default function GoogleAuthButton() {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
  const [googleLogin, { isError }] = useGoogleLoginMutation();
  const [googleError, setGoogleError] = useState(false);
  const completeAuth = useCompleteAuth();

  if (!clientId) return null;

  return (
    <div className="mt-5">
      <div className="relative my-5 flex items-center">
        <div className="grow border-t border-line" />
        <span className="mx-3 shrink text-xs font-medium text-ink-muted">or</span>
        <div className="grow border-t border-line" />
      </div>
      <div className="flex justify-center">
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
      </div>
      {(googleError || isError) && (
        <ErrorMessage message="Google sign-in failed." className="mt-3" />
      )}
    </div>
  );
}
