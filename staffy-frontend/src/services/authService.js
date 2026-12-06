import axios from "axios";

import { API_BASE_URL } from "../config";

export const login = async (username, password) => {
  try {
    const response = await axios.post(`${API_BASE_URL}/users/login`, {
      username,
      password,
    });

    return response.data;
  } catch (error) {
    return Promise.reject(error);
  }
};

// Demo mode only: the fixed demo accounts (empty list when demo mode is off).
export const getDemoAccounts = async () => {
  try {
    const response = await axios.get(`${API_BASE_URL}/demo/accounts`);
    return Array.isArray(response.data) ? response.data : [];
  } catch {
    return [];
  }
};

export const demoLogin = async (role) => {
  const response = await axios.post(`${API_BASE_URL}/demo/login`, { role });
  return response.data;
};

export const getCurrentUser = async () => {
  const token = localStorage.getItem("token");

  const response = await axios.get(`${API_BASE_URL}/users/me`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return response.data;
};
