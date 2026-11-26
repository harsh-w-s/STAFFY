import axios from "axios";

const API_BASE_URL = "http://localhost:8080";

export const getEmployees = async () => {
  const token = localStorage.getItem("token");

  const response = await axios.get(`${API_BASE_URL}/users/employees`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return response.data;
};

export const getUsers = async (page = 0) => {
  const token = localStorage.getItem("token");

  const response = await axios.get(`${API_BASE_URL}/users?page=${page}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return response.data;
};

export const getUsersUnderManager = async (page = 0) => {
  const token = localStorage.getItem("token");

  const response = await axios.get(`${API_BASE_URL}/users/team?page=${page}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return response.data;
};
