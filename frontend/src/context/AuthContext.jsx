
import React, { createContext, useReducer } from "react";

export const AuthContext = createContext();

const INITIAL_STATE = {
  user: JSON.parse(localStorage.getItem("user")) || null,
};

function reducer(state, action) {
  switch (action.type) {
    case "LOGIN_SUCCESS":
      // Save user object: { username, uuid }
      localStorage.setItem("user", JSON.stringify(action.payload));
      return { user: action.payload };

    case "LOGOUT":
      localStorage.removeItem("user");
      return { user: null };

    default:
      return state;
  }
}

export const AuthContextProvider = ({ children }) => {
  const [state, dispatch] = useReducer(reducer, INITIAL_STATE);

  return (
    <AuthContext.Provider value={{ user: state.user, dispatch }}>
      {children}
    </AuthContext.Provider>
  );
};
