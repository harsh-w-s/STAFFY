import axios from "axios";

import { API_BASE_URL } from "../config";

const getAuthHeader = () => {
  const token = localStorage.getItem("token");

  return {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  };
};

export const getAdminDashboard = async () => {
  const response = await axios.get(
    `${API_BASE_URL}/dashboard/admin`,
    getAuthHeader(),
  );

  return response.data;
};

export const getManagerDashboard = async () => {
  const response = await axios.get(
    `${API_BASE_URL}/dashboard/manager`,
    getAuthHeader(),
  );

  return response.data;
};

export const getEmployeeDashboard = async () => {
  const response = await axios.get(
    `${API_BASE_URL}/dashboard/employee`,
    getAuthHeader(),
  );

  return response.data;
};
