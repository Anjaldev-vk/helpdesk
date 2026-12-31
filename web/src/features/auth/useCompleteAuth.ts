import { useNavigate } from "react-router-dom";

import { api, type Tokens } from "../../api";
import { useAppDispatch } from "../../hooks";
import { loggedIn } from "./authSlice";

export function useCompleteAuth() {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  return (tokens: Tokens) => {
    dispatch(loggedIn(tokens));
    dispatch(api.util.prefetch("me", undefined, { force: true }));
    navigate("/tickets");
  };
}
